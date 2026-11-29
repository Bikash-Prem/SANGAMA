"""Signed Capacity Mandates.

A mandate is what one maker has agreed to, in her own words, read back to her
and confirmed with a keypad press: how many pieces of one design class, ready by
which date, the least she accepts per piece, and until when the offer stands.

The signature is an HMAC-SHA256 over the exact confirmed terms. In production
it stands in for "terms were read back on the call and she pressed 1"; the
``confirmation_ref`` field binds the signature to that call record.

Limitation (also in LIMITS.md): HMAC is symmetric. It proves the terms were not
changed after the platform recorded the confirmation, but the platform holds the
key, so it is tamper-evidence, not third-party non-repudiation. Asymmetric
signatures held by an independent party are the upgrade path.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone

SIGNATURE_VERSION = "v1"


class MandateError(ValueError):
    """Raised when mandate terms are malformed (not when verification fails)."""


@dataclass(frozen=True)
class Mandate:
    mandate_id: str
    maker_id: str
    design_class: str
    qty: int
    ready_by: date
    # Private minimum price per piece, in paise. repr=False so it never lands in
    # logs or tracebacks by accident. It must never leave the rules layer.
    floor_paise: int = field(repr=False)
    expires_at: datetime
    signed_at: datetime
    confirmation_ref: str = ""
    signature: str = ""

    def __post_init__(self) -> None:
        if not self.mandate_id or not self.maker_id or not self.design_class:
            raise MandateError("mandate_id, maker_id and design_class are required")
        if not isinstance(self.qty, int) or isinstance(self.qty, bool) or self.qty <= 0:
            raise MandateError("qty must be a positive integer")
        if not isinstance(self.floor_paise, int) or self.floor_paise < 0:
            raise MandateError("floor_paise must be a non-negative integer (paise)")
        for name in ("expires_at", "signed_at"):
            value = getattr(self, name)
            if not isinstance(value, datetime) or value.tzinfo is None:
                raise MandateError(f"{name} must be a timezone-aware datetime")
        if not isinstance(self.ready_by, date) or isinstance(self.ready_by, datetime):
            raise MandateError("ready_by must be a date")
        if self.expires_at <= self.signed_at:
            raise MandateError("expires_at must be after signed_at")

    def canonical_terms(self) -> bytes:
        """Exact bytes that are signed. Any change to any term changes these."""
        terms = {
            "v": SIGNATURE_VERSION,
            "mandate_id": self.mandate_id,
            "maker_id": self.maker_id,
            "design_class": self.design_class,
            "qty": self.qty,
            "ready_by": self.ready_by.isoformat(),
            "floor_paise": self.floor_paise,
            "expires_at": _utc_iso(self.expires_at),
            "signed_at": _utc_iso(self.signed_at),
            "confirmation_ref": self.confirmation_ref,
        }
        return json.dumps(terms, sort_keys=True, separators=(",", ":")).encode("utf-8")


@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    reason: str

    def __bool__(self) -> bool:  # allows `if verify(...):`
        return self.ok


def _utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _mac(terms: bytes, key: bytes) -> str:
    return hmac.new(key, terms, hashlib.sha256).hexdigest()


def sign(mandate: Mandate, key: bytes) -> Mandate:
    """Return a copy of the mandate carrying a signature over its exact terms.

    Call this only after the maker heard every number read back and confirmed on
    the keypad. The voice layer (Phase 3) is the only intended caller.
    """
    if not key:
        raise MandateError("signing key must not be empty")
    return replace(mandate, signature=_mac(mandate.canonical_terms(), key))


def verify(mandate: Mandate, key: bytes, now: datetime) -> VerifyResult:
    """Check a mandate on every use. Rejects unsigned, tampered and expired."""
    if now.tzinfo is None:
        raise MandateError("now must be timezone-aware")
    if not mandate.signature:
        return VerifyResult(False, "unsigned")
    expected = _mac(mandate.canonical_terms(), key)
    if not hmac.compare_digest(expected, mandate.signature):
        return VerifyResult(False, "signature mismatch (tampered or forged)")
    if now >= mandate.expires_at:
        return VerifyResult(False, "expired")
    if now < mandate.signed_at:
        return VerifyResult(False, "signed in the future")
    return VerifyResult(True, "ok")


def valid_mandates(
    mandates: Iterable[Mandate], key: bytes, now: datetime
) -> tuple[list[Mandate], dict[str, str]]:
    """Split mandates into usable ones and a {mandate_id: reason} rejection map."""
    good: list[Mandate] = []
    rejected: dict[str, str] = {}
    for m in mandates:
        result = verify(m, key, now)
        if result.ok:
            good.append(m)
        else:
            rejected[m.mandate_id] = result.reason
    return good, rejected
