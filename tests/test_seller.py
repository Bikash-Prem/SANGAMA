"""Seller side of the shop: makers list products with photos, set price and stock, see their orders."""

from __future__ import annotations

import pytest

from api.auth import Actor, Role
from services.demo_scenario import seed_world
from tests.helpers import World, client

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 200
ADDR = {"name": "Asha K", "phone": "9812345678", "line1": "12 Temple Road", "city": "Mysuru", "pincode": "570001"}


def H(role: str, who: str, key: str | None = None) -> dict:
    h = {"X-Role": role, "X-Actor-Id": who}
    if key:
        h["Idempotency-Key"] = key
    return h


@pytest.fixture()
def world():
    w = World()
    seed_world(w.svc, makers=2)
    return w, client(w)


def photo(c, who="maker1") -> str:
    r = c.post("/v1/seller/photos", content=JPEG, headers={**H("maker", who), "Content-Type": "image/jpeg"})
    assert r.status_code == 201, r.text
    return r.json()["photo_id"]


def listing(c, who="maker1", key="p1", **over):
    body = {"title": "Lacquered spinning top", "category": "toys", "price_paise": 25_000, "mrp_paise": 30_000,
            "stock": 5, "description": "Hand-turned top.", "highlights": ["Turned wood"],
            "photo_ids": [photo(c, who)], **over}
    return c.post("/v1/seller/products", json=body, headers=H("maker", who, key))


def test_maker_lists_a_product_that_buyers_can_find_and_buy(world):
    w, c = world
    r = listing(c)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["seller_id"] == "maker1" and p["cluster_id"] == "channapatna" and p["stock"] == 5
    assert p["images"][0].startswith("/v1/public/product-photos/ph_")
    img = c.get(p["images"][0])
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg" and img.content == JPEG
    shop = c.get("/v1/public/products?q=spinning").json()["items"]
    assert p["product_id"] in {x["product_id"] for x in shop}
    o = c.post("/v1/shop/orders", headers=H("buyer", "b1", "o1"),
               json={"items": [{"product_id": p["product_id"], "qty": 2}], "address": ADDR})
    assert o.status_code == 201, o.text
    mine = c.get("/v1/seller/orders", headers=H("maker", "maker1")).json()["items"]
    assert len(mine) == 1 and mine[0]["items"][0]["qty"] == 2 and mine[0]["total_paise"] == 50_000
    assert "address" not in mine[0]  # staff ship; the maker only sees what to get ready
    assert c.get("/v1/seller/orders", headers=H("maker", "maker2")).json()["items"] == []
    stock = c.get("/v1/seller/products", headers=H("maker", "maker1")).json()["items"][0]["stock"]
    assert stock == 3


def test_listing_replays_on_the_same_idempotency_key(world):
    _, c = world
    ph = photo(c)
    body = {"title": "Rattle", "category": "toys", "price_paise": 10_000, "stock": 1, "photo_ids": [ph]}
    a = c.post("/v1/seller/products", json=body, headers=H("maker", "maker1", "same"))
    b = c.post("/v1/seller/products", json=body, headers=H("maker", "maker1", "same"))
    assert a.json()["product_id"] == b.json()["product_id"]
    assert len(c.get("/v1/seller/products", headers=H("maker", "maker1")).json()["items"]) == 1


def test_seller_edits_price_stock_and_hides_a_product(world):
    _, c = world
    pid = listing(c).json()["product_id"]
    r = c.patch(f"/v1/seller/products/{pid}", json={"price_paise": 20_000, "stock": 9},
                headers=H("maker", "maker1", "e1"))
    assert r.status_code == 200 and r.json()["price_paise"] == 20_000 and r.json()["stock"] == 9
    r = c.patch(f"/v1/seller/products/{pid}", json={"active": False}, headers=H("maker", "maker1", "e2"))
    assert r.json()["active"] is False
    assert c.get(f"/v1/public/products/{pid}").status_code == 404  # hidden from the shop
    assert len(c.get("/v1/seller/products", headers=H("maker", "maker1")).json()["items"]) == 1  # still hers


def test_other_makers_and_buyers_cannot_touch_a_listing(world):
    _, c = world
    pid = listing(c).json()["product_id"]
    r = c.patch(f"/v1/seller/products/{pid}", json={"stock": 0}, headers=H("maker", "maker2", "x"))
    assert r.status_code == 404
    assert c.get("/v1/seller/products", headers=H("buyer", "b1")).status_code == 403
    assert c.post("/v1/seller/photos", content=JPEG, headers=H("buyer", "b1")).status_code == 403


def test_coordinator_lists_for_a_maker_of_their_cluster_only(world):
    w, c = world
    ph = photo(c)
    body = {"title": "Toy cart", "category": "toys", "price_paise": 40_000, "stock": 2, "photo_ids": [ph],
            "seller_id": "maker2"}
    coord = Actor(Role.COORDINATOR, "coord1", "channapatna")
    p = w.svc.create_product(coord, body)
    assert p["seller_id"] == "maker2" and p["cluster_id"] == "channapatna"
    other = Actor(Role.COORDINATOR, "coord9", "ilkal")
    from api.auth import Forbidden

    with pytest.raises(Forbidden):
        w.svc.create_product(other, body)
    assert all(x["cluster_id"] == "ilkal" for x in w.svc.seller_products(other)["items"])


@pytest.mark.parametrize("bad", [b"GIF89a....", b"<svg onload=alert(1)>", b""])
def test_only_real_jpeg_png_webp_photos_are_accepted(world, bad):
    _, c = world
    r = c.post("/v1/seller/photos", content=bad, headers={**H("maker", "maker1"), "Content-Type": "image/jpeg"})
    assert r.status_code == 422


def test_photo_size_limit_and_listing_rules(world):
    _, c = world
    big = b"\xff\xd8\xff" + b"\x00" * 2_000_001
    assert c.post("/v1/seller/photos", content=big, headers=H("maker", "maker1")).status_code == 422
    assert listing(c, key="m", mrp_paise=10_000).status_code == 422  # M.R.P. below the price
    assert listing(c, key="ph", photo_ids=["ph_missing00000"]).status_code == 422
    assert listing(c, key="cat", category="weapons").status_code == 422
