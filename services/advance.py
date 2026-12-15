"""Advance payment (SIMULATED test money). Fixed-code rules live in core/advance.py. The guard and pay are untouched."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, Role, require
from api.observability import current_trace_id
from core import advance as rules
from core.order import OrderView
from db import eventstore
from db.models import AdvanceEntry
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid

SYSTEM = Actor(Role.SYSTEM, "advance")


class AdvanceMixin(ServiceBase):
    advance_bps = rules.ADVANCE_BPS  # settable; the app sets it from SANGAMA_ADVANCE_BPS

    # ---------------------------------------------------------------- ledger helpers
    def _adv_entries(self, s: Session, order_id: str) -> list[AdvanceEntry]:
        rows = s.execute(select(AdvanceEntry).where(AdvanceEntry.order_id == order_id)).scalars()
        # PAID always comes first, then what closed it (two entries can share one timestamp)
        return sorted(rows, key=lambda e: (e.kind != "PAID", e.created_at))

    def _advance_held(self, s: Session, order_id: str) -> int:
        """Paise of a held advance (0 when none): the balance collected at approval is the price minus this."""
        rows = self._adv_entries(s, order_id)
        return next((e.amount_paise for e in rows if e.kind == "PAID"), 0) if rules.status([e.kind for e in rows]) == "HELD" else 0

    def _adv_add(self, s: Session, v: OrderView, kind: str, amount: int, reference: str, note: str, who: str) -> AdvanceEntry:
        e = AdvanceEntry(id=new_id("adv"), order_id=v.order_id, buyer_id=v.buyer_id, kind=kind, amount_paise=amount,
                         reference=reference, note=note, created_at=self.clock.now())
        s.add(e)
        s.flush()
        # The audit log holds the order, the kind, the amount and the made-up reference. Nothing else exists to hold.
        eventstore.append(s, f"advance:{v.order_id}", f"ADVANCE_{kind}", {
            "order_id": v.order_id, "amount_paise": amount, "reference": reference, "method": rules.METHOD},
            who, self.clock.now(), current_trace_id())
        s.info["wrote"] = True
        return e

    def _advance_after_event(self, s: Session, v: OrderView, type_: str, actor: Actor) -> None:
        """An order that ends settles its advance by fixed rule: delivered = applied, lapsed = refunded in full."""
        kind = rules.closing_kind(v.state)
        if kind is None:
            return
        rows = self._adv_entries(s, v.order_id)
        if rules.status([e.kind for e in rows]) != "HELD":
            return
        paid = next(e for e in rows if e.kind == "PAID")
        self._adv_add(s, v, kind, paid.amount_paise, paid.reference,
                      "the order was delivered and settled" if kind == "APPLIED" else "the order lapsed",
                      SYSTEM.label)

    # ---------------------------------------------------------------- views
    def _advance_dict(self, s: Session, v: OrderView) -> dict:
        rows = self._adv_entries(s, v.order_id)
        st = rules.status([e.kind for e in rows])
        paid = next((e for e in rows if e.kind == "PAID"), None)
        paid_paise = paid.amount_paise if paid else 0
        return {
            "order_id": v.order_id, "status": st, "method": rules.METHOD,
            "label_en": rules.LABEL_EN, "label_kn": rules.LABEL_KN,
            "price_paise": v.price_paise, "advance_bps": self.advance_bps,
            "due_paise": rules.due(v.price_paise, self.advance_bps) if st == "NONE" else None,
            "paid_paise": paid_paise, "balance_paise": rules.balance(v.price_paise, paid_paise),
            "reference": paid.reference if paid else None,
            "can_pay": rules.can_pay(v.state, st, v.price_paise), "can_refund": rules.can_refund(v.state, st),
            "entries": [{"kind": e.kind, "amount_paise": e.amount_paise, "reference": e.reference, "note": e.note,
                         "at": e.created_at.isoformat(), "receipt_en": rules.receipt(e.kind, e.amount_paise, e.reference, "en"),
                         "receipt_kn": rules.receipt(e.kind, e.amount_paise, e.reference, "kn")} for e in rows],
        }

    def order_advance(self, actor: Actor, order_id: str) -> dict:
        """The buyer who owns the order, or a coordinator of its cluster, or an admin. Makers see nothing."""
        require(actor, "advance.read")
        with self.tx() as s:
            return self._advance_dict(s, self.own_order(s, actor, order_id))  # type: ignore[attr-defined]

    # ---------------------------------------------------------------- actions (buyer only)
    def pay_advance(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "advance.pay")

        def fn(s: Session) -> dict:
            v = self.own_order(s, actor, order_id)  # type: ignore[attr-defined]
            st = rules.status([e.kind for e in self._adv_entries(s, order_id)])
            if st != "NONE":
                raise Conflict("the advance for this order was already paid")
            if v.state not in rules.PAYABLE_STATES or not v.price_paise:
                raise Invalid("the advance can be paid once the order has a quoted price and before it is approved")
            amount = rules.due(v.price_paise, self.advance_bps)
            assert amount is not None  # price_paise is set  # nosec B101
            ref = "SIM-ADV-" + new_id("")[-8:].upper()
            self._adv_add(s, v, "PAID", amount, ref, "simulated test money", actor.label)
            self.track(s, "advance_paid")
            return self._advance_dict(s, v)

        return self.run(actor, "advance.pay", idem_key, {"order_id": order_id}, fn)

    def refund_advance(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        """The buyer takes the advance back in full, until the makers have approved and the balance is collected."""
        require(actor, "advance.pay")

        def fn(s: Session) -> dict:
            v = self.own_order(s, actor, order_id)  # type: ignore[attr-defined]
            rows = self._adv_entries(s, order_id)
            st = rules.status([e.kind for e in rows])
            if st != "HELD":
                raise Conflict("there is no held advance to take back")
            if not rules.can_refund(v.state, st):
                raise Conflict("the advance can only be taken back before the order is approved")
            paid = next(e for e in rows if e.kind == "PAID")
            self._adv_add(s, v, "REFUNDED", paid.amount_paise, paid.reference, "taken back by the buyer", actor.label)
            return self._advance_dict(s, v)

        return self.run(actor, "advance.refund", idem_key, {"order_id": order_id}, fn)


__all__ = ["AdvanceMixin"]
