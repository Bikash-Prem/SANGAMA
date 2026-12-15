"""Order read model, rebuilt purely from events (event sourcing).

``replay(events)`` folds an order's event stream into an ``OrderView``. Nothing
else writes order state; the database stores only events. To change an order,
the service appends an event; to read it, the service replays.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, cast

from core.lifecycle import OrderState


@dataclass
class Line:
    line_id: str
    mandate_id: str
    maker_id: str
    qty: int
    unit_pay_paise: int  # private: only the maker herself and settlement see this
    approved: bool = False
    active: bool = True


@dataclass
class Adjustment:
    adj_id: str
    maker_id: str
    amount_paise: int  # negative = deduction
    reason: str
    status: str = "PROPOSED"  # PROPOSED | APPROVED | DECLINED (decided by the maker only)


@dataclass
class OrderView:
    order_id: str
    buyer_id: str = ""
    design_class: str = ""
    qty: int = 0
    deadline: date | None = None
    sourcing_deadline: datetime | None = None
    state: OrderState = OrderState.REQUESTED
    parent_id: str | None = None
    children: list[str] = field(default_factory=list)
    price_paise: int | None = None
    fee_bps: int = 0
    p_on_time: float | None = None
    firm_qty: int = 0
    last_refusal: str = ""
    buyer_accepted: bool = False
    lines: dict[str, Line] = field(default_factory=dict)
    declined_mandates: set[str] = field(default_factory=set)
    payment_ref: str | None = None
    production_started_at: datetime | None = None
    stages_done: dict[str, dict[str, int]] = field(default_factory=dict)  # maker -> stage -> qty
    last_checkin_at: dict[str, datetime] = field(default_factory=dict)
    delivered_at: dict[str, datetime] = field(default_factory=dict)
    missed: dict[str, list[str]] = field(default_factory=dict)  # maker -> milestones
    withdrawn: list[dict[str, Any]] = field(default_factory=list)
    wip_owed: dict[str, int] = field(default_factory=dict)  # maker -> paise for finished stages
    resume_state: OrderState | None = None
    qc: dict[str, str] = field(default_factory=dict)  # maker -> PASS | REWORK
    adjustments: dict[str, Adjustment] = field(default_factory=dict)
    payouts: dict[str, int] = field(default_factory=dict)
    fee_paise: int | None = None
    notes: str = ""  # the buyer's note for the makers
    version: int = 0

    # Derived -----------------------------------------------------------------
    def active_lines(self) -> list[Line]:
        return [l for l in self.lines.values() if l.active]

    def active_qty(self) -> int:
        return sum(l.qty for l in self.active_lines())

    def gap_qty(self) -> int:
        return max(0, self.qty - self.active_qty())

    def active_makers(self) -> list[str]:
        return sorted({l.maker_id for l in self.active_lines()})

    def qty_by_maker(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for l in self.active_lines():
            out[l.maker_id] = out.get(l.maker_id, 0) + l.qty
        return out

    def all_lines_approved(self) -> bool:
        lines = self.active_lines()
        return bool(lines) and all(l.approved for l in lines)

    def committed_by_mandate(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for l in self.active_lines():
            out[l.mandate_id] = out.get(l.mandate_id, 0) + l.qty
        return out


def _d(value: Any) -> date | None:
    return date.fromisoformat(value) if isinstance(value, str) else value


def _dt(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if isinstance(value, str) else value


def apply(view: OrderView, type_: str, data: dict, at: datetime) -> OrderView:
    """Apply one event. Pure with respect to anything outside ``view``."""
    view.version += 1
    if "to_state" in data:
        view.state = OrderState(data["to_state"])

    if type_ == "ORDER_REQUESTED":
        view.buyer_id = data["buyer_id"]
        view.design_class = data["design_class"]
        view.qty = data["qty"]
        view.deadline = _d(data["deadline"])
        view.sourcing_deadline = _dt(data["sourcing_deadline"])
        view.parent_id = data.get("parent_id")
        view.notes = data.get("notes", "")
    elif type_ == "QUOTE_REFUSED":
        view.firm_qty = data.get("firm_qty", 0)
        view.last_refusal = data.get("reason", "")
    elif type_ == "QUOTED":
        view.price_paise = data["price_paise"]
        view.fee_bps = data["fee_bps"]
        view.p_on_time = data.get("p_on_time")
        view.firm_qty = view.qty
        view.last_refusal = ""
        view.buyer_accepted = False
        view.lines = {
            l["line_id"]: Line(l["line_id"], l["mandate_id"], l["maker_id"], l["qty"], l["unit_pay_paise"])
            for l in data["lines"]
        }
    elif type_ == "BUYER_ACCEPTED":
        view.buyer_accepted = True
    elif type_ == "MAKER_APPROVED":
        for l in view.active_lines():
            if l.maker_id == data["maker_id"]:
                l.approved = True
    elif type_ == "MAKER_DECLINED":
        for l in view.lines.values():
            if l.maker_id == data["maker_id"]:
                view.declined_mandates.add(l.mandate_id)
        view.lines = {}
        view.price_paise = None
        view.p_on_time = None
        view.buyer_accepted = False
        view.firm_qty = 0
        view.last_refusal = ""
    elif type_ == "REPLAN_LINE_DECLINED":
        for l in view.active_lines():
            if l.maker_id == data["maker_id"] and not l.approved:
                l.active = False
                view.declined_mandates.add(l.mandate_id)
    elif type_ == "ORDER_REVISED":
        if "qty" in data:
            view.qty = data["qty"]
        if "deadline" in data:
            view.deadline = _d(data["deadline"])
        if "sourcing_deadline" in data:
            view.sourcing_deadline = _dt(data["sourcing_deadline"])
        view.lines = {}
        view.price_paise = None
        view.p_on_time = None
        view.buyer_accepted = False
        view.firm_qty = 0
        view.last_refusal = ""
    elif type_ == "ORDER_SPLIT":
        view.qty = data["kept_qty"]
        view.last_refusal = ""
        view.children.append(data["child_order_id"])
    elif type_ == "APPROVED":
        view.payment_ref = data.get("payment_ref")
    elif type_ == "PRODUCTION_STARTED":
        view.production_started_at = at
    elif type_ == "CHECKIN":
        maker = data["maker_id"]
        done = view.stages_done.setdefault(maker, {})
        for stage, q in data["stages"].items():
            done[stage] = max(done.get(stage, 0), int(q))  # cumulative, never goes backwards
        view.last_checkin_at[maker] = at
        if data.get("delivered") and maker not in view.delivered_at:
            view.delivered_at[maker] = at
    elif type_ == "CHECKIN_MISSED":
        view.missed.setdefault(data["maker_id"], []).append(data["milestone"])
    elif type_ in ("WITHDRAWN", "LOT_REPLACED"):
        maker = data["maker_id"]
        for l in view.active_lines():
            if l.maker_id == maker:
                l.active = False
        if data.get("wip_owed_paise"):
            view.wip_owed[maker] = view.wip_owed.get(maker, 0) + data["wip_owed_paise"]
        view.withdrawn.append({"maker_id": maker, "type": type_, "work_started": data.get("work_started", False)})
        view.qc.pop(maker, None)
        view.delivered_at.pop(maker, None)
        view.resume_state = OrderState(data["resume_state"])
    elif type_ == "REPLAN_PROPOSED":
        for l in data["lines"]:
            view.lines[l["line_id"]] = Line(l["line_id"], l["mandate_id"], l["maker_id"], l["qty"], l["unit_pay_paise"])
        if "p_on_time" in data:
            view.p_on_time = data["p_on_time"]
    elif type_ == "REPLAN_GAP":
        view.firm_qty = data.get("firm_qty", view.active_qty())
        view.last_refusal = data.get("reason", "")
    elif type_ == "RESUMED":
        view.resume_state = None
        view.firm_qty = view.qty
        view.last_refusal = ""
    elif type_ == "QC_RESULT":
        view.qc[data["maker_id"]] = data["result"]
    elif type_ == "ADJUSTMENT_PROPOSED":
        view.adjustments[data["adj_id"]] = Adjustment(data["adj_id"], data["maker_id"], data["amount_paise"], data["reason"])
    elif type_ in ("ADJUSTMENT_APPROVED", "ADJUSTMENT_DECLINED"):
        view.adjustments[data["adj_id"]].status = "APPROVED" if type_ == "ADJUSTMENT_APPROVED" else "DECLINED"
    elif type_ == "SETTLED":
        view.payouts = dict(data["payouts"])
        view.fee_paise = data["fee_paise"]
    # LAPSED, SOURCING_STARTED, QC_STARTED, TRANSITION_REJECTED: state change (if any) only.
    return view


def replay(order_id: str, events: Iterable[Any]) -> OrderView:
    """``events``: objects with .type, .data, .at (datetime or ISO string), in order."""
    view = OrderView(order_id=order_id)
    for e in events:
        apply(view, e.type, e.data, cast(datetime, _dt(e.at)))  # every stored event has a timestamp
    return view
