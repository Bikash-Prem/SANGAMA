"""Sell on SANGAMA, part 2: listings backed by signed capacity.

A listing is a product plus the maker's SIGNED capacity (pieces, by when, minimum price). It is stored as a
design (so the buyer's product picker, the sourcing preview and the guard work unchanged) and a mandate
(the existing signed capacity). Buyers can only order within signed, unreserved capacity: the guard does that
exactly as it always has. Nothing here prices, approves or commits an offer.

    DRAFT -> PENDING_REVIEW -> LIVE <-> PAUSED          PENDING_REVIEW -> REJECTED     any -> ARCHIVED

Editing capacity never changes a signed version: it signs a new one and retires the old one.
Photos are public only after a coordinator approves them (and only if the maker consented to show photos).
"""

from __future__ import annotations

import math
import struct
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.auth import Actor, Role, require
from api.observability import current_trace_id
from db import eventstore
from db.models import (
    ClusterRecord,
    ConsentRecord,
    DesignRecord,
    Listing,
    ListingPhoto,
    ListingVersion,
    MakerProfile,
    MakerRecord,
    UserRecord,
)
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound
from services.seller import sniff_photo

MAX_PHOTOS = 6
MAX_PHOTO_BYTES = 2_000_000
PHOTOS_PER_HOUR = 30
LISTINGS_PER_HOUR = 10
MANDATE_DAYS = 90  # the longest an offer can stay open
ACTIVE = ("DRAFT", "PENDING_REVIEW", "LIVE", "PAUSED")  # statuses that hold capacity


# ---------------------------------------------------------------------- photo hygiene (no dependencies)
def strip_metadata(data: bytes, ctype: str) -> bytes:
    """Drop EXIF (GPS, camera, time), XMP, IPTC and text chunks. Also proves the file is structurally the type
    it claims: a spoofed or truncated file raises Invalid instead of being stored."""
    try:
        if ctype == "image/jpeg":
            return _strip_jpeg(data)
        if ctype == "image/png":
            return _strip_png(data)
        return _strip_webp(data)
    except (struct.error, IndexError):
        raise Invalid("this is not a valid photo") from None


def _strip_jpeg(d: bytes) -> bytes:
    if not d.startswith(b"\xff\xd8"):
        raise Invalid("this is not a valid photo")
    out, i = bytearray(b"\xff\xd8"), 2
    while i < len(d):
        if d[i] != 0xFF:
            raise Invalid("this is not a valid photo")
        while d[i] == 0xFF:  # fill bytes
            i += 1
        m = d[i]
        i += 1
        if m == 0xD9:
            out += b"\xff\xd9"
            return bytes(out)
        if m == 0x01 or 0xD0 <= m <= 0xD7:
            out += bytes([0xFF, m])
            continue
        (ln,) = struct.unpack(">H", d[i:i + 2])
        seg = d[i - 2:i + ln]  # marker bytes + length + payload
        if len(seg) != ln + 2:
            raise Invalid("this is not a valid photo")
        if m == 0xDA:  # start of scan: compressed data to the end; keep it untouched
            out += seg + d[i + ln:]
            if not d.rstrip(b"\x00").endswith(b"\xff\xd9"):
                raise Invalid("this is not a valid photo")
            return bytes(out)
        if m not in (0xE1, 0xED, 0xFE):  # APP1 (EXIF/XMP), APP13 (IPTC), comments are dropped
            out += seg
        i += ln
    raise Invalid("this is not a valid photo")


def _strip_png(d: bytes) -> bytes:
    sig = b"\x89PNG\r\n\x1a\n"
    if not d.startswith(sig):
        raise Invalid("this is not a valid photo")
    out, i, seen_end = bytearray(sig), 8, False
    while i < len(d):
        ln, typ = struct.unpack(">I4s", d[i:i + 8])
        chunk = d[i:i + 12 + ln]
        if len(chunk) != 12 + ln:
            raise Invalid("this is not a valid photo")
        if typ not in (b"eXIf", b"tEXt", b"iTXt", b"zTXt", b"tIME"):
            out += chunk
        i += 12 + ln
        if typ == b"IEND":
            seen_end = True
            break
    if not seen_end:
        raise Invalid("this is not a valid photo")
    return bytes(out)


