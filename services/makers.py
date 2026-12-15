"""Makers, purpose-specific consent, and DPDP Act 2023 data-principal rights."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, Forbidden, Role, require, require_self
from api.observability import current_trace_id
from common import crypto
from db import eventstore
from db.models import (
    CONSENT_ITEMS,
    ConsentRecord,
    DataAccessLog,
    DataRequest,
    MakerRecord,
    MandateRecord,
    MediaRecord,
    ReservationRecord,
    UserRecord,
)
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound

# Purpose text read to the maker (in her language) before she presses 1. Purpose-limited:
# consent for one item never implies consent for another.
PURPOSES = {
    "mandate": "store the quantity, date and least price you agree to, to match you to orders",
    "phone": "call and message you about orders and payments",
    "voice_public": "play your recorded story on the public craft passport page",
    "story_public": "show your written story and first name on the public craft passport page",
    "photo": "store photos of your work for quality checks",
}


class MakersMixin(ServiceBase):
    def register_maker(self, actor: Actor, maker_id: str, display_name: str, cluster: str,
                       language: str = "kn", consents: dict | None = None, phone: str | None = None,
                       evidence: str = "", prior_unit_income_paise: int | None = None,
                       idem_key: str | None = None, village: str | None = None) -> dict:
        require(actor, "maker.register")
        consents = {k: bool(v) for k, v in (consents or {}).items()}
        req = {"maker_id": maker_id, "display_name": display_name, "cluster": cluster, "language": language,
               "consents": consents, "phone_given": bool(phone), "evidence": evidence}
        if village:
            req["village"] = village  # only when given, so earlier idempotency keys still replay

        def fn(s: Session) -> dict:
            if s.get(MakerRecord, maker_id):
                raise Conflict("maker already registered")
            unknown = set(consents) - set(CONSENT_ITEMS)
            if unknown:
                raise Invalid(f"unknown consent items {sorted(unknown)}")
            phone_hash = phone_enc = None
            if phone:
                if not consents.get("phone"):
                    raise Invalid("a phone number may be stored only with phone consent")
                norm = crypto.normalise_phone(phone)
                phone_hash, phone_enc = crypto.lookup_hash(norm), norm
                if s.execute(select(MakerRecord).where(MakerRecord.phone_hash == phone_hash)).first():
                    raise Conflict("phone number already registered")
            now = self.clock.now()
            s.add(MakerRecord(maker_id=maker_id, display_name=display_name, phone_enc=phone_enc,
                              phone_hash=phone_hash, cluster=cluster, language=language, created_at=now,
                              prior_unit_income_paise=prior_unit_income_paise, village=village or None))
            s.flush()
            for item, granted in consents.items():
                s.add(ConsentRecord(maker_id=maker_id, item=item, purpose=PURPOSES[item], granted=granted,
                                    at=now, evidence=evidence or f"registered-by:{actor.label}"))
            eventstore.append(s, f"maker:{maker_id}", "MAKER_REGISTERED",
                              {"cluster": cluster, "language": language, "consents": consents},
                              actor.label, now, current_trace_id())
            self.track(s, "maker_registered", cluster=cluster, language=language)
            return {"maker_id": maker_id, "consents": consents}

        return self.run(actor, "maker.register", idem_key, req, fn)

    # ---------------------------------------------------------------- consent
    def has_consent(self, s: Session, maker_id: str, item: str) -> bool:
        row = s.execute(select(ConsentRecord).where(ConsentRecord.maker_id == maker_id, ConsentRecord.item == item)
                        .order_by(ConsentRecord.id.desc()).limit(1)).scalar_one_or_none()
        return bool(row and row.granted)

    def consents(self, s: Session, maker_id: str) -> dict[str, bool]:
        return {item: self.has_consent(s, maker_id, item) for item in CONSENT_ITEMS}

    def set_consent(self, actor: Actor, maker_id: str, item: str, granted: bool, evidence: str,
                    idem_key: str | None = None) -> dict:
        """Grant or withdraw one consent. A coordinator may record it only with call evidence."""
        if actor.role not in (Role.MAKER, Role.SYSTEM, Role.COORDINATOR):
            raise Forbidden("only the maker (or an evidenced assisted call) can change consent")
        require_self(actor, maker_id)
        if item not in CONSENT_ITEMS:
            raise Invalid(f"unknown consent item {item!r}")
        if actor.role is Role.COORDINATOR and not evidence:
            raise Invalid("assisted consent needs the call or form reference as evidence")

        def fn(s: Session) -> dict:
            m = s.get(MakerRecord, maker_id)
            if m is None or m.erased_at:
                raise NotFound("maker not found")
            now = self.clock.now()
            s.add(ConsentRecord(maker_id=maker_id, item=item, purpose=PURPOSES[item], granted=granted, at=now,
                                evidence=evidence or actor.label))
            eventstore.append(s, f"maker:{maker_id}", "CONSENT_GRANTED" if granted else "CONSENT_WITHDRAWN",
                              {"item": item}, actor.label, now, current_trace_id())
            if not granted:
                self._apply_withdrawal(s, m, item)
            return {"maker_id": maker_id, "item": item, "granted": granted}

        return self.run(actor, "maker.consent", idem_key, {"maker_id": maker_id, "item": item, "granted": granted}, fn)

    def _apply_withdrawal(self, s: Session, m: MakerRecord, item: str) -> None:
        """Stop the processing the consent covered. Contracts already approved continue (see PRIVACY.md)."""
        now = self.clock.now()
        if item == "mandate":
            committed = self._committed_mandates(s, m.maker_id)
            for r in s.execute(select(MandateRecord).where(MandateRecord.maker_id == m.maker_id,
                                                           MandateRecord.revoked.is_(False))).scalars():
                if r.mandate_id not in committed:
                    r.revoked, r.revoked_reason = True, "consent withdrawn"
        elif item == "phone":
            m.phone_enc = None
            m.phone_hash = None
        elif item in ("voice_public", "story_public"):
            pass  # passport rendering checks consent at read time; nothing public remains
        elif item == "photo":
            for media in s.execute(select(MediaRecord).where(MediaRecord.owner_maker_id == m.maker_id,
                                                             MediaRecord.kind == "photo",
                                                             MediaRecord.deleted_at.is_(None))).scalars():
                media.deleted_at = now

    def _committed_mandates(self, s: Session, maker_id: str) -> set[str]:
        rows = s.execute(select(ReservationRecord.mandate_id).join(
            MandateRecord, MandateRecord.mandate_id == ReservationRecord.mandate_id).where(
            MandateRecord.maker_id == maker_id, ReservationRecord.status == "COMMITTED"))
        return {r[0] for r in rows}

    def consent_status(self, actor: Actor, maker_id: str) -> dict:
        require(actor, "maker.read_own") if actor.role is Role.MAKER else require(actor, "privacy.manage")
        require_self(actor, maker_id)
        with self.tx() as s:
            return {"maker_id": maker_id, "consents": self.consents(s, maker_id),
                    "purposes": PURPOSES}

    # ---------------------------------------------------------------- profile
    def maker_profile(self, actor: Actor, maker_id: str, purpose: str = "coordination") -> dict:
        """Decrypts personal fields; every call is written to the data-access log."""
        if actor.role is not Role.MAKER:
            require(actor, "maker.read_profile")
        require_self(actor, maker_id)
        with self.tx() as s:
            m = s.get(MakerRecord, maker_id)
            if m is None or m.erased_at:
                raise NotFound("maker not found")
            self.log_access(s, actor, maker_id, ["display_name", "phone"], purpose)
            phone = m.phone_enc
            return {"maker_id": maker_id, "display_name": m.display_name, "cluster": m.cluster,
                    "language": m.language,
                    "phone_masked": (phone[:3] + "*****" + phone[-3:]) if phone else None,
                    "history": {"on_time": m.on_time, "late": m.late},
                    "consents": self.consents(s, maker_id)}

    def directory(self, actor: Actor, cluster: str | None = None) -> list[dict]:
        """Coordinator's maker directory: no phones, no floors."""
        require(actor, "maker.read_profile")
        with self.tx() as s:
            q = select(MakerRecord).where(MakerRecord.erased_at.is_(None))
            if cluster:
                q = q.where(MakerRecord.cluster == cluster)
            out = []
            for m in s.execute(q.order_by(MakerRecord.maker_id)).scalars():
                active = s.execute(select(MandateRecord.qty).where(
                    MandateRecord.maker_id == m.maker_id, MandateRecord.revoked.is_(False))).all()
                out.append({"maker_id": m.maker_id, "display_name": m.display_name, "cluster": m.cluster,
                            "language": m.language, "on_time": m.on_time, "late": m.late,
                            "active_mandates": len(active), "signed_qty": sum(a[0] for a in active)})
            self.log_access(s, actor, "*", ["display_name"], "directory")
            return out

    # ---------------------------------------------------------------- data-principal rights
    def export_my_data(self, actor: Actor, maker_id: str) -> dict:
        """DPDP s.11 right to information: everything we hold about her, in one document."""
        if actor.role is not Role.MAKER:
            require(actor, "privacy.manage")
        require_self(actor, maker_id)
        with self.tx() as s:
            m = s.get(MakerRecord, maker_id)
            if m is None:
                raise NotFound("maker not found")
            now = self.clock.now()
            s.add(DataRequest(request_id=new_id("dr"), maker_id=maker_id, kind="EXPORT", status="DONE",
                              created_at=now, completed_at=now))
            self.log_access(s, actor, maker_id, ["*"], "data export")
            consents = [{"item": c.item, "granted": c.granted, "purpose": c.purpose, "at": c.at.isoformat(),
                         "evidence": c.evidence} for c in s.execute(
                select(ConsentRecord).where(ConsentRecord.maker_id == maker_id).order_by(ConsentRecord.id)).scalars()]
            mandates = [{"mandate_id": r.mandate_id, "design_class": r.design_class, "qty": r.qty,
                         "ready_by": r.ready_by.isoformat(), "floor_paise": r.floor_paise,
                         "signed_at": r.signed_at.isoformat(), "revoked": r.revoked}
                        for r in s.execute(select(MandateRecord).where(MandateRecord.maker_id == maker_id)).scalars()]
            media = [{"media_id": x.media_id, "kind": x.kind, "deleted": x.deleted_at is not None}
                     for x in s.execute(select(MediaRecord).where(MediaRecord.owner_maker_id == maker_id)).scalars()]
            access = [{"actor": a.actor, "fields": a.fields, "purpose": a.purpose, "at": a.at.isoformat()}
                      for a in s.execute(select(DataAccessLog).where(
                          DataAccessLog.subject_maker_id == maker_id).order_by(DataAccessLog.id)).scalars()]
            profile = {"display_name": m.display_name, "phone": m.phone_enc, "cluster": m.cluster,
                       "language": m.language, "history": {"on_time": m.on_time, "late": m.late}}
            if m.village:
                profile["village"] = m.village
            return {"maker_id": maker_id, "exported_at": now.isoformat(),
                    "profile": profile,
                    "consents": consents, "mandates": mandates, "media": media, "access_log": access}

    def erase_my_data(self, actor: Actor, maker_id: str, idem_key: str | None = None) -> dict:
        """DPDP s.12 erasure. Refused while she has an approved commitment in progress.

        Personal fields, media and login are erased. The pseudonymous ledger
        (events, payouts) is retained for statutory financial record-keeping;
        see docs/PRIVACY.md (ASSUMED retention basis, needs counsel review).
        """
        if actor.role is not Role.MAKER:
            require(actor, "privacy.manage")
        require_self(actor, maker_id)

        def fn(s: Session) -> dict:
            m = s.get(MakerRecord, maker_id)
            if m is None:
                raise NotFound("maker not found")
            now = self.clock.now()
            if self._committed_mandates(s, maker_id):
                s.add(DataRequest(request_id=new_id("dr"), maker_id=maker_id, kind="ERASE", status="REFUSED",
                                  created_at=now, completed_at=now))
                raise Conflict("she has an approved order in progress; finish or withdraw from it first")
            m.display_name = None
            m.phone_enc = None
            m.phone_hash = None
            m.village = None
            m.erased_at = now
            for r in s.execute(select(MandateRecord).where(MandateRecord.maker_id == maker_id,
                                                           MandateRecord.revoked.is_(False))).scalars():
                r.revoked, r.revoked_reason = True, "erased"
            for media in s.execute(select(MediaRecord).where(MediaRecord.owner_maker_id == maker_id)).scalars():
                media.deleted_at = now
                media.transcript = None
            for u in s.execute(select(UserRecord).where(UserRecord.maker_id == maker_id)).scalars():
                u.active = False
            self._erase_selling_data(s, maker_id)  # type: ignore[attr-defined]
            s.add(ConsentRecord(maker_id=maker_id, item="mandate", purpose="erased", granted=False, at=now,
                                evidence="erasure"))
            s.add(DataRequest(request_id=new_id("dr"), maker_id=maker_id, kind="ERASE", status="DONE",
                              created_at=now, completed_at=now))
            eventstore.append(s, f"maker:{maker_id}", "MAKER_ERASED", {}, actor.label, now, current_trace_id())
            return {"maker_id": maker_id, "erased": True}

        return self.run(actor, "maker.erase", idem_key, {"maker_id": maker_id}, fn)
