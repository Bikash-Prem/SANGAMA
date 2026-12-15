"""SQLAlchemy 2 models. PostgreSQL 16 in production, SQLite for unit tests.

Order state is NOT authoritative here: events are (see db/eventstore.py).
``order_projections`` and ``reservations`` are projections rebuilt from events
and kept in the same transaction as the event that changes them.

Constraints live in the database, not only in code (CHECKs, FKs, uniques).
Private values (floors, phones, emails, voice clip keys) are encrypted at the
field level with AES-256-GCM (common/crypto.py).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from common import crypto
from db import advance_triggers, order_mandate_triggers


class UTCDateTime(TypeDecorator):
    """Timezone-aware datetimes stored as fixed-width ISO-8601 UTC strings.

    Fixed width (microseconds always present) keeps string order == time order,
    so range queries and indexes work on both PostgreSQL and SQLite.
    """

    impl = String(32)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime refused; use timezone-aware UTC")
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f+00:00")

    def process_result_value(self, value, dialect):
        return None if value is None else datetime.fromisoformat(value)


class EncryptedInt(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else crypto.encrypt_str(str(int(value)))

    def process_result_value(self, value, dialect):
        return None if value is None else int(crypto.decrypt_str(value))


class EncryptedStr(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else crypto.encrypt_str(value)

    def process_result_value(self, value, dialect):
        return None if value is None else crypto.decrypt_str(value)


class Base(DeclarativeBase):
    pass


# --------------------------------------------------------------------------- audit log
class EventRecord(Base):
    """Append-only, hash-chained audit log. One global chain across all streams."""

    __tablename__ = "events"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    stream: Mapped[str] = mapped_column(String(80))
    type: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSON)
    actor: Mapped[str] = mapped_column(String(80))
    at: Mapped[str] = mapped_column(String(40))
    trace_id: Mapped[str] = mapped_column(String(64))
    prev_hash: Mapped[str] = mapped_column(String(64))
    hash: Mapped[str] = mapped_column(String(64), unique=True)
    __table_args__ = (
        CheckConstraint("seq > 0", name="ck_events_seq_positive"),
        Index("ix_events_stream_seq", "stream", "seq"),
        Index("ix_events_type", "type"),
    )


class ChainHead(Base):
    """Single row locked FOR UPDATE to serialise appends on PostgreSQL."""

    __tablename__ = "chain_head"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seq: Mapped[int] = mapped_column(Integer, default=0)
    hash: Mapped[str] = mapped_column(String(64))
    __table_args__ = (CheckConstraint("id = 1", name="ck_chain_head_singleton"),)


class OutboxRecord(Base):
    """Transactional outbox: written in the same transaction as the event."""

    __tablename__ = "outbox"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_seq: Mapped[int] = mapped_column(ForeignKey("events.seq"), unique=True)
    topic: Mapped[str] = mapped_column(String(80))
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str] = mapped_column(Text, default="")
    __table_args__ = (Index("ix_outbox_unpublished", "published_at", "id"),)


# --------------------------------------------------------------------------- reference data
class CraftRecord(Base):
    """Craft-specific schema: production stages, design attributes, credential types."""

    __tablename__ = "crafts"
    craft_id: Mapped[str] = mapped_column(String(40), primary_key=True)  # e.g. "channapatna"
    name: Mapped[str] = mapped_column(String(120))
    medium: Mapped[str] = mapped_column(String(40))  # wood | weave | clay | metal | ...
    stages: Mapped[list] = mapped_column(JSON)  # [[name, weight_bps], ...] summing to 10000
    attributes: Mapped[dict] = mapped_column(JSON, default=dict)  # JSON-schema-like spec per design
    credential_types: Mapped[list] = mapped_column(JSON, default=list)  # e.g. ["GI", "HANDLOOM_MARK"]


class ClusterRecord(Base):
    __tablename__ = "clusters"
    cluster_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    craft_id: Mapped[str] = mapped_column(ForeignKey("crafts.craft_id"))
    fee_bps: Mapped[int] = mapped_column(Integer, default=1000)
    max_share_bps: Mapped[int] = mapped_column(Integer, default=4000)
    __table_args__ = (
        CheckConstraint("fee_bps >= 0 AND fee_bps <= 5000", name="ck_cluster_fee"),
        CheckConstraint("max_share_bps > 0 AND max_share_bps <= 10000", name="ck_cluster_share"),
    )


class DesignRecord(Base):
    __tablename__ = "designs"
    design_class: Mapped[str] = mapped_column(String(80), primary_key=True)
    craft_id: Mapped[str] = mapped_column(ForeignKey("crafts.craft_id"), index=True)
    cluster_id: Mapped[str] = mapped_column(ForeignKey("clusters.cluster_id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    attributes: Mapped[dict] = mapped_column(JSON, default=dict)
    reference_media_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class CredentialRecord(Base):
    """Evidence that allows a label (GI, handloom mark). No credential -> no label."""

    __tablename__ = "credentials"
    credential_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    subject_type: Mapped[str] = mapped_column(String(16))  # design | maker | cluster
    subject_id: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(40))  # GI | HANDLOOM_MARK | CRAFT_MARK | ...
    registry_ref: Mapped[str] = mapped_column(String(200))  # registration number / certificate id
    verified_by: Mapped[str] = mapped_column(String(80))
    verified_at: Mapped[datetime] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    __table_args__ = (
        Index("ix_credentials_subject", "subject_type", "subject_id"),
        CheckConstraint("subject_type IN ('design','maker','cluster')", name="ck_credential_subject"),
    )


# --------------------------------------------------------------------------- people
class MakerRecord(Base):
    __tablename__ = "makers"
    maker_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str | None] = mapped_column(EncryptedStr, nullable=True)
    phone_enc: Mapped[str | None] = mapped_column(EncryptedStr, nullable=True)
    phone_hash: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    cluster: Mapped[str] = mapped_column(String(64), index=True)
    language: Mapped[str] = mapped_column(String(16), default="kn")
    on_time: Mapped[int] = mapped_column(Integer, default=0)
    late: Mapped[int] = mapped_column(Integer, default=0)
    # Self-reported income per piece before SANGAMA (ASSUMED baseline, unverified), for the
    # "maker earnings vs prior" pilot metric. Encrypted: it is her personal financial data.
    prior_unit_income_paise: Mapped[int | None] = mapped_column(EncryptedInt, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    erased_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)  # DPDP erasure tombstone
    # Village name (migration 0002). Shown publicly only as a k-anonymous aggregate, or next to her
    # first name on a buyer's order when she consented to story_public. Cleared on erasure.
    village: Mapped[str | None] = mapped_column(String(80), nullable=True)
    __table_args__ = (
        CheckConstraint("on_time >= 0 AND late >= 0", name="ck_maker_history"),
        CheckConstraint("language IN ('kn','en','hi','te','ta','mr')", name="ck_maker_language"),
    )


CONSENT_ITEMS = ("mandate", "phone", "voice_public", "story_public", "photo")


class ConsentRecord(Base):
    """One row per (maker, item). Purpose-specific; withdrawal keeps history."""

    __tablename__ = "consents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    maker_id: Mapped[str] = mapped_column(ForeignKey("makers.maker_id"))
    item: Mapped[str] = mapped_column(String(24))
    purpose: Mapped[str] = mapped_column(Text)
    granted: Mapped[bool] = mapped_column(Boolean)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
    evidence: Mapped[str] = mapped_column(String(200))  # call ref / IVR recording id / form id
    __table_args__ = (
        Index("ix_consents_maker_item", "maker_id", "item", "id"),
        CheckConstraint("item IN ('mandate','phone','voice_public','story_public','photo')", name="ck_consent_item"),
    )


class UserRecord(Base):
    __tablename__ = "users"
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    role: Mapped[str] = mapped_column(String(16))
    login_hash: Mapped[str] = mapped_column(String(64), unique=True)  # peppered hash of phone/email
    login_enc: Mapped[str] = mapped_column(EncryptedStr)
    maker_id: Mapped[str | None] = mapped_column(ForeignKey("makers.maker_id"), nullable=True)
    org: Mapped[str] = mapped_column(String(120), default="")
    cluster: Mapped[str | None] = mapped_column(String(64), nullable=True)  # coordinator scope
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (
        CheckConstraint("role IN ('maker','buyer','coordinator','admin','system')", name="ck_user_role"),
    )


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"
    challenge_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    login_hash: Mapped[str] = mapped_column(String(64), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (CheckConstraint("attempts >= 0", name="ck_otp_attempts"),)


class RefreshToken(Base):
    """Rotating refresh tokens. Reuse of a rotated token revokes the whole family."""

    __tablename__ = "refresh_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), index=True)
    family_id: Mapped[str] = mapped_column(String(64), index=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    rotated: Mapped[bool] = mapped_column(Boolean, default=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


# --------------------------------------------------------------------------- mandates & capacity
class MandateRecord(Base):
    __tablename__ = "mandates"
    mandate_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str] = mapped_column(ForeignKey("makers.maker_id"))
    design_class: Mapped[str] = mapped_column(String(80))
    qty: Mapped[int] = mapped_column(Integer)
    ready_by = mapped_column(Date)
    floor_paise: Mapped[int] = mapped_column(EncryptedInt)  # PRIVATE, AES-GCM at rest
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    signed_at: Mapped[datetime] = mapped_column(UTCDateTime)
    confirmation_ref: Mapped[str] = mapped_column(String(120))
    signature: Mapped[str] = mapped_column(String(64))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    revoked_reason: Mapped[str] = mapped_column(Text, default="")
    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_mandate_qty"),
        CheckConstraint("expires_at > signed_at", name="ck_mandate_window"),
        Index("ix_mandates_design_active", "design_class", "revoked", "ready_by"),
        Index("ix_mandates_maker", "maker_id"),
    )


class MandateDraft(Base):
    __tablename__ = "mandate_drafts"
    draft_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str] = mapped_column(ForeignKey("makers.maker_id"), index=True)
    design_class: Mapped[str] = mapped_column(String(80))
    qty: Mapped[int] = mapped_column(Integer)
    ready_by = mapped_column(Date)
    floor_paise: Mapped[int] = mapped_column(EncryptedInt)
    mandate_expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    draft_expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    status: Mapped[str] = mapped_column(String(16), default="PENDING")
    mandate_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_draft_qty"),
        CheckConstraint("status IN ('PENDING','CONFIRMED','CANCELLED','EXPIRED')", name="ck_draft_status"),
    )


class ReservationRecord(Base):
    """Capacity held (QUOTED, TTL) or committed (approved) on a mandate for an order line."""

    __tablename__ = "reservations"
    line_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(64), index=True)
    mandate_id: Mapped[str] = mapped_column(ForeignKey("mandates.mandate_id"))
    qty: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12))  # HELD | COMMITTED | RELEASED | CONSUMED
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_reservation_qty"),
        CheckConstraint("status IN ('HELD','COMMITTED','RELEASED','CONSUMED')", name="ck_reservation_status"),
        Index("ix_reservations_mandate_status", "mandate_id", "status"),
    )


class OrderProjection(Base):
    """Read model for lists, boards and pagination. Rebuildable from events."""

    __tablename__ = "order_projections"
    order_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    buyer_id: Mapped[str] = mapped_column(String(64))
    design_class: Mapped[str] = mapped_column(String(80))
    cluster: Mapped[str] = mapped_column(String(64), default="")
    state: Mapped[str] = mapped_column(String(16))
    qty: Mapped[int] = mapped_column(Integer)
    firm_qty: Mapped[int] = mapped_column(Integer, default=0)
    deadline = mapped_column(Date)
    sourcing_deadline: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    quote_expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    version: Mapped[int] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_projection_qty"),
        Index("ix_proj_buyer", "buyer_id", "updated_at"),
        Index("ix_proj_state", "state", "updated_at"),
        Index("ix_proj_cluster_state", "cluster", "state"),
    )


class IdempotencyRecord(Base):
    __tablename__ = "idempotency"
    key: Mapped[str] = mapped_column(String(240), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)


# --------------------------------------------------------------------------- media, passport, privacy
class MediaRecord(Base):
    __tablename__ = "media"
    media_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_maker_id: Mapped[str | None] = mapped_column(ForeignKey("makers.maker_id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(16))  # photo | voice | reference
    storage_key: Mapped[str] = mapped_column(EncryptedStr)
    consent_item: Mapped[str | None] = mapped_column(String(24), nullable=True)
    transcript: Mapped[str | None] = mapped_column(EncryptedStr, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    __table_args__ = (CheckConstraint("kind IN ('photo','voice','reference')", name="ck_media_kind"),)


class QualityCheckRecord(Base):
    __tablename__ = "quality_checks"
    check_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(64), index=True)
    maker_id: Mapped[str] = mapped_column(String(64))
    media_id: Mapped[str] = mapped_column(ForeignKey("media.media_id"))
    metrics: Mapped[dict] = mapped_column(JSON)
    flags: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16), default="PENDING_REVIEW")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class PassportRecord(Base):
    __tablename__ = "passports"
    passport_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(64), index=True)
    design_class: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class DataAccessLog(Base):
    """Every read of personal data: who, whose, which fields, why."""

    __tablename__ = "data_access_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(80))
    subject_maker_id: Mapped[str] = mapped_column(String(64), index=True)
    fields: Mapped[list] = mapped_column(JSON)
    purpose: Mapped[str] = mapped_column(String(80))
    at: Mapped[datetime] = mapped_column(UTCDateTime)


class DataRequest(Base):
    __tablename__ = "data_requests"
    request_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    __table_args__ = (
        CheckConstraint("kind IN ('EXPORT','ERASE','CORRECT')", name="ck_dr_kind"),
        CheckConstraint("status IN ('OPEN','DONE','REFUSED')", name="ck_dr_status"),
    )


# --------------------------------------------------------------------------- ops
class DeadLetter(Base):
    __tablename__ = "dead_letters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task: Mapped[str] = mapped_column(String(80), index=True)
    payload: Mapped[dict] = mapped_column(JSON)
    error: Mapped[str] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
    replayed: Mapped[bool] = mapped_column(Boolean, default=False)


class WebhookNonce(Base):
    __tablename__ = "webhook_nonces"
    source: Mapped[str] = mapped_column(String(24), primary_key=True)
    nonce: Mapped[str] = mapped_column(String(120), primary_key=True)
    at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)


class FeatureFlag(Base):
    __tablename__ = "feature_flags"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    rollout_pct: Mapped[int] = mapped_column(Integer, default=100)
    __table_args__ = (CheckConstraint("rollout_pct BETWEEN 0 AND 100", name="ck_flag_pct"),)


class AnalyticsEvent(Base):
    """Privacy-safe product analytics: no names, phones, floors or free text."""

    __tablename__ = "analytics_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(48), index=True)
    props: Mapped[dict] = mapped_column(JSON)
    at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)


class VoiceSession(Base):
    """IVR dialogue state so a dropped 2G call can resume where it left off."""

    __tablename__ = "voice_sessions"
    session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    call_ref: Mapped[str] = mapped_column(String(120), unique=True)
    state: Mapped[str] = mapped_column(String(24))
    slots: Mapped[dict] = mapped_column(JSON, default=dict)  # qty, date, design: never the floor
    floor_slot: Mapped[int | None] = mapped_column(EncryptedInt, nullable=True)  # floor, encrypted
    language: Mapped[str] = mapped_column(String(8), default="kn")
    retries: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


# --------------------------------------------------------------------------- shop (migration 0003)
SHOP_STATUSES = ("PLACED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED")


class ProductRecord(Base):
    """A ready-made item a cluster sells from stock (the shop). Custom bulk work stays in orders."""

    __tablename__ = "products"
    product_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), index=True)  # toys | sarees | decor | ...
    craft_id: Mapped[str] = mapped_column(ForeignKey("crafts.craft_id"), index=True)
    cluster_id: Mapped[str] = mapped_column(ForeignKey("clusters.cluster_id"), index=True)
    price_paise: Mapped[int] = mapped_column(Integer)
    mrp_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    images: Mapped[list] = mapped_column(JSON, default=list)  # public paths, first is the cover
    description: Mapped[str] = mapped_column(Text, default="")
    highlights: Mapped[list] = mapped_column(JSON, default=list)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # The maker who sells it (None: the cluster's own starting catalog).
    seller_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    __table_args__ = (
        CheckConstraint("price_paise > 0", name="ck_product_price"),
        CheckConstraint("stock >= 0", name="ck_product_stock"),
    )


class ProductPhotoRecord(Base):
    """A product photo a seller uploaded. Kept in the database: a free host's disk is wiped on restart."""

    __tablename__ = "product_photos"
    photo_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner: Mapped[str] = mapped_column(String(80), index=True)  # actor label of the uploader
    content_type: Mapped[str] = mapped_column(String(32))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