def _strip_webp(d: bytes) -> bytes:
    if not (d[:4] == b"RIFF" and d[8:12] == b"WEBP"):
        raise Invalid("this is not a valid photo")
    body, i = bytearray(), 12
    while i < len(d):
        tag, ln = struct.unpack("<4sI", d[i:i + 8])
        pad = ln & 1
        chunk = bytearray(d[i:i + 8 + ln + pad])
        if len(chunk) != 8 + ln + pad:
            raise Invalid("this is not a valid photo")
        if tag == b"VP8X":
            chunk[8] &= ~(0x08 | 0x04)  # no EXIF / XMP flags
        if tag not in (b"EXIF", b"XMP "):
            body += chunk
        i += 8 + ln + pad
    return b"RIFF" + struct.pack("<I", len(body) + 4) + b"WEBP" + bytes(body)


def weeks_until(d: date, today: date) -> int:
    return max(1, math.ceil((d - today).days / 7))


# ---------------------------------------------------------------------- views
def _cap_view(svc, s: Session, v: ListingVersion | None, committed: dict[str, int]) -> dict | None:
    if v is None:
        return None
    used = committed.get(v.mandate_id, 0)
    return {"version": v.version, "qty": v.qty, "ready_by": v.ready_by.isoformat(), "floor_paise": v.floor_paise,
            "reserved": used, "remaining": max(0, v.qty - used), "mandate_id": v.mandate_id}


def listing_review_items(svc, s: Session, actor: Actor) -> dict:
    """What a coordinator must review: listings waiting for approval, and photos waiting for approval."""
    lq = select(Listing).where(Listing.status == "PENDING_REVIEW").order_by(Listing.created_at)
    pq = (select(ListingPhoto, Listing).join(Listing, ListingPhoto.listing_id == Listing.listing_id)
          .where(ListingPhoto.status == "PENDING", Listing.status != "PENDING_REVIEW").order_by(ListingPhoto.created_at))
    if actor.role is Role.COORDINATOR and actor.cluster:
        lq, pq = lq.where(Listing.cluster_id == actor.cluster), pq.where(Listing.cluster_id == actor.cluster)
    listings = []
    for lst in s.execute(lq).scalars():
        v = svc._current_version(s, lst.listing_id)
        m = s.get(MakerRecord, lst.maker_id)
        listings.append({"listing_id": lst.listing_id, "title": lst.title, "description": lst.description,
                         "materials": lst.materials, "size": lst.size, "mode": lst.mode,
                         "lead_time_days": lst.lead_time_days, "min_order": lst.min_order,
                         "maker": m.display_name if m else None, "village": m.village if m else None,
                         "qty": v.qty if v else None, "ready_by": v.ready_by.isoformat() if v else None,  # never the price
                         "photos": [{"photo_id": p.photo_id, "status": p.status} for p in svc._photos_of(s, lst.listing_id)]})
    photos = [{"photo_id": p.photo_id, "listing_id": lst.listing_id, "title": lst.title}
              for p, lst in s.execute(pq).all()]
    return {"listings": listings, "photos": photos}


