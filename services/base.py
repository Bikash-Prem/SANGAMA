"""Shared plumbing for all service modules: transactions, idempotency, events,
projections, capacity reservations, locks, analytics and personal-data access logs.

Invariants enforced here for every module:
  * Order state changes only by appending an event; reads replay events.
  * Every event that touches an order re-derives, in the same transaction,
    the order projection and the capacity reservations (projections of events).
  * Every transition is checked; illegal ones are refused AND written to the log.
  * Mutating calls take an idempotency key: a retry returns the first result.
  * Capacity is computed under a per-design advisory lock (PostgreSQL), so two
    concurrent quotes can never both sell the same signed pieces.
"""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from collections import OrderedDict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from adapters.payments import PaymentPort
from api.auth import Actor, Role
from api.observability import Metrics, current_trace_id, info
from core import settlement
from core.allocator import DEFAULT_FEE_BPS, DEFAULT_MAX_SHARE, Plan, PlanLine
from core.guard import GuardConfig
from core.lifecycle import IllegalTransition, OrderState, check_transition
from core.mandates import Mandate
from core.order import OrderView, replay
from core.reliability import History, p_on_time
from db import eventstore
from db.models import (
    AnalyticsEvent,
    ClusterRecord,
    CraftRecord,
    DataAccessLog,
    DesignRecord,
    IdempotencyRecord,
    MakerRecord,
    MandateRecord,
    OrderProjection,
    ReservationRecord,
)
from services.errors import Clock, Conflict, NotFound

S = OrderState
ACTIVE_STATES = (S.QUOTED, S.APPROVED, S.IN_PRODUCTION, S.QUALITY_CHECK, S.RE_PLANNING)
P_ON_TIME_NOTE = ("ASSUMED model: estimate from each maker's delivery history with a 50/50 starting "
                  "assumption for new makers; independent makers; not a guarantee")


def order_stream(order_id: str) -> str:
    return f"order:{order_id}"


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def request_hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def to_mandate(r: MandateRecord) -> Mandate:
    return Mandate(
        mandate_id=r.mandate_id, maker_id=r.maker_id, design_class=r.design_class, qty=r.qty,
        ready_by=r.ready_by, floor_paise=r.floor_paise, expires_at=r.expires_at,
        signed_at=r.signed_at, confirmation_ref=r.confirmation_ref, signature=r.signature,
    )


