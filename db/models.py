"""SQLAlchemy models. PostgreSQL in production, SQLite in tests.

Order state is NOT stored here: only events are (see db/eventstore.py).
Tables here hold signed mandates (with private floors, access-controlled),
maker profiles with per-purpose consent flags, and idempotency records.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, Date, Integer, String, Text, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator


class UTCDateTime(TypeDecorator):
    """Stores timezone-aware datetimes as ISO-8601 UTC strings (portable, exact)."""

    impl = String(40)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime refused; use timezone-aware UTC")
        return value.astimezone(timezone.utc).isoformat()

    def process_result_value(self, value, dialect):
        return None if value is None else datetime.fromisoformat(value)


class Base(DeclarativeBase):
    pass


class EventRecord(Base):
    """Append-only, hash-chained audit log. One global chain across all streams."""

    __tablename__ = "events"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    stream: Mapped[str] = mapped_column(String(80), index=True)
    type: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSON)
    actor: Mapped[str] = mapped_column(String(80))
    at: Mapped[str] = mapped_column(String(40))  # ISO string, hashed exactly as stored
    trace_id: Mapped[str] = mapped_column(String(64))
    prev_hash: Mapped[str] = mapped_column(String(64))
    hash: Mapped[str] = mapped_column(String(64), unique=True)


class ChainHead(Base):
    """Single row locked (SELECT ... FOR UPDATE) to serialise appends on PostgreSQL."""

    __tablename__ = "chain_head"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seq: Mapped[int] = mapped_column(Integer, default=0)
    hash: Mapped[str] = mapped_column(String(64))


class MakerRecord(Base):
    __tablename__ = "makers"
    maker_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120))
    cluster: Mapped[str] = mapped_column(String(64))
    language: Mapped[str] = mapped_column(String(16), default="kn")
    # DPDP Act 2023: purpose-limited, explicit consent per data use. Default False.
    consent_mandate: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_voice_public: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_story_public: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_photo: Mapped[bool] = mapped_column(Boolean, default=False)
    on_time: Mapped[int] = mapped_column(Integer, default=0)
    late: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class MandateRecord(Base):
    __tablename__ = "mandates"
    mandate_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str] = mapped_column(String(64), index=True)
    design_class: Mapped[str] = mapped_column(String(80), index=True)
    qty: Mapped[int] = mapped_column(Integer)
    ready_by = mapped_column(Date)
    floor_paise: Mapped[int] = mapped_column(Integer)  # PRIVATE
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    signed_at: Mapped[datetime] = mapped_column(UTCDateTime)
    confirmation_ref: Mapped[str] = mapped_column(String(120))
    signature: Mapped[str] = mapped_column(String(64))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    revoked_reason: Mapped[str] = mapped_column(Text, default="")


class MandateDraft(Base):
    """Terms captured on the call, waiting for read-back and keypad 1."""

    __tablename__ = "mandate_drafts"
    draft_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str] = mapped_column(String(64), index=True)
    design_class: Mapped[str] = mapped_column(String(80))
    qty: Mapped[int] = mapped_column(Integer)
    ready_by = mapped_column(Date)
    floor_paise: Mapped[int] = mapped_column(Integer)  # PRIVATE
    mandate_expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    draft_expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    status: Mapped[str] = mapped_column(String(16), default="PENDING")
    mandate_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class IdempotencyRecord(Base):
    __tablename__ = "idempotency"
    key: Mapped[str] = mapped_column(String(200), primary_key=True)  # "<scope>:<client key>"
    request_hash: Mapped[str] = mapped_column(String(64))
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class AppendOnlyViolation(RuntimeError):
    pass


@event.listens_for(EventRecord, "before_update")
def _no_update(mapper, connection, target):  # pragma: no cover - exercised in tests
    raise AppendOnlyViolation("events are append-only; updates are refused")


@event.listens_for(EventRecord, "before_delete")
def _no_delete(mapper, connection, target):  # pragma: no cover - exercised in tests
    raise AppendOnlyViolation("events are append-only; deletes are refused")