PROFILE_STATUSES = ("DRAFT", "SUBMITTED", "VERIFIED", "REJECTED", "SUSPENDED")
LISTING_STATUSES = ("DRAFT", "PENDING_REVIEW", "LIVE", "PAUSED", "REJECTED", "ARCHIVED")


class MakerProfile(Base):
    """A person applying to sell. Their account is a buyer until a coordinator verifies them in person;
    verification creates the maker record and turns the account into a maker (maker_id set)."""

    __tablename__ = "maker_profiles"
    profile_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), unique=True)
    maker_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(16), default="DRAFT", index=True)
    step: Mapped[int] = mapped_column(Integer, default=1)  # save and resume
    name: Mapped[str] = mapped_column(EncryptedStr, default="")
    village: Mapped[str] = mapped_column(String(80), default="")
    cluster_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    craft_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str] = mapped_column(String(16), default="kn")
    weekly_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)  # pieces she can make a week
    story: Mapped[str] = mapped_column(Text, default="")
    # Proof for the in-person check. Credential number and reference person are plain references; the ID
    # photo itself lives encrypted in maker_proofs and is deleted when the coordinator decides.
    credential_ref: Mapped[str] = mapped_column(String(60), default="")
    reference_person: Mapped[str] = mapped_column(String(80), default="")
    id_type: Mapped[str | None] = mapped_column(String(16), nullable=True)  # AADHAAR | PAN | VOTER | OTHER
    status_reason: Mapped[str] = mapped_column(Text, default="")  # why rejected / suspended / changes asked
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (
        CheckConstraint("status IN ('DRAFT','SUBMITTED','VERIFIED','REJECTED','SUSPENDED')", name="ck_profile_status"),
        CheckConstraint("weekly_capacity IS NULL OR weekly_capacity > 0", name="ck_profile_weekly"),
    )


