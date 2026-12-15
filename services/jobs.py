"""Scheduled jobs: lapse stale sourcing and expired quote holds; expire unanswered
re-plan proposals; flag missed check-ins (early warning only, never a deduction).

Each job is idempotent and safe to run concurrently with itself: it re-reads
state inside one transaction and only acts on what is still due.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, require
from core.lifecycle import OrderState
from core.order import OrderView
from db.models import OrderProjection, ReservationRecord
from services.base import ServiceBase

S = OrderState
CHECKIN_GRACE = timedelta(days=1)   # ASSUMED: a milestone is "missed" one day after it passes
CHECKIN_WINDOW = timedelta(days=2)  # ASSUMED: a check-in up to 2 days before a milestone counts


class JobsMixin(ServiceBase):
    def run_due_jobs(self, actor: Actor) -> dict:
        require(actor, "jobs.run")
        lapsed, warnings, expired_proposals = [], [], []
        now = self.clock.now()
        with self.tx() as s:
            due = s.execute(select(OrderProjection.order_id, OrderProjection.state).where(
                OrderProjection.state.in_((S.REQUESTED.value, S.SOURCING.value, S.QUOTED.value,
                                           S.IN_PRODUCTION.value, S.RE_PLANNING.value)))).all()
            for order_id, _state in due:
                v = self.order(s, order_id)
                if v.state in (S.REQUESTED, S.SOURCING, S.QUOTED) and now >= v.sourcing_deadline:
                    self.move(s, v, S.LAPSED, "LAPSED", {"reason": "sourcing deadline passed"}, actor)
                    lapsed.append(order_id)
                elif v.state is S.QUOTED and self._hold_expired(s, order_id, now):
                    self.move(s, v, S.LAPSED, "LAPSED", {"reason": "quote hold expired"}, actor)
                    lapsed.append(order_id)
                elif v.state is S.RE_PLANNING and self._hold_expired(s, order_id, now):
                    expired_proposals += self._expire_proposals(s, v, actor)
                elif v.state is S.IN_PRODUCTION and v.production_started_at:
                    warnings += self._scan_checkins(s, v, now, actor)
            expired_mandates = self.expire_order_mandates(s, now)  # type: ignore[attr-defined]
        self.metrics.queue_depth["due_jobs"] = len(due)
        return {"lapsed": lapsed, "checkin_warnings": warnings, "expired_proposals": expired_proposals,
                "expired_mandates": expired_mandates}

    def _hold_expired(self, s: Session, order_id: str, now: datetime) -> bool:
        exp = s.execute(select(ReservationRecord.expires_at).where(
            ReservationRecord.order_id == order_id, ReservationRecord.status == "HELD")).scalars().all()
        return any(e is not None and e <= now for e in exp)

    def _expire_proposals(self, s: Session, v: OrderView, actor: Actor) -> list[str]:
        """A replacement maker who did not answer in time is released; try the next one."""
        makers = sorted({l.maker_id for l in v.active_lines() if not l.approved})
        for m in makers:
            v = self.emit(s, v.order_id, "REPLAN_LINE_DECLINED", {"maker_id": m, "why": "no answer in time"}, actor)
        if makers:
            self.try_replan(s, v, actor)  # type: ignore[attr-defined]
        return makers

    def _scan_checkins(self, s: Session, v: OrderView, now: datetime, actor: Actor) -> list[dict]:
        start = v.production_started_at
        end = datetime.combine(v.deadline, time.min, tzinfo=timezone.utc)
        if end <= start:
            return []
        out = []
        for maker in v.active_makers():
            if maker in v.delivered_at:
                continue
            for label, frac in (("halfway", 0.5), ("75%", 0.75)):
                t = start + (end - start) * frac
                if now < t + CHECKIN_GRACE or label in v.missed.get(maker, []):
                    continue
                last = v.last_checkin_at.get(maker)
                if last is not None and last >= t - CHECKIN_WINDOW:
                    continue
                backups = self.backups(s, v)
                self.emit(s, v.order_id, "CHECKIN_MISSED", {
                    "maker_id": maker, "milestone": label, "backup_makers": backups, "deduction_paise": 0,
                }, actor)
                out.append({"order_id": v.order_id, "maker_id": maker, "milestone": label, "backup_makers": backups})
        return out

    def backups(self, s: Session, v: OrderView) -> list[str]:
        """Makers with spare valid signed capacity for this design and date (not already in the order)."""
        committed = self.committed(s)
        now = self.clock.now()
        in_order = set(v.active_makers())
        spare: set[str] = set()
        for m in self.mandates_for(s, v.design_class):
            if m.maker_id in in_order or m.ready_by > v.deadline or now >= m.expires_at:
                continue
            if m.qty - committed.get(m.mandate_id, 0) > 0:
                spare.add(m.maker_id)
        return sorted(spare)
