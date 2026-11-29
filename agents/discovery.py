"""Discovery agent: who should the coordinator call to close a sourcing gap?

Read-only and deterministic. It ranks makers with spare, valid, signed capacity
(or makers in the cluster without a current mandate, who could be asked to sign)
by reliability and fit. It never contacts anyone and never creates a mandate:
the coordinator decides, and the maker signs by voice + keypad herself.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from api.auth import Actor, require
from core.reliability import History
from db.models import MakerRecord


def suggest_makers(svc: Any, actor: Actor, order_id: str, limit: int = 10) -> dict:
    require(actor, "order.read_board")
    with svc.tx() as s:
        v = svc.order(s, order_id)
        gap = v.gap_qty() if v.lines else v.qty - v.firm_qty
        committed = svc.committed(s)
        now = svc.clock.now()
        in_order = set(v.active_makers())
        withdrawn = {w["maker_id"] for w in v.withdrawn}
        spare: dict[str, int] = {}
        for m in svc.mandates_for(s, v.design_class):
            if m.maker_id in in_order or m.maker_id in withdrawn or m.ready_by > v.deadline or now >= m.expires_at:
                continue
            free = m.qty - committed.get(m.mandate_id, 0)
            if free > 0:
                spare[m.maker_id] = spare.get(m.maker_id, 0) + free
        cluster = svc.cluster_of(s, v.design_class)
        q = select(MakerRecord).where(MakerRecord.erased_at.is_(None))
        if cluster:
            q = q.where(MakerRecord.cluster == cluster)
        rows = []
        for mk in s.execute(q).scalars():
            if mk.maker_id in in_order or mk.maker_id in withdrawn:
                continue
            rel = History(mk.on_time, mk.late).mean()
            rows.append({
                "maker_id": mk.maker_id,
                "action": "ask to confirm existing mandate" if mk.maker_id in spare else "ask whether she wants to sign",
                "spare_signed_qty": spare.get(mk.maker_id, 0),
                "reliability": round(rel, 2),
                "history_n": mk.on_time + mk.late,
                "language": mk.language,
                "has_mandate_consent": svc.has_consent(s, mk.maker_id, "mandate"),
            })
        rows.sort(key=lambda r: (-r["spare_signed_qty"], -r["reliability"], r["maker_id"]))
        return {"order_id": order_id, "gap_qty": gap, "suggestions": rows[:limit],
                "note": "suggestions only; nothing is committed until a maker signs by keypad"}
