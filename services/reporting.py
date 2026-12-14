"""Audit verification, pilot metrics (persisted analytics), and maker market signals."""

from __future__ import annotations

import statistics
from datetime import datetime

from sqlalchemy import func, select

from api.auth import Actor, Role, require
from core.reliability import calibration
from core.signals import Headroom, SettledLine, headroom_band, price_range
from db import eventstore
from db.models import AnalyticsEvent, EventRecord, MandateRecord, OrderProjection
from services.base import ServiceBase


class ReportingMixin(ServiceBase):
    def verify_audit(self, actor: Actor) -> dict:
        require(actor, "audit.verify")
        with self.tx() as s:
            c = eventstore.verify(s)
            return {"ok": c.ok, "checked": c.checked, "first_bad_seq": c.first_bad_seq, "reason": c.reason}

    def metrics_snapshot(self, actor: Actor) -> dict:
        require(actor, "metrics.read")
        return self.metrics.snapshot()

    def pilot_metrics(self, actor: Actor) -> dict:
        """The pilot's stop criteria, computed from persisted privacy-safe analytics events."""
        require(actor, "metrics.read")
        with self.tx() as s:
            ev = list(s.execute(select(AnalyticsEvent)).scalars())
        by: dict[str, list[dict]] = {}
        for e in ev:
            by.setdefault(e.name, []).append(e.props)
        decisions = by.get("guard_decision", [])
        refused = sum(1 for d in decisions if d["decision"] != "APPROVED")
        quotes_ok = sum(1 for d in decisions if d["decision"] == "APPROVED" and d.get("proposer") != "replan")
        settled = by.get("order_settled", [])
        forecasts = [(d["p_on_time"], d["on_time"]) for d in settled if d.get("p_on_time") is not None]
        cal = calibration([p for p, _ in forecasts], [y for _, y in forecasts]) if forecasts else None
        secs = [d["seconds"] for d in by.get("mandate_confirmed", [])]
        ratios = [d["ratio"] for d in by.get("maker_earnings_vs_prior", [])]
        return {
            "label": "computed from this deployment's records; synthetic unless collected in the field",
            "mandate_completion_s": {"median": statistics.median(secs) if secs else None, "n": len(secs)},
            "guard_refusal_rate": (refused / len(decisions)) if decisions else None,
            "quote_to_order_rate": (len(by.get("order_approved", [])) / quotes_ok) if quotes_ok else None,
            "on_time_rate": (sum(1 for d in settled if d["on_time"]) / len(settled)) if settled else None,
            "forecast_calibration": {"brier": cal.brier, "bins": cal.bins} if cal else None,
            "maker_earnings_vs_prior": {"median_ratio": statistics.median(ratios) if ratios else None,
                                        "n": len(ratios), "basis": "ASSUMED self-reported prior income"},
        }

    def market_signals(self, actor: Actor, design_class: str) -> dict:
        """Shown to makers. Settled orders only, k>=5 makers, middle half, rounded, delayed.

        Descriptive only: there is no recommended price and no collective floor.
        """
        require(actor, "signals.read")
        now = self.clock.now()
        with self.tx() as s:
            lines: list[SettledLine] = []
            for e in s.execute(select(EventRecord).where(EventRecord.type == "SETTLED")).scalars():
                oid = e.stream.split(":", 1)[1]
                p = s.get(OrderProjection, oid)
                if p is None or p.design_class != design_class:
                    continue
                at = datetime.fromisoformat(e.at)
                for maker, unit in (e.data.get("unit_pay") or {}).items():
                    lines.append(SettledLine(oid, maker, design_class, int(unit), at, "SETTLED"))
            pr = price_range(lines, design_class, now)
            open_qty = s.execute(select(func.coalesce(func.sum(OrderProjection.qty - OrderProjection.firm_qty), 0))
                                 .where(OrderProjection.design_class == design_class,
                                        OrderProjection.state == "SOURCING")).scalar() or 0
            committed = self.committed(s)
            cap: dict[str, int] = {}
            for m in self.mandates_for(s, design_class):
                if m.expires_at > now:
                    cap[m.maker_id] = cap.get(m.maker_id, 0) + max(0, m.qty - committed.get(m.mandate_id, 0))
            band = headroom_band(int(open_qty), cap)
            out = {
                "design_class": design_class,
                "headroom": band.value,
                "price_range": None if pr is None else {"low_paise": pr.low_paise, "high_paise": pr.high_paise,
                                                       "label": pr.label},
                "suppressed": pr is None,
                "note": "shown only when at least 5 makers have settled orders; past settlements, not advice",
            }
            if actor.role is Role.MAKER:
                mine = s.execute(select(MandateRecord).where(MandateRecord.maker_id == actor.actor_id,
                                                             MandateRecord.design_class == design_class,
                                                             MandateRecord.revoked.is_(False))
                                     .order_by(MandateRecord.signed_at)).scalars().all()
                out["my_floor_paise"] = mine[-1].floor_paise if mine else None  # hers only, latest signed
            return out


__all__ = ["ReportingMixin", "Headroom"]
