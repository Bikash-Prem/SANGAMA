"""Maker approvals, production check-ins, and the saga's compensations:
withdrawal -> re-plan, failed quality -> rework or replace, adjustments -> maker decides.

The system never deducts pay on its own. Finished stages are always owed.
"""

from __future__ import annotations

from datetime import datetime, time, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, require, require_self
from core import settlement
from core.allocator import PlanLine
from core.guard import guard_replan
from core.lifecycle import IllegalTransition, OrderState, check_transition
from core.order import OrderView
from core.reliability import reliability_means
from db.models import MakerRecord, MandateRecord, ReservationRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound

S = OrderState


class ProductionMixin(ServiceBase):
    def maybe_advance(self, s: Session, v: OrderView, actor: Actor) -> OrderView:
        if v.state is S.QUOTED and v.buyer_accepted and v.all_lines_approved():
            # Money moves only now: every piece covered, buyer and every maker approved.
            # The balance: the price less a held advance (test money paid earlier). Without an advance it is the whole price.
            pay = self.payments.create_collect(v.order_id, v.price_paise - self._advance_held(s, v.order_id), f"collect:{v.order_id}")
            self.track(s, "order_approved", makers=len(v.active_makers()))
            return self.move(s, v, S.APPROVED, "APPROVED", {"payment_ref": pay.ref, "payment_status": pay.status}, actor)
        if v.state is S.RE_PLANNING and v.gap_qty() == 0 and v.all_lines_approved():
            return self.move(s, v, v.resume_state, "RESUMED", {}, actor)
        return v

    # ---------------------------------------------------------------- maker views & approvals
    def maker_pending(self, actor: Actor, maker_id: str) -> dict:
        """Her pending approvals with her own pay. Only she sees this."""
        require(actor, "maker.read_own")
        require_self(actor, maker_id)
        with self.tx() as s:
            order_ids = [r[0] for r in s.execute(
                select(ReservationRecord.order_id).join(MandateRecord, MandateRecord.mandate_id == ReservationRecord.mandate_id)
                .where(MandateRecord.maker_id == maker_id, ReservationRecord.status.in_(("HELD", "COMMITTED"))).distinct())]
            lines, adjustments, active = [], [], []
            for oid in order_ids:
                v = self.order(s, oid, actor)
                for l in self._her_lines(v, maker_id):
                    item = {"order_id": oid, "design_class": v.design_class, "qty": l.qty,
                            "deadline": v.deadline.isoformat(), "unit_pay_paise": l.unit_pay_paise,
                            "state": v.state.value, "stages_done": v.stages_done.get(maker_id, {}),
                            "stages": [n for n, _ in self.stages(s, v.design_class)]}
                    if not l.approved and v.state in (S.QUOTED, S.RE_PLANNING):
                        lines.append(item)
                    elif l.approved:
                        active.append(item)
                for a in v.adjustments.values():
                    if a.maker_id == maker_id and a.status == "PROPOSED":
                        adjustments.append({"order_id": oid, "adj_id": a.adj_id, "amount_paise": a.amount_paise,
                                            "reason": a.reason})
            return {"maker_id": maker_id, "lines": lines, "active": active, "adjustments": adjustments}

    def _her_lines(self, v: OrderView, maker_id: str):
        return [l for l in v.active_lines() if l.maker_id == maker_id]

    def _approve(self, s: Session, order_id: str, maker_id: str, actor: Actor) -> dict:
        v = self.order(s, order_id, actor)
        if v.state not in (S.QUOTED, S.RE_PLANNING):
            raise IllegalTransition(v.state, S.APPROVED)
        if not any(not l.approved for l in self._her_lines(v, maker_id)):
            raise Conflict("nothing awaiting this maker's approval")
        v = self.emit(s, order_id, "MAKER_APPROVED", {"maker_id": maker_id}, actor)
        v = self.maybe_advance(s, v, actor)
        return {"order_id": order_id, "state": v.state.value}

    def maker_approve(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None,
                      require_signed: bool = False) -> dict:
        """Approve her share. From the app (``require_signed``) she must sign her order mandate instead while one
        is waiting; the phone flow, which reads the terms aloud and takes a keypad press, keeps this path."""
        require(actor, "maker.approve_line")
        require_self(actor, maker_id)

        def fn(s: Session) -> dict:
            if require_signed and any(m.maker_id == maker_id and m.status == "SENT"
                                      for m in self._live(s, order_id)):  # type: ignore[attr-defined]
                raise Conflict("open your mandate, listen to it and sign it; that is how you approve")
            return self._approve(s, order_id, maker_id, actor)

        return self.run(actor, "maker.approve", idem_key, {"order_id": order_id, "maker_id": maker_id}, fn)

    def _decline(self, s: Session, order_id: str, maker_id: str, actor: Actor) -> dict:
        v = self.order(s, order_id, actor)
        if not any(not l.approved for l in self._her_lines(v, maker_id)):
            raise Conflict("nothing awaiting this maker's decision")
        if v.state is S.QUOTED:
            v = self.move(s, v, S.SOURCING, "MAKER_DECLINED", {"maker_id": maker_id}, actor)
        elif v.state is S.RE_PLANNING:
            v = self.emit(s, order_id, "REPLAN_LINE_DECLINED", {"maker_id": maker_id}, actor)
            v = self.try_replan(s, v, actor)
        else:
            raise IllegalTransition(v.state, S.SOURCING)
        return {"order_id": order_id, "state": v.state.value}

    def maker_decline(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None) -> dict:
        require(actor, "maker.approve_line")
        require_self(actor, maker_id)
        return self.run(actor, "maker.decline", idem_key, {"order_id": order_id, "maker_id": maker_id},
                        lambda s: self._decline(s, order_id, maker_id, actor))

    # ---------------------------------------------------------------- production
    def start_production(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.start_production")

        def fn(s: Session) -> dict:
            v = self.move(s, self.order(s, order_id, actor), S.IN_PRODUCTION, "PRODUCTION_STARTED", {}, actor)
            return self.board_dict(v)  # type: ignore[attr-defined]

        return self.run(actor, "order.start_production", idem_key, {"order_id": order_id}, fn)

    def checkin(self, actor: Actor, order_id: str, maker_id: str, stages: dict[str, int],
                idem_key: str | None = None) -> dict:
        """Cumulative stage counts, e.g. {"turning": 60, "lacquering": 30}."""
        require(actor, "maker.checkin")
        require_self(actor, maker_id)
        req = {"order_id": order_id, "maker_id": maker_id, "stages": stages}

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            if v.state not in (S.IN_PRODUCTION, S.QUALITY_CHECK, S.RE_PLANNING):
                raise Conflict(f"check-ins are not accepted in {v.state.value}")
            her_qty = sum(l.qty for l in self._her_lines(v, maker_id))
            if her_qty == 0:
                raise Conflict("maker has no active lines on this order")
            craft_stages = self.stages(s, v.design_class)
            known = {name for name, _ in craft_stages}
            for stage, q in stages.items():
                if stage not in known:
                    raise Invalid(f"unknown stage {stage!r}; expected one of {sorted(known)}")
                if not 0 <= int(q) <= her_qty:
                    raise Invalid(f"stage count must be between 0 and {her_qty}")
            prev = v.stages_done.get(maker_id, {})
            merged = {**prev, **{k: max(int(q), prev.get(k, 0)) for k, q in stages.items()}}
            delivered = merged.get(craft_stages[-1][0], 0) >= her_qty
            self.emit(s, order_id, "CHECKIN", {"maker_id": maker_id, "stages": stages, "delivered": delivered}, actor)
            return {"order_id": order_id, "maker_id": maker_id, "stages": merged, "delivered": delivered}

        return self.run(actor, "maker.checkin", idem_key, req, fn)

    def wip_owed(self, s: Session, v: OrderView, maker_id: str) -> int:
        """Pay for stages she has finished, spread over her lines in order."""
        done = dict(v.stages_done.get(maker_id, {}))
        craft_stages = self.stages(s, v.design_class)
        total = 0
        for l in sorted(self._her_lines(v, maker_id), key=lambda x: x.line_id):
            take = {k: min(q, l.qty) for k, q in done.items()}
            total += settlement.stage_value(v.design_class, l.unit_pay_paise, take, l.qty, stages=craft_stages)
            done = {k: q - take[k] for k, q in done.items()}
        return total

    def withdraw(self, actor: Actor, order_id: str, maker_id: str, idem_key: str | None = None) -> dict:
        """She can always withdraw. Before work starts: no penalty. After: finished stages are paid."""
        require(actor, "maker.withdraw")
        require_self(actor, maker_id)
        return self.run(actor, "maker.withdraw", idem_key, {"order_id": order_id, "maker_id": maker_id},
                        lambda s: self._withdraw(s, order_id, maker_id, actor))

    def _withdraw(self, s: Session, order_id: str, maker_id: str, actor: Actor) -> dict:
        v = self.order(s, order_id, actor)
        if not self._her_lines(v, maker_id):
            raise Conflict("maker has no active lines on this order")
        if v.state is S.QUOTED:
            v = self.move(s, v, S.SOURCING, "MAKER_DECLINED", {"maker_id": maker_id, "why": "withdrew"}, actor)
            return {"order_id": order_id, "state": v.state.value, "wip_owed_paise": 0, "work_started": False}
        started = settlement.work_started(v.stages_done.get(maker_id, {}))
        owed = self.wip_owed(s, v, maker_id) if started else 0
        resume = v.resume_state if v.state is S.RE_PLANNING else (
            S.APPROVED if v.state is S.APPROVED else S.IN_PRODUCTION)
        data = {"maker_id": maker_id, "work_started": started, "wip_owed_paise": owed,
                "resume_state": resume.value, "penalty_paise": 0}
        if v.state is S.RE_PLANNING:
            v = self.emit(s, order_id, "WITHDRAWN", data, actor)
        else:
            v = self.move(s, v, S.RE_PLANNING, "WITHDRAWN", data, actor)
        for mid in {l.mandate_id for l in v.lines.values() if l.maker_id == maker_id}:
            rec = s.get(MandateRecord, mid)
            rec.revoked, rec.revoked_reason = True, f"withdrew from {order_id}"
        v = self.try_replan(s, v, actor)
        self.track(s, "maker_withdrew", work_started=started)
        return {"order_id": order_id, "state": v.state.value, "wip_owed_paise": owed, "work_started": started}

    def try_replan(self, s: Session, v: OrderView, actor: Actor) -> OrderView:
        """Saga compensation: re-source the gap from spare signed makers, through the guard."""
        gap = v.gap_qty()
        if gap == 0:
            return self.maybe_advance(s, v, actor)
        self.lock_capacity(s, v.design_class)
        # The coordinator fee is the risk buffer: replacements and pay owed for finished
        # stages come out of it; kept makers' agreed pay is never touched. If even the
        # whole fee cannot cover the gap, the guard refuses and a human talks to the buyer.
        budget = (v.price_paise
                  - sum(l.unit_pay_paise * l.qty for l in v.active_lines()) - sum(v.wip_owed.values()))
        withdrawn = {w["maker_id"] for w in v.withdrawn}
        pool = [m for m in self.mandates_for(s, v.design_class)
                if m.mandate_id not in v.declined_mandates and m.maker_id not in withdrawn]
        committed = self.committed(s, exclude_order=v.order_id)
        for mid, q in v.committed_by_mandate().items():
            committed[mid] = committed.get(mid, 0) + q
        cfg = self.guard_config(s, v.design_class)
        result = guard_replan(v.design_class, v.qty, v.deadline, v.qty_by_maker(), gap, budget, pool,
                              self.key, self.clock.now(), reliability_means(self.histories(s)), cfg, committed)
        self.metrics.guard_decisions[result.decision.value] += 1
        self.track(s, "guard_decision", decision=result.decision.value, proposer="replan")
        if not result.ok:
            return self.emit(s, v.order_id, "REPLAN_GAP",
                             {"firm_qty": v.active_qty(), "gap_qty": gap, "reason": result.reason}, actor)
        floors = self.floors(s, [l.mandate_id for l in result.plan.lines])
        priced = [settlement.PricedLine(l.mandate_id, l.maker_id, l.qty, floors[l.mandate_id]) for l in result.plan.lines]
        pays = settlement.unit_pays(priced, budget)
        tag = f"r{len(v.withdrawn)}"
        new_lines = [{"line_id": f"{l.mandate_id}#{tag}", "mandate_id": l.mandate_id, "maker_id": l.maker_id,
                      "qty": l.qty, "unit_pay_paise": pays[l.mandate_id]} for l in result.plan.lines]
        all_lines = [PlanLine(l.mandate_id, l.maker_id, l.qty) for l in v.active_lines()] + list(result.plan.lines)
        return self.emit(s, v.order_id, "REPLAN_PROPOSED",
                         {"lines": new_lines, "p_on_time": self.p_on_time(s, v, all_lines)}, actor)

    def replan(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.replan")

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            if v.state is not S.RE_PLANNING:
                raise Conflict("order is not re-planning")
            return self.board_dict(self.try_replan(s, v, actor))  # type: ignore[attr-defined]

        return self.run(actor, "order.replan", idem_key, {"order_id": order_id}, fn)

    # ---------------------------------------------------------------- quality
    def start_qc(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.start_qc")

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            waiting = [m for m in v.active_makers() if m not in v.delivered_at]
            if v.state is S.IN_PRODUCTION and waiting:
                raise Conflict(f"{len(waiting)} maker(s) have not reported the final stage yet")
            return self.board_dict(self.move(s, v, S.QUALITY_CHECK, "QC_STARTED", {}, actor))  # type: ignore[attr-defined]

        return self.run(actor, "order.start_qc", idem_key, {"order_id": order_id}, fn)

    def qc_result(self, actor: Actor, order_id: str, maker_id: str, result: str, notes: str = "",
                  check_id: str | None = None, idem_key: str | None = None) -> dict:
        """Coordinator decides. PASS, REWORK (she fixes it) or REPLACE (re-plan the lot).

        REPLACE never cuts her pay by itself: finished stages stay owed. Any
        deduction must be proposed separately and approved by her.
        """
        require(actor, "order.qc_result")
        req = {"order_id": order_id, "maker_id": maker_id, "result": result, "notes": notes, "check_id": check_id}

        def fn(s: Session) -> dict:
            if result not in ("PASS", "REWORK", "REPLACE"):
                raise Invalid("result must be PASS, REWORK or REPLACE")
            v = self.order(s, order_id, actor)
            if v.state is not S.QUALITY_CHECK:
                raise IllegalTransition(v.state, S.SETTLED if result == "PASS" else S.RE_PLANNING)
            if maker_id not in v.active_makers():
                raise Conflict("maker has no active lines on this order")
            if result == "REPLACE":
                owed = self.wip_owed(s, v, maker_id)
                v = self.move(s, v, S.RE_PLANNING, "LOT_REPLACED", {
                    "maker_id": maker_id, "work_started": True, "wip_owed_paise": owed,
                    "resume_state": S.IN_PRODUCTION.value, "notes": notes, "decided_by": actor.label,
                    "check_id": check_id,
                }, actor)
                v = self.try_replan(s, v, actor)
            else:
                v = self.emit(s, order_id, "QC_RESULT", {"maker_id": maker_id, "result": result, "notes": notes,
                                                         "decided_by": actor.label, "check_id": check_id}, actor)
            if check_id:
                from db.models import QualityCheckRecord

                qc = s.get(QualityCheckRecord, check_id)
                if qc is None or qc.order_id != order_id or qc.maker_id != maker_id:
                    raise NotFound("quality check not found for this maker and order")
                qc.status = "DECIDED"
            return self.board_dict(v)  # type: ignore[attr-defined]

        return self.run(actor, "order.qc_result", idem_key, req, fn)

    # ---------------------------------------------------------------- adjustments (maker decides)
    def propose_adjustment(self, actor: Actor, order_id: str, maker_id: str, amount_paise: int, reason: str,
                           idem_key: str | None = None) -> dict:
        require(actor, "order.propose_adjustment")
        req = {"order_id": order_id, "maker_id": maker_id, "amount_paise": amount_paise, "reason": reason}

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            if v.state in (S.SETTLED, S.LAPSED):
                raise Conflict("order is closed")
            if not reason.strip():
                raise Invalid("an adjustment needs a reason the maker can hear")
            adj_id = new_id("adj")
            self.emit(s, order_id, "ADJUSTMENT_PROPOSED", {"adj_id": adj_id, "maker_id": maker_id,
                                                           "amount_paise": amount_paise, "reason": reason}, actor)
            return {"adj_id": adj_id, "status": "PROPOSED", "note": "takes effect only if the maker approves"}

        return self.run(actor, "order.propose_adjustment", idem_key, req, fn)

    def decide_adjustment(self, actor: Actor, order_id: str, adj_id: str, approve: bool,
                          idem_key: str | None = None) -> dict:
        require(actor, "maker.decide_adjustment")

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
            a = v.adjustments.get(adj_id)
            if a is None:
                raise NotFound("adjustment not found")
            require_self(actor, a.maker_id)
            if a.status != "PROPOSED":
                raise Conflict(f"adjustment already {a.status.lower()}")
            self.emit(s, order_id, "ADJUSTMENT_APPROVED" if approve else "ADJUSTMENT_DECLINED", {"adj_id": adj_id}, actor)
            return {"adj_id": adj_id, "status": "APPROVED" if approve else "DECLINED"}

        return self.run(actor, "maker.decide_adjustment", idem_key,
                        {"order_id": order_id, "adj_id": adj_id, "approve": approve}, fn)

    # ---------------------------------------------------------------- settlement
    def settle(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "order.settle")

        def fn(s: Session) -> dict:
            v = self.order(s, order_id, actor)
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
                    rec.on_time += int(on_time)
                    rec.late += int(not on_time)
                    if rec.prior_unit_income_paise:
                        unit = next(l.unit_pay_paise for l in v.active_lines() if l.maker_id == m)
                        self.track(s, "maker_earnings_vs_prior", ratio=round(unit / rec.prior_unit_income_paise, 3),
                                   basis="ASSUMED self-reported prior income, unverified")
            order_on_time = all(outcomes.values())
            self.metrics.on_time["on_time" if order_on_time else "late"] += 1
            if v.p_on_time is not None:
                self.metrics.forecasts.append((v.p_on_time, order_on_time))
            v = self.move(s, v, S.SETTLED, "SETTLED", {
                "payouts": payouts, "fee_paise": fee, "payout_refs": refs,
                "maker_on_time": outcomes, "order_on_time": order_on_time, "p_on_time": v.p_on_time,
                "unit_pay": {l.maker_id: l.unit_pay_paise for l in v.active_lines()},
            }, actor)
            self.track(s, "order_settled", on_time=order_on_time, p_on_time=v.p_on_time, makers=len(makers))
            return {"order_id": order_id, "state": v.state.value, "makers_paid": len(payouts),
                    "order_on_time": order_on_time}

        return self.run(actor, "order.settle", idem_key, {"order_id": order_id}, fn)