class MakerProof(Base):
    """A proof photo: WORK (workshop, work in progress) or ID (an identity document). Stored encrypted
    (base64 under field encryption), EXIF removed. An ID photo is seen only by the verifying coordinator
    and is deleted when that coordinator decides."""

    __tablename__ = "maker_proofs"
    proof_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    profile_id: Mapped[str] = mapped_column(ForeignKey("maker_profiles.profile_id"), index=True)
    kind: Mapped[str] = mapped_column(String(6))
    content_type: Mapped[str] = mapped_column(String(32))
    data: Mapped[str] = mapped_column(EncryptedStr)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (CheckConstraint("kind IN ('WORK','ID')", name="ck_proof_kind"),)


class MakerConsentRecord(Base):
    """Onboarding consents, timestamped, one row per change (history kept). Copied to `consents` on verify."""

    __tablename__ = "maker_consents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[str] = mapped_column(ForeignKey("maker_profiles.profile_id"), index=True)
    item: Mapped[str] = mapped_column(String(24))  # passport | photos | signals
    granted: Mapped[bool] = mapped_column(Boolean)
    at: Mapped[datetime] = mapped_column(UTCDateTime)


class MakerVerification(Base):
    """Every coordinator or admin decision about a maker (the audit log has it too)."""

    __tablename__ = "maker_verifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[str] = mapped_column(ForeignKey("maker_profiles.profile_id"), index=True)
    decision: Mapped[str] = mapped_column(String(16))  # VERIFIED | REJECTED | CHANGES | SUSPENDED | REINSTATED
    checklist: Mapped[dict] = mapped_column(JSON, default=dict)
    note: Mapped[str] = mapped_column(Text, default="")
    by: Mapped[str] = mapped_column(String(80))
    at: Mapped[datetime] = mapped_column(UTCDateTime)


