"""Request bodies (Pydantic v2, strict bounds). Responses are role-scoped dicts built by
the service views (buyers and coordinators never receive floors or maker pay)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Id = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Consents(Strict):
    mandate: bool = False
    phone: bool = False
    voice_public: bool = False
    story_public: bool = False
    photo: bool = False


class RegisterMaker(Strict):
    maker_id: str = Id
    display_name: str = Field(min_length=1, max_length=120)
    cluster: str = Field(min_length=1, max_length=64)
    language: Literal["kn", "en", "hi", "te", "ta", "mr"] = "kn"
    phone: str | None = Field(default=None, max_length=20)
    consents: Consents = Consents()
    evidence: str = Field(default="", max_length=200)
    prior_unit_income_paise: int | None = Field(default=None, ge=0, le=10**9)
    village: str | None = Field(default=None, min_length=1, max_length=80)


class ConsentChange(Strict):
    item: Literal["mandate", "phone", "voice_public", "story_public", "photo"]
    granted: bool
    evidence: str = Field(default="", max_length=200)


class DraftMandate(Strict):
    maker_id: str = Id
    design_class: str = Field(min_length=1, max_length=80)
    qty: int = Field(gt=0, le=100_000)
    ready_by: date
    floor_paise: int = Field(ge=0, le=10**9)
    valid_days: int = Field(default=14, ge=1, le=90)


class ConfirmMandate(Strict):
    digit: str = Field(pattern=r"^[0-9*#]$")
    call_ref: str = Field(min_length=1, max_length=120)


class Revoke(Strict):
    reason: str = Field(default="", max_length=500)


class ShopLine(Strict):
    product_id: str = Id
    qty: int = Field(ge=1, le=20)


class ShopAddress(Strict):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern=r"^[6-9][0-9]{9}$")
    line1: str = Field(min_length=3, max_length=160)
    line2: str = Field(default="", max_length=160)
    city: str = Field(min_length=2, max_length=60)
    state: str = Field(default="Karnataka", min_length=2, max_length=60)
    pincode: str = Field(pattern=r"^[1-9][0-9]{5}$")


class ShopOrder(Strict):
    items: list[ShopLine] = Field(min_length=1, max_length=20)
    address: ShopAddress
    payment: Literal["cod"] = "cod"


PhotoId = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9_\-]+$")


class SellerProduct(Strict):
    title: str = Field(min_length=3, max_length=160)
    category: Literal["toys", "decor", "sarees"]
    price_paise: int = Field(ge=100, le=10_000_000)  # Rs 1 to Rs 1,00,000
    mrp_paise: int | None = Field(default=None, ge=100, le=10_000_000)
    stock: int = Field(ge=0, le=10_000)
    description: str = Field(default="", max_length=2000)
    highlights: list[str] = Field(default_factory=list, max_length=6)
    photo_ids: list[str] = Field(min_length=1, max_length=6)
    seller_id: str | None = Field(default=None, max_length=64)  # staff listing for a maker of their cluster
    cluster_id: str | None = Field(default=None, max_length=40)  # admin listing for a cluster


class SellerProductPatch(Strict):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    category: Literal["toys", "decor", "sarees"] | None = None
    price_paise: int | None = Field(default=None, ge=100, le=10_000_000)
    mrp_paise: int | None = Field(default=None, ge=100, le=10_000_000)
    stock: int | None = Field(default=None, ge=0, le=10_000)
    description: str | None = Field(default=None, max_length=2000)
    highlights: list[str] | None = Field(default=None, max_length=6)
    photo_ids: list[str] | None = Field(default=None, min_length=1, max_length=6)
    active: bool | None = None


class SellProfile(Strict):
    """Onboarding answers, saved step by step (every field optional until submit)."""

    name: str | None = Field(default=None, max_length=80)
    village: str | None = Field(default=None, max_length=80)
    cluster_id: str | None = Field(default=None, max_length=40)
    craft_id: str | None = Field(default=None, max_length=40)
    years: int | None = Field(default=None, ge=0, le=80)
    language: Literal["kn", "en"] | None = None
    weekly_capacity: int | None = Field(default=None, ge=1, le=100_000)
    story: str | None = Field(default=None, max_length=1500)
    credential_ref: str | None = Field(default=None, max_length=60)
    reference_person: str | None = Field(default=None, max_length=80)
    id_type: Literal["AADHAAR", "PAN", "VOTER", "OTHER"] | None = None
    step: int = Field(default=1, ge=1, le=5)


class SellConsents(Strict):
    id_check: bool | None = None  # a coordinator may look at my ID photo; it is deleted after the check
    passport: bool | None = None  # show my name and story on my craft passport
    photos: bool | None = None  # show my photos
    signals: bool | None = None  # anonymised use in market signals


class MakerDecision(Strict):
    decision: Literal["VERIFIED", "REJECTED", "CHANGES"]
    verified_in_person: bool = False
    craft_matches_cluster: bool = False
    proof_checked: bool = False
    photos_consented: bool = False
    note: str = Field(default="", max_length=500)


class Reason(Strict):
    reason: str = Field(default="", max_length=500)


class ListingBody(Strict):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    materials: str = Field(default="", max_length=200)
    size: str = Field(default="", max_length=120)
    mode: Literal["READY", "MTO"]
    capacity_per_week: int | None = Field(default=None, ge=1, le=100_000)
    lead_time_days: int = Field(ge=0, le=365)
    min_order: int = Field(default=1, ge=1, le=100_000)
    qty: int = Field(ge=1, le=100_000)
    ready_by: date
    floor_paise: int = Field(ge=100, le=10**9)
    photo_ids: list[str] = Field(min_length=1, max_length=6)
    confirm: bool = False


class CapacityBody(Strict):
    qty: int = Field(ge=1, le=100_000)
    ready_by: date
    floor_paise: int = Field(ge=100, le=10**9)
    confirm: bool = False


class ListingReview(Strict):
    approve: bool
    reason: str = Field(default="", max_length=500)


class PhotoDecision(Strict):
    approve: bool
    reason: str = Field(default="", max_length=500)


class ShopAdvance(Strict):
    to: Literal["PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"]


class RequestOrder(Strict):
    design_class: str = Field(min_length=1, max_length=80)
    qty: int = Field(gt=0, le=100_000)
    deadline: date
    sourcing_days: int = Field(default=7, ge=1, le=60)
    notes: str = Field(default="", max_length=500)  # for the makers; plain text


class Revise(Strict):
    qty: int | None = Field(default=None, gt=0, le=100_000)
    deadline: date | None = None
    split: bool = False


class Quote(Strict):
    price_paise: int = Field(gt=0, le=10**12)


class Checkin(Strict):
    stages: dict[str, int] = Field(max_length=12)


class Quality(Strict):
    result: Literal["PASS", "REWORK", "REPLACE"]
    notes: str = Field(default="", max_length=1000)
    check_id: str | None = Field(default=None, max_length=64)


class ProposeAdjustment(Strict):
    maker_id: str = Id
    amount_paise: int = Field(ge=-10**9, le=10**9)
    reason: str = Field(min_length=1, max_length=500)


class DecideAdjustment(Strict):
    approve: bool


class OtpRequest(Strict):
    login: str = Field(min_length=5, max_length=254)


class OtpVerify(Strict):
    challenge_id: str = Field(min_length=1, max_length=64)
    code: str = Field(pattern=r"^\d{6}$")
    login: str = Field(min_length=5, max_length=254)


class BuyerLogin(Strict):
    login: str = Field(min_length=5, max_length=254)


class RefreshBody(Strict):
    refresh_token: str | None = Field(default=None, max_length=200)


class OidcBody(Strict):
    id_token: str = Field(min_length=10, max_length=8000)


class StaffUser(Strict):
    role: Literal["coordinator", "admin", "system", "buyer"]
    login: str = Field(min_length=5, max_length=254)
    cluster: str | None = Field(default=None, max_length=64)
    org: str = Field(default="", max_length=120)


class Craft(Strict):
    name: str = Field(min_length=1, max_length=120)
    medium: str = Field(min_length=1, max_length=40)
    stages: list[tuple[str, int]] = Field(min_length=1, max_length=12)
    attributes: dict = {}
    credential_types: list[str] = []


class Cluster(Strict):
    name: str = Field(min_length=1, max_length=120)
    craft_id: str = Id
    fee_bps: int = Field(default=1000, ge=0, le=5000)
    max_share_bps: int = Field(default=4000, gt=0, le=10000)


class Design(Strict):
    craft_id: str = Id
    cluster_id: str = Id
    name: str = Field(min_length=1, max_length=120)
    attributes: dict = {}


class Credential(Strict):
    subject_type: Literal["design", "maker", "cluster"]
    subject_id: str = Field(min_length=1, max_length=80)
    kind: str = Field(min_length=1, max_length=40)
    registry_ref: str = Field(min_length=1, max_length=200)


class Flag(Strict):
    enabled: bool
    rollout_pct: int = Field(default=100, ge=0, le=100)


class AdvanceClock(Strict):
    days: float = Field(default=0, ge=0, le=365)
    hours: float = Field(default=0, ge=0, le=24 * 365)


class ReadBack(Strict):
    lang: str = Field(default="kn", pattern="^(kn|en)$")


class SignMandate(Strict):
    code: str = Field(min_length=4, max_length=4, pattern="^[0-9]{4}$")


class DeclineMandate(Strict):
    reason: str = Field(min_length=1, max_length=20)


class MandateQuestion(Strict):
    text: str = Field(min_length=1, max_length=500)


class IssueMandate(Strict):
    maker_id: str = Field(min_length=1, max_length=64)


class WriteReview(Strict):
    order_id: str = Field(min_length=1, max_length=64)
    stars: int = Field(ge=1, le=5)
    text: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list, max_length=5)
    photo_ids: list[str] = Field(default_factory=list, max_length=3)
    photo_consent: bool = False
    show_name: bool = False


class EditReview(Strict):
    stars: int = Field(ge=1, le=5)
    text: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list, max_length=5)


class ReviewReply(Strict):
    text: str = Field(min_length=2, max_length=500)


class ReportReview(Strict):
    reason: str = Field(min_length=1, max_length=40)
    note: str = Field(default="", max_length=300)


class ModerateReview(Strict):
    action: Literal["approve", "hide", "restore", "dismiss"]
    note: str = Field(default="", max_length=300)
