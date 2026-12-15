"""Buyer requests, guarded quoting, acceptance, revision/split, and role-scoped views."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from api.auth import Actor, Role, require
from core import settlement
from core.guard import Offer, guard
from core.lifecycle import IllegalTransition, OrderState, check_transition
from core.order import OrderView
from core.reliability import reliability_means
from db import eventstore
from db.models import OrderProjection
from services.base import P_ON_TIME_NOTE, ServiceBase, new_id, order_stream
from services.errors import Invalid, NotFound

S = OrderState


def encode_cursor(updated_at: datetime, order_id: str) -> str:
    import base64

    return base64.urlsafe_b64encode(f"{updated_at.isoformat()}|{order_id}".encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, str]:
    import base64

    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        ts, oid = raw.split("|", 1)
        return datetime.fromisoformat(ts), oid
    except Exception as exc:
        raise Invalid("bad cursor") from exc


class OrdersMixin(ServiceBase):
    # ---------------------------------------------------------------- buyer
    def request_order(self, actor: Actor, design_class: str, qty: int, deadline: date,
                      sourcing_days: int = 7, idem_key: str | None = None, notes: str = "") -> dict:
        require(actor, "order.request")
        notes = (notes or "").strip()
        req = {"design_class": design_class, "qty": qty, "deadline": deadline, "sourcing_days": sourcing_days}
        if notes:
            req["notes"] = notes  # only when given, so earlier idempotency keys still replay

        def fn(s: Session) -> dict:
            if qty <= 0:
                raise Invalid("qty must be positive")
            if len(notes) > 500:
                raise Invalid("notes can be 500 characters at most")
            now = self.clock.now()
            if deadline <= now.date():
                raise Invalid("deadline must be in the future")
            d = self.design(s, design_class)
            if d is not None and not d.active:
                raise Invalid("design is not active")
            order_id = new_id("ord")
            self._create_order(s, actor, order_id, design_class, qty, deadline, now + timedelta(days=sourcing_days), None, notes)
            self.track(s, "order_requested", qty_band=_band(qty), design_class=design_class)
            return self.buyer_dict(s, self.order(s, order_id, actor))

        return self.run(actor, "order.request", idem_key, req, fn)

    def _create_order(self, s, actor, order_id, design_class, qty, deadline, sourcing_deadline, parent_id, notes=""):
        self.emit(s, order_id, "ORDER_REQUESTED", {
            "buyer_id": actor.actor_id, "design_class": design_class, "qty": qty, "deadline": deadline,
            "sourcing_deadline": sourcing_deadline, "parent_id": parent_id, "to_state": S.REQUESTED.value,
            **({"notes": notes} if notes else {}),
        }, actor)
        self.move(s, self.order(s, order_id), S.SOURCING, "SOURCING_STARTED", {}, actor)

    def own_order(self, s: Session, actor: Actor, order_id: str) -> OrderView:
        v = self.order(s, order_id, actor)
        if actor.role is Role.BUYER and v.buyer_id != actor.actor_id:
            raise NotFound(f"order {order_id} not found")  # never reveal other buyers' orders
        return v

    def buyer_view(self, actor: Actor, order_id: str) -> dict:
        require(actor, "order.read_buyer")
        with self.tx() as s:
            return self.buyer_dict(s, self.own_order(s, actor, order_id))

    def buyer_orders(self, actor: Actor, cursor: str | None = None, limit: int = 20) -> dict:
        require(actor, "order.read_buyer")
        with self.tx() as s:
            rows = self._page(s, [OrderProjection.buyer_id == actor.actor_id], cursor, limit)
            items = [self.buyer_dict(s, v) for v in self.views_for(s, rows[:limit])]
            nxt = encode_cursor(rows[limit - 1].updated_at, rows[limit - 1].order_id) if len(rows) > limit else None
            return {"items": items, "next_cursor": nxt}

    def _page(self, s: Session, where: list, cursor: str | None, limit: int) -> list[OrderProjection]:
        limit = max(1, min(limit, 100))
        q = select(OrderProjection).where(*where)
        if cursor:
            ts, oid = decode_cursor(cursor)
            q = q.where(or_(OrderProjection.updated_at < ts,
                            and_(OrderProjection.updated_at == ts, OrderProjection.order_id < oid)))
        return list(s.execute(q.order_by(OrderProjection.updated_at.desc(), OrderProjection.order_id.desc())
                              .limit(limit + 1)).scalars())

    def etag(self, s: Session, order_id: str) -> str:
        p = s.get(OrderProjection, order_id)
        if p is None:
            raise NotFound(f"order {order_id} not found")
        return f'W/"{order_id}-{p.version}"'

    def buyer_dict(self, s: Session, v: OrderView) -> dict:
        """Everything a buyer sees. Built from guard-derived events only. No makers, floors or pay."""
        firm = v.active_qty() if v.state is S.RE_PLANNING else (v.qty if v.price_paise is not None else v.firm_qty)
        out: dict[str, Any] = {
            "order_id": v.order_id, "state": v.state.value, "design_class": v.design_class, "qty": v.qty,
            "deadline": v.deadline.isoformat() if v.deadline else None,
            "sourcing_deadline": v.sourcing_deadline.isoformat() if v.sourcing_deadline else None,
            "firm_qty": firm, "sourcing_qty": max(0, v.qty - firm),
            "parent_id": v.parent_id, "children": v.children, "version": v.version,
            "labels": self.memo(s, ("labels", v.design_class),
                                lambda: self.labels_for(s, v.design_class)),  # type: ignore[attr-defined]
            "design_name": self.memo(s, ("design_name", v.design_class), lambda: self.design_name(s, v.design_class)),
            "progress": self._progress(s, v),
            "timeline": self._timeline(s, v),
        }
        if v.state is S.SOURCING:
            if v.last_refusal and firm >= v.qty:
                # Every piece can be made; it was the price that did not reach the makers' floors.
                out["status_text"] = f"all {v.qty} pieces can be made; waiting for a price the makers accept"
                out["options"] = []
            else:
                out["status_text"] = (f"firm {firm}, {v.qty - firm} still being sourced"
                                      if v.last_refusal else "sourcing makers")
                out["options"] = ["split delivery", "later date", "smaller order"] if v.last_refusal else []
        elif v.state is S.RE_PLANNING:
            out["status_text"] = (f"firm {firm}, {v.qty - firm} being re-sourced" if v.gap_qty()
                                  else "replacement makers are confirming")
        else:
            out["status_text"] = {
                "REQUESTED": "request received", "QUOTED": "quote ready",
                "APPROVED": "approved; production starting", "IN_PRODUCTION": "in production",
                "QUALITY_CHECK": "quality check", "SETTLED": "delivered", "LAPSED": "lapsed",
            }.get(v.state.value, v.state.value.replace("_", " ").lower())
        if v.price_paise is not None:
            p = s.get(OrderProjection, v.order_id)
            out["quote"] = {
                "price_paise": v.price_paise, "qty": v.qty,
                "p_on_time": v.p_on_time, "p_on_time_note": P_ON_TIME_NOTE,
                "maker_count": len(v.active_makers()), "buyer_accepted": v.buyer_accepted,
                # Past deliveries behind the estimate; the UI withholds the number when this is thin.
                "history_deliveries": sum(h.on_time + h.late for m, h in self.memo(s, ("histories",), lambda: self.histories(s)).items()
                                          if m in set(v.active_makers())),
                "expires_at": p.quote_expires_at.isoformat() if p and p.quote_expires_at and v.state is S.QUOTED else None,
            }
        return out

    def design_name(self, s: Session, design_class: str) -> str:
        d = self.design(s, design_class)
        return d.name if d else design_class.replace("-", " ").capitalize()

    def _progress(self, s: Session, v: OrderView) -> dict:
        """Aggregate production progress per stage (no maker identities)."""
        stages = [n for n, _ in self.memo(s, ("stages", v.design_class), lambda: self.stages(s, v.design_class))]
        active = set(v.active_makers())
        done = {st: sum(min(d.get(st, 0), v.qty_by_maker().get(m, 0)) for m, d in v.stages_done.items() if m in active)
                for st in stages}
        return {"stages": [{"stage": st, "done": done[st], "of": v.qty} for st in stages],
                "finished": done[stages[-1]] if stages else 0}

    BUYER_TIMELINE = {
        "ORDER_REQUESTED": "Request received",
        "QUOTE_REFUSED": "Not enough signed capacity yet for this request",
        "QUOTED": "Quote ready for you",
        "BUYER_ACCEPTED": "You accepted the quote",
        "APPROVED": "Every maker approved their share; payment authorised",
        "PRODUCTION_STARTED": "Production started",
        "WITHDRAWN": "A maker stepped back; their share is being re-sourced",
        "LOT_REPLACED": "A lot is being remade by another maker",
        "REPLAN_PROPOSED": "Replacement maker found",
        "RESUMED": "Plan complete again",
        "QC_STARTED": "Quality check started",
        "SETTLED": "Delivered and settled",
        "LAPSED": "Request lapsed",
        "ORDER_REVISED": "You changed the request",
        "ORDER_SPLIT": "Split into a firm delivery and a follow-up order",
    }

    def _timeline(self, s: Session, v: OrderView) -> list[dict]:
        out = []
        for e in self.events_of(s, v):
            text = self.BUYER_TIMELINE.get(e.type)
            if e.type == "QUOTE_REFUSED" and e.data.get("decision") == "PRICE_TOO_LOW":
                text = "Price was below what the makers accept"
            if text:
                out.append({"at": e.at, "event": e.type, "text": text})
        return out

    def accept_quote(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.accept")

        def fn(s: Session) -> dict:
            v = self.own_order(s, actor, order_id)
            if v.state is not S.QUOTED:
                raise IllegalTransition(v.state, S.APPROVED)
            v = self.emit(s, order_id, "BUYER_ACCEPTED", {}, actor)
            v = self.maybe_advance(s, v, actor)  # type: ignore[attr-defined]
            self.track(s, "quote_accepted")
            return self.buyer_dict(s, v)

        return self.run(actor, "order.accept", idem_key, {"order_id": order_id}, fn)

    def revise_order(self, actor: Actor, order_id: str, qty: int | None = None, deadline: date | None = None,
                     split: bool = False, idem_key: str | None = None) -> dict:
        """Buyer accepts a smaller order, a later date, or a split delivery."""
        require(actor, "order.revise")
        req = {"order_id": order_id, "qty": qty, "deadline": deadline, "split": split}

        def fn(s: Session) -> dict:
            v = self.own_order(s, actor, order_id)
            check_transition(v.state, S.SOURCING)
            now = self.clock.now()
            if split:
                if v.state is not S.SOURCING or not 0 < v.firm_qty < v.qty:
                    raise Invalid("split needs a partial cover: some pieces firm, some still being sourced")
                child = new_id("ord")
                kept, rest = v.firm_qty, v.qty - v.firm_qty
                self.move(s, v, S.SOURCING, "ORDER_SPLIT", {"kept_qty": kept, "child_order_id": child}, actor)
                self._create_order(s, actor, child, v.design_class, rest, deadline or v.deadline,
                                   max(v.sourcing_deadline, now + timedelta(days=7)), order_id)
                return {**self.buyer_dict(s, self.order(s, order_id, actor)), "child": self.buyer_dict(s, self.order(s, child, actor))}
            data: dict[str, Any] = {}
            if qty is not None:
                if qty <= 0:
                    raise Invalid("qty must be positive")
                data["qty"] = qty
            if deadline is not None:
                if deadline <= now.date():
                    raise Invalid("deadline must be in the future")
                data["deadline"] = deadline
            if not data:
                raise Invalid("nothing to revise")
            self.move(s, v, S.SOURCING, "ORDER_REVISED", data, actor)
            return self.buyer_dict(s, self.order(s, order_id, actor))

        return self.run(actor, "order.revise", idem_key, req, fn)

    # ---------------------------------------------------------------- the guarded door
    def quote(self, actor: Actor, order_id: str, price_paise: int, idem_key: str | None = None,
              proposer: str = "coordinator") -> dict:
        """Propose an offer. The guard decides; only its output reaches the buyer."""
        require(actor, "order.quote")
        req = {"order_id": order_id, "price_paise": price_paise}

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            check_transition(v.state, S.QUOTED)
            self.lock_capacity(s, v.design_class)
            now = self.clock.now()
            cfg = self.guard_config(s, v.design_class)
            mandates = [m for m in self.mandates_for(s, v.design_class) if m.mandate_id not in v.declined_mandates]
            offer = Offer(order_id, v.design_class, v.qty, v.deadline, price_paise)
            from opentelemetry import trace  # no-op unless OTEL is configured

            with trace.get_tracer("sangama").start_as_current_span("guard.quote") as span:
                result = guard(offer, mandates, self.key, now, reliability_means(self.histories(s)), cfg,
                               committed=self.committed(s, exclude_order=order_id))
                span.set_attribute("sangama.order_id", order_id)
                span.set_attribute("sangama.guard.decision", result.decision.value)
                span.set_attribute("sangama.guard.mandates", len(mandates))
            self.metrics.guard_decisions[result.decision.value] += 1
            self.track(s, "guard_decision", decision=result.decision.value, proposer=proposer)
            if not result.ok:
                self.emit(s, order_id, "QUOTE_REFUSED", {
                    "decision": result.decision.value, "reason": result.reason,
                    "firm_qty": result.covered_qty, "price_paise": price_paise,
                    "earliest_full_date": result.earliest_full_date, "proposer": proposer,
                }, actor)
                return {"ok": False, "decision": result.decision.value, "reason": result.reason,
                        "earliest_full_date": result.earliest_full_date.isoformat() if result.earliest_full_date else None,
                        "order": self.buyer_dict(s, self.order(s, order_id, actor))}
            floors = self.floors(s, [l.mandate_id for l in result.plan.lines])
            priced = [settlement.PricedLine(l.mandate_id, l.maker_id, l.qty, floors[l.mandate_id]) for l in result.plan.lines]
            pays = settlement.unit_pays(priced, settlement.maker_budget(price_paise, cfg.fee_bps))
            lines = [{"line_id": f"{l.mandate_id}#q", "mandate_id": l.mandate_id, "maker_id": l.maker_id,
                      "qty": l.qty, "unit_pay_paise": pays[l.mandate_id]} for l in result.plan.lines]
            p = self.p_on_time(s, v, list(result.plan.lines))
            hold_until = min(v.sourcing_deadline, now + self.quote_ttl)
            v = self.move(s, v, S.QUOTED, "QUOTED", {
                "price_paise": price_paise, "fee_bps": cfg.fee_bps, "lines": lines, "p_on_time": p,
                "proposer": proposer, "quote_expires_at": hold_until,
            }, actor, hold_until=hold_until)
            return {"ok": True, "decision": "APPROVED", "reason": "approved", "order": self.buyer_dict(s, v)}

        return self.run(actor, "order.quote", idem_key, req, fn)

    def guard_preview(self, actor: Actor, order_id: str, price_paise: int) -> dict:
        """Read-only guard evaluation for the dialogue agent's read_guard_result tool. Writes nothing."""
        require(actor, "order.quote")
        with self.tx() as s:
            v = self.order(s, order_id, actor)
            cfg = self.guard_config(s, v.design_class)
            mandates = [m for m in self.mandates_for(s, v.design_class) if m.mandate_id not in v.declined_mandates]
            r = guard(Offer(order_id, v.design_class, v.qty, v.deadline, price_paise), mandates, self.key,
                      self.clock.now(), reliability_means(self.histories(s)), cfg,
                      committed=self.committed(s, exclude_order=order_id))
            return {"ok": r.ok, "decision": r.decision.value, "reason": r.reason, "firm_qty": r.covered_qty,
                    "qty": v.qty, "deadline": v.deadline.isoformat(), "state": v.state.value,
                    "earliest_full_date": r.earliest_full_date.isoformat() if r.earliest_full_date else None}

    # ---------------------------------------------------------------- coordinator views
    def board(self, actor: Actor, state: str | None = None, cursor: str | None = None, limit: int = 50) -> dict:
        require(actor, "order.read_board")
        with self.tx() as s:
            where = []
            if state:
                where.append(OrderProjection.state == state)
            if actor.role is Role.COORDINATOR and getattr(actor, "cluster", None):
                where.append(OrderProjection.cluster == actor.cluster)  # row-level: own cluster only
            rows = self._page(s, where, cursor, limit)
            items = [self.board_dict(v) for v in self.views_for(s, rows[:limit])]
            nxt = encode_cursor(rows[limit - 1].updated_at, rows[limit - 1].order_id) if len(rows) > limit else None
            return {"items": items, "next_cursor": nxt}

    def order_detail(self, actor: Actor, order_id: str) -> dict:
        require(actor, "order.read_board")
        with self.tx() as s:
            v = self.order(s, order_id, actor)
            events = eventstore.read_stream(s, order_stream(order_id))
            return {**self.board_dict(v), "events": [
                {"seq": e.seq, "type": e.type, "actor": e.actor, "at": e.at, "hash": e.hash[:16]} for e in events]}

    def _design_name_cached(self, design_class: str) -> str:
        cache = self.__dict__.setdefault("_design_names", {})
        if design_class not in cache:
            with self.tx() as s:
                cache[design_class] = self.design_name(s, design_class)
        return cache[design_class]

    def board_summary(self, actor: Actor) -> dict:
        """Coordinator KPIs for the dashboard."""
        require(actor, "order.read_board")
        from db.models import QualityCheckRecord

        with self.tx() as s:
            q = select(OrderProjection)
            if actor.role is Role.COORDINATOR and actor.cluster:
                q = q.where(OrderProjection.cluster == actor.cluster)
            rows = list(s.execute(q).scalars())
            by_state: dict[str, int] = {}
            for r in rows:
                by_state[r.state] = by_state.get(r.state, 0) + 1
            open_rows = [r for r in rows if r.state in ("SOURCING", "RE_PLANNING")]
            gap = sum(max(0, r.qty - r.firm_qty) for r in open_rows)
            missed = 0
            awaiting_makers = 0
            busy = [r for r in rows if r.state in ("IN_PRODUCTION", "QUOTED", "RE_PLANNING")]
            for v in self.views_for(s, busy):
                missed += sum(len(x) for x in v.missed.values())
                awaiting_makers += sum(1 for l in v.active_lines() if not l.approved)
            qc_queue = len(s.execute(select(QualityCheckRecord).where(
                QualityCheckRecord.status.in_(("PENDING_REVIEW", "QUEUED")))).scalars().all())
            return {"by_state": by_state, "open_orders": len(open_rows), "pieces_to_source": gap,
                    "missed_checkins": missed, "maker_approvals_pending": awaiting_makers,
                    "quality_queue": qc_queue, "total_orders": len(rows)}

    def board_dict(self, v: OrderView) -> dict:
        """Coordinator view: makers and quantities, no floors, no per-maker pay."""
        return {
            "order_id": v.order_id, "state": v.state.value, "design_class": v.design_class, "qty": v.qty,
            "design_name": self._design_name_cached(v.design_class), "price_paise": v.price_paise,
            "deadline": v.deadline.isoformat() if v.deadline else None, "version": v.version,
            "firm_qty": v.active_qty() if v.lines else v.firm_qty,
            "gap_qty": v.gap_qty() if v.lines else v.qty - v.firm_qty,
            "last_refusal": v.last_refusal, "buyer_accepted": v.buyer_accepted, "p_on_time": v.p_on_time,
            "lines": [{"maker_id": l.maker_id, "mandate_id": l.mandate_id, "qty": l.qty, "approved": l.approved}
                      for l in v.active_lines()],
            "stages_done": v.stages_done, "delivered": sorted(v.delivered_at), "missed_checkins": v.missed,
            "withdrawn": v.withdrawn, "qc": v.qc,
            "pending_adjustments": sum(1 for a in v.adjustments.values() if a.status == "PROPOSED"),
        }


def _band(qty: int) -> str:
    return "<100" if qty < 100 else "100-499" if qty < 500 else "500+"


__all__ = ["OrdersMixin", "timezone"]
