from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from core.mandates import MandateError, sign, valid_mandates, verify
from tests.conftest import KEY, NOW, make_mandate


def test_signed_mandate_verifies():
    assert verify(make_mandate("m1", "maker1"), KEY, NOW).ok


@pytest.mark.parametrize(
    "change",
    [
        {"qty": 61},
        {"floor_paise": 19_999},
        {"ready_by": make_mandate("x", "y").ready_by + timedelta(days=1)},
        {"maker_id": "someone-else"},
        {"design_class": "other-design"},
        {"expires_at": NOW + timedelta(days=99)},
    ],
)
def test_tampered_terms_rejected(change):
    tampered = replace(make_mandate("m1", "maker1"), **change)
    result = verify(tampered, KEY, NOW)
    assert not result.ok
    assert "mismatch" in result.reason


def test_forged_mandate_rejected():
    forged = make_mandate("m1", "maker1", key=b"attacker-key")
    result = verify(forged, KEY, NOW)
    assert not result.ok and "mismatch" in result.reason


def test_unsigned_mandate_rejected():
    result = verify(make_mandate("m1", "maker1", key=None), KEY, NOW)
    assert not result.ok and result.reason == "unsigned"


def test_expired_mandate_rejected():
    m = make_mandate("m1", "maker1", expires_in=timedelta(days=10))
    assert verify(m, KEY, NOW).ok
    assert verify(m, KEY, m.expires_at).reason == "expired"
    assert verify(m, KEY, m.expires_at + timedelta(seconds=1)).reason == "expired"


def test_valid_mandates_splits_and_explains():
    good = make_mandate("m1", "maker1")
    forged = make_mandate("m2", "maker2", key=b"nope")
    expired = make_mandate("m3", "maker3", expires_in=timedelta(seconds=1))
    later = NOW + timedelta(minutes=1)
    ok, rejected = valid_mandates([good, forged, expired], KEY, later)
    assert [m.mandate_id for m in ok] == ["m1"]
    assert set(rejected) == {"m2", "m3"}


def test_floor_never_in_repr():
    m = make_mandate("m1", "maker1", floor=12_345)
    assert "12345" not in repr(m)


def test_naive_datetimes_refused():
    with pytest.raises(MandateError):
        replace(make_mandate("m1", "maker1"), expires_at=datetime(2026, 12, 30))
    with pytest.raises(MandateError):
        verify(make_mandate("m1", "maker1"), KEY, datetime(2026, 12, 1))


def test_bad_terms_refused():
    with pytest.raises(MandateError):
        make_mandate("m1", "maker1", qty=0)
    with pytest.raises(MandateError):
        make_mandate("m1", "maker1", floor=-1)


def test_empty_key_refused():
    with pytest.raises(MandateError):
        sign(make_mandate("m1", "maker1", key=None), b"")
