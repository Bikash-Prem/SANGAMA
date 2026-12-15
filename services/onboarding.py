"""Sell on SANGAMA, part 1: a person applies to sell, a coordinator verifies them in person.

    DRAFT --submit--> SUBMITTED --verify--> VERIFIED --admin--> SUSPENDED --admin--> VERIFIED
                          |  \\-- reject --> REJECTED (reason shown)    (resubmit after fixing)
                          \\---- changes --> DRAFT (what to fix is shown)

The applicant is a buyer account until verified. Verification creates the maker record (the same one
coordinators have always registered) and turns the account into a maker; from then on every existing
maker feature (mandates, orders, earnings) applies.

KYC is SIMULATED: no Aadhaar, PAN, bank or ID document is collected. A coordinator ticks "verified in
person" and leaves a note. Nothing here approves, prices or commits an offer: that stays with the guard.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.auth import Actor, Forbidden, Role, require
from api.observability import current_trace_id
from common import crypto
from db import eventstore
from db.models import (
    ClusterRecord,
    ConsentRecord,
    CraftRecord,
    Listing,
    MakerConsentRecord,
    MakerProfile,
    MakerProof,
    MakerRecord,
    MakerVerification,
    NotificationRecord,
    UserRecord,
)
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound

CONSENT_ITEMS = ("passport", "photos", "signals")
ID_CONSENT = "id_check"  # a separate, required yes: "a coordinator may look at my ID photo; it is deleted after"
ID_TYPES = ("AADHAAR", "PAN", "VOTER", "OTHER")
MIN_WORK_PHOTOS, MAX_WORK_PHOTOS = 2, 4
PROOFS_PER_HOUR = 12
# onboarding consent -> the existing per-item consent it becomes when the maker record is created
CONSENT_MAP = {"passport": "story_public", "photos": "photo"}
EDITABLE = ("DRAFT", "REJECTED")  # a rejected applicant may fix the answers and apply again
LANGS = ("kn", "en")


def _mask(login: str) -> str:
    return "••••" + login[-4:] if len(login) > 4 else "••••"


class OnboardingMixin(ServiceBase):
    # ------------------------------------------------------------------ helpers
    def _user_id_of(self, s: Session, actor: Actor) -> str:
        """Makers carry their maker id in the token; notifications and profiles hang off the user."""
        if actor.role is Role.MAKER:
            u = s.execute(select(UserRecord).where(UserRecord.maker_id == actor.actor_id)).scalar_one_or_none()
            if u is None:
                raise NotFound("no account for this maker")
            return u.user_id
        return actor.actor_id

    def notify(self, s: Session, user_id: str, kind: str, text: str, link: str = "") -> None:
        s.add(NotificationRecord(user_id=user_id, kind=kind, text=text[:300], link=link, created_at=self.clock.now()))

    def _notify_staff(self, s: Session, cluster_id: str | None, kind: str, text: str, link: str) -> None:
        q = select(UserRecord).where(UserRecord.role == "coordinator", UserRecord.active.is_(True))
        for u in s.execute(q).scalars():
            if not u.cluster or u.cluster == cluster_id:
                self.notify(s, u.user_id, kind, text, link)

    def _audit(self, s: Session, stream: str, type_: str, data: dict, actor: Actor) -> None:
        eventstore.append(s, stream, type_, data, actor.label, self.clock.now(), current_trace_id())

    def _profile_of(self, s: Session, actor: Actor, create: bool = False) -> MakerProfile | None:
        uid = self._user_id_of(s, actor)
        p = s.execute(select(MakerProfile).where(MakerProfile.user_id == uid)).scalar_one_or_none()
        if p is None and create:
            p = MakerProfile(profile_id=new_id("mpf"), user_id=uid, created_at=self.clock.now())
            s.add(p)
            s.flush()
        return p

    def _consents_of(self, s: Session, profile_id: str) -> dict[str, bool | None]:
        out: dict[str, bool | None] = dict.fromkeys((*CONSENT_ITEMS, ID_CONSENT))
        rows = s.execute(select(MakerConsentRecord).where(MakerConsentRecord.profile_id == profile_id)
                         .order_by(MakerConsentRecord.id)).scalars()
        for r in rows:
            out[r.item] = r.granted
        return out

    def _proof_summary(self, s: Session, profile_id: str) -> dict:
        rows = list(s.execute(select(MakerProof.proof_id, MakerProof.kind).where(MakerProof.profile_id == profile_id)
                              .order_by(MakerProof.created_at)))
        return {"work": [r[0] for r in rows if r[1] == "WORK"], "id": next((r[0] for r in rows if r[1] == "ID"), None)}

    def _profile_view(self, s: Session, p: MakerProfile, staff: bool = False) -> dict:
        out = {"profile_id": p.profile_id, "status": p.status, "step": p.step, "name": p.name, "village": p.village,
               "cluster_id": p.cluster_id, "craft_id": p.craft_id, "years": p.years, "language": p.language,
               "weekly_capacity": p.weekly_capacity, "story": p.story, "status_reason": p.status_reason,
               "maker_id": p.maker_id, "consents": self._consents_of(s, p.profile_id),
               "credential_ref": p.credential_ref, "reference_person": p.reference_person, "id_type": p.id_type,
               "proof": self._proof_summary(s, p.profile_id),
               "submitted_at": p.submitted_at.isoformat() if p.submitted_at else None}
        if staff:
            u = s.get(UserRecord, p.user_id)
            out["phone_masked"] = _mask(u.login_enc) if u else None
        return out

    # ------------------------------------------------------------------ the applicant
    def my_sell_profile(self, actor: Actor) -> dict:
        require(actor, "sell.apply")
        with self.tx() as s:
            p = self._profile_of(s, actor)
            return {"profile": self._profile_view(s, p) if p else None,
                    "clusters": [{"cluster_id": c.cluster_id, "name": c.name, "craft_id": c.craft_id}
                                 for c in s.execute(select(ClusterRecord)).scalars()],
                    "crafts": [{"craft_id": c.craft_id, "name": c.name}
                               for c in s.execute(select(CraftRecord)).scalars()]}

    def save_sell_profile(self, actor: Actor, fields: dict, step: int) -> dict:
        require(actor, "sell.apply")
        with self.tx() as s:
            p = self._profile_of(s, actor, create=True)
            if p.status not in EDITABLE:
                raise Conflict(f"your application is {p.status.lower()}; it cannot be edited now")
            if "cluster_id" in fields and fields["cluster_id"]:
                if s.get(ClusterRecord, fields["cluster_id"]) is None:
                    raise Invalid("choose one of the listed clusters")
            if "craft_id" in fields and fields["craft_id"]:
                if s.get(CraftRecord, fields["craft_id"]) is None:
                    raise Invalid("choose one of the listed crafts")
            for k, v in fields.items():
                if k == "language" and v not in LANGS:
                    raise Invalid("language must be kn or en")
                if k == "id_type" and v and v not in ID_TYPES:
                    raise Invalid(f"ID type must be one of {', '.join(ID_TYPES)}")
                if k in ("name", "village", "cluster_id", "craft_id", "years", "language", "weekly_capacity", "story",
                         "credential_ref", "reference_person", "id_type"):
                    setattr(p, k, v.strip() if isinstance(v, str) else v)
            p.step = max(1, min(5, step))
            if p.status == "REJECTED":
                p.status = "DRAFT"  # reapplying; the earlier decision stays in the audit log
            s.info["wrote"] = True
            return self._profile_view(s, p)

    def set_sell_consents(self, actor: Actor, items: dict[str, bool]) -> dict:
        """Each consent is separate and can be changed later; every change is a new timestamped row."""
        require(actor, "sell.apply")
        if not items or set(items) - set(CONSENT_ITEMS) - {ID_CONSENT}:
            raise Invalid(f"consent items are {', '.join((*CONSENT_ITEMS, ID_CONSENT))}")
        with self.tx() as s:
            p = self._profile_of(s, actor, create=True)
            now = self.clock.now()
            have = self._consents_of(s, p.profile_id)
            for item, granted in items.items():
                if have.get(item) is granted:
                    continue
                s.add(MakerConsentRecord(profile_id=p.profile_id, item=item, granted=bool(granted), at=now))
                if p.maker_id and item in CONSENT_MAP:  # already a maker: the live consent changes too
                    s.add(ConsentRecord(maker_id=p.maker_id, item=CONSENT_MAP[item], purpose=f"onboarding {item}",
                                        granted=bool(granted), at=now, evidence="changed by the maker in the app"))
            self._audit(s, f"maker_profile:{p.profile_id}", "SELL_CONSENT_CHANGED",
                        {"items": {k: bool(v) for k, v in items.items()}}, actor)
            s.info["wrote"] = True
            return {"consents": self._consents_of(s, p.profile_id)}

    def submit_sell_profile(self, actor: Actor) -> dict:
        require(actor, "sell.apply")
        with self.tx() as s:
            p = self._profile_of(s, actor)
            if p is None:
                raise Invalid("fill in your details first")
            if p.status not in EDITABLE:
                raise Conflict(f"your application is already {p.status.lower()}")
            missing = [k for k, v in (("name", p.name), ("village", p.village), ("cluster", p.cluster_id),
                                      ("craft", p.craft_id), ("pieces per week", p.weekly_capacity)) if not v]
            if missing:
                raise Invalid(f"please fill in: {', '.join(missing)}")
            have = self._consents_of(s, p.profile_id)
            if any(have[k] is None for k in CONSENT_ITEMS):
                raise Invalid("answer all three consent questions (yes or no)")
            cl = s.get(ClusterRecord, p.cluster_id)
            if cl is None or cl.craft_id != p.craft_id:
                raise Invalid("the craft you chose is not made in that cluster")
            proof = self._proof_summary(s, p.profile_id)
            if len(proof["work"]) < MIN_WORK_PHOTOS:
                raise Invalid(f"add at least {MIN_WORK_PHOTOS} photos of your workshop or work in progress")
            if not proof["id"] or not p.id_type:
                raise Invalid("add a photo of an identity document and say which one it is")
            if have[ID_CONSENT] is not True:
                raise Invalid("agree that a coordinator may look at your ID photo (it is deleted after the check)")
            if not p.reference_person.strip():
                raise Invalid("name a person in your cluster who knows your work")
            p.status, p.status_reason, p.submitted_at = "SUBMITTED", "", self.clock.now()
            self._audit(s, f"maker_profile:{p.profile_id}", "SELL_SUBMITTED", {"cluster": p.cluster_id, "craft": p.craft_id}, actor)
            self._notify_staff(s, p.cluster_id, "maker_submitted", "A maker applied to sell and waits for verification.",
                               "/coordinator/sellers")
            self.notify(s, p.user_id, "submitted", "We received your application. A coordinator will verify you in person.")
            s.info["wrote"] = True
            return self._profile_view(s, p)

    # ------------------------------------------------------------------ coordinator / admin
    def _scope(self, actor: Actor, cluster_id: str | None) -> None:
        if actor.role is Role.COORDINATOR and actor.cluster and cluster_id != actor.cluster:
            raise NotFound("no such application")  # not 403: other clusters' people stay invisible

    def sell_queue(self, actor: Actor) -> dict:
        require(actor, "sell.verify")
        from services.listings import listing_review_items  # avoid a cycle: listings builds on onboarding

        with self.tx() as s:
            q = select(MakerProfile).where(MakerProfile.status == "SUBMITTED").order_by(MakerProfile.submitted_at)
            if actor.role is Role.COORDINATOR and actor.cluster:
                q = q.where(MakerProfile.cluster_id == actor.cluster)
            return {"makers": [self._profile_view(s, p, staff=True) for p in s.execute(q).scalars()],
                    **listing_review_items(self, s, actor)}

    def decide_maker(self, actor: Actor, profile_id: str, decision: str, checklist: dict, note: str,
                     idem_key: str | None = None) -> dict:
        require(actor, "sell.verify")
        if decision not in ("VERIFIED", "REJECTED", "CHANGES"):
            raise Invalid("decision must be VERIFIED, REJECTED or CHANGES")
        if decision != "VERIFIED" and not note.strip():
            raise Invalid("write the reason the maker will read")

        def fn(s: Session) -> dict:
            p = s.get(MakerProfile, profile_id, with_for_update=True)
            if p is None:
                raise NotFound("no such application")
            self._scope(actor, p.cluster_id)
            if p.status != "SUBMITTED":
                raise Conflict(f"this application is {p.status.lower()}, not waiting for a decision")
            now = self.clock.now()
            if decision == "VERIFIED":
                if not (checklist.get("verified_in_person") and checklist.get("craft_matches_cluster")
                        and checklist.get("proof_checked")):
                    raise Invalid("tick 'verified in person', 'craft matches cluster' and 'proof checked' before approving")
                self._make_maker(s, p, actor)
                p.status, p.status_reason = "VERIFIED", ""
                self.notify(s, p.user_id, "verified", "You are verified. Sign in again to open your shop and add your first listing.", "/seller/shop")
            elif decision == "REJECTED":
                p.status, p.status_reason = "REJECTED", note.strip()
                self.notify(s, p.user_id, "rejected", "Your application was not approved: " + note.strip(), "/seller/apply")
            else:
                p.status, p.status_reason = "DRAFT", note.strip()
                self.notify(s, p.user_id, "changes", "Please change your application: " + note.strip(), "/seller/apply")
            p.decided_at = now
            if self._purge_id_photo(s, p.profile_id):  # the ID photo is deleted as soon as a decision is made
                self._audit(s, f"maker_profile:{p.profile_id}", "SELL_ID_DELETED", {}, actor)
            s.add(MakerVerification(profile_id=p.profile_id, decision=decision, checklist=checklist,
                                    note=note.strip(), by=actor.label, at=now))
            self._audit(s, f"maker_profile:{p.profile_id}", f"SELL_{decision}",
                        {"checklist": checklist, "maker_id": p.maker_id}, actor)
            s.info["wrote"] = True
            return self._profile_view(s, p, staff=True)

        return self.run(actor, "sell.decide", idem_key, {"profile_id": profile_id, "decision": decision,
                                                         "checklist": checklist, "note": note}, fn)

    def _purge_id_photo(self, s: Session, profile_id: str) -> bool:
        rows = list(s.execute(select(MakerProof).where(MakerProof.profile_id == profile_id, MakerProof.kind == "ID")).scalars())
        for r in rows:
            s.delete(r)
        return bool(rows)

    # ------------------------------------------------------------------ proof
    def upload_proof(self, actor: Actor, kind: str, data: bytes) -> dict:
        """kind WORK (2 to 4 photos of the workshop or work in progress) or ID (one identity document photo)."""
        import base64

        from services.listings import strip_metadata
        from services.seller import sniff_photo

        require(actor, "sell.apply")
        if kind not in ("WORK", "ID"):
            raise Invalid("proof kind is WORK or ID")
        if not data:
            raise Invalid("the photo is empty")
        if len(data) > 2_000_000:
            raise Invalid("the photo is larger than 2 MB")
        ctype = sniff_photo(data)
        clean = strip_metadata(data, ctype)
        with self.tx() as s:
            p = self._profile_of(s, actor, create=True)
            if p.status not in EDITABLE:
                raise Conflict(f"your application is {p.status.lower()}; it cannot be changed now")
            since = self.clock.now() - timedelta(hours=1)
            recent = s.execute(select(func.count()).select_from(MakerProof)
                               .where(MakerProof.profile_id == p.profile_id, MakerProof.created_at > since)).scalar_one()
            if recent >= PROOFS_PER_HOUR:
                raise Conflict("too many uploads in the last hour; wait a little")
            if kind == "ID":
                self._purge_id_photo(s, p.profile_id)  # one ID photo: a new one replaces the old
            elif len(self._proof_summary(s, p.profile_id)["work"]) >= MAX_WORK_PHOTOS:
                raise Invalid(f"at most {MAX_WORK_PHOTOS} work photos")
            pid = new_id("prf")
            s.add(MakerProof(proof_id=pid, profile_id=p.profile_id, kind=kind, content_type=ctype,
                             data=base64.b64encode(clean).decode("ascii"), created_at=self.clock.now()))
            s.info["wrote"] = True
            return {"proof_id": pid, "kind": kind}

    def delete_proof(self, actor: Actor, proof_id: str) -> dict:
        require(actor, "sell.apply")
        with self.tx() as s:
            p = self._profile_of(s, actor)
            row = s.get(MakerProof, proof_id)
            if p is None or row is None or row.profile_id != p.profile_id:
                raise NotFound("no such photo")
            if p.status not in EDITABLE:
                raise Conflict(f"your application is {p.status.lower()}; it cannot be changed now")
            s.delete(row)
            s.info["wrote"] = True
            return {"deleted": proof_id}

    def view_proof(self, actor: Actor, proof_id: str) -> tuple[bytes, str]:
        """The verifying coordinator of the applicant's cluster, while the application waits. Every view is audited."""
        import base64

        require(actor, "sell.verify")
        with self.tx() as s:
            row = s.get(MakerProof, proof_id)
            p = s.get(MakerProfile, row.profile_id) if row else None
            if row is None or p is None or p.status != "SUBMITTED":
                raise NotFound("no such photo")
            self._scope(actor, p.cluster_id)
            self._audit(s, f"maker_profile:{p.profile_id}", "SELL_PROOF_VIEWED", {"proof_id": proof_id, "kind": row.kind}, actor)
            s.info["wrote"] = True
            return base64.b64decode(row.data), row.content_type

    def _purge_all_proof(self, s: Session, profile_id: str) -> None:
        for r in s.execute(select(MakerProof).where(MakerProof.profile_id == profile_id)).scalars():
            s.delete(r)

    def _make_maker(self, s: Session, p: MakerProfile, actor: Actor) -> None:
        """Create the maker record and turn the account into a maker. Same row coordinators always created."""
        from services.identity import _normalise_login

        u = s.get(UserRecord, p.user_id)
        if u is None or u.role not in ("buyer", "maker"):
            raise Conflict("this account cannot become a maker")
        now = self.clock.now()
        maker_id = p.maker_id or new_id("mkr")
        phone_hash = phone_enc = None
        if _normalise_login(u.login_enc)[1] == "phone":
            phone_hash, phone_enc = crypto.lookup_hash(u.login_enc), u.login_enc
            if s.execute(select(MakerRecord).where(MakerRecord.phone_hash == phone_hash)).first():
                raise Conflict("this phone number already belongs to a maker")
        s.add(MakerRecord(maker_id=maker_id, display_name=p.name, phone_enc=phone_enc, phone_hash=phone_hash,
                          cluster=p.cluster_id or "", language=p.language, created_at=now, village=p.village or None))
        s.flush()
        have = self._consents_of(s, p.profile_id)
        ev = f"onboarding {p.profile_id}, verified by {actor.label}"
        for item, existing in CONSENT_MAP.items():
            s.add(ConsentRecord(maker_id=maker_id, item=existing, purpose=f"onboarding: {item}",
                                granted=bool(have.get(item)), at=now, evidence=ev))
        if phone_hash:
            s.add(ConsentRecord(maker_id=maker_id, item="phone", purpose="call and message you about orders",
                                granted=True, at=now, evidence="signed in with this number"))
        u.role, u.maker_id, u.cluster = "maker", maker_id, p.cluster_id
        p.maker_id = maker_id
        self._audit(s, f"maker:{maker_id}", "MAKER_REGISTERED",
                    {"cluster": p.cluster_id, "language": p.language, "via": "onboarding"}, actor)

    def suspend_maker(self, actor: Actor, profile_id: str, reason: str, idem_key: str | None = None) -> dict:
        require(actor, "sell.suspend")
        if not reason.strip():
            raise Invalid("write the reason")

        def fn(s: Session) -> dict:
            p = s.get(MakerProfile, profile_id, with_for_update=True)
            if p is None:
                raise NotFound("no such maker")
            if p.status != "VERIFIED":
                raise Conflict("only a verified maker can be suspended")
            u = s.get(UserRecord, p.user_id)
            u.active = False  # cannot sign in
            p.status, p.status_reason = "SUSPENDED", reason.strip()
            for lst in s.execute(select(Listing).where(Listing.maker_id == p.maker_id,
                                                       Listing.status == "LIVE")).scalars():
                self.set_listing_status(s, lst, "PAUSED", "maker suspended")
            now = self.clock.now()
            s.add(MakerVerification(profile_id=p.profile_id, decision="SUSPENDED", checklist={}, note=reason.strip(),
                                    by=actor.label, at=now))
            self._audit(s, f"maker_profile:{p.profile_id}", "SELL_SUSPENDED", {"maker_id": p.maker_id}, actor)
            self.notify(s, p.user_id, "suspended", "Your shop is paused: " + reason.strip())
            s.info["wrote"] = True
            return self._profile_view(s, p, staff=True)

        return self.run(actor, "sell.suspend", idem_key, {"profile_id": profile_id, "reason": reason}, fn)

    def reinstate_maker(self, actor: Actor, profile_id: str, reason: str, idem_key: str | None = None) -> dict:
        require(actor, "sell.suspend")
        if not reason.strip():
            raise Invalid("write the reason")

        def fn(s: Session) -> dict:
            p = s.get(MakerProfile, profile_id, with_for_update=True)
            if p is None:
                raise NotFound("no such maker")
            if p.status != "SUSPENDED":
                raise Conflict("this maker is not suspended")
            s.get(UserRecord, p.user_id).active = True
            p.status, p.status_reason = "VERIFIED", ""
            s.add(MakerVerification(profile_id=p.profile_id, decision="REINSTATED", checklist={}, note=reason.strip(),
                                    by=actor.label, at=self.clock.now()))
            self._audit(s, f"maker_profile:{p.profile_id}", "SELL_REINSTATED", {"maker_id": p.maker_id}, actor)
            self.notify(s, p.user_id, "reinstated", "You can sell again. Resume your listings from My shop.", "/seller/shop")
            s.info["wrote"] = True
            return self._profile_view(s, p, staff=True)

        return self.run(actor, "sell.reinstate", idem_key, {"profile_id": profile_id, "reason": reason}, fn)

    def admin_makers(self, actor: Actor) -> dict:
        require(actor, "sell.suspend")
        with self.tx() as s:
            rows = s.execute(select(MakerProfile).order_by(MakerProfile.created_at.desc()).limit(200)).scalars()
            return {"items": [self._profile_view(s, p, staff=True) for p in rows]}

    def export_maker(self, actor: Actor, profile_id: str) -> dict:
        """Everything we hold about the applicant, for a data request. Her private minimum prices are left
        out: they are hers alone. Erasure uses the existing privacy request (erase_my_data)."""
        require(actor, "sell.suspend")
        with self.tx() as s:
            p = s.get(MakerProfile, profile_id)
            if p is None:
                raise NotFound("no such maker")
            ver = s.execute(select(MakerVerification).where(MakerVerification.profile_id == profile_id)
                            .order_by(MakerVerification.id)).scalars()
            cons = s.execute(select(MakerConsentRecord).where(MakerConsentRecord.profile_id == profile_id)
                             .order_by(MakerConsentRecord.id)).scalars()
            lst = s.execute(select(Listing).where(Listing.maker_id == p.maker_id)).scalars() if p.maker_id else []
            self.log_access(s, actor, p.maker_id or p.user_id, ["profile"], "admin export of a maker's data")  # type: ignore[attr-defined]
            return {"profile": self._profile_view(s, p, staff=True),
                    "consent_history": [{"item": c.item, "granted": c.granted, "at": c.at.isoformat()} for c in cons],
                    "decisions": [{"decision": v.decision, "note": v.note, "by": v.by, "at": v.at.isoformat()} for v in ver],
                    "listings": [{"listing_id": x.listing_id, "title": x.title, "status": x.status} for x in lst]}

    # ------------------------------------------------------------------ notifications
    def notifications(self, actor: Actor) -> dict:
        with self.tx() as s:
            try:
                uid = self._user_id_of(s, actor)
            except NotFound:  # a maker registered by a coordinator has no account yet: no messages
                return {"unread": 0, "items": []}
            rows = s.execute(select(NotificationRecord).where(NotificationRecord.user_id == uid)
                             .order_by(NotificationRecord.id.desc()).limit(50)).scalars().all()
            return {"unread": sum(1 for r in rows if not r.read),
                    "items": [{"id": r.id, "kind": r.kind, "text": r.text, "link": r.link, "read": r.read,
                               "at": r.created_at.isoformat()} for r in rows]}

    def read_notifications(self, actor: Actor) -> dict:
        with self.tx() as s:
            try:
                uid = self._user_id_of(s, actor)
            except NotFound:
                return {"ok": True}
            for r in s.execute(select(NotificationRecord).where(NotificationRecord.user_id == uid,
                                                                NotificationRecord.read.is_(False))).scalars():
                r.read = True
            s.info["wrote"] = True
        return {"ok": True}


__all__ = ["OnboardingMixin", "Forbidden"]