class Listing(Base):
    """A product a verified maker offers, backed by a signed capacity (a mandate) through its design."""

    __tablename__ = "listings"
    listing_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    maker_id: Mapped[str] = mapped_column(ForeignKey("makers.maker_id"), index=True)
    design_class: Mapped[str] = mapped_column(ForeignKey("designs.design_class"), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    craft_id: Mapped[str] = mapped_column(ForeignKey("crafts.craft_id"))
    cluster_id: Mapped[str] = mapped_column(ForeignKey("clusters.cluster_id"), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    materials: Mapped[str] = mapped_column(String(200), default="")
    size: Mapped[str] = mapped_column(String(120), default="")
    lead_time_days: Mapped[int] = mapped_column(Integer)
    min_order: Mapped[int] = mapped_column(Integer, default=1)
    mode: Mapped[str] = mapped_column(String(8))  # READY | MTO
    capacity_per_week: Mapped[int | None] = mapped_column(Integer, nullable=True)  # MTO
    status: Mapped[str] = mapped_column(String(16), default="DRAFT", index=True)
    status_reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (
        CheckConstraint("status IN ('DRAFT','PENDING_REVIEW','LIVE','PAUSED','REJECTED','ARCHIVED')", name="ck_listing_status"),
        CheckConstraint("mode IN ('READY','MTO')", name="ck_listing_mode"),
        CheckConstraint("lead_time_days >= 0 AND min_order >= 1", name="ck_listing_numbers"),
    )


class ListingVersion(Base):
    """One signed capacity per version. Editing capacity makes a new version; old ones are never changed."""

    __tablename__ = "listing_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_id: Mapped[str] = mapped_column(ForeignKey("listings.listing_id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    qty: Mapped[int] = mapped_column(Integer)
    ready_by = mapped_column(Date)
    floor_paise: Mapped[int] = mapped_column(EncryptedInt)  # her minimum price per piece, private
    mandate_id: Mapped[str] = mapped_column(String(64))
    superseded: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (CheckConstraint("qty > 0", name="ck_lv_qty"),)


class ListingPhoto(Base):
    """A listing photo. Public only once a coordinator approves it; EXIF is stripped before storing."""

    __tablename__ = "listing_photos"
    photo_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    listing_id: Mapped[str | None] = mapped_column(ForeignKey("listings.listing_id"), nullable=True, index=True)
    owner_maker_id: Mapped[str] = mapped_column(String(64), index=True)
    content_type: Mapped[str] = mapped_column(String(32))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    status: Mapped[str] = mapped_column(String(10), default="PENDING")  # PENDING | APPROVED | REJECTED
    position: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name="ck_lphoto_status"),)


