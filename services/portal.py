"""Read models for the web portals and the public landing page.

* Maker earnings (her own pay, paise integers) from the settlement ledger.
* Coordinator helpline for the "Call coordinator" button.
* Buyer-safe views of an order: its passport link, and the makers who consented to be named.
* Public, unauthenticated aggregates: clusters with k-anonymous village counts, live capacity.

Nothing here writes, except the data-access log line for earnings (her financial data).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, Forbidden, Role, require, require_self
from common.clusters import CLUSTER_GEO
from core.lifecycle import OrderState
from core.order import OrderView
from core.signals import K_ANON
from db.models import (
    ClusterRecord,
    DesignRecord,
    EventRecord,
    MakerRecord,
    MandateRecord,
    OrderProjection,
    PassportRecord,
    ReservationRecord,
)
from services.base import ServiceBase
from services.errors import NotFound

S = OrderState
# Her approved lines are owed once money is collected (APPROVED) until settlement.
PENDING_STATES = (S.APPROVED, S.IN_PRODUCTION, S.QUALITY_CHECK, S.RE_PLANNING)
CLOSED_STATES = ("SETTLED", "LAPSED")


def initials(name: str) -> str:
    parts = [p for p in name.replace(".", " ").split() if p]
    return "".join(p[0].upper() for p in parts[:2])


def mask_phone(phone: str) -> str:
    return phone[:3] + "*****" + phone[-3:] if len(phone) > 6 else "*****"


class PortalMixin(ServiceBase):
    # ---------------------------------------------------------------- maker portal
    def _maker_in_scope(self, s: Session, actor: Actor, maker_id: str, permission: str) -> MakerRecord:
        require(actor, permission)
        require_self(actor, maker_id)
        m = s.get(MakerRecord, maker_id)
        if m is None or m.erased_at:
            raise NotFound("maker not found")
        if actor.role is Role.COORDINATOR and actor.cluster and m.cluster != actor.cluster:
            raise Forbidden("a coordinator sees only makers in her own cluster")
        return m

    def maker_earnings(self, actor: Actor, maker_id: str) -> dict:
        """Paid (settled payouts) and pending (approved, not yet settled) pay, per order, in paise."""
        with self.tx() as s:
            self._maker_in_scope(s, actor, maker_id, "maker.earnings")
            order_ids = {r[0] for r in s.execute(
                select(ReservationRecord.order_id).join(MandateRecord, MandateRecord.mandate_id == ReservationRecord.mandate_id)
                .where(MandateRecord.maker_id == maker_id).distinct())}
            for e in s.execute(select(EventRecord).where(EventRecord.type == "SETTLED")).scalars():
                if maker_id in (e.data.get("payouts") or {}):
                    order_ids.add(e.stream.split(":", 1)[1])
            rows: list[dict] = []
            for oid in sorted(order_ids):
                try:
                    v = self.order(s, oid, actor)
                except NotFound:
                    continue
                row = self._earning_row(v, maker_id)
                if row is not None:
                    rows.append(row)
            if actor.role is not Role.MAKER:
                self.log_access(s, actor, maker_id, ["earnings"], "earnings")
            return {"maker_id": maker_id, "currency": "INR",
                    "paid_paise": sum(r["paid_paise"] for r in rows),
                    "pending_paise": sum(r["pending_paise"] for r in rows),
                    "orders": rows,
                    "note": "paid = settled sandbox payouts; pending = approved work not yet settled"}

    @staticmethod
    def _earning_row(v: OrderView, maker_id: str) -> dict | None:
        paid = pending = 0
        if v.state is S.SETTLED:
            paid = int(v.payouts.get(maker_id, 0))
        elif v.state in PENDING_STATES:
            pending = sum(l.unit_pay_paise * l.qty for l in v.active_lines() if l.maker_id == maker_id and l.approved)
            pending += v.wip_owed.get(maker_id, 0)
            pending += sum(a.amount_paise for a in v.adjustments.values()
                           if a.maker_id == maker_id and a.status == "APPROVED")
            pending = max(0, pending)
        if not paid and not pending:
            return None
        row = {"order_id": v.order_id, "design_class": v.design_class, "state": v.state.value,
               "qty": sum(l.qty for l in v.active_lines() if l.maker_id == maker_id),
               "paid_paise": paid, "pending_paise": pending}
        return row

    def maker_contact(self, actor: Actor, maker_id: str, helplines: dict[str, dict[str, str]]) -> dict:
        """Her cluster coordinator's helpline (a staff number), from deployment config."""
        with self.tx() as s:
            m = self._maker_in_scope(s, actor, maker_id, "maker.contact")
            cluster = m.cluster
        h = helplines.get(cluster) or {}
        phone = str(h.get("phone") or "").replace(" ", "")
        if not phone:
            raise NotFound("no coordinator helpline is configured for this cluster")
        return {"name": str(h.get("name") or "Cluster coordinator"), "phone_masked": mask_phone(phone),
                "tel": f"tel:{phone}", "cluster": cluster}

    # ---------------------------------------------------------------- buyer-safe order views
    def _readable_order(self, s: Session, actor: Actor, order_id: str) -> OrderView:
        if actor.role is Role.BUYER:
            require(actor, "order.read_buyer")
            return self.own_order(s, actor, order_id)  # 404 unless it is hers
        require(actor, "order.read_board")
        return self.order(s, order_id, actor)

    def order_passport_ref(self, actor: Actor, order_id: str, base_url: str) -> dict:
        with self.tx() as s:
            self._readable_order(s, actor, order_id)
            p = s.execute(select(PassportRecord).where(PassportRecord.order_id == order_id)).scalar_one_or_none()
            if p is None:
                raise NotFound("no passport has been issued for this order yet")
            return {"passport_id": p.passport_id, "url": f"{base_url.rstrip('/')}/p/{p.passport_id}"}

    def order_makers_public(self, actor: Actor, order_id: str) -> list[dict]:
        """Who made it, as the passport would show: first name (+ village) only with story_public
        consent. No maker ids, phones, quantities or pay."""
        with self.tx() as s:
            v = self._readable_order(s, actor, order_id)
            out = []
            for mid in v.active_makers():
                m = s.get(MakerRecord, mid)
                if m is None or m.erased_at or not self.has_consent(s, mid, "story_public"):
                    continue
                name = (m.display_name or "").strip()
                if not name:
                    continue
                entry = {"first_name": name.split(" ")[0], "initials": initials(name)}
                if m.village:
                    entry["village"] = m.village
                out.append(entry)
            return out

    # ---------------------------------------------------------------- public aggregates (no auth)
    def _active_mandates(self, s: Session) -> list[tuple[MandateRecord, MakerRecord]]:
        now = self.clock.now()
        q = (select(MandateRecord, MakerRecord).join(MakerRecord, MakerRecord.maker_id == MandateRecord.maker_id)
             .where(MandateRecord.revoked.is_(False), MakerRecord.erased_at.is_(None)))
        return [(md, mk) for md, mk in s.execute(q).all() if md.expires_at > now]

    def public_clusters(self, k: int = K_ANON) -> list[dict]:
        """Clusters with village pins. A village appears only when at least k makers live there;
        smaller villages are rolled up into the cluster total. Counts are aggregates only."""
        return self.cached(("public_clusters", k), lambda: self._public_clusters(k), max_age_s=30.0)

    def _public_clusters(self, k: int) -> list[dict]:
        with self.tx() as s:
            makers = list(s.execute(select(MakerRecord).where(MakerRecord.erased_at.is_(None))).scalars())
            active = self._active_mandates(s)
            out = []
            for c in s.execute(select(ClusterRecord).order_by(ClusterRecord.cluster_id)).scalars():
                geo = CLUSTER_GEO.get(c.cluster_id, {})
                members = [m for m in makers if m.cluster == c.cluster_id]
                by_village: dict[str, set[str]] = {}
                for m in members:
                    if m.village:
                        by_village.setdefault(m.village, set()).add(m.maker_id)
                cluster_active = [md for md, mk in active if mk.cluster == c.cluster_id]
                villages = []
                for name, ids in sorted(by_village.items()):
                    if len(ids) < k:
                        continue  # rolled up: too few makers to show without singling anyone out
                    lat, lon = geo.get("villages", {}).get(name, (None, None))
                    villages.append({"name": name, "lat": lat, "lon": lon,
                                     "active_mandates": sum(1 for md in cluster_active if md.maker_id in ids)})
                out.append({"id": c.cluster_id, "name": c.name, "district": geo.get("district"),
                            "lat": geo.get("lat"), "lon": geo.get("lon"), "villages": villages,
                            "active_mandates": len(cluster_active) if len(members) >= k else None})
            return out

    def public_capacity(self, cluster: str) -> dict:
        """Live aggregate for the landing card: signed pieces still free, open demand, open orders.
        Every anonymous visitor asks for the same numbers, so they are computed once per write."""
        return self.cached(("public_capacity", cluster), lambda: self._public_capacity(cluster))

    def _public_capacity(self, cluster: str) -> dict:
        now = self.clock.now()
        with self.tx() as s:
            designs = {d.design_class for d in s.execute(
                select(DesignRecord).where(DesignRecord.cluster_id == cluster)).scalars()}
            committed = self.committed(s)
            firm = sum(max(0, md.qty - committed.get(md.mandate_id, 0))
                       for md, _ in self._active_mandates(s) if md.design_class in designs)
            projections = list(s.execute(select(OrderProjection).where(OrderProjection.cluster == cluster)).scalars())
            sourcing = sum(max(0, p.qty - p.firm_qty) for p in projections if p.state == "SOURCING")
            open_orders = sum(1 for p in projections if p.state not in CLOSED_STATES)
            return {"cluster": cluster, "firm_qty": int(firm), "sourcing_qty": int(sourcing),
                    "open_orders": open_orders, "as_of": now.replace(microsecond=0).isoformat()}


__all__ = ["PortalMixin", "initials", "mask_phone"]
