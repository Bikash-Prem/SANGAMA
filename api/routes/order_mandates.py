"""/v1 order mandates: a maker reads, hears, signs or declines her share of an accepted order.

Roles are enforced in the service (``require`` plus ownership checks), not here. A maker sees only her own
mandates; another maker's id answers 404. Coordinators and admins see them without pay or minimum price.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from api import schemas as sc
from api.auth import Actor
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import Sangama

router = APIRouter(prefix="/v1", tags=["order-mandates"], route_class=FastJSONRoute)


@router.get("/order-mandates", summary="A maker's own order mandates (every version)")
def mine(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.my_order_mandates(a)


@router.get("/order-mandates/{mandate_id}", summary="One order mandate: the maker's own full view, or staff view without money")
def one(mandate_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.order_mandate(a, mandate_id)


@router.get("/order-mandates/{mandate_id}/check", summary="Run the guard for mandates now (changes nothing)")
def check(mandate_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.check_order_mandate(a, mandate_id)


@router.get("/order-mandates/{mandate_id}/verify", summary="Recompute the hash and check the signature")
def verify(mandate_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.verify_order_mandate(a, mandate_id)


@router.get("/order-mandates/{mandate_id}/pdf", summary="The agreement as a PDF (maker: full; staff: without money)")
def pdf(mandate_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    body = s.order_mandate_pdf(a, mandate_id)
    return Response(body, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="agreement-{mandate_id}.pdf"', "Cache-Control": "no-store"})


@router.post("/order-mandates/{mandate_id}/read-back", summary="The terms as fixed-template text to read aloud")
def read_back(mandate_id: str, body: sc.ReadBack, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.read_back(a, mandate_id, body.lang)


@router.post("/order-mandates/{mandate_id}/sign", summary="Sign with the code from the read-back (demo signature)")
def sign(mandate_id: str, body: sc.SignMandate, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.sign_order_mandate(a, mandate_id, body.code, idem_key=k)


@router.post("/order-mandates/{mandate_id}/decline", summary="Decline, with a reason from the list")
def decline(mandate_id: str, body: sc.DeclineMandate, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.decline_order_mandate(a, mandate_id, body.reason, idem_key=k)


@router.post("/order-mandates/{mandate_id}/question", summary="Ask the coordinator a question")
def question(mandate_id: str, body: sc.MandateQuestion, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.ask_order_mandate_question(a, mandate_id, body.text, idem_key=k)


@router.post("/order-mandates/{mandate_id}/withdraw", summary="Withdraw from a signed share; the order re-plans")
def withdraw(mandate_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.withdraw_order_mandate(a, mandate_id, idem_key=k)


@router.get("/orders/{order_id}/order-mandates", summary="Coordinator or admin: all versions. Buyer: counts and dates only")
def of_order(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.order_mandates_of_order(a, order_id)


@router.post("/orders/{order_id}/order-mandates/issue", summary="Coordinator: send a maker's mandate again")
def issue(order_id: str, body: sc.IssueMandate, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.issue_order_mandate(a, order_id, body.maker_id, idem_key=k)
