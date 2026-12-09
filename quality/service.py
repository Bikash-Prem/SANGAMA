"""Photo submission and the coordinator's quality review queue."""

from __future__ import annotations

from sqlalchemy import select

from api.auth import Actor, Forbidden, require, require_self
from db.models import MediaRecord, QualityCheckRecord
from services.base import new_id
from services.errors import Conflict, Invalid, NotFound

MAX_PHOTO = 8_000_000
JPEG, PNG = b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n"


def submit_photo(svc, storage, actor: Actor, order_id: str, maker_id: str, data: bytes) -> dict:
    require(actor, "quality.submit")
    require_self(actor, maker_id)
    if not data or len(data) > MAX_PHOTO:
        raise Invalid("photo must be 1 byte to 8 MB")
    if not (data.startswith(JPEG) or data.startswith(PNG)):
        raise Invalid("photo must be JPEG or PNG")  # magic-number check, not the client's content-type
    with svc.tx() as s:
        if not svc.has_consent(s, maker_id, "photo"):
            raise Forbidden("photo consent is required before photos are stored")
        v = svc.order(s, order_id)
        if maker_id not in v.active_makers():
            raise Conflict("maker has no active lines on this order")
        media_id, check_id = new_id("med"), new_id("qc")
        key = f"photos/{order_id}/{maker_id}/{media_id}.img"
        storage.put(key, data, "image/jpeg")
        s.add(MediaRecord(media_id=media_id, owner_maker_id=maker_id, kind="photo", storage_key=key,
                          consent_item="photo", created_at=svc.clock.now()))
        s.flush()
        s.add(QualityCheckRecord(check_id=check_id, order_id=order_id, maker_id=maker_id, media_id=media_id,
                                 metrics={}, flags=[], status="QUEUED", created_at=svc.clock.now()))
    return {"check_id": check_id, "task": {"name": "analyse_photo", "payload": {"check_id": check_id}}}


def review_queue(svc, actor: Actor, order_id: str | None = None) -> list[dict]:
    require(actor, "quality.review")
    with svc.tx() as s:
        q = select(QualityCheckRecord).where(QualityCheckRecord.status.in_(("PENDING_REVIEW", "QUEUED")))
        if order_id:
            q = q.where(QualityCheckRecord.order_id == order_id)
        return [{"check_id": c.check_id, "order_id": c.order_id, "maker_id": c.maker_id, "status": c.status,
                 "flags": c.flags, "metrics": {k: v for k, v in c.metrics.items() if k != "reference" and k != "new"},
                 "created_at": c.created_at.isoformat(),
                 "note": "flags are hints; you decide PASS, REWORK or REPLACE"}
                for c in s.execute(q.order_by(QualityCheckRecord.created_at)).scalars()]


def mark_decided(svc, check_id: str | None) -> None:
    if not check_id:
        return
    with svc.tx() as s:
        c = s.get(QualityCheckRecord, check_id)
        if c is None:
            raise NotFound("quality check not found")
        c.status = "DECIDED"