class ListingsMixin(ServiceBase):
    # ------------------------------------------------------------------ helpers
    def _verified_maker(self, s: Session, actor: Actor) -> MakerProfile:
        require(actor, "listing.own")
        p = s.execute(select(MakerProfile).where(MakerProfile.maker_id == actor.actor_id)).scalar_one_or_none()
        if p is None or p.status != "VERIFIED":
            raise Forbidden_("only a verified maker can sell: ask your coordinator to verify you")
        return p

    def _own(self, s: Session, actor: Actor, listing_id: str, for_update: bool = True) -> Listing:
        lst = s.get(Listing, listing_id, with_for_update=for_update)
        if lst is None or lst.maker_id != actor.actor_id:
            raise NotFound("no such listing")  # 404, not 403: other makers' listings stay invisible
        return lst

    def _current_version(self, s: Session, listing_id: str) -> ListingVersion | None:
        return s.execute(select(ListingVersion).where(ListingVersion.listing_id == listing_id,
                                                      ListingVersion.superseded.is_(False))
                         .order_by(ListingVersion.version.desc()).limit(1)).scalar_one_or_none()

    def _photos_of(self, s: Session, listing_id: str) -> list[ListingPhoto]:
        return list(s.execute(select(ListingPhoto).where(ListingPhoto.listing_id == listing_id)
                              .order_by(ListingPhoto.position)).scalars())

    def _is_listing_design(self, s: Session, design_class: str) -> bool:
        lst = s.execute(select(Listing).where(Listing.design_class == design_class)).scalar_one_or_none()
        return lst is not None and lst.status in ACTIVE

    def _audit_listing(self, s: Session, lst: Listing, type_: str, data: dict, who: str) -> None:
        eventstore.append(s, f"listing:{lst.listing_id}", type_, {"maker_id": lst.maker_id, **data}, who,
                          self.clock.now(), current_trace_id())

    def set_listing_status(self, s: Session, lst: Listing, status: str, reason: str = "", actor: Actor | None = None) -> None:
        lst.status, lst.status_reason = status, reason
        d = s.get(DesignRecord, lst.design_class)
        if d is not None:
            d.active = status == "LIVE"  # the buyer's picker lists only LIVE designs
        self._audit_listing(s, lst, f"LISTING_{status}", {"reason": reason}, actor.label if actor else "system")

    def _limit(self, s: Session, model, owner_col, owner: str, per_hour: int, what: str) -> None:
        since = self.clock.now() - timedelta(hours=1)
        n = s.execute(select(func.count()).select_from(model).where(owner_col == owner, model.created_at > since)).scalar_one()
        if n >= per_hour:
            raise Conflict(f"too many {what} in the last hour; wait a little")

    def _guard_capacity(self, s: Session, profile: MakerProfile, mode: str, qty: int, ready_by: date, floor_paise: int,
                        capacity_per_week: int | None, exclude_listing: str | None = None) -> None:
        """The fixed-code guard for listings and capacity changes. Plain-language refusals."""
        today = self.clock.now().date()
        if not 1 <= qty <= 100_000:
            raise Invalid("pieces must be between 1 and 100000")
        if ready_by <= today:
            raise Invalid("the ready-by date must be after today")
        if ready_by > today + timedelta(days=MANDATE_DAYS):
            raise Invalid(f"the ready-by date can be at most {MANDATE_DAYS} days away")
        if floor_paise < 100:
            raise Invalid("the lowest price per piece must be at least Rs 1")
        if mode == "MTO":
            if not capacity_per_week or capacity_per_week < 1:
                raise Invalid("say how many pieces you make in a week")
            if qty > capacity_per_week * weeks_until(ready_by, today):
                raise Invalid(f"{qty} pieces is more than {capacity_per_week} a week allows by that date")
            weekly = profile.weekly_capacity or 0
            others = s.execute(select(Listing, ListingVersion).join(ListingVersion, ListingVersion.listing_id == Listing.listing_id)
                               .where(Listing.maker_id == profile.maker_id, Listing.mode == "MTO",
                                      Listing.status.in_(ACTIVE), ListingVersion.superseded.is_(False))).all()
            plan = [(v.ready_by, v.qty) for lst, v in others if lst.listing_id != exclude_listing] + [(ready_by, qty)]
            for d in sorted({r for r, _ in plan}):
                total = sum(q for r, q in plan if r <= d)
                cap = weekly * weeks_until(d, today)
                if total > cap:
                    raise Invalid(f"your listings together promise {total} pieces by {d.isoformat()}, but at "
                                  f"{weekly} a week you can make about {cap}. The same pieces cannot be sold twice.")

    # ------------------------------------------------------------------ photos
    def upload_listing_photo(self, actor: Actor, data: bytes) -> dict:
        with self.tx() as s:
            self._verified_maker(s, actor)
            if not data:
                raise Invalid("the photo is empty")
            if len(data) > MAX_PHOTO_BYTES:
                raise Invalid("the photo is larger than 2 MB")
            ctype = sniff_photo(data)
            clean = strip_metadata(data, ctype)
            self._limit(s, ListingPhoto, ListingPhoto.owner_maker_id, actor.actor_id, PHOTOS_PER_HOUR, "photos")
            pid = new_id("lph")
            s.add(ListingPhoto(photo_id=pid, owner_maker_id=actor.actor_id, content_type=ctype, data=clean,
                               created_at=self.clock.now()))
            s.info["wrote"] = True
            return {"photo_id": pid, "status": "PENDING"}

    def listing_photo(self, photo_id: str) -> tuple[bytes, str]:
        """Public: only an approved photo of a maker who consented to show photos."""
        with self.tx() as s:
            ph = s.get(ListingPhoto, photo_id)
            if ph is None or ph.status != "APPROVED" or not self.has_consent(s, ph.owner_maker_id, "photo"):  # type: ignore[attr-defined]
                raise NotFound("no such photo")
            return ph.data, ph.content_type

    def listing_photo_urls(self, s: Session) -> dict[str, str]:
        """design_class -> public URL of the first approved, consented photo, for the buyer's picker."""
        out: dict[str, str] = {}
        rows = s.execute(select(ListingPhoto, Listing).join(Listing, ListingPhoto.listing_id == Listing.listing_id)
                         .where(Listing.status == "LIVE", ListingPhoto.status == "APPROVED")
                         .order_by(ListingPhoto.position)).all()
        for ph, lst in rows:
            if lst.design_class not in out and self.has_consent(s, lst.maker_id, "photo"):  # type: ignore[attr-defined]
                out[lst.design_class] = f"/v1/public/listing-photos/{ph.photo_id}"
        return out

    def photo_preview(self, actor: Actor, photo_id: str) -> tuple[bytes, str]:
        """A photo that is not public yet: the maker who uploaded it, or the coordinator who reviews it."""
        with self.tx() as s:
            ph = s.get(ListingPhoto, photo_id)
            if ph is None:
                raise NotFound("no such photo")
            if actor.role is Role.MAKER and ph.owner_maker_id == actor.actor_id:
                return ph.data, ph.content_type
            require(actor, "listing.review")
            lst = s.get(Listing, ph.listing_id) if ph.listing_id else None
            if lst is None:
                raise NotFound("no such photo")
            self._scope_listing(actor, lst)
            return ph.data, ph.content_type

    def decide_photo(self, actor: Actor, photo_id: str, approve: bool, reason: str = "") -> dict:
        require(actor, "listing.review")
        if not approve and not reason.strip():
            raise Invalid("write the reason the maker will read")
        with self.tx() as s:
            ph = s.get(ListingPhoto, photo_id, with_for_update=True)
            lst = s.get(Listing, ph.listing_id) if ph and ph.listing_id else None
            if ph is None or lst is None:
                raise NotFound("no such photo")
            self._scope_listing(actor, lst)
            ph.status = "APPROVED" if approve else "REJECTED"
            self._audit_listing(s, lst, "PHOTO_APPROVED" if approve else "PHOTO_REJECTED", {"photo_id": photo_id,
                                                                                         "reason": reason}, actor.label)
            if not approve:
                self.notify(s, self._user_of_maker(s, lst.maker_id), "photo_rejected",  # type: ignore[attr-defined]
                            f"A photo of {lst.title} was not approved: {reason.strip()}", "/seller/shop")
            s.info["wrote"] = True
            return {"photo_id": photo_id, "status": ph.status}

    def _scope_listing(self, actor: Actor, lst: Listing) -> None:
        if actor.role is Role.COORDINATOR and actor.cluster and lst.cluster_id != actor.cluster:
            raise NotFound("no such listing")

    def _user_of_maker(self, s: Session, maker_id: str) -> str:
        u = s.execute(select(UserRecord).where(UserRecord.maker_id == maker_id)).scalar_one_or_none()
        return u.user_id if u else maker_id

    def _erase_selling_data(self, s: Session, maker_id: str) -> None:
        """Part of the existing erasure: clear the application text, delete photos, close the listings."""
        for p in s.execute(select(MakerProfile).where(MakerProfile.maker_id == maker_id)).scalars():
            p.name, p.village, p.story, p.years = "", "", "", None
            p.status_reason, p.credential_ref, p.reference_person, p.id_type = "", "", "", None
            self._purge_all_proof(s, p.profile_id)  # type: ignore[attr-defined]
        for ph in s.execute(select(ListingPhoto).where(ListingPhoto.owner_maker_id == maker_id)).scalars():
            ph.data, ph.status = b"", "REJECTED"
        for lst in s.execute(select(Listing).where(Listing.maker_id == maker_id, Listing.status != "ARCHIVED")).scalars():
            lst.description = ""
            self.set_listing_status(s, lst, "ARCHIVED", "maker data erased")

    # ------------------------------------------------------------------ create / change capacity
    def create_listing(self, actor: Actor, body: dict, idem_key: str) -> dict:
        """Create the listing, sign its capacity (draft + confirm "1", like the phone call) and send it for review.
        The maker must confirm the plain read-back (`confirm: true`)."""
        if not body.get("confirm"):
            raise Invalid("read the summary and confirm it before signing")

        def stage_a(s: Session) -> dict:
            prof = self._verified_maker(s, actor)
            maker = s.get(MakerRecord, actor.actor_id)
            if maker is None or maker.erased_at:
                raise NotFound("maker not registered")
            self._limit(s, Listing, Listing.maker_id, actor.actor_id, LISTINGS_PER_HOUR, "listings")
            self._guard_capacity(s, prof, body["mode"], body["qty"], body["ready_by"], body["floor_paise"],
                                 body.get("capacity_per_week"))
            if not 1 <= len(body["photo_ids"]) <= MAX_PHOTOS:
                raise Invalid(f"add 1 to {MAX_PHOTOS} photos")
            photos = []
            for pid in body["photo_ids"]:
                ph = s.get(ListingPhoto, pid, with_for_update=True)
                if ph is None or ph.owner_maker_id != actor.actor_id or ph.listing_id is not None:
                    raise Invalid("a photo is missing or already used; upload it again")
                photos.append(ph)
            cl = s.get(ClusterRecord, maker.cluster)
            if cl is None:
                raise Invalid("your cluster is not set up; ask your coordinator")
            lid = new_id("lst")
            s.add(DesignRecord(design_class=lid, craft_id=cl.craft_id, cluster_id=cl.cluster_id, name=body["title"],
                               attributes={"materials": body.get("materials", ""), "size": body.get("size", "")},
                               active=False))
            s.flush()
            s.add(Listing(listing_id=lid, maker_id=actor.actor_id, design_class=lid, title=body["title"],
                          craft_id=cl.craft_id, cluster_id=cl.cluster_id, description=body.get("description", ""),
                          materials=body.get("materials", ""), size=body.get("size", ""),
                          lead_time_days=body["lead_time_days"], min_order=body["min_order"], mode=body["mode"],
                          capacity_per_week=body.get("capacity_per_week"), status="DRAFT",
                          created_at=self.clock.now()))
            s.flush()
            for i, ph in enumerate(photos):
                ph.listing_id, ph.position = lid, i
            # her explicit confirmation of the read-back is her consent to store this offer
            if not self.has_consent(s, actor.actor_id, "mandate"):  # type: ignore[attr-defined]
                s.add(ConsentRecord(maker_id=actor.actor_id, item="mandate", purpose="store the quantity, date and "
                                    "least price you agree to, to match you to orders", granted=True,
                                    at=self.clock.now(), evidence=f"read-back confirmed in the app for {lid}"))
            s.info["wrote"] = True
            return {"listing_id": lid}

        a = self.run(actor, "listing.create", idem_key, {k: str(v) for k, v in body.items() if k != "confirm"}, stage_a)
        lid = a["listing_id"]
        try:
            self._sign_capacity(actor, lid, body["qty"], body["ready_by"], body["floor_paise"], idem_key, 1)
        except Exception:
            self._discard_draft(lid)
            raise
        return self._listing_view_for(actor, lid)

    def _sign_capacity(self, actor: Actor, listing_id: str, qty: int, ready_by: date, floor_paise: int,
                       key: str, version: int, retire: str | None = None) -> None:
        d = self.draft_mandate(actor, actor.actor_id, listing_id, qty, ready_by, floor_paise, MANDATE_DAYS,
                               idem_key=f"{key}-d")  # type: ignore[attr-defined]
        c = self.confirm_mandate(actor, d["draft_id"], "1", f"app:listing:{listing_id}:v{version}",
                                 idem_key=f"{key}-c")  # type: ignore[attr-defined]
        if c.get("status") != "CONFIRMED":
            raise Conflict("the capacity could not be signed; try again")
        with self.tx() as s:
            if s.execute(select(ListingVersion).where(ListingVersion.listing_id == listing_id,
                                                      ListingVersion.version == version)).first():
                return  # a replay: already recorded
            if retire:
                old = s.execute(select(ListingVersion).where(ListingVersion.listing_id == listing_id,
                                                             ListingVersion.mandate_id == retire)).scalar_one()
                old.superseded = True
            s.add(ListingVersion(listing_id=listing_id, version=version, qty=qty, ready_by=ready_by,
                                 floor_paise=floor_paise, mandate_id=c["mandate_id"], created_at=self.clock.now()))
            lst = s.get(Listing, listing_id)
            if lst.status == "DRAFT":
                self.set_listing_status(s, lst, "PENDING_REVIEW", "", actor)
                self._notify_staff(s, lst.cluster_id, "listing_review", f"{lst.title} waits for your review.",  # type: ignore[attr-defined]
                                   "/coordinator/sellers")
                self.notify(s, self._user_of_maker(s, lst.maker_id), "listing_submitted",  # type: ignore[attr-defined]
                            f"{lst.title} is with the coordinator for review.", "/seller/shop")
            self._audit_listing(s, lst, "CAPACITY_SIGNED", {"version": version, "qty": qty, "ready_by": ready_by.isoformat(),
                                                           "mandate_id": c["mandate_id"]}, actor.label)
            s.info["wrote"] = True

    def _discard_draft(self, listing_id: str) -> None:
        with self.tx() as s:
            lst = s.get(Listing, listing_id)
            if lst is None or lst.status != "DRAFT":
                return
            for ph in self._photos_of(s, listing_id):
                ph.listing_id = None
            s.flush()
            s.delete(lst)
            s.flush()
            d = s.get(DesignRecord, listing_id)
            if d is not None:
                s.delete(d)

    def new_capacity_version(self, actor: Actor, listing_id: str, body: dict, idem_key: str) -> dict:
        if not body.get("confirm"):
            raise Invalid("read the summary and confirm it before signing")
        with self.tx() as s:
            prof = self._verified_maker(s, actor)
            lst = self._own(s, actor, listing_id)
            if lst.status in ("ARCHIVED", "REJECTED"):
                raise Conflict("this listing is closed")
            cur = self._current_version(s, listing_id)
            if cur is None:
                raise Conflict("this listing has no signed capacity yet")
            if self.committed(s).get(cur.mandate_id, 0) > 0:  # type: ignore[attr-defined]
                raise Conflict("part of this capacity is already promised to an order. Pause the listing and add "
                               "a new one, or wait until those orders are finished.")
            self._guard_capacity(s, prof, lst.mode, body["qty"], body["ready_by"], body["floor_paise"],
                                 lst.capacity_per_week, exclude_listing=listing_id)
            nxt, old_mandate = cur.version + 1, cur.mandate_id
        self._sign_capacity(actor, listing_id, body["qty"], body["ready_by"], body["floor_paise"], idem_key, nxt,
                            retire=old_mandate)
        try:
            self.revoke_mandate(actor, old_mandate, "replaced by a new signed version",  # type: ignore[attr-defined]
                                idem_key=f"{idem_key}-r")
        except Conflict:
            pass  # committed in the meantime: the new version is recorded, the old one stays until orders finish
        return self._listing_view_for(actor, listing_id)

    # ------------------------------------------------------------------ status changes
    def listing_action(self, actor: Actor, listing_id: str, action: str) -> dict:
        with self.tx() as s:
            self._verified_maker(s, actor)
            lst = self._own(s, actor, listing_id)
            if action == "pause" and lst.status == "LIVE":
                self.set_listing_status(s, lst, "PAUSED", "paused by the maker", actor)
            elif action == "resume" and lst.status == "PAUSED":
                self.set_listing_status(s, lst, "LIVE", "", actor)
            elif action == "archive" and lst.status != "ARCHIVED":
                self.set_listing_status(s, lst, "ARCHIVED", "archived by the maker", actor)
            else:
                raise Conflict(f"a {lst.status.lower().replace('_', ' ')} listing cannot be {action}d")
            s.info["wrote"] = True
        if action == "archive":
            with self.tx() as s:
                cur = self._current_version(s, listing_id)
                mid = cur.mandate_id if cur else None
            if mid:
                try:
                    self.revoke_mandate(actor, mid, "listing archived", idem_key=f"arch-{listing_id}")  # type: ignore[attr-defined]
                except Conflict:
                    pass
        return self._listing_view_for(actor, listing_id)

    def review_listing(self, actor: Actor, listing_id: str, approve: bool, reason: str = "") -> dict:
        require(actor, "listing.review")
        if not approve and not reason.strip():
            raise Invalid("write the reason the maker will read")
        with self.tx() as s:
            lst = s.get(Listing, listing_id, with_for_update=True)
            if lst is None:
                raise NotFound("no such listing")
            self._scope_listing(actor, lst)
            if lst.status != "PENDING_REVIEW":
                raise Conflict(f"this listing is {lst.status.lower().replace('_', ' ')}, not waiting for review")
            uid = self._user_of_maker(s, lst.maker_id)
            if approve:
                self.set_listing_status(s, lst, "LIVE", "", actor)
                self.notify(s, uid, "listing_live", f"{lst.title} is live. Buyers can now order it.", "/seller/shop")
            else:
                self.set_listing_status(s, lst, "REJECTED", reason.strip(), actor)
                self.notify(s, uid, "listing_rejected", f"{lst.title} was not approved: {reason.strip()}", "/seller/shop")
            s.info["wrote"] = True
            return {"listing_id": listing_id, "status": lst.status}

    # ------------------------------------------------------------------ the maker's shop
    def _listing_view(self, s: Session, lst: Listing, committed: dict[str, int]) -> dict:
        return {"listing_id": lst.listing_id, "title": lst.title, "description": lst.description,
                "materials": lst.materials, "size": lst.size, "mode": lst.mode,
                "capacity_per_week": lst.capacity_per_week, "lead_time_days": lst.lead_time_days,
                "min_order": lst.min_order, "status": lst.status, "status_reason": lst.status_reason,
                "photos": [{"photo_id": p.photo_id, "status": p.status} for p in self._photos_of(s, lst.listing_id)],
                "capacity": _cap_view(self, s, self._current_version(s, lst.listing_id), committed)}

    def _listing_view_for(self, actor: Actor, listing_id: str) -> dict:
        with self.tx() as s:
            return self._listing_view(s, self._own(s, actor, listing_id, for_update=False), self.committed(s))  # type: ignore[attr-defined]

    def my_shop(self, actor: Actor) -> dict:
        require(actor, "listing.own")
        with self.tx() as s:
            p = s.execute(select(MakerProfile).where(MakerProfile.maker_id == actor.actor_id)).scalar_one_or_none()
            committed = self.committed(s)  # type: ignore[attr-defined]
            rows = s.execute(select(Listing).where(Listing.maker_id == actor.actor_id)
                             .order_by(Listing.created_at.desc())).scalars()
            return {"status": p.status if p else None, "status_reason": p.status_reason if p else "",
                    "listings": [self._listing_view(s, x, committed) for x in rows]}

    def admin_listings(self, actor: Actor) -> dict:
        require(actor, "sell.suspend")
        with self.tx() as s:
            out = []
            for lst in s.execute(select(Listing).order_by(Listing.created_at.desc()).limit(200)).scalars():
                m = s.get(MakerRecord, lst.maker_id)
                v = self._current_version(s, lst.listing_id)
                out.append({"listing_id": lst.listing_id, "title": lst.title, "status": lst.status,
                            "maker": m.display_name if m else None, "cluster_id": lst.cluster_id,
                            "qty": v.qty if v else None})
            return {"items": out}


def Forbidden_(msg: str):
    from api.auth import Forbidden

    return Forbidden(msg)


__all__ = ["ListingsMixin", "listing_review_items", "strip_metadata"]
