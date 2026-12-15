"""/v1 shop: public product catalog, cash-on-delivery orders, fulfilment steps for cluster staff."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response

from api import schemas as sc
from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(tags=["shop"], route_class=FastJSONRoute)


@router.get("/v1/public/products", summary="Shop catalog (no sign-in)")
def products(request: Request, response: Response, q: str = Query("", max_length=80),
             category: str = Query("", max_length=40, pattern=r"^[a-z]*$"),
             sort: str = Query("", pattern=r"^(rating)?$")):
    response.headers["Cache-Control"] = "public, max-age=30"
    return request.app.state.svc.products(q.strip(), category, sort)


@router.get("/v1/public/products/{product_id}", summary="One product (no sign-in)")
def product(product_id: str, request: Request, response: Response):
    response.headers["Cache-Control"] = "public, max-age=30"
    return request.app.state.svc.product(product_id)


@router.post("/v1/shop/orders", status_code=201, summary="Place a cash-on-delivery order")
def place(body: sc.ShopOrder, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.place_shop_order(a, [i.model_dump() for i in body.items], body.address.model_dump(), body.payment,
                              idem_key=k)


@router.get("/v1/shop/orders", summary="Your shop orders (staff: all shop orders)")
def my_orders(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.shop_orders(a)


@router.get("/v1/shop/orders/{order_id}")
def one(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.shop_order(a, order_id)


@router.post("/v1/shop/orders/{order_id}/cancel", summary="Cancel before it ships")
def cancel(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.cancel_shop_order(a, order_id, idem_key=k)


@router.post("/v1/shop/orders/{order_id}/advance", summary="Cluster staff: next delivery step")
def advance(order_id: str, body: sc.ShopAdvance, a: Actor = Depends(actor), k: str = Depends(idem),
            s: Sangama = Depends(svc)):
    return s.advance_shop_order(a, order_id, body.to, idem_key=k)