class NotificationRecord(Base):
    """In-app messages. WhatsApp and calls stay simulated."""

    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    text: Mapped[str] = mapped_column(String(300))
    link: Mapped[str] = mapped_column(String(120), default="")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ShopOrderRecord(Base):
    """A shop purchase: fixed items at list price, cash on delivery, status with dated history."""

    __tablename__ = "shop_orders"
    order_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    buyer_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(20))
    payment: Mapped[str] = mapped_column(String(16))
    items: Mapped[list] = mapped_column(JSON)  # [{product_id, title, image, qty, price_paise}]
    total_paise: Mapped[int] = mapped_column(Integer)
    address: Mapped[str] = mapped_column(EncryptedStr)  # JSON; name, phone and address are personal data
    history: Mapped[list] = mapped_column(JSON)  # [{status, at}]
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (
        CheckConstraint("total_paise > 0", name="ck_shop_total"),
        CheckConstraint("payment IN ('COD')", name="ck_shop_payment"),
        CheckConstraint("status IN ('PLACED','PACKED','SHIPPED','OUT_FOR_DELIVERY','DELIVERED','CANCELLED')",
                        name="ck_shop_status"),
    )


# --------------------------------------------------------------------------- order mandates (migration 0007)
ORDER_MANDATE_STATUSES = ("DRAFT", "SENT", "SIGNED", "DECLINED", "EXPIRED", "SUPERSEDED", "WITHDRAWN")


