"""Append-only, hash-chained event store on top of SQLAlchemy.

ORM listeners refuse updates and deletes of events. On PostgreSQL a
migration should also add a trigger that refuses UPDATE/DELETE on ``events``
and revoke those privileges from the app role (see db/migrations/README.md).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.audit import GENESIS, ChainCheck, event_hash, verify_chain
from db.models import ChainHead, EventRecord, OutboxRecord


def _jsonable(obj: Any) -> Any:
    """Normalise payloads so the hash is computed on exactly what is stored."""
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, datetime):
        return obj.astimezone(timezone.utc).isoformat()
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if hasattr(obj, "value") and not isinstance(obj, (int, float, str, bool)):
        return obj.value  # Enum
    return obj


def append(
    session: Session,
    stream: str,
    type_: str,
    data: dict,
    actor: str,
    at: datetime,
    trace_id: str,
) -> EventRecord:
    head = session.execute(select(ChainHead).where(ChainHead.id == 1).with_for_update()).scalar_one_or_none()
    if head is None:
        head = ChainHead(id=1, seq=0, hash=GENESIS)
        session.add(head)
        session.flush()
    seq = head.seq + 1
    payload = _jsonable(data)
    at_s = at.astimezone(timezone.utc).isoformat()
    h = event_hash(seq, stream, type_, payload, actor, at_s, trace_id, head.hash)
    rec = EventRecord(
        seq=seq, stream=stream, type=type_, data=payload, actor=actor,
        at=at_s, trace_id=trace_id, prev_hash=head.hash, hash=h,
    )
    session.add(rec)
    # ChainHead is bookkeeping, not part of the audit log, so updating it is allowed.
    head.seq = seq
    head.hash = h
    session.flush()
    # Transactional outbox: same transaction as the event, so publishing can never
    # be lost or run ahead of the commit. Payload is a pointer, never personal data:
    # consumers re-read the projection they are allowed to see.
    session.add(OutboxRecord(
        event_seq=seq, topic=stream.split(":", 1)[0],
        payload={"seq": seq, "stream": stream, "type": type_, "at": at_s},
        created_at=at,
    ))
    session.flush()
    return rec


def read_stream(session: Session, stream: str) -> list[EventRecord]:
    return list(session.execute(select(EventRecord).where(EventRecord.stream == stream).order_by(EventRecord.seq)).scalars())


def read_streams(session: Session, streams: list[str]) -> dict[str, list[EventRecord]]:
    """Several streams in one query (list views), each in seq order."""
    out: dict[str, list[EventRecord]] = {st: [] for st in streams}
    if not streams:
        return out
    q = select(EventRecord).where(EventRecord.stream.in_(streams)).order_by(EventRecord.stream, EventRecord.seq)
    for e in session.execute(q).scalars():
        out[e.stream].append(e)
    return out


def streams_with_prefix(session: Session, prefix: str) -> list[str]:
    rows = session.execute(select(EventRecord.stream).where(EventRecord.stream.like(f"{prefix}%")).distinct())
    return sorted(r[0] for r in rows)


def all_events(session: Session) -> list[EventRecord]:
    return list(session.execute(select(EventRecord).order_by(EventRecord.seq)).scalars())


def verify(session: Session) -> ChainCheck:
    return verify_chain(all_events(session))
