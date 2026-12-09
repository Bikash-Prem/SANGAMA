"""Server-Sent Events for the live order board and buyer quote status.

SSE over HTTP/1.1 or HTTP/2 survives corporate proxies and mobile networks
better than WebSockets, needs no extra protocol on the load balancer, and the
browser reconnects automatically with Last-Event-ID. Events carry only
{order_id, type, state, version}; clients re-fetch the view their role allows.

Fan-out: the service pushes in-process; with several API replicas the outbox
relay publishes to Redis pub/sub and each replica re-broadcasts (workers/outbox.py).
"""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager


def public(event: dict) -> dict:
    """The event as clients see it: keys starting with "_" are server-side routing metadata."""
    return {k: v for k, v in event.items() if not k.startswith("_")}


def in_scope(actor, event: dict) -> bool:
    """Board-wide streams: a coordinator scoped to a cluster gets only that cluster's events."""
    from api.auth import Role

    if actor.role is Role.COORDINATOR and actor.cluster:
        return event.get("_cluster") == actor.cluster
    return True


class Broadcaster:
    def __init__(self) -> None:
        self._subs: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue, Callable[[dict], bool]]] = set()
        self._lock = threading.Lock()

    def publish(self, event: dict) -> None:
        """Thread-safe: called from sync service code running in the threadpool."""
        with self._lock:
            subs = list(self._subs)
        for loop, q, allowed in subs:
            if allowed(event):
                try:
                    loop.call_soon_threadsafe(q.put_nowait, event)
                except RuntimeError:
                    pass  # loop closed: subscriber is gone

    async def subscribe(self, allowed: Callable[[dict], bool], heartbeat_s: float = 15.0,
                        max_events: int | None = None) -> AsyncIterator[str]:
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        entry = (loop, q, allowed)
        with self._lock:
            self._subs.add(entry)
        sent = 0
        try:
            yield "retry: 5000\n\n"
            while max_events is None or sent < max_events:
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=heartbeat_s)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                sent += 1
                yield f"id: {ev.get('order_id')}-{ev.get('version')}\nevent: order\ndata: {json.dumps(public(ev))}\n\n"
        finally:
            with self._lock:
                self._subs.discard(entry)

    @asynccontextmanager
    async def listen(self, allowed: Callable[[dict], bool]) -> AsyncIterator[asyncio.Queue]:
        """Raw event queue for non-SSE transports (WebSocket fallback, public snapshots)."""
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        entry = (loop, q, allowed)
        with self._lock:
            self._subs.add(entry)
        try:
            yield q
        finally:
            with self._lock:
                self._subs.discard(entry)

    @property
    def subscribers(self) -> int:
        return len(self._subs)
