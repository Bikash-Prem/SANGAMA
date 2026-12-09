"""Transactional-outbox relay: publish committed events at least once, in order.

Each batch claims rows with ``FOR UPDATE SKIP LOCKED`` (PostgreSQL), so several
relay replicas never publish the same row concurrently. Consumers de-duplicate
by ``seq``. A publish failure leaves the row unpublished and records the error;
the next run retries it.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Protocol

from sqlalchemy import select

from db.models import OutboxRecord


class Bus(Protocol):
    def publish(self, topic: str, message: dict) -> None: ...


class MemoryBus:
    def __init__(self) -> None:
        self.messages: list[tuple[str, dict]] = []
        self.subscribers: list[Callable[[str, dict], None]] = []

    def publish(self, topic: str, message: dict) -> None:
        self.messages.append((topic, message))
        for fn in self.subscribers:
            fn(topic, message)


class RedisBus:
    """Redis pub/sub fan-out to every API replica's SSE broadcaster."""

    def __init__(self, client, channel_prefix: str = "sangama:") -> None:
        self.client, self.prefix = client, channel_prefix

    def publish(self, topic: str, message: dict) -> None:
        self.client.publish(self.prefix + topic, json.dumps(message))


def relay(sm, bus: Bus, batch: int = 200) -> dict:
    published = failed = 0
    with sm() as s:
        q = select(OutboxRecord).where(OutboxRecord.published_at.is_(None)).order_by(OutboxRecord.id).limit(batch)
        if s.bind.dialect.name == "postgresql":
            q = q.with_for_update(skip_locked=True)
        rows = list(s.execute(q).scalars())
        for r in rows:
            try:
                bus.publish(r.topic, r.payload)
                r.published_at = datetime.now(timezone.utc)
                published += 1
            except Exception as exc:  # noqa: BLE001
                r.attempts += 1
                r.last_error = f"{type(exc).__name__}: {exc}"[:500]
                failed += 1
                break  # keep order: stop at the first failure, retry next run
        s.commit()
        lag = s.query(OutboxRecord).filter(OutboxRecord.published_at.is_(None)).count()
    from api import metrics_prom

    metrics_prom.OUTBOX_LAG.set(lag)
    return {"published": published, "failed": failed, "lag": lag}
