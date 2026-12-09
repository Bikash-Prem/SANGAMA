"""Shared fixtures. All data here is synthetic test data, not field data."""

from __future__ import annotations

import os

os.environ.setdefault("SANGAMA_NO_DEFAULT_APP", "1")  # tests build their own app and in-memory DB
os.environ.setdefault("SANGAMA_ENV", "test")

from datetime import date, datetime, timedelta, timezone

import pytest

from core.mandates import Mandate, sign

KEY = b"test-only-signing-key"
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
DEADLINE = date(2026, 12, 20)
DESIGN = "channapatna-rattle-v1"
FLOOR = 20_000  # Rs 200 per piece, synthetic


def make_mandate(
    mid: str,
    maker: str,
    qty: int = 60,
    ready_by: date = date(2026, 12, 15),
    floor: int = FLOOR,
    expires_in: timedelta = timedelta(days=10),
    design: str = DESIGN,
    key: bytes | None = KEY,
) -> Mandate:
    m = Mandate(
        mandate_id=mid,
        maker_id=maker,
        design_class=design,
        qty=qty,
        ready_by=ready_by,
        floor_paise=floor,
        expires_at=NOW + expires_in,
        signed_at=NOW - timedelta(hours=1),
        confirmation_ref=f"call-{mid}",
    )
    return sign(m, key) if key else m


@pytest.fixture
def four_makers() -> list[Mandate]:
    return [make_mandate(f"m{i}", f"maker{i}") for i in range(1, 5)]


@pytest.fixture
def reliability() -> dict[str, float]:
    return {f"maker{i}": 0.9 for i in range(1, 10)}
