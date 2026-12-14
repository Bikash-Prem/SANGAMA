"""Selling in the shop: makers (and cluster staff for them) list products, set price and stock,
upload photos and see the shop orders for what they sell.

Who may touch a product:
    maker        products she sells (seller_id is her maker id); new ones go to her cluster
    coordinator  products of her cluster (her own listings or a maker's, e.g. for a maker without a phone)
    admin        every product

Photos are stored in the database (product_photos): a free host's disk is wiped on every restart.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, Forbidden, Role, require
from db.models import ClusterRecord, MakerRecord, ProductPhotoRecord, ProductRecord, ShopOrderRecord
from services.base import ServiceBase, new_id
from services.errors import Invalid, NotFound

CATEGORIES = ("toys", "decor", "sarees")
MAX_PHOTO_BYTES = 2_000_000
MAX_PHOTOS = 6
_MAGIC = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"))


def sniff_photo(data: bytes) -> str:
    """The real type from the first bytes (the client's Content-Type is not trusted)."""
    for magic, ctype in _MAGIC:
        if data.startswith(magic):
            return ctype
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    raise Invalid("upload a JPEG, PNG or WebP photo")


def _seller_view(p: ProductRecord) -> dict:
    from services.shop import _product_view

    return {**_product_view(p), "stock": p.stock, "active": p.active, "seller_id": p.seller_id,
            "photo_ids": list(p.images)}


class SellerMixin(ServiceBase):
    # ------------------------------------------------------------------ photos
    def upload_product_photo(self, actor: Actor, data: bytes) -> dict:
        require(actor, "shop.sell")
        if not data:
            raise Invalid("the photo is empty")
        if len(data) > MAX_PHOTO_BYTES:
            raise Invalid("the photo is larger than 2 MB")
        ctype = sniff_photo(data)
        with self.tx() as s:
            pid = new_id("ph")
            s.add(ProductPhotoRecord(photo_id=pid, owner=actor.label, content_type=ctype, data=data,
                                     created_at=self.clock.now()))
            s.info["wrote"] = True
        from services.shop import image_url

        return {"photo_id": pid, "url": image_url(pid)}

    def product_photo(self, photo_id: str) -> tuple[bytes, str]:
        with self.tx() as s:
            ph = s.get(ProductPhotoRecord, photo_id)
            if ph is None:
                raise NotFound("no such photo")
            return ph.data, ph.content_type

    # ------------------------------------------------------------------ listings
    def _maker(self, s: Session, maker_id: str) -> MakerRecord:
        m = s.get(MakerRecord, maker_id)
        if m is None or m.erased_at:
            raise NotFound("no such maker")
        return m

    def _may_edit(self, s: Session, actor: Actor, p: ProductRecord) -> None:
        if actor.role is Role.ADMIN:
            return
        if actor.role is Role.COORDINATOR and (not actor.cluster or p.cluster_id == actor.cluster):
            return
        if actor.role is Role.MAKER and p.seller_id == actor.actor_id:
            return
        raise NotFound("no such product")  # not 403: ids must not reveal other sellers' listings

    def _check_photos(self, s: Session, photo_ids: list[str]) -> list[str]:
        if not 1 <= len(photo_ids) <= MAX_PHOTOS:
            raise Invalid(f"add 1 to {MAX_PHOTOS} photos")
        for ph in photo_ids:
            if not ph.startswith("ph_"):
                continue  # a starting-catalog photo already in the app
            if s.get(ProductPhotoRecord, ph) is None:
                raise Invalid("a photo was not uploaded; add it again")
        return photo_ids

    def seller_products(self, actor: Actor) -> dict:
        require(actor, "shop.sell")
        with self.tx() as s:
            stmt = select(ProductRecord)
            if actor.role is Role.MAKER:
                stmt = stmt.where(ProductRecord.seller_id == actor.actor_id)
            elif actor.role is Role.COORDINATOR and actor.cluster:
                stmt = stmt.where(ProductRecord.cluster_id == actor.cluster)
            rows = s.execute(stmt.order_by(ProductRecord.created_at.desc(), ProductRecord.product_id)).scalars()
            return {"items": [_seller_view(p) for p in rows]}

    def create_product(self, actor: Actor, body: dict, idem_key: str | None = None) -> dict:
        require(actor, "shop.sell")
        if body["category"] not in CATEGORIES:
            raise Invalid(f"category must be one of {', '.join(CATEGORIES)}")
        if body.get("mrp_paise") is not None and body["mrp_paise"] < body["price_paise"]:
            raise Invalid("M.R.P. cannot be lower than the price")

        def fn(s: Session) -> dict:
            seller_id = body.get("seller_id")
            if actor.role is Role.MAKER:
                seller_id = actor.actor_id
                cluster_id = self._maker(s, actor.actor_id).cluster
            elif seller_id:
                cluster_id = self._maker(s, seller_id).cluster
                if actor.role is Role.COORDINATOR and actor.cluster and cluster_id != actor.cluster:
                    raise Forbidden("a coordinator lists products only for makers of her cluster")
            elif actor.role is Role.COORDINATOR and actor.cluster:
                cluster_id = actor.cluster
            else:
                cluster_id = body.get("cluster_id") or ""
            cluster = s.get(ClusterRecord, cluster_id)
            if cluster is None:
                raise Invalid("choose the cluster this product comes from")
            p = ProductRecord(product_id=new_id("pr"), title=body["title"].strip(), category=body["category"],
                              craft_id=cluster.craft_id, cluster_id=cluster.cluster_id,
                              price_paise=body["price_paise"], mrp_paise=body.get("mrp_paise"),
                              images=self._check_photos(s, body["photo_ids"]),
                              description=body.get("description", "").strip(),
                              highlights=[h.strip() for h in body.get("highlights", []) if h.strip()],
                              stock=body["stock"], active=True, created_at=self.clock.now(), seller_id=seller_id)
            s.add(p)
            s.flush()
            s.info["wrote"] = True
            return _seller_view(p)

        return self.run(actor, "shop.sell.create", idem_key, body, fn)

    def update_product(self, actor: Actor, product_id: str, changes: dict, idem_key: str | None = None) -> dict:
        require(actor, "shop.sell")
        if "category" in changes and changes["category"] not in CATEGORIES:
            raise Invalid(f"category must be one of {', '.join(CATEGORIES)}")

        def fn(s: Session) -> dict:
            p = s.get(ProductRecord, product_id, with_for_update=True)
            if p is None:
                raise NotFound("no such product")
            self._may_edit(s, actor, p)
            for k in ("title", "description"):
                if k in changes:
                    setattr(p, k, changes[k].strip())
            for k in ("category", "price_paise", "stock", "active"):
                if k in changes:
                    setattr(p, k, changes[k])
            if "mrp_paise" in changes:
                p.mrp_paise = changes["mrp_paise"]
            if "highlights" in changes:
                p.highlights = [h.strip() for h in changes["highlights"] if h.strip()]
            if "photo_ids" in changes:
                p.images = self._check_photos(s, changes["photo_ids"])
            if p.mrp_paise is not None and p.mrp_paise < p.price_paise:
                raise Invalid("M.R.P. cannot be lower than the price")
            s.info["wrote"] = True
            return _seller_view(p)

        return self.run(actor, "shop.sell.update", idem_key, {"product_id": product_id, **changes}, fn)

    # ------------------------------------------------------------------ orders for my products
    def seller_orders(self, actor: Actor) -> dict:
        """Shop orders that contain the seller's products, with only those lines. No buyer address:
        cluster staff pack and ship (/coordinator/shop); the maker sees what to get ready."""
        require(actor, "shop.sell")
        with self.tx() as s:
            mine = select(ProductRecord.product_id)
            if actor.role is Role.MAKER:
                mine = mine.where(ProductRecord.seller_id == actor.actor_id)
            elif actor.role is Role.COORDINATOR and actor.cluster:
                mine = mine.where(ProductRecord.cluster_id == actor.cluster)
            ids = set(s.execute(mine).scalars())
            out = []
            rows = s.execute(select(ShopOrderRecord).order_by(ShopOrderRecord.created_at.desc()).limit(300)).scalars()
            for o in rows:
                lines = [ln for ln in o.items if ln["product_id"] in ids]
                if lines:
                    out.append({"order_id": o.order_id, "status": o.status, "created_at": o.created_at.isoformat(),
                                "items": lines, "total_paise": sum(ln["qty"] * ln["price_paise"] for ln in lines)})
            return {"items": out[:100]}