class ServiceBase:
    def __init__(
        self,
        sm: sessionmaker,
        signing_key: bytes,
        payments: PaymentPort,
        clock: Clock | None = None,
        config: GuardConfig = GuardConfig(),
        metrics: Metrics | None = None,
        quote_ttl: timedelta = timedelta(hours=72),
        notifier: Callable[[dict], None] | None = None,
    ) -> None:
        if not signing_key:
            raise ValueError("signing key required")
        self.sm = sm
        # Write generation: bumped after every committed transaction that flushed a change. Read
        # caches key on it, so they can never serve data older than the last write.
        self.write_gen = 0
        from sqlalchemy import event

        event.listen(sm, "after_flush", lambda sess, _ctx: sess.info.__setitem__("wrote", True))
        self.key = signing_key
        self.payments = payments
        self.clock = clock or Clock()
        self.config = config
        self.metrics = metrics or Metrics()
        self.quote_ttl = quote_ttl
        self.notifier = notifier  # in-process push (SSE); the outbox relay is the durable path

    # ------------------------------------------------------------------ transactions
    @contextmanager
    def tx(self) -> Iterator[Session]:
        s = self.sm()
        try:
            yield s
            s.commit()
            if s.info.pop("wrote", False):
                self.write_gen += 1
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    def run(self, actor: Actor, scope: str, idem_key: str | None, request: dict, fn: Callable[[Session], dict]) -> dict:
        """Run ``fn`` in one transaction, idempotently, logging illegal transitions."""
        try:
            with self.tx() as s:
                full = rh = None
                if idem_key is not None:
                    full = f"{scope}:{actor.label}:{idem_key}"[:240]
                    rh = request_hash(request)
                    rec = s.get(IdempotencyRecord, full)
                    if rec is not None:
                        if rec.request_hash != rh:
                            raise Conflict("idempotency key reused with a different request")
                        return {**rec.response, "idempotent_replay": True}
                result = fn(s)
                if full is not None:
                    s.add(IdempotencyRecord(key=full, request_hash=rh, response=result, created_at=self.clock.now()))
                    s.flush()  # a concurrent execution of the same key fails HERE, before commit
                return result
        except IntegrityError:
            # Two executions of one idempotency key raced (client retry while the first was still
            # running). This one was rolled back; answer with the winner's stored result.
            if idem_key is None:
                raise
            with self.tx() as s:
                rec = s.get(IdempotencyRecord, f"{scope}:{actor.label}:{idem_key}"[:240])
            if rec is None:
                raise
            if rec.request_hash != request_hash(request):
                raise Conflict("idempotency key reused with a different request") from None
            return {**rec.response, "idempotent_replay": True}
        except IllegalTransition as exc:
            order_id = request.get("order_id", "?")
            with self.tx() as s:
                eventstore.append(
                    s, order_stream(order_id), "TRANSITION_REJECTED",
                    {"from": exc.current.value, "attempted": exc.target.value, "operation": scope},
                    actor.label, self.clock.now(), current_trace_id(),
                )
            self.metrics.transitions_rejected += 1
            from api import metrics_prom

            metrics_prom.TRANSITIONS_REJECTED.inc()
            info("transition rejected", order_id=order_id, frm=exc.current.value, to=exc.target.value)
            raise Conflict(str(exc)) from exc

    # ------------------------------------------------------------------ events & projections
    def emit(self, s: Session, order_id: str, type_: str, data: dict, actor: Actor,
             hold_until: datetime | None = None) -> OrderView:
        eventstore.append(s, order_stream(order_id), type_, data, actor.label, self.clock.now(), current_trace_id())
        info("event", order_id=order_id, type=type_, to_state=data.get("to_state"))
        view = self.order(s, order_id)
        self._sync_reservations(s, view, hold_until)
        self._sync_projection(s, view)
        self._after_order_event(s, view, type_, data, actor)
        self._advance_after_event(s, view, type_, actor)
        if self.notifier:
            # "_cluster" is routing metadata for stream scoping; api/stream.py strips "_" keys before sending.
            self.notifier({"order_id": order_id, "type": type_, "state": view.state.value, "version": view.version,
                           "_cluster": self.cluster_of(s, view.design_class)})
        return view

    def _after_order_event(self, s: Session, view: OrderView, type_: str, data: dict, actor: Actor) -> None:
        """Extension point: services that react to order events (order mandates) override this."""

    def _advance_after_event(self, s: Session, view: OrderView, type_: str, actor: Actor) -> None:
        """Extension point: the advance payment (services/advance.py) settles itself when an order ends."""

    def move(self, s: Session, view: OrderView, target: OrderState, type_: str, data: dict, actor: Actor,
             hold_until: datetime | None = None) -> OrderView:
        check_transition(view.state, target)
        return self.emit(s, view.order_id, type_, {**data, "to_state": target.value}, actor, hold_until)

    # ------------------------------------------------------------------ shared read cache
    def cached(self, key: tuple, fn: Callable[[], Any], max_age_s: float = 1.0) -> Any:
        """Process-wide cache for hot, identical reads (public aggregates). An entry is reused only
        while no write has committed since it was computed and it is younger than ``max_age_s``
        (time-based facts such as mandate expiry). Concurrent misses compute once (single flight)."""
        import time

        store: dict = self.__dict__.setdefault("_shared_cache", {})
        locks: dict = self.__dict__.setdefault("_shared_locks", {})
        guard: threading.Lock = self.__dict__.setdefault("_shared_guard", threading.Lock())

        def fresh(hit) -> bool:
            return hit is not None and hit[0] == self.write_gen and time.monotonic() - hit[1] < max_age_s

        hit = store.get(key)
        if fresh(hit):
            return hit[2]
        with guard:
            lock = locks.setdefault(key, threading.Lock())
        with lock:
            hit = store.get(key)
            if fresh(hit):
                return hit[2]
            gen, at = self.write_gen, time.monotonic()
            value = fn()
            store[key] = (gen, at, value)
            return value

    # ------------------------------------------------------------------ per-request memo
    def memo(self, s: Session, key: tuple, fn: Callable[[], Any]) -> Any:
        """Cache a lookup for the life of one transaction (one request). List pages call the same
        design/label/history lookups once per row; inside one transaction the answer cannot change."""
        d = s.info.setdefault("memo", {})
        if key not in d:
            d[key] = fn()
        return d[key]

    # ------------------------------------------------------------------ read-side snapshot cache
    _VIEW_CACHE_MAX = 20_000

    def views_for(self, s: Session, rows: list[OrderProjection]) -> list[OrderView]:
        """Order views for list pages, without one event-stream query per row.

        Views are cached by (order_id, version). The projection row already carries the version, so
        any new event changes the key and the stale view is never served. Misses are loaded with a
        single batched query. The returned views are shared: callers must treat them as read-only
        (list and summary code only reads them; commands keep using ``order()``)."""
        cache: OrderedDict[str, OrderView] = self.__dict__.setdefault("_views", OrderedDict())
        lock: threading.Lock = self.__dict__.setdefault("_views_lock", threading.Lock())
        out: dict[str, OrderView] = {}
        missing: list[str] = []
        with lock:
            for r in rows:
                v = cache.get(r.order_id)
                if v is not None and v.version == r.version:
                    cache.move_to_end(r.order_id)
                    out[r.order_id] = v
                else:
                    missing.append(r.order_id)
        if missing:
            loaded = eventstore.read_streams(s, [order_stream(o) for o in missing])
            fresh = {o: replay(o, loaded[order_stream(o)]) for o in missing if loaded[order_stream(o)]}
            events: dict[str, tuple[int, list]] = self.__dict__.setdefault("_view_events", {})
            with lock:
                for o, v in fresh.items():
                    cache[o] = v
                    cache.move_to_end(o)
                    events[o] = (v.version, loaded[order_stream(o)])
                while len(cache) > self._VIEW_CACHE_MAX:
                    old, _ = cache.popitem(last=False)
                    events.pop(old, None)
            out.update(fresh)
        return [out[r.order_id] for r in rows if r.order_id in out]

    def events_of(self, s: Session, v: OrderView) -> list:
        """The order's events: from the snapshot cache when it holds this exact version."""
        hit = self.__dict__.get("_view_events", {}).get(v.order_id)
        if hit is not None and hit[0] == v.version:
            return hit[1]
        return eventstore.read_stream(s, order_stream(v.order_id))

    def order(self, s: Session, order_id: str, actor: Actor | None = None) -> OrderView:
        """Load an order. With ``actor``, a coordinator scoped to a cluster sees only that cluster's
        orders: any other order is reported as not found, so its id does not even confirm it exists."""
        events = eventstore.read_stream(s, order_stream(order_id))
        if not events or events[0].type != "ORDER_REQUESTED":
            raise NotFound(f"order {order_id} not found")
        v = replay(order_id, events)
        if (actor is not None and actor.role is Role.COORDINATOR and actor.cluster
                and self.cluster_of(s, v.design_class) != actor.cluster):
            raise NotFound(f"order {order_id} not found")
        return v

    def _sync_projection(self, s: Session, v: OrderView) -> None:
        p = s.get(OrderProjection, v.order_id)
        held = s.execute(select(func.min(ReservationRecord.expires_at)).where(
            ReservationRecord.order_id == v.order_id, ReservationRecord.status == "HELD")).scalar()
        values = dict(
            buyer_id=v.buyer_id, design_class=v.design_class, cluster=self.cluster_of(s, v.design_class),
            state=v.state.value, qty=v.qty, firm_qty=v.active_qty() if v.lines else v.firm_qty,
            deadline=v.deadline, sourcing_deadline=v.sourcing_deadline, quote_expires_at=held,
            version=v.version, updated_at=self.clock.now(),
        )
        if p is None:
            s.add(OrderProjection(order_id=v.order_id, **values))
        else:
            for k, val in values.items():
                setattr(p, k, val)

    def _sync_reservations(self, s: Session, v: OrderView, hold_until: datetime | None) -> None:
        """Reservations are a pure function of the order's lines and state."""
        desired: dict[str, tuple[str, int, str]] = {}
        if v.state in ACTIVE_STATES or v.state is S.SETTLED:
            for l in v.active_lines():
                if v.state is S.SETTLED:
                    status = "CONSUMED"
                elif v.state is not S.QUOTED and l.approved:
                    status = "COMMITTED"
                else:
                    status = "HELD"
                desired[f"{v.order_id}/{l.line_id}"] = (l.mandate_id, l.qty, status)
        existing = {r.line_id: r for r in s.execute(
            select(ReservationRecord).where(ReservationRecord.order_id == v.order_id)).scalars()}
        default_hold = hold_until or (self.clock.now() + self.quote_ttl)
        for key, (mid, qty, status) in desired.items():
            r = existing.get(key)
            if r is None:
                s.add(ReservationRecord(line_id=key, order_id=v.order_id, mandate_id=mid, qty=qty, status=status,
                                        expires_at=default_hold if status == "HELD" else None))
            else:
                if r.status != status:
                    r.status = status
                    r.expires_at = (r.expires_at or default_hold) if status == "HELD" else None
                r.qty = qty
        for key, r in existing.items():
            if key not in desired and r.status != "RELEASED":
                r.status = "RELEASED"
                r.expires_at = None
        s.flush()

    # ------------------------------------------------------------------ capacity
    def lock_capacity(self, s: Session, design_class: str) -> None:
        """Serialise capacity decisions per design (no-op on SQLite, which serialises writers)."""
        if s.bind.dialect.name == "postgresql":
            s.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"capacity:{design_class}"})

    def committed(self, s: Session, exclude_order: str | None = None) -> dict[str, int]:
        now = self.clock.now()
        q = select(ReservationRecord.mandate_id, ReservationRecord.qty, ReservationRecord.status,
                   ReservationRecord.expires_at, ReservationRecord.order_id).where(
            ReservationRecord.status.in_(("HELD", "COMMITTED", "CONSUMED")))
        out: dict[str, int] = {}
        for mid, qty, status, exp, oid in s.execute(q):
            if oid == exclude_order:
                continue
            if status == "HELD" and exp is not None and exp <= now:
                continue  # TTL passed: the hold no longer blocks anyone
            out[mid] = out.get(mid, 0) + qty
        return out

    def mandates_for(self, s: Session, design_class: str) -> list[Mandate]:
        rows = s.execute(select(MandateRecord).where(
            MandateRecord.design_class == design_class, MandateRecord.revoked.is_(False))).scalars()
        return [to_mandate(r) for r in rows]

    def orders_touching_mandate(self, s: Session, mandate_id: str) -> list[str]:
        rows = s.execute(select(ReservationRecord.order_id).where(
            ReservationRecord.mandate_id == mandate_id, ReservationRecord.status != "RELEASED").distinct())
        return [r[0] for r in rows]

    # ------------------------------------------------------------------ catalog lookups
    def design(self, s: Session, design_class: str) -> DesignRecord | None:
        return s.get(DesignRecord, design_class)

    def cluster_of(self, s: Session, design_class: str) -> str:
        d = s.get(DesignRecord, design_class)
        return d.cluster_id if d else ""

    def guard_config(self, s: Session, design_class: str) -> GuardConfig:
        d = s.get(DesignRecord, design_class)
        if d is None:
            return self.config
        c = s.get(ClusterRecord, d.cluster_id)
        if c is None:
            return self.config
        share = c.max_share_bps / 10000
        if self._is_listing_design(s, design_class):  # type: ignore[attr-defined]
            # DECISION (flagged in the README): a listing is ONE maker's product the buyer chose, so the
            # "no maker above X% of an order" cap, which spreads a bulk order across makers, is lifted for it.
            # Signed, unreserved capacity and every price rule still apply unchanged.
            share = 1.0
        return GuardConfig(fee_bps=c.fee_bps, max_share=share, min_lot=self.config.min_lot)

    def stages(self, s: Session, design_class: str) -> tuple[tuple[str, int], ...]:
        d = s.get(DesignRecord, design_class)
        if d is not None:
            craft = s.get(CraftRecord, d.craft_id)
            if craft is not None:
                return tuple((str(n), int(w)) for n, w in craft.stages)
        return settlement.stages_for(design_class)

    # ------------------------------------------------------------------ helpers
    def histories(self, s: Session) -> dict[str, History]:
        return {m.maker_id: History(m.on_time, m.late) for m in s.execute(select(MakerRecord)).scalars()}

    def p_on_time(self, s: Session, view: OrderView, lines: list[PlanLine]) -> float:
        plan = Plan(view.design_class, view.deadline, sum(l.qty for l in lines), tuple(lines))
        return round(p_on_time(plan, self.histories(s)).p, 3)

    def floors(self, s: Session, mandate_ids: list[str]) -> dict[str, int]:
        return {mid: s.get(MandateRecord, mid).floor_paise for mid in mandate_ids}

    def track(self, s: Session, name: str, **props: Any) -> None:
        """Privacy-safe analytics: callers pass only counts, durations, enums and ratios."""
        s.add(AnalyticsEvent(name=name, props=props, at=self.clock.now()))
        from api import metrics_prom as mp

        if name == "guard_decision":
            mp.GUARD_DECISIONS.labels(props.get("decision", "?"), props.get("proposer", "?")).inc()
        elif name == "mandate_confirmed":
            mp.MANDATE_COMPLETION.observe(float(props.get("seconds", 0)))
        elif name == "order_settled":
            mp.ORDERS_SETTLED.labels(str(bool(props.get("on_time")))).inc()

    def log_access(self, s: Session, actor: Actor, maker_id: str, fields: list[str], purpose: str) -> None:
        s.add(DataAccessLog(actor=actor.label, subject_maker_id=maker_id, fields=fields, purpose=purpose,
                            at=self.clock.now()))


__all__ = ["ServiceBase", "S", "order_stream", "new_id", "to_mandate", "P_ON_TIME_NOTE",
           "DEFAULT_FEE_BPS", "DEFAULT_MAX_SHARE"]