class OrderMandate(Base):
    """One maker's agreement for one order: what she makes, for how much, by when. Not to be confused with
    ``mandates`` (her signed capacity, made before any order). Terms never change after the row is created
    (a database trigger enforces it); any change is a new version that she signs again."""

    __tablename__ = "order_mandates"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(64), index=True)
    maker_id: Mapped[str] = mapped_column(ForeignKey("makers.maker_id"))
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12))
    terms_json: Mapped[dict] = mapped_column(JSON)  # everything shown to her; no private minimum price
    private_enc: Mapped[str] = mapped_column(EncryptedStr)  # JSON: her private minimum prices, her eyes only
    terms_hash: Mapped[str] = mapped_column(String(64))  # SHA-256 of the exact terms and private part
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    readback_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    signed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    signature: Mapped[str] = mapped_column(String(64), default="")
    signature_method: Mapped[str] = mapped_column(String(40), default="")
    declined_reason: Mapped[str] = mapped_column(String(40), default="")
    status_note: Mapped[str] = mapped_column(String(200), default="")
    __table_args__ = (
        CheckConstraint("status IN ('DRAFT','SENT','SIGNED','DECLINED','EXPIRED','SUPERSEDED','WITHDRAWN')",
                        name="ck_order_mandate_status"),
        CheckConstraint("version >= 1", name="ck_order_mandate_version"),
        UniqueConstraint("order_id", "maker_id", "version", name="uq_order_mandate_version"),
        Index("ix_order_mandates_maker_status", "maker_id", "status"),
        Index("ix_order_mandates_order_status", "order_id", "status"),
    )


