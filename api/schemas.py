"""Request bodies. Responses are plain dicts built by the service's view functions,
which decide what each role may see (no floors to buyers or coordinators)."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class Consents(BaseModel):
    mandate: bool = False
    voice_public: bool = False
    story_public: bool = False
    photo: bool = False


class RegisterMaker(BaseModel):
    maker_id: str = Field(min_length=1, max_length=64)
    display_name: str = Field(min_length=1, max_length=120)
    cluster: str
    language: str = "kn"
    consents: Consents = Consents()


class DraftMandate(BaseModel):
    maker_id: str
    design_class: str
    qty: int = Field(gt=0)
    ready_by: date
    floor_paise: int = Field(ge=0)
    valid_days: int = Field(default=14, ge=1, le=90)


class ConfirmMandate(BaseModel):
    digit: str = Field(min_length=1, max_length=1)
    call_ref: str = Field(min_length=1, max_length=120)


class Revoke(BaseModel):
    reason: str = ""


class RequestOrder(BaseModel):
    design_class: str
    qty: int = Field(gt=0)
    deadline: date
    sourcing_days: int = Field(default=7, ge=1, le=60)


class Revise(BaseModel):
    qty: int | None = Field(default=None, gt=0)
    deadline: date | None = None
    split: bool = False


class Quote(BaseModel):
    price_paise: int = Field(gt=0)


class Checkin(BaseModel):
    stages: dict[str, int]


class Quality(BaseModel):
    result: str
    notes: str = ""


class ProposeAdjustment(BaseModel):
    maker_id: str
    amount_paise: int
    reason: str = Field(min_length=1)


class DecideAdjustment(BaseModel):
    approve: bool


class AdvanceClock(BaseModel):
    days: float = 0
    hours: float = 0
