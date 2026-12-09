"""Signed, verified inbound webhooks (telephony, WhatsApp, payments).

Signature scheme (our providers' adapters normalise to this):
    X-Sangama-Timestamp: <unix seconds>
    X-Sangama-Signature: v1=<hex HMAC-SHA256(secret, f"{timestamp}.{raw_body}")>
    X-Sangama-Event-Id:  <provider event id, used as the replay nonce>
Rejected if the signature is wrong, the timestamp is outside +/-300 s, or the
event id was already processed (replay). The nonce insert and the effect share
one transaction, so a retried webhook is processed exactly once.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db.models import WebhookNonce

REPLAY_WINDOW_S = 300


class WebhookRejected(Exception):
    def __init__(self, status: int, reason: str):
        super().__init__(reason)
        self.status, self.reason = status, reason


def sign(secret: bytes, timestamp: int, body: bytes) -> str:
    return "v1=" + hmac.new(secret, f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def verify(secret: bytes, headers: dict, body: bytes, now: float | None = None) -> str:
    """Returns the event id. Raises WebhookRejected."""
    if not secret:
        raise WebhookRejected(503, "webhook secret not configured")
    ts_raw = headers.get("x-sangama-timestamp", "")
    sig = headers.get("x-sangama-signature", "")
    event_id = headers.get("x-sangama-event-id", "")
    if not ts_raw.isdigit() or not sig or not event_id or len(event_id) > 120:
        raise WebhookRejected(400, "missing signature headers")
    ts = int(ts_raw)
    if abs((now or time.time()) - ts) > REPLAY_WINDOW_S:
        raise WebhookRejected(401, "timestamp outside replay window")
    if not hmac.compare_digest(sign(secret, ts, body), sig):
        raise WebhookRejected(401, "bad signature")
    return event_id


def claim_nonce(s: Session, source: str, event_id: str) -> bool:
    """True if this event id is new. Same transaction as the side effect."""
    try:
        with s.begin_nested():
            s.add(WebhookNonce(source=source, nonce=event_id, at=datetime.now(timezone.utc)))
        return True
    except IntegrityError:
        return False


def purge_old_nonces(s: Session, older_than: timedelta = timedelta(days=7)) -> int:
    cutoff = datetime.now(timezone.utc) - older_than
    return s.query(WebhookNonce).filter(WebhookNonce.at < cutoff).delete()
