"""/v1/orders/{id}/advance: the SIMULATED (test money) advance. Roles and ownership are enforced in the service."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(tags=["advance"], route_class=FastJSONRoute)


@router.get("/v1/orders/{order_id}/advance", summary="The advance for an order (buyer who owns it; staff of its cluster)")
def advance(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.order_advance(a, order_id)


@router.post("/v1/orders/{order_id}/advance/pay", summary="Pay the advance (test money; no card or bank details)")
def pay(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.pay_advance(a, order_id, idem_key=k)


@router.post("/v1/orders/{order_id}/advance/refund", summary="Take the advance back in full (before approval)")
def refund(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.refund_advance(a, order_id, idem_key=k)
