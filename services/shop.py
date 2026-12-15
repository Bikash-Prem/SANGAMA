"""The shop: ready-made products bought at list price, paid cash on delivery.

Separate from custom bulk orders (services/orders.py), which go through quotes, mandates and the
capacity guard. A shop order is a simple fulfilment flow:

    PLACED -> PACKED -> SHIPPED -> OUT_FOR_DELIVERY -> DELIVERED      (cluster staff advance it)
    PLACED | PACKED -> CANCELLED                                      (the buyer, before dispatch)

Stock is taken when the order is placed and returned if it is cancelled.
"""

from __future__ import annotations

import json
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from api.auth import Actor, Role, require
from db.models import ProductRecord, ShopOrderRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound

FLOW = ("PLACED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED")
CANCELLABLE = ("PLACED", "PACKED")
MAX_LINES = 20
MAX_QTY = 20
DELIVERY_DAYS = 6  # promised delivery window shown at checkout and on the order
IMAGE_BASE = "/products/"
PHOTO_BASE = "/v1/public/product-photos/"


def image_url(ref: str) -> str:
    """A seller's uploaded photo (ph_...) is served by the API; the starting catalog ships with the app."""
    return PHOTO_BASE + ref if ref.startswith("ph_") else IMAGE_BASE + ref + ".jpg"


def _product_view(p: ProductRecord) -> dict:
    return {"product_id": p.product_id, "title": p.title, "category": p.category, "craft_id": p.craft_id,
            "cluster_id": p.cluster_id, "price_paise": p.price_paise, "mrp_paise": p.mrp_paise,
            "images": [image_url(i) for i in p.images], "description": p.description,
            "highlights": list(p.highlights), "in_stock": p.stock > 0, "stock_left": min(p.stock, 10)}