class OrderMandateMessage(Base):
    """A maker's question about her mandate, sent to the coordinator."""

    __tablename__ = "order_mandate_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mandate_id: Mapped[str] = mapped_column(ForeignKey("order_mandates.id"), index=True)
    sender: Mapped[str] = mapped_column(String(80))
    text: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


order_mandate_triggers.attach(OrderMandate.__table__)


# --------------------------------------------------------------------------- product reviews (migration 0008)
REVIEW_STATUSES = ("PUBLISHED", "HELD", "HIDDEN", "DELETED")


class Review(Base):
    """A buyer's review of one product from one delivered shop order. One per order and product (a unique key).
    Averages are never stored: they are computed from these rows on every read, so they cannot drift."""

    __tablename__ = "reviews"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.product_id"), index=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("shop_orders.order_id"))
    buyer_id: Mapped[str] = mapped_column(String(64), index=True)
    stars: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(String(1000), default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    photos: Mapped[list] = mapped_column(JSON, default=list)  # review photo ids, at most 3
    photo_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    label: Mapped[str] = mapped_column(String(80))  # "Asha" or "Buyer from Mysuru": all the public sees of the buyer
    status: Mapped[str] = mapped_column(String(10), default="PUBLISHED")
    hold_reason: Mapped[str] = mapped_column(String(160), default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)  # shown with a label, never counted
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    edited_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    reply_text: Mapped[str] = mapped_column(String(500), default="")
    replied_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    replied_by: Mapped[str] = mapped_column(String(80), default="")
    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_review_order_product"),
        CheckConstraint("stars BETWEEN 1 AND 5", name="ck_review_stars"),
        CheckConstraint("status IN ('PUBLISHED','HELD','HIDDEN','DELETED')", name="ck_review_status"),
        Index("ix_reviews_product_status", "product_id", "status"),
    )


class ReviewEdit(Base):
    """What a review said before each edit. Kept for moderators; never shown publicly."""

    __tablename__ = "review_edits"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(ForeignKey("reviews.id"), index=True)
    stars: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(String(1000))
    tags: Mapped[list] = mapped_column(JSON)
    edited_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ReviewReport(Base):
    """Someone flagged a review. One report per person per review; a person decides, nothing hides on its own."""

    __tablename__ = "review_reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(ForeignKey("reviews.id"), index=True)
    reporter: Mapped[str] = mapped_column(String(80))
    reason: Mapped[str] = mapped_column(String(40))
    note: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("review_id", "reporter", name="uq_review_report_once"),)


class ReviewPhoto(Base):
    """A photo a buyer attached to a review (EXIF removed). Public only while its review is published and the buyer consented."""

    __tablename__ = "review_photos"
    photo_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64), index=True)
    review_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    content_type: Mapped[str] = mapped_column(String(32))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)



# --------------------------------------------------------------------------- append-only guard
class AppendOnlyViolation(RuntimeError):
    pass


@event.listens_for(EventRecord, "before_update")
def _no_update(mapper, connection, target):
    raise AppendOnlyViolation("events are append-only; updates are refused")


@event.listens_for(EventRecord, "before_delete")
def _no_delete(mapper, connection, target):
    raise AppendOnlyViolation("events are append-only; deletes are refused")


# --------------------------------------------------------------------------- advance payment (migration 0009)
class AdvanceEntry(Base):
    """One line of the SIMULATED (test money) advance ledger. Append-only (database triggers). The status of an
    advance is derived from these rows, never stored. At most one PAID, one APPLIED and one REFUNDED per order."""

    __tablename__ = "advance_entries"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(64), index=True)
    buyer_id: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # PAID | APPLIED | REFUNDED
    amount_paise: Mapped[int] = mapped_column(Integer)
    reference: Mapped[str] = mapped_column(String(40))  # a made-up code; the only "payment detail" there is
    note: Mapped[str] = mapped_column(String(160), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    __table_args__ = (
        UniqueConstraint("order_id", "kind", name="uq_advance_order_kind"),
        CheckConstraint("kind IN ('PAID','APPLIED','REFUNDED')", name="ck_advance_kind"),
        CheckConstraint("amount_paise > 0", name="ck_advance_amount"),
    )


advance_triggers.attach(AdvanceEntry.__table__)
