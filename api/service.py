"""Application service: every business operation, transport-agnostic.

The FastAPI routes (api/app.py) are a thin shell over this class, and so will
be the IVR/WhatsApp workers. Rules:
  * Order state changes only by appending an event; reads replay events.
  * Every transition is checked against core.lifecycle; illegal ones are
    refused AND recorded in the audit log.
  * Every mutating call takes an idempotency key; a retry returns the first
    result and executes nothing twice.
  * Offers and re-plans pass core.guard. Nothing else can create plan lines.
  * Private floors are read here only to feed the guard and pay arithmetic;
    they never appear in any return value except the maker's own mandates.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Callable, Iterator

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from adapters.payments import PaymentPort
from api.auth import Actor, Forbidden, Role, require, require_self
from api.observability import Metrics, current_trace_id, info
from core import settlement
from core.allocator import Plan, PlanLine
from core.guard import GuardConfig, Offer, guard, guard_replan
from core.lifecycle import RESERVING, IllegalTransition, OrderState, check_transition
from core.mandates import Mandate, sign
from core.order import OrderView, replay
from core.reliability import History, p_on_time, reliability_means
from db import eventstore
from db.models import IdempotencyRecord, MakerRecord, MandateDraft, MandateRecord

S = OrderState

# ASSUMED operational defaults (pilot settings, not measurements).
DRAFT_TTL = timedelta(minutes=30)          # read-back must be confirmed within the call window
CHECKIN_GRACE = timedelta(days=1)          # a milestone is "missed" one day after it passes
CHECKIN_WINDOW = timedelta(days=2)         # a check-in up to 2 days before a milestone counts for it
P_ON_TIME_NOTE = "estimate from a synthetic reliability model (Beta prior, independent makers); not a guarantee"


class ServiceError(Exception):
    status = 400


class NotFound(ServiceError):
    status = 404


class Conflict(ServiceError):
    status = 409


class Invalid(ServiceError):
    status = 422


class Clock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


@dataclass
class FakeClock(Clock):
    current: datetime

    def now(self) -> datetime:
        return self.current

    def advance(self, **kw) -> None:
        self.current = self.current + timedelta(**kw)


def _order_stream(order_id: str) -> str:
    return f"order:{order_id}"


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _request_hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _to_mandate(r: MandateRecord) -> Mandate:
    return Mandate(
        mandate_id=r.mandate_id, maker_id=r.maker_id, design_class=r.design_class, qty=r.qty,
        ready_by=r.ready_by, floor_paise=r.floor_paise, expires_at=r.expires_at,
        signed_at=r.signed_at, confirmation_ref=r.confirmation_ref, signature=r.signature,
    )


class Sangama:
    def __init__(
        self,
        sm: sessionmaker,
        signing_key: bytes,
        payments: PaymentPort,
        clock: Clock | None = None,
        config: GuardConfig = GuardConfig(),
        metrics: Metrics | None = None,
    ) -> None:
        if not signing_key:
            raise ValueError("signing key required")
        self.sm = sm
        self.key = signing_key
        self.payments = payments
        self.clock = clock or Clock()
        self.config = config
        self.metrics = metrics or Metrics()

    # ------------------------------------------------------------------ plumbing
    @contextmanager
    def _tx(self) -> Iterator[Session]:
        s = self.sm()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    def _run(
        self,
        actor: Actor,
        scope: str,
        idem_key: str | None,
        request: dict,
        fn: Callable[[Session], dict],
    ) -> dict:
        """Run ``fn`` in one transaction, idempotently, logging illegal transitions."""
        try:
            with self._tx() as s:
                rec = None
                if idem_key is not None:
                    full = f"{scope}:{actor.label}:{idem_key}"
                    rh = _request_hash(request)
                    rec = s.get(IdempotencyRecord, full)
                    if rec is not None:
                        if rec.request_hash != rh:
                            raise Conflict("idempotency key reused with a different request")
                        return {**rec.response, "idempotent_replay": True}
                result = fn(s)
                if idem_key is not None:
                    s.add(IdempotencyRecord(key=full, request_hash=rh, response=result, created_at=self.clock.now()))
                return result
        except IllegalTransition as exc:
            order_id = request.get("order_id", "?")
            with self._tx() as s:
                eventstore.append(
                    s, _order_stream(order_id), "TRANSITION_REJECTED",
                    {"from": exc.current.value, "attempted": exc.target.value, "operation": scope},
                    actor.label, self.clock.now(), current_trace_id(),
                )
            self.metrics.transitions_rejected += 1
            info("transition rejected", order_id=order_id, frm=exc.current.value, to=exc.target.value)
            raise Conflict(str(exc)) from exc

    def _emit(self, s: Session, order_id: str, type_: str, data: dict, actor: Actor) -> None:
        eventstore.append(s, _order_stream(order_id), type_, data, actor.label, self.clock.now(), current_trace_id())
        info("event", order_id=order_id, type=type_, to_state=data.get("to_state"))

    def _move(self, s: Session, view: OrderView, target: OrderState, type_: str, data: dict, actor: Actor) -> OrderView:
        check_transition(view.state, target)
        self._emit(s, view.order_id, type_, {**data, "to_state": target.value}, actor)
        return self._order(s, view.order_id)

    def _order(self, s: Session, order_id: str) -> OrderView:
        events = eventstore.read_stream(s, _order_stream(order_id))
        if not events or events[0].type != "ORDER_REQUESTED":
            raise NotFound(f"order {order_id} not found")
        return replay(order_id, events)

    def _all_orders(self, s: Session) -> list[OrderView]:
        return [self._order(s, st.split(":", 1)[1]) for st in eventstore.streams_with_prefix(s, "order:")]

    def _committed(self, s: Session, exclude_order: str | None = None) -> dict[str, int]:
        out: dict[str, int] = {}
        for v in self._all_orders(s):
            if v.order_id == exclude_order or v.state not in RESERVING:
                continue
            for mid, q in v.committed_by_mandate().items():
                out[mid] = out.get(mid, 0) + q
        return out

    def _mandates(self, s: Session, design_class: str) -> list[Mandate]:
        rows = s.execute(
            select(MandateRecord).where(MandateRecord.design_class == design_class, MandateRecord.revoked.is_(False))
        ).scalars()
        return [_to_mandate(r) for r in rows]

    def _histories(self, s: Session) -> dict[str, History]:
        return {m.maker_id: History(m.on_time, m.late) for m in s.execute(select(MakerRecord)).scalars()}

    def _p_on_time(self, s: Session, view: OrderView, lines: list[PlanLine]) -> float:
        plan = Plan(view.design_class, view.deadline, sum(l.qty for l in lines), tuple(lines))
        return round(p_on_time(plan, self._histories(s)).p, 3)

    def _floors(self, s: Session, mandate_ids: list[str]) -> dict[str, int]:
        return {mid: s.get(MandateRecord, mid).floor_paise for mid in mandate_ids}

    # ------------------------------------------------------------------ makers & mandates
    def register_maker(self, actor: Actor, maker_id: str, display_name: str, cluster: str,
                       language: str = "kn", consents: dict | None = None, idem_key: str | None = None) -> dict:
        require(actor, "maker.register")
        consents = consents or {}
        req = {"maker_id": maker_id, "display_name": display_name, "cluster": cluster, "language": language, "consents": consents}

        def fn(s: Session) -> dict:
            if s.get(MakerRecord, maker_id):
                raise Conflict("maker already registered")
            s.add(MakerRecord(
                maker_id=maker_id, display_name=display_name, cluster=cluster, language=language,
                consent_mandate=bool(consents.get("mandate", False)),
                consent_voice_public=bool(consents.get("voice_public", False)),
                consent_story_public=bool(consents.get("story_public", False)),
                consent_photo=bool(consents.get("photo", False)),
                created_at=self.clock.now(),
            ))
            eventstore.append(s, f"maker:{maker_id}", "MAKER_REGISTERED",
                              {"cluster": cluster, "language": language, "consents": consents},
                              actor.label, self.clock.now(), current_trace_id())
            return {"maker_id": maker_id, "consents": consents}

        return self._run(actor, "maker.register", idem_key, req, fn)

    def draft_mandate(self, actor: Actor, maker_id: str, design_class: str, qty: int, ready_by: date,
                      floor_paise: int, valid_days: int = 14, idem_key: str | None = None) -> dict:
        """Terms captured on the call. Nothing is binding until confirm_mandate with keypad 1."""
        require(actor, "mandate.draft")
        require_self(actor, maker_id)
        req = {"maker_id": maker_id, "design_class": design_class, "qty": qty, "ready_by": ready_by,
               "floor_paise": floor_paise, "valid_days": valid_days}

        def fn(s: Session) -> dict:
            maker = s.get(MakerRecord, maker_id)
            if maker is None:
                raise NotFound("maker not registered")
            if not maker.consent_mandate:
                raise Forbidden("maker has not consented to mandate data use")
            if qty <= 0 or floor_paise < 0 or not 1 <= valid_days <= 90:
                raise Invalid("qty must be positive, floor non-negative, validity 1-90 days")
            now = self.clock.now()
            if ready_by < now.date():
                raise Invalid("ready-by date is in the past")
            draft = MandateDraft(
                draft_id=_new_id("drf"), maker_id=maker_id, design_class=design_class, qty=qty,
                ready_by=ready_by, floor_paise=floor_paise, mandate_expires_at=now + timedelta(days=valid_days),
                created_at=now, draft_expires_at=now + DRAFT_TTL,
            )
            s.add(draft)
            # Read-back goes only to this maker's call. Every number is confirmed on the keypad.
            return {
                "draft_id": draft.draft_id,
                "read_back": {"design_class": design_class, "qty": qty, "ready_by": ready_by.isoformat(),
                              "floor_paise": floor_paise, "valid_until": draft.mandate_expires_at.isoformat()},
                "prompt": "press 1 to confirm, 2 to change",
            }

        return self._run(actor, "mandate.draft", idem_key, req, fn)

    def confirm_mandate(self, actor: Actor, draft_id: str, digit: str, call_ref: str, idem_key: str | None = None) -> dict:
        require(actor, "mandate.confirm")
        req = {"draft_id": draft_id, "digit": digit, "call_ref": call_ref}

        def fn(s: Session) -> dict:
            d = s.get(MandateDraft, draft_id)
            if d is None:
                raise NotFound("draft not found")
            require_self(actor, d.maker_id)
            now = self.clock.now()
            if d.status != "PENDING":
                raise Conflict(f"draft already {d.status.lower()}")
            if now >= d.draft_expires_at:
                d.status = "EXPIRED"
                return {"draft_id": draft_id, "status": "EXPIRED"}
            if digit != "1":
                d.status = "CANCELLED"
                return {"draft_id": draft_id, "status": "CANCELLED", "next": "re-ask terms"}
            m = sign(Mandate(
                mandate_id=_new_id("mnd"), maker_id=d.maker_id, design_class=d.design_class, qty=d.qty,
                ready_by=d.ready_by, floor_paise=d.floor_paise, expires_at=d.mandate_expires_at,
                signed_at=now, confirmation_ref=call_ref,
            ), self.key)
            s.add(MandateRecord(
                mandate_id=m.mandate_id, maker_id=m.maker_id, design_class=m.design_class, qty=m.qty,
                ready_by=m.ready_by, floor_paise=m.floor_paise, expires_at=m.expires_at, signed_at=m.signed_at,
                confirmation_ref=m.confirmation_ref, signature=m.signature,
            ))
            d.status = "CONFIRMED"
            d.mandate_id = m.mandate_id
            # The audit log gets a digest of the terms, never the floor itself.
            eventstore.append(s, f"mandate:{m.mandate_id}", "MANDATE_CONFIRMED", {
                "maker_id": m.maker_id, "design_class": m.design_class, "qty": m.qty,
                "ready_by": m.ready_by, "expires_at": m.expires_at, "call_ref": call_ref,
                "terms_sha256": hashlib.sha256(m.canonical_terms()).hexdigest(),
            }, actor.label, now, current_trace_id())
            self.metrics.mandate_completion_s.append((now - d.created_at).total_seconds())
            return {"draft_id": draft_id, "status": "CONFIRMED", "mandate_id": m.mandate_id}

        return self._run(actor, "mandate.confirm", idem_key, req, fn)

    def my_mandates(self, actor: Actor, maker_id: str) -> list[dict]:
        require(actor, "mandate.read_own")
        require_self(actor, maker_id)
        with self._tx() as s:
            committed = self._committed(s)
            rows = s.execute(select(MandateRecord).where(MandateRecord.maker_id == maker_id)).scalars()
            return [{
                "mandate_id": r.mandate_id, "design_class": r.design_class, "qty": r.qty,
                "committed_qty": committed.get(r.mandate_id, 0), "ready_by": r.ready_by.isoformat(),
                "floor_paise": r.floor_paise,  # visible to her only
                "expires_at": r.expires_at.isoformat(), "revoked": r.revoked,
            } for r in rows]

    def revoke_mandate(self, actor: Actor, mandate_id: str, reason: str = "", idem_key: str | None = None) -> dict:
        require(actor, "mandate.revoke")

        def fn(s: Session) -> dict:
            r = s.get(MandateRecord, mandate_id)
            if r is None:
                raise NotFound("mandate not found")
            require_self(actor, r.maker_id)
            for v in self._all_orders(s):
                if mandate_id not in v.committed_by_mandate():
                    continue
                if v.state is S.QUOTED:
                    self._move(s, v, S.SOURCING, "MAKER_DECLINED", {"maker_id": r.maker_id, "why": "mandate revoked"}, actor)
                elif v.state in RESERVING and v.state is not S.SETTLED:
                    raise Conflict(f"mandate is committed to order {v.order_id}; withdraw from that order instead")
            r.revoked = True
            r.revoked_reason = reason
            eventstore.append(s, f"mandate:{mandate_id}", "MANDATE_REVOKED", {"reason": reason},
                              actor.label, self.clock.now(), current_trace_id())
            return {"mandate_id": mandate_id, "revoked": True}

        return self._run(actor, "mandate.revoke", idem_key, {"mandate_id": mandate_id, "reason": reason}, fn)

    # ------------------------------------------------------------------ buyer
    def request_order(self, actor: Actor, design_class: str, qty: int, deadline: date,
                      sourcing_days: int = 7, idem_key: str | None = None) -> dict:
        require(actor, "order.request")
        req = {"design_class": design_class, "qty": qty, "deadline": deadline, "sourcing_days": sourcing_days}

        def fn(s: Session) -> dict:
            if qty <= 0:
                raise Invalid("qty must be positive")
            now = self.clock.now()
            if deadline <= now.date():
                raise Invalid("deadline must be in the future")
            order_id = _new_id("ord")
            self._create_order(s, actor, order_id, design_class, qty, deadline, now + timedelta(days=sourcing_days), None)
            return self._buyer_dict(self._order(s, order_id))

        return self._run(actor, "order.request", idem_key, req, fn)

    def _create_order(self, s, actor, order_id, design_class, qty, deadline, sourcing_deadline, parent_id):
        buyer_id = actor.actor_id
        self._emit(s, order_id, "ORDER_REQUESTED", {
            "buyer_id": buyer_id, "design_class": design_class, "qty": qty, "deadline": deadline,
            "sourcing_deadline": sourcing_deadline, "parent_id": parent_id, "to_state": S.REQUESTED.value,
        }, actor)
        view = self._order(s, order_id)
        self._move(s, view, S.SOURCING, "SOURCING_STARTED", {}, actor)

    def _own_order(self, s: Session, actor: Actor, order_id: str) -> OrderView:
        v = self._order(s, order_id)
        if actor.role is Role.BUYER and v.buyer_id != actor.actor_id:
            raise NotFound(f"order {order_id} not found")  # do not reveal other buyers' orders
        return v

    def buyer_view(self, actor: Actor, order_id: str) -> dict:
        require(actor, "order.read_buyer")
        with self._tx() as s:
            return self._buyer_dict(self._own_order(s, actor, order_id))

    def _buyer_dict(self, v: OrderView) -> dict:
        """Everything a buyer sees. Built from guard-derived events only. No makers, floors or pay."""
        firm = v.active_qty() if v.state is S.RE_PLANNING else (v.qty if v.price_paise is not None else v.firm_qty)
        out: dict[str, Any] = {
            "order_id": v.order_id, "state": v.state.value, "design_class": v.design_class, "qty": v.qty,
            "deadline": v.deadline.isoformat() if v.deadline else None,
            "sourcing_deadline": v.sourcing_deadline.isoformat() if v.sourcing_deadline else None,
            "firm_qty": firm, "sourcing_qty": max(0, v.qty - firm),
            "parent_id": v.parent_id, "children": v.children,
        }
        if v.state is S.SOURCING:
            out["status_text"] = (f"firm {firm}, {v.qty - firm} still being sourced"
                                  if v.last_refusal else "sourcing makers")
            out["options"] = ["split delivery", "later date", "smaller order"] if v.last_refusal else []
        elif v.state is S.RE_PLANNING:
            out["status_text"] = (f"firm {firm}, {v.qty - firm} being re-sourced" if v.gap_qty()
                                  else "replacement makers are confirming")
        else:
            out["status_text"] = v.state.value.replace("_", " ").lower()
        if v.price_paise is not None:
            out["quote"] = {
                "price_paise": v.price_paise, "qty": v.qty,
                "p_on_time": v.p_on_time, "p_on_time_note": P_ON_TIME_NOTE,
                "maker_count": len(v.active_makers()), "buyer_accepted": v.buyer_accepted,
            }
        return out

    def accept_quote(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.accept")

        def fn(s: Session) -> dict:
            v = self._own_order(s, actor, order_id)
            if v.state is not S.QUOTED:
                raise IllegalTransition(v.state, S.APPROVED)
            self._emit(s, order_id, "BUYER_ACCEPTED", {}, actor)
            v = self._maybe_advance(s, self._order(s, order_id), actor)
            return self._buyer_dict(v)

        return self._run(actor, "order.accept", idem_key, {"order_id": order_id}, fn)

    def revise_order(self, actor: Actor, order_id: str, qty: int | None = None, deadline: date | None = None,
                     split: bool = False, idem_key: str | None = None) -> dict:
        """Buyer accepts a smaller order, a later date, or a split delivery."""
        require(actor, "order.revise")
        req = {"order_id": order_id, "qty": qty, "deadline": deadline, "split": split}

        def fn(s: Session) -> dict:
            v = self._own_order(s, actor, order_id)
            check_transition(v.state, S.SOURCING)
            now = self.clock.now()
            if split:
                if v.state is not S.SOURCING or not 0 < v.firm_qty < v.qty:
                    raise Invalid("split needs a partial cover: some pieces firm, some still being sourced")
                child = _new_id("ord")
                kept, rest = v.firm_qty, v.qty - v.firm_qty
                self._move(s, v, S.SOURCING, "ORDER_SPLIT", {"kept_qty": kept, "child_order_id": child}, actor)
                self._create_order(s, actor, child, v.design_class, rest, deadline or v.deadline,
                                   max(v.sourcing_deadline, now + timedelta(days=7)), order_id)
                return {**self._buyer_dict(self._order(s, order_id)), "child": self._buyer_dict(self._order(s, child))}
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
            self._move(s, v, S.SOURCING, "ORDER_REVISED", data, actor)
            return self._buyer_dict(self._order(s, order_id))

        return self._run(actor, "order.revise", idem_key, req, fn)

    # ------------------------------------------------------------------ quoting (the guarded door)
    def quote(self, actor: Actor, order_id: str, price_paise: int, idem_key: str | None = None) -> dict:
        """Propose an offer. The guard decides; only its output reaches the buyer."""
        require(actor, "order.quote")
        req = {"order_id": order_id, "price_paise": price_paise}

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            check_transition(v.state, S.QUOTED)
            now = self.clock.now()
            mandates = [m for m in self._mandates(s, v.design_class) if m.mandate_id not in v.declined_mandates]
            histories = self._histories(s)
            offer = Offer(order_id, v.design_class, v.qty, v.deadline, price_paise)
            result = guard(offer, mandates, self.key, now, reliability_means(histories), self.config,
                           committed=self._committed(s, exclude_order=order_id))
            self.metrics.guard_decisions[result.decision.value] += 1
            if not result.ok:
                self._emit(s, order_id, "QUOTE_REFUSED", {
                    "decision": result.decision.value, "reason": result.reason,
                    "firm_qty": result.covered_qty, "price_paise": price_paise,
                    "earliest_full_date": result.earliest_full_date,
                }, actor)
                return {"ok": False, "decision": result.decision.value, "reason": result.reason,
                        "order": self._buyer_dict(self._order(s, order_id))}
            floors = self._floors(s, [l.mandate_id for l in result.plan.lines])
            priced = [settlement.PricedLine(l.mandate_id, l.maker_id, l.qty, floors[l.mandate_id]) for l in result.plan.lines]
            pays = settlement.unit_pays(priced, settlement.maker_budget(price_paise, self.config.fee_bps))
            lines = [{"line_id": f"{l.mandate_id}#q", "mandate_id": l.mandate_id, "maker_id": l.maker_id,
                      "qty": l.qty, "unit_pay_paise": pays[l.mandate_id]} for l in result.plan.lines]
            p = self._p_on_time(s, v, list(result.plan.lines))
            self._move(s, v, S.QUOTED, "QUOTED", {
                "price_paise": price_paise, "fee_bps": self.config.fee_bps, "lines": lines, "p_on_time": p,
            }, actor)
            return {"ok": True, "decision": "APPROVED", "reason": "approved",
                    "order": self._buyer_dict(self._order(s, order_id))}

        return self._run(actor, "order.quote", idem_key, req, fn)

    def _maybe_advance(self, s: Session, v: OrderView, actor: Actor) -> OrderView:
        if v.state is S.QUOTED and v.buyer_accepted and v.all_lines_approved():
            # Money moves only now: every piece covered, buyer and every maker approved.
            pay = self.payments.create_collect(v.order_id, v.price_paise, f"collect:{v.order_id}")
            return self._move(s, v, S.APPROVED, "APPROVED", {"payment_ref": pay.ref, "payment_status": pay.status}, actor)
        if v.state is S.RE_PLANNING and v.gap_qty() == 0 and v.all_lines_approved():
            return self._move(s, v, v.resume_state, "RESUMED", {}, actor)
        return v

    # ------------------------------------------------------------------ maker actions
    def maker_pending(self, actor: Actor, maker_id: str) -> dict:
        """Her pending approvals with her own pay. Only she sees this."""
        require(actor, "maker.read_own")
        require_self(actor, maker_id)
        with self._tx() as s:
            lines, adjustments = [], []
            for v in self._all_orders(s):
                for l in v.active_lines():
                    if l.maker_id == maker_id and not l.approved and v.state in (S.QUOTED, S.RE_PLANNING):
                        lines.append({"order_id": v.order_id, "design_class": v.design_class, "qty": l.qty,
                                      "deadline": v.deadline.isoformat(), "unit_pay_paise": l.unit_pay_paise})
                for a in v.adjustments.values():
                    if a.maker_id == maker_id and a.status == "PROPOSED":
                        adjustments.append({"order_id": v.order_id, "adj_id": a.adj_id,
                                            "amount_paise": a.amount_paise, "reason": a.reason})
            return {"maker_id": maker_id, "lines": lines, "adjustments": adjustments}

    def _her_lines(self, v: OrderView, maker_id: str):
        return [l for l in v.active_lines() if l.maker_id == maker_id]

    def maker_approve(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None) -> dict:
        require(actor, "maker.approve_line")
        require_self(actor, maker_id)

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            if v.state not in (S.QUOTED, S.RE_PLANNING):
                raise IllegalTransition(v.state, S.APPROVED)
            if not any(not l.approved for l in self._her_lines(v, maker_id)):
                raise Conflict("nothing awaiting this maker's approval")
            self._emit(s, order_id, "MAKER_APPROVED", {"maker_id": maker_id}, actor)
            v = self._maybe_advance(s, self._order(s, order_id), actor)
            return {"order_id": order_id, "state": v.state.value}

        return self._run(actor, "maker.approve", idem_key, {"order_id": order_id, "maker_id": maker_id}, fn)

    def maker_decline(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None) -> dict:
        require(actor, "maker.approve_line")
        require_self(actor, maker_id)

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            if not any(not l.approved for l in self._her_lines(v, maker_id)):
                raise Conflict("nothing awaiting this maker's decision")
            if v.state is S.QUOTED:
                v = self._move(s, v, S.SOURCING, "MAKER_DECLINED", {"maker_id": maker_id}, actor)
            elif v.state is S.RE_PLANNING:
                self._emit(s, order_id, "REPLAN_LINE_DECLINED", {"maker_id": maker_id}, actor)
                v = self._try_replan(s, self._order(s, order_id), actor)
            else:
                raise IllegalTransition(v.state, S.SOURCING)
            return {"order_id": order_id, "state": v.state.value}

        return self._run(actor, "maker.decline", idem_key, {"order_id": order_id, "maker_id": maker_id}, fn)

    def checkin(self, actor: Actor, order_id: str, maker_id: str, stages: dict[str, int],
                idem_key: str | None = None) -> dict:
        """Cumulative stage counts, e.g. {"turning": 60, "lacquering": 30}."""
        require(actor, "maker.checkin")
        require_self(actor, maker_id)
        req = {"order_id": order_id, "maker_id": maker_id, "stages": stages}

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            if v.state not in (S.IN_PRODUCTION, S.QUALITY_CHECK, S.RE_PLANNING):
                raise Conflict(f"check-ins are not accepted in {v.state.value}")
            her_qty = sum(l.qty for l in self._her_lines(v, maker_id))
            if her_qty == 0:
                raise Conflict("maker has no active lines on this order")
            known = {name for name, _ in settlement.stages_for(v.design_class)}
            for stage, q in stages.items():
                if stage not in known:
                    raise Invalid(f"unknown stage {stage!r}; expected one of {sorted(known)}")
                if not 0 <= int(q) <= her_qty:
                    raise Invalid(f"stage count must be between 0 and {her_qty}")
            merged = {**v.stages_done.get(maker_id, {}), **{k: max(int(q), v.stages_done.get(maker_id, {}).get(k, 0)) for k, q in stages.items()}}
            delivered = merged.get(settlement.final_stage(v.design_class), 0) >= her_qty
            self._emit(s, order_id, "CHECKIN", {"maker_id": maker_id, "stages": stages, "delivered": delivered}, actor)
            return {"order_id": order_id, "maker_id": maker_id, "stages": merged, "delivered": delivered}

        return self._run(actor, "maker.checkin", idem_key, req, fn)

    def _wip_owed(self, v: OrderView, maker_id: str) -> int:
        """Pay for stages she has finished, spread over her lines in order."""
        done = dict(v.stages_done.get(maker_id, {}))
        total = 0
        for l in sorted(self._her_lines(v, maker_id), key=lambda x: x.line_id):
            take = {k: min(q, l.qty) for k, q in done.items()}
            total += settlement.stage_value(v.design_class, l.unit_pay_paise, take, l.qty)
            done = {k: q - take[k] for k, q in done.items()}
        return total

    def withdraw(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None) -> dict:
        """She can always withdraw. Before work starts: no penalty. After: finished stages are paid."""
        require(actor, "maker.withdraw")
        require_self(actor, maker_id)

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            if not self._her_lines(v, maker_id):
                raise Conflict("maker has no active lines on this order")
            if v.state is S.QUOTED:
                v = self._move(s, v, S.SOURCING, "MAKER_DECLINED", {"maker_id": maker_id, "why": "withdrew"}, actor)
                return {"order_id": order_id, "state": v.state.value, "wip_owed_paise": 0, "work_started": False}
            started = settlement.work_started(v.stages_done.get(maker_id, {}))
            owed = self._wip_owed(v, maker_id) if started else 0
            resume = v.resume_state if v.state is S.RE_PLANNING else (
                S.APPROVED if v.state is S.APPROVED else S.IN_PRODUCTION)
            data = {"maker_id": maker_id, "work_started": started, "wip_owed_paise": owed,
                    "resume_state": resume.value, "penalty_paise": 0}
            if v.state is S.RE_PLANNING:
                self._emit(s, order_id, "WITHDRAWN", data, actor)
                v = self._order(s, order_id)
            else:
                v = self._move(s, v, S.RE_PLANNING, "WITHDRAWN", data, actor)
            for mid in {l.mandate_id for l in v.lines.values() if l.maker_id == maker_id}:
                rec = s.get(MandateRecord, mid)
                rec.revoked, rec.revoked_reason = True, f"withdrew from {order_id}"
            v = self._try_replan(s, v, actor)
            return {"order_id": order_id, "state": v.state.value, "wip_owed_paise": owed, "work_started": started}

        return self._run(actor, "maker.withdraw", idem_key, {"order_id": order_id, "maker_id": maker_id}, fn)

    def _try_replan(self, s: Session, v: OrderView, actor: Actor) -> OrderView:
        """Saga compensation: re-source the gap from spare signed makers, through the guard."""
        gap = v.gap_qty()
        if gap == 0:
            return self._maybe_advance(s, v, actor)
        # The coordinator fee is the risk buffer: replacement makers and pay owed for
        # finished stages come out of it before any kept maker's agreed pay is touched
        # (which never happens). If even the whole fee cannot cover the gap, the guard
        # refuses and the coordinator must talk to the buyer.
        budget = (v.price_paise
                  - sum(l.unit_pay_paise * l.qty for l in v.active_lines()) - sum(v.wip_owed.values()))
        withdrawn = {w["maker_id"] for w in v.withdrawn}
        pool = [m for m in self._mandates(s, v.design_class)
                if m.mandate_id not in v.declined_mandates and m.maker_id not in withdrawn]
        committed = self._committed(s, exclude_order=v.order_id)
        for mid, q in v.committed_by_mandate().items():
            committed[mid] = committed.get(mid, 0) + q
        result = guard_replan(v.design_class, v.qty, v.deadline, v.qty_by_maker(), gap, budget, pool,
                              self.key, self.clock.now(), reliability_means(self._histories(s)), self.config, committed)
        self.metrics.guard_decisions[result.decision.value] += 1
        if not result.ok:
            self._emit(s, v.order_id, "REPLAN_GAP", {"firm_qty": v.active_qty(), "gap_qty": gap, "reason": result.reason}, actor)
            return self._order(s, v.order_id)
        floors = self._floors(s, [l.mandate_id for l in result.plan.lines])
        priced = [settlement.PricedLine(l.mandate_id, l.maker_id, l.qty, floors[l.mandate_id]) for l in result.plan.lines]
        pays = settlement.unit_pays(priced, budget)
        tag = f"r{len(v.withdrawn)}"
        new_lines = [{"line_id": f"{l.mandate_id}#{tag}", "mandate_id": l.mandate_id, "maker_id": l.maker_id,
                      "qty": l.qty, "unit_pay_paise": pays[l.mandate_id]} for l in result.plan.lines]
        all_lines = [PlanLine(l.mandate_id, l.maker_id, l.qty) for l in v.active_lines()] + list(result.plan.lines)
        self._emit(s, v.order_id, "REPLAN_PROPOSED", {"lines": new_lines, "p_on_time": self._p_on_time(s, v, all_lines)}, actor)
        return self._order(s, v.order_id)

    # ------------------------------------------------------------------ coordinator
    def replan(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.replan")

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            if v.state is not S.RE_PLANNING:
                raise Conflict("order is not re-planning")
            v = self._try_replan(s, v, actor)
            return self._board_dict(v)

        return self._run(actor, "order.replan", idem_key, {"order_id": order_id}, fn)

    def start_production(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.start_production")

        def fn(s: Session) -> dict:
            v = self._move(s, self._order(s, order_id), S.IN_PRODUCTION, "PRODUCTION_STARTED", {}, actor)
            return self._board_dict(v)

        return self._run(actor, "order.start_production", idem_key, {"order_id": order_id}, fn)

    def start_qc(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.start_qc")

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            waiting = [m for m in v.active_makers() if m not in v.delivered_at]
            if v.state is S.IN_PRODUCTION and waiting:
                raise Conflict(f"{len(waiting)} maker(s) have not reported the final stage yet")
            v = self._move(s, v, S.QUALITY_CHECK, "QC_STARTED", {}, actor)
            return self._board_dict(v)

        return self._run(actor, "order.start_qc", idem_key, {"order_id": order_id}, fn)

    def qc_result(self, actor: Actor, order_id: str, maker_id: str, result: str, notes: str = "",
                  idem_key: str | None = None) -> dict:
        """Coordinator decides. PASS, REWORK (she fixes it) or REPLACE (re-plan the lot).

        REPLACE never cuts her pay by itself: finished stages stay owed. Any
        deduction must be proposed separately and approved by her.
        """
        require(actor, "order.qc_result")
        req = {"order_id": order_id, "maker_id": maker_id, "result": result, "notes": notes}

        def fn(s: Session) -> dict:
            if result not in ("PASS", "REWORK", "REPLACE"):
                raise Invalid("result must be PASS, REWORK or REPLACE")
            v = self._order(s, order_id)
            if v.state is not S.QUALITY_CHECK:
                raise IllegalTransition(v.state, S.SETTLED if result == "PASS" else S.RE_PLANNING)
            if maker_id not in v.active_makers():
                raise Conflict("maker has no active lines on this order")
            if result == "REPLACE":
                owed = self._wip_owed(v, maker_id)
                v = self._move(s, v, S.RE_PLANNING, "LOT_REPLACED", {
                    "maker_id": maker_id, "work_started": True, "wip_owed_paise": owed,
                    "resume_state": S.IN_PRODUCTION.value, "notes": notes, "decided_by": actor.label,
                }, actor)
                v = self._try_replan(s, v, actor)
            else:
                self._emit(s, order_id, "QC_RESULT", {"maker_id": maker_id, "result": result,
                                                      "notes": notes, "decided_by": actor.label}, actor)
                v = self._order(s, order_id)
            return self._board_dict(v)

        return self._run(actor, "order.qc_result", idem_key, req, fn)

    def propose_adjustment(self, actor: Actor, order_id: str, maker_id: str, amount_paise: int, reason: str,
                           idem_key: str | None = None) -> dict:
        require(actor, "order.propose_adjustment")
        req = {"order_id": order_id, "maker_id": maker_id, "amount_paise": amount_paise, "reason": reason}

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            if v.state in (S.SETTLED, S.LAPSED):
                raise Conflict("order is closed")
            adj_id = _new_id("adj")
            self._emit(s, order_id, "ADJUSTMENT_PROPOSED", {"adj_id": adj_id, "maker_id": maker_id,
                                                            "amount_paise": amount_paise, "reason": reason}, actor)
            return {"adj_id": adj_id, "status": "PROPOSED", "note": "takes effect only if the maker approves"}

        return self._run(actor, "order.propose_adjustment", idem_key, req, fn)

    def decide_adjustment(self, actor: Actor, order_id: str, adj_id: str, approve: bool,
                          idem_key: str | None = None) -> dict:
        require(actor, "maker.decide_adjustment")

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            a = v.adjustments.get(adj_id)
            if a is None:
                raise NotFound("adjustment not found")
            require_self(actor, a.maker_id)
            if a.status != "PROPOSED":
                raise Conflict(f"adjustment already {a.status.lower()}")
            self._emit(s, order_id, "ADJUSTMENT_APPROVED" if approve else "ADJUSTMENT_DECLINED", {"adj_id": adj_id}, actor)
            return {"adj_id": adj_id, "status": "APPROVED" if approve else "DECLINED"}

        return self._run(actor, "maker.decide_adjustment", idem_key, {"order_id": order_id, "adj_id": adj_id, "approve": approve}, fn)

    def settle(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.settle")

        def fn(s: Session) -> dict:
            v = self._order(s, order_id)
            check_transition(v.state, S.SETTLED)
            makers = v.active_makers()
            not_passed = [m for m in makers if v.qc.get(m) != "PASS"]
            if not_passed:
                raise Conflict(f"{len(not_passed)} maker lot(s) have not passed quality check")
            if any(a.status == "PROPOSED" for a in v.adjustments.values()):
                raise Conflict("an adjustment is waiting for the maker's decision")
            payouts: dict[str, int] = {}
            for l in v.active_lines():
                payouts[l.maker_id] = payouts.get(l.maker_id, 0) + l.unit_pay_paise * l.qty
            for m, owed in v.wip_owed.items():
                payouts[m] = payouts.get(m, 0) + owed
            for a in v.adjustments.values():
                if a.status == "APPROVED":  # only adjustments she approved
                    payouts[a.maker_id] = max(0, payouts.get(a.maker_id, 0) + a.amount_paise)
            fee = v.price_paise - sum(payouts.values())
            if fee < 0:
                raise Conflict("payouts exceed the order price; coordinator review needed")
            refs = {m: self.payments.payout(m, amt, f"payout:{order_id}:{m}").ref for m, amt in sorted(payouts.items())}
            outcomes = {}
            deadline_end = datetime.combine(v.deadline, time.max, tzinfo=timezone.utc)
            for m in makers:
                on_time = v.delivered_at.get(m, self.clock.now()) <= deadline_end
                outcomes[m] = on_time
                rec = s.get(MakerRecord, m)
                if rec is not None:
                    if on_time:
                        rec.on_time += 1
                    else:
                        rec.late += 1
            order_on_time = all(outcomes.values())
            self.metrics.on_time["on_time" if order_on_time else "late"] += 1
            if v.p_on_time is not None:
                self.metrics.forecasts.append((v.p_on_time, order_on_time))
            v = self._move(s, v, S.SETTLED, "SETTLED", {
                "payouts": payouts, "fee_paise": fee, "payout_refs": refs,
                "maker_on_time": outcomes, "order_on_time": order_on_time, "p_on_time": v.p_on_time,
                "unit_pay": {l.maker_id: l.unit_pay_paise for l in v.active_lines()},
            }, actor)
            return {"order_id": order_id, "state": v.state.value, "makers_paid": len(payouts), "order_on_time": order_on_time}

        return self._run(actor, "order.settle", idem_key, {"order_id": order_id}, fn)

    def board(self, actor: Actor) -> list[dict]:
        require(actor, "order.read_board")
        with self._tx() as s:
            return [self._board_dict(v) for v in self._all_orders(s)]

    def order_detail(self, actor: Actor, order_id: str) -> dict:
        require(actor, "order.read_board")
        with self._tx() as s:
            v = self._order(s, order_id)
            events = eventstore.read_stream(s, _order_stream(order_id))
            return {**self._board_dict(v), "events": [
                {"seq": e.seq, "type": e.type, "actor": e.actor, "at": e.at, "hash": e.hash[:16]} for e in events]}

    def _board_dict(self, v: OrderView) -> dict:
        """Coordinator view: makers and quantities, no floors, no per-maker pay."""
        return {
            "order_id": v.order_id, "state": v.state.value, "design_class": v.design_class, "qty": v.qty,
            "deadline": v.deadline.isoformat() if v.deadline else None,
            "firm_qty": v.active_qty() if v.lines else v.firm_qty, "gap_qty": v.gap_qty() if v.lines else v.qty - v.firm_qty,
            "last_refusal": v.last_refusal, "buyer_accepted": v.buyer_accepted, "p_on_time": v.p_on_time,
            "lines": [{"maker_id": l.maker_id, "mandate_id": l.mandate_id, "qty": l.qty, "approved": l.approved}
                      for l in v.active_lines()],
            "stages_done": v.stages_done, "delivered": sorted(v.delivered_at), "missed_checkins": v.missed,
            "withdrawn": v.withdrawn, "qc": v.qc,
            "pending_adjustments": sum(1 for a in v.adjustments.values() if a.status == "PROPOSED"),
        }

    # ------------------------------------------------------------------ background jobs
    def run_due_jobs(self, actor: Actor) -> dict:
        """Lapse stale sourcing; flag missed check-ins (early warning only, never a deduction)."""
        require(actor, "jobs.run")
        lapsed, warnings = [], []
        now = self.clock.now()
        with self._tx() as s:
            for v in self._all_orders(s):
                if v.state in (S.REQUESTED, S.SOURCING, S.QUOTED) and now >= v.sourcing_deadline:
                    self._move(s, v, S.LAPSED, "LAPSED", {"reason": "sourcing deadline passed"}, actor)
                    lapsed.append(v.order_id)
                elif v.state is S.IN_PRODUCTION and v.production_started_at:
                    warnings += self._scan_checkins(s, v, now, actor)
        return {"lapsed": lapsed, "checkin_warnings": warnings}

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
                backups = self._backups(s, v)
                self._emit(s, v.order_id, "CHECKIN_MISSED", {
                    "maker_id": maker, "milestone": label, "backup_makers": backups, "deduction_paise": 0,
                }, actor)
                out.append({"order_id": v.order_id, "maker_id": maker, "milestone": label, "backup_makers": backups})
        return out

    def _backups(self, s: Session, v: OrderView) -> list[str]:
        """Makers with spare valid signed capacity for this design and date (not already in the order)."""
        committed = self._committed(s)
        now = self.clock.now()
        in_order = set(v.active_makers())
        spare: set[str] = set()
        for m in self._mandates(s, v.design_class):
            if m.maker_id in in_order or m.ready_by > v.deadline or now >= m.expires_at:
                continue
            if m.qty - committed.get(m.mandate_id, 0) > 0:
                spare.add(m.maker_id)
        return sorted(spare)

    # ------------------------------------------------------------------ audit & metrics
    def verify_audit(self, actor: Actor) -> dict:
        require(actor, "audit.verify")
        with self._tx() as s:
            c = eventstore.verify(s)
            return {"ok": c.ok, "checked": c.checked, "first_bad_seq": c.first_bad_seq, "reason": c.reason}

    def metrics_snapshot(self, actor: Actor) -> dict:
        require(actor, "metrics.read")
        return self.metrics.snapshot()
