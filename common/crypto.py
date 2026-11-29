"""Field-level encryption (AES-256-GCM) and peppered lookup hashes.

Floors, phone numbers, emails and voice clips are encrypted before they reach
the database or object storage. Ciphertext format: ``v1:<b64(nonce|ct|tag)>``.
The key id prefix lets us rotate keys: decrypt tries the named version.

Lookup hashes (phone -> maker) use HMAC-SHA256 with a separate pepper so the
database never holds a phone number in a form that can be brute-forced
offline without the pepper.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from threading import Lock

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_lock = Lock()
_keys: dict[str, bytes] = {}
_current = "v1"
_pepper: bytes = b""


class CryptoNotConfigured(RuntimeError):
    pass


def configure(field_key: bytes, pepper: bytes, version: str = "v1", old_keys: dict[str, bytes] | None = None) -> None:
    global _current, _pepper
    if len(field_key) != 32:
        raise ValueError("field key must be 32 bytes")
    with _lock:
        _keys.clear()
        _keys.update(old_keys or {})
        _keys[version] = field_key
        _current = version
        _pepper = pepper


def _ensure() -> None:
    if not _keys:
        # Lazily configure from settings so models work in scripts and tests.
        from common.config import settings

        s = settings()
        configure(s.field_key, s.pii_pepper)


def encrypt_bytes(plain: bytes, aad: bytes = b"") -> str:
    _ensure()
    nonce = os.urandom(12)
    ct = AESGCM(_keys[_current]).encrypt(nonce, plain, aad or None)
    return f"{_current}:" + base64.urlsafe_b64encode(nonce + ct).decode()


def decrypt_bytes(token: str, aad: bytes = b"") -> bytes:
    _ensure()
    version, _, body = token.partition(":")
    key = _keys.get(version)
    if key is None:
        raise CryptoNotConfigured(f"no key for version {version}")
    raw = base64.urlsafe_b64decode(body)
    return AESGCM(key).decrypt(raw[:12], raw[12:], aad or None)


def encrypt_str(value: str) -> str:
    return encrypt_bytes(value.encode())


def decrypt_str(token: str) -> str:
    return decrypt_bytes(token).decode()


def lookup_hash(value: str) -> str:
    """Deterministic, peppered hash for equality lookups (phone, email)."""
    _ensure()
    norm = value.strip().lower().replace(" ", "")
    return hmac.new(_pepper, norm.encode(), hashlib.sha256).hexdigest()


def normalise_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 10:
        digits = "91" + digits
    if len(digits) < 11 or len(digits) > 15:
        raise ValueError("phone number must have 10-15 digits")
    return "+" + digits