class ShopMixin(ServiceBase):
    # ------------------------------------------------------------------ catalog (public)
    def seed_products(self) -> int:
        """Insert catalog products the database does not have yet. Products already there (their stock,
        price, edits) are never touched. Returns how many products were added."""
        from services.shop_catalog import PRODUCTS

        with self.tx() as s:
            have = set(s.execute(select(ProductRecord.product_id)).scalars())
            new = [p for p in PRODUCTS if p[0] not in have]
            if not new:
                return 0
            now = self.clock.now()
            for i, (pid, title, cat, craft, cluster, price, mrp, imgs, stock, desc, hl) in enumerate(new):
                # one microsecond apart, so "newest first / catalog order" is stable and matches the list
                s.add(ProductRecord(product_id=pid, title=title, category=cat, craft_id=craft, cluster_id=cluster,
                                    price_paise=price * 100, mrp_paise=mrp * 100 if mrp else None, images=imgs,
                                    description=desc, highlights=hl, stock=stock, active=True,
                                    created_at=now + timedelta(microseconds=i)))
            s.info["wrote"] = True
            return len(new)

    def products(self, q: str = "", category: str = "", sort: str = "") -> dict:
        with self.tx() as s:
            stmt = select(ProductRecord).where(ProductRecord.active.is_(True))
            if category:
                stmt = stmt.where(ProductRecord.category == category)
            if q:
                like = f"%{q.lower()}%"
                stmt = stmt.where(or_(func.lower(ProductRecord.title).like(like),
                                      func.lower(ProductRecord.description).like(like),
                                      func.lower(ProductRecord.category).like(like)))
            rows = list(s.execute(stmt.order_by(ProductRecord.created_at, ProductRecord.product_id)).scalars())
            ratings = self.rating_summaries(s, [p.product_id for p in rows])  # type: ignore[attr-defined]
            items = [{**_product_view(p), "rating": ratings[p.product_id]} for p in rows]
            if sort == "rating":
                # A product needs MIN_TO_RANK real reviews before its average can lift it; the rest keep catalog order.
                from core.review_filter import MIN_TO_RANK

                ranked = sorted((i for i in items if i["rating"]["count"] >= MIN_TO_RANK),
                                key=lambda i: (-i["rating"]["average"], -i["rating"]["count"]))
                items = ranked + [i for i in items if i["rating"]["count"] < MIN_TO_RANK]
            return {"items": items}

    def product(self, product_id: str) -> dict:
        with self.tx() as s:
            p = s.get(ProductRecord, product_id)
            if p is None or not p.active:
                raise NotFound("no such product")
            return {**_product_view(p), "rating": self.rating_summaries(s, [product_id])[product_id]}  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ orders
    def _shop_view(self, o: ShopOrderRecord, with_address: bool = True) -> dict:
        placed = o.created_at
        out = {"order_id": o.order_id, "status": o.status, "payment": o.payment, "items": o.items,
               "total_paise": o.total_paise, "history": o.history, "created_at": placed.isoformat(),
               "updated_at": o.updated_at.isoformat(),
               "expected_by": (placed + timedelta(days=DELIVERY_DAYS)).date().isoformat(),
               "cancellable": o.status in CANCELLABLE}
        if with_address:
            out["address"] = json.loads(o.address)
        return out

    def place_shop_order(self, actor: Actor, items: list[dict], address: dict, payment: str,
                         idem_key: str | None = None) -> dict:
        require(actor, "shop.order")
        if payment != "cod":
            raise Invalid("only cash on delivery is available right now")
        if not items or len(items) > MAX_LINES:
            raise Invalid(f"an order holds 1 to {MAX_LINES} products")
        wanted: dict[str, int] = {}
        for it in items:
            wanted[it["product_id"]] = wanted.get(it["product_id"], 0) + int(it["qty"])
        if any(q < 1 or q > MAX_QTY for q in wanted.values()):
            raise Invalid(f"quantity per product must be 1 to {MAX_QTY}")
        request = {"items": sorted(wanted.items()), "address": address, "payment": payment}

        def fn(s: Session) -> dict:
            lines, total = [], 0
            for pid, qty in wanted.items():
                p = s.get(ProductRecord, pid, with_for_update=True)
                if p is None or not p.active:
                    raise NotFound(f"product {pid} is no longer sold")
                if p.stock < qty:
                    raise Conflict(f"only {p.stock} left of {p.title}" if p.stock else f"{p.title} is out of stock")
                p.stock -= qty
                lines.append({"product_id": pid, "title": p.title, "image": image_url(p.images[0]),
                              "qty": qty, "price_paise": p.price_paise})
                total += qty * p.price_paise
            now = self.clock.now()
            o = ShopOrderRecord(order_id=new_id("so"), buyer_id=actor.actor_id, status="PLACED", payment="COD",
                                items=lines, total_paise=total, address=json.dumps(address),
                                history=[{"status": "PLACED", "at": now.isoformat()}], created_at=now, updated_at=now)
            s.add(o)
            s.flush()
            s.info["wrote"] = True
            return self._shop_view(o)

        return self.run(actor, "shop.order", idem_key, request, fn)

    def _own_or_staff(self, s: Session, actor: Actor, order_id: str) -> ShopOrderRecord:
        o = s.get(ShopOrderRecord, order_id)
        if o is None:
            raise NotFound("no such order")
        if actor.role is Role.BUYER and o.buyer_id != actor.actor_id:
            raise NotFound("no such order")  # 404, not 403: the id must not reveal another buyer's order
        if actor.role not in (Role.BUYER, Role.COORDINATOR, Role.ADMIN):
            raise NotFound("no such order")
        return o

    def shop_orders(self, actor: Actor) -> dict:
        """A buyer sees their own orders; cluster staff see every shop order (newest first)."""
        if actor.role is Role.BUYER:
            require(actor, "shop.order")
        else:
            require(actor, "shop.manage")
        with self.tx() as s:
            stmt = select(ShopOrderRecord).order_by(ShopOrderRecord.created_at.desc()).limit(100)
            if actor.role is Role.BUYER:
                stmt = stmt.where(ShopOrderRecord.buyer_id == actor.actor_id)
            staff = actor.role is not Role.BUYER
            return {"items": [self._shop_view(o, with_address=staff) for o in s.execute(stmt).scalars()]}

    def shop_order(self, actor: Actor, order_id: str) -> dict:
        with self.tx() as s:
            return self._shop_view(self._own_or_staff(s, actor, order_id))

    def _move(self, s: Session, o: ShopOrderRecord, status: str) -> dict:
        now = self.clock.now()
        o.status = status
        o.history = [*o.history, {"status": status, "at": now.isoformat()}]
        o.updated_at = now
        s.info["wrote"] = True
        return self._shop_view(o)

    def cancel_shop_order(self, actor: Actor, order_id: str, idem_key: str | None = None) -> dict:
        require(actor, "shop.order")

        def fn(s: Session) -> dict:
            o = self._own_or_staff(s, actor, order_id)
            if o.status not in CANCELLABLE:
                raise Conflict("this order has already shipped and can no longer be cancelled")
            for line in o.items:
                p = s.get(ProductRecord, line["product_id"])
                if p is not None:
                    p.stock += line["qty"]
            return self._move(s, o, "CANCELLED")

        return self.run(actor, "shop.cancel", idem_key, {"order_id": order_id}, fn)

    def advance_shop_order(self, actor: Actor, order_id: str, to: str, idem_key: str | None = None) -> dict:
        """Cluster staff move an order one step along the delivery flow."""
        require(actor, "shop.manage")

        def fn(s: Session) -> dict:
            o = self._own_or_staff(s, actor, order_id)
            if o.status not in FLOW or o.status == FLOW[-1]:
                raise Conflict(f"a {o.status.lower()} order cannot move on")
            nxt = FLOW[FLOW.index(o.status) + 1]
            if to != nxt:
                raise Conflict(f"next step is {nxt}, not {to}")
            return self._move(s, o, nxt)

        return self.run(actor, "shop.advance", idem_key, {"order_id": order_id, "to": to}, fn)
