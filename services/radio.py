"""Weekly radio: composed on read from data the app already holds. Nothing new is collected or stored."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select

from api.auth import Actor, Role, require
from core import radio as radio_rules
from db.models import ClusterRecord, DesignRecord, MakerRecord, OrderMandate, ProductRecord, Review
from services.base import ServiceBase
from services.errors import Invalid, NotFound


class RadioMixin(ServiceBase):
    def weekly_radio(self, actor: Actor, cluster: str | None = None) -> dict:
        """The bulletin for one cluster. A maker hears her own cluster, a coordinator hers, an admin picks one."""
        require(actor, "radio.read")
        now = self.clock.now()
        with self.tx() as s:
            if actor.role is Role.MAKER:
                m = s.get(MakerRecord, actor.actor_id)
                if m is None or m.erased_at is not None:
                    raise NotFound("no maker profile")
                cid = m.cluster
            elif actor.role is Role.COORDINATOR and actor.cluster:
                cid = actor.cluster
            else:
                cid = cluster or s.execute(select(ClusterRecord.cluster_id).order_by(ClusterRecord.cluster_id)).scalars().first()
            if not cid:
                raise Invalid("no cluster yet")
            cl = s.get(ClusterRecord, cid)
            if cl is None:
                raise NotFound("no such cluster")
            designs = s.execute(select(DesignRecord).where(DesignRecord.cluster_id == cid, DesignRecord.active.is_(True))
                                .order_by(DesignRecord.name)).scalars().all()
            names = [(d.design_class, d.name) for d in designs]
            live = s.execute(select(func.count()).select_from(ProductRecord)
                             .where(ProductRecord.cluster_id == cid, ProductRecord.active.is_(True))).scalar_one()
            week_ago = now - timedelta(days=7)
            new_reviews = s.execute(select(func.count()).select_from(Review).join(ProductRecord, ProductRecord.product_id == Review.product_id)
                                    .where(ProductRecord.cluster_id == cid, Review.status == "PUBLISHED",
                                           Review.is_demo.is_(False), Review.created_at >= week_ago)).scalar_one()
            mine = None
            if actor.role is Role.MAKER:
                mine = {"agreements_waiting": s.execute(select(func.count()).select_from(OrderMandate).where(
                    OrderMandate.maker_id == actor.actor_id, OrderMandate.status == "SENT")).scalar_one()}
            cname = cl.name
        rows = []
        for dc, name in names:  # the same fixed-code view makers already get: k >= 5, rounded, a week old
            sig = self.market_signals(actor, dc)
            rows.append({"name": name, "headroom": sig["headroom"], "price_range": sig["price_range"]})
        return radio_rules.compose({"week": radio_rules.week_start(now.date()), "cluster": cname, "designs": rows,
                                    "shop": {"live_products": int(live), "new_reviews": int(new_reviews)}, "mine": mine})
