"""/v1 read routes for the web portals: maker earnings and helpline, buyer-safe order views."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from api.auth import Actor
from api.deps import actor, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(prefix="/v1", tags=["portal"], route_class=FastJSONRoute)


@router.get("/makers/{maker_id}/earnings", summary="Her pay: settled (paid) and approved-not-settled (pending), paise")
def earnings(maker_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.maker_earnings(a, maker_id)


@router.get("/makers/{maker_id}/contact", summary="Her cluster coordinator's helpline")
def contact(maker_id: str, request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.maker_contact(a, maker_id, request.app.state.settings.cluster_helplines)


@router.get("/orders/{order_id}/passport", summary="The order's craft passport link, once issued")
def passport_ref(order_id: str, request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.order_passport_ref(a, order_id, request.app.state.settings.public_base_url)


@router.get("/orders/{order_id}/makers", summary="Makers who consented to be named (first name, initials, village)")
def order_makers(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.order_makers_public(a, order_id)
