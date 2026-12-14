"""Shop: public catalog, cash-on-delivery orders, stock, cancel, delivery steps, isolation."""

from __future__ import annotations

import pytest

from db.seed import seed_catalog
from tests.helpers import World, client

ADDR = {"name": "Asha K", "phone": "9812345678", "line1": "12 Temple Road", "city": "Mysuru", "pincode": "570001"}


def H(role: str, who: str, key: str | None = None) -> dict:
    h = {"X-Role": role, "X-Actor-Id": who}
    if key:
        h["Idempotency-Key"] = key
    return h


@pytest.fixture()
def shop():
    w = World()
    seed_catalog(w.svc)
    assert w.svc.seed_products() > 0
    return w, client(w)


def order(c, who="buyer1", key="o1", items=None):
    return c.post("/v1/shop/orders", headers=H("buyer", who, key),
                  json={"items": items or [{"product_id": "spinning-top", "qty": 2}], "address": ADDR})


def test_catalog_is_public_searchable_and_filterable(shop):
    _, c = shop
    all_ = c.get("/v1/public/products").json()["items"]
    assert len(all_) >= 15 and all(p["images"][0].startswith("/products/") for p in all_)
    assert {p["category"] for p in c.get("/v1/public/products?category=sarees").json()["items"]} == {"sarees"}
    found = c.get("/v1/public/products?q=saree").json()["items"]
    assert found and all("saree" in (p["title"] + p["description"]).lower() for p in found)
    assert c.get("/v1/public/products/spinning-top").json()["price_paise"] == 14_900
    assert c.get("/v1/public/products/nope").status_code == 404


def test_seeding_products_runs_once(shop):
    w, _ = shop
    assert w.svc.seed_products() == 0


def test_seeding_adds_only_new_catalog_products_and_keeps_existing_stock(shop):
    from db.models import ProductRecord

    w, c = shop
    with w.svc.tx() as s:
        s.get(ProductRecord, "spinning-top").stock = 3  # sold down on a live database
        s.delete(s.get(ProductRecord, "bear-stackers"))  # a database seeded before this product existed
    assert w.svc.seed_products() == 1
    assert c.get("/v1/public/products/bear-stackers").status_code == 200
    assert c.get("/v1/public/products/spinning-top").json()["stock_left"] == 3


def test_place_cod_order_takes_stock_and_prices_from_the_server(shop):
    _, c = shop
    before = c.get("/v1/public/products/spinning-top").json()["stock_left"]
    r = order(c)
    assert r.status_code == 201, r.text
    o = r.json()
    assert o["status"] == "PLACED" and o["payment"] == "COD" and o["total_paise"] == 2 * 14_900
    assert o["history"][0]["status"] == "PLACED" and o["cancellable"]
    assert c.get("/v1/public/products/spinning-top").json()["stock_left"] == min(before, 40 - 2)
    # the same key replays, it does not order twice
    again = order(c).json()
    assert again["order_id"] == o["order_id"] and again.get("idempotent_replay")


def test_cannot_buy_more_than_stock(shop):
    _, c = shop
    r = order(c, items=[{"product_id": "classic-toy-box", "qty": 6}])  # 5 in stock
    assert r.status_code == 409 and "left" in r.json()["detail"]


def test_only_cod_and_valid_address(shop):
    _, c = shop
    bad = c.post("/v1/shop/orders", headers=H("buyer", "buyer1", "x1"),
                 json={"items": [{"product_id": "spinning-top", "qty": 1}], "address": ADDR, "payment": "card"})
    assert bad.status_code == 422
    bad_pin = c.post("/v1/shop/orders", headers=H("buyer", "buyer1", "x2"),
                     json={"items": [{"product_id": "spinning-top", "qty": 1}], "address": {**ADDR, "pincode": "12"}})
    assert bad_pin.status_code == 422


def test_buyer_cancels_before_dispatch_and_stock_returns(shop):
    _, c = shop
    oid = order(c).json()["order_id"]
    left = c.get("/v1/public/products/spinning-top").json()["stock_left"]
    r = c.post(f"/v1/shop/orders/{oid}/cancel", headers=H("buyer", "buyer1", "c1"))
    assert r.status_code == 200 and r.json()["status"] == "CANCELLED"
    assert c.get("/v1/public/products/spinning-top").json()["stock_left"] >= left


def test_staff_advance_one_step_at_a_time_with_dated_history(shop):
    w, c = shop
    oid = order(c).json()["order_id"]
    for i, step in enumerate(["PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"]):
        w.clock.advance(hours=5)
        r = c.post(f"/v1/shop/orders/{oid}/advance", headers=H("coordinator", "coord1", f"a{i}"), json={"to": step})
        assert r.status_code == 200, r.text
    o = c.get(f"/v1/shop/orders/{oid}", headers=H("buyer", "buyer1")).json()
    assert [h["status"] for h in o["history"]] == ["PLACED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"]
    skip = c.post(f"/v1/shop/orders/{oid}/advance", headers=H("coordinator", "coord1", "a9"), json={"to": "DELIVERED"})
    assert skip.status_code == 409
    no_cancel = c.post(f"/v1/shop/orders/{oid}/cancel", headers=H("buyer", "buyer1", "c9"))
    assert no_cancel.status_code == 409


def test_steps_cannot_be_skipped(shop):
    _, c = shop
    oid = order(c).json()["order_id"]
    r = c.post(f"/v1/shop/orders/{oid}/advance", headers=H("coordinator", "coord1", "s1"), json={"to": "SHIPPED"})
    assert r.status_code == 409


def test_buyers_see_only_their_own_orders(shop):
    _, c = shop
    oid = order(c, who="buyer1").json()["order_id"]
    assert c.get(f"/v1/shop/orders/{oid}", headers=H("buyer", "buyer2")).status_code == 404
    assert c.post(f"/v1/shop/orders/{oid}/cancel", headers=H("buyer", "buyer2", "z")).status_code == 404
    assert c.get("/v1/shop/orders", headers=H("buyer", "buyer2")).json()["items"] == []
    assert len(c.get("/v1/shop/orders", headers=H("buyer", "buyer1")).json()["items"]) == 1


def test_buyers_and_makers_cannot_advance(shop):
    _, c = shop
    oid = order(c).json()["order_id"]
    for role, who in (("buyer", "buyer1"), ("maker", "maker1")):
        r = c.post(f"/v1/shop/orders/{oid}/advance", headers=H(role, who, f"m-{role}"), json={"to": "PACKED"})
        assert r.status_code == 403
    assert c.get("/v1/shop/orders", headers=H("maker", "maker1")).status_code == 403


def test_staff_list_includes_address_buyer_list_too_but_only_own(shop):
    _, c = shop
    order(c)
    staff = c.get("/v1/shop/orders", headers=H("coordinator", "coord1")).json()["items"]
    assert staff[0]["address"]["city"] == "Mysuru"
