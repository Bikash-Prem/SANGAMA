"""/v1 orders: buyer, guarded quoting, maker actions, coordinator board, live streams."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse

from api import schemas as sc
from api.auth import Actor, Role, require
from api.deps import actor, etag_response, idem, svc
from api.fastjson import FastJSONRoute
from api.stream import in_scope
from services import PreconditionFailed, Sangama

router = APIRouter(prefix="/v1", tags=["orders"], route_class=FastJSONRoute)


def _check_if_match(s: Sangama, order_id: str, if_match: str | None) -> None:
    """Optional optimistic concurrency: If-Match must equal the current ETag."""
    if if_match is None:
        return
    with s.tx() as session:
        if s.etag(session, order_id) != if_match.strip():
            raise PreconditionFailed("order changed since you loaded it; reload and try again")


@router.post("/orders", status_code=201)
def request_order(body: sc.RequestOrder, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.request_order(a, body.design_class, body.qty, body.deadline, body.sourcing_days, idem_key=k, notes=body.notes)


@router.get("/orders")
def my_orders(cursor: str | None = Query(None, max_length=200), limit: int = Query(20, ge=1, le=100),
              a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.buyer_orders(a, cursor, limit)


@router.get("/orders/{order_id}")
def buyer_view(order_id: str, response: Response, a: Actor = Depends(actor), s: Sangama = Depends(svc),
               if_none_match: str | None = Header(None)):
    view = s.buyer_view(a, order_id)
    etag = f'W/"{order_id}-{view["version"]}"'
    if etag_response(response, etag, if_none_match):
        return Response(status_code=304, headers={"ETag": etag})
    return view


@router.post("/orders/{order_id}/accept")
def accept(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc),
           if_match: str | None = Header(None)):
    _check_if_match(s, order_id, if_match)
    return s.accept_quote(a, order_id, idem_key=k)


@router.post("/orders/{order_id}/revise")
def revise(order_id: str, body: sc.Revise, a: Actor = Depends(actor), k: str = Depends(idem),
           s: Sangama = Depends(svc)):
    return s.revise_order(a, order_id, body.qty, body.deadline, body.split, idem_key=k)


@router.post("/orders/{order_id}/quote", summary="Propose a price; the guard decides")
def quote(order_id: str, body: sc.Quote, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.quote(a, order_id, body.price_paise, idem_key=k)


@router.post("/orders/{order_id}/makers/{maker_id}/approve")
def approve(order_id: str, maker_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.maker_approve(a, order_id, maker_id, idem_key=k, require_signed=True)


@router.post("/orders/{order_id}/makers/{maker_id}/decline")
def decline(order_id: str, maker_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.maker_decline(a, order_id, maker_id, idem_key=k)


@router.post("/orders/{order_id}/makers/{maker_id}/checkin")
def checkin(order_id: str, maker_id: str, body: sc.Checkin, a: Actor = Depends(actor), k: str = Depends(idem),
            s: Sangama = Depends(svc)):
    return s.checkin(a, order_id, maker_id, body.stages, idem_key=k)


@router.post("/orders/{order_id}/makers/{maker_id}/withdraw")
def withdraw(order_id: str, maker_id: str, a: Actor = Depends(actor), k: str = Depends(idem),
             s: Sangama = Depends(svc)):
    return s.withdraw(a, order_id, maker_id, idem_key=k)


@router.post("/orders/{order_id}/makers/{maker_id}/quality")
def quality(order_id: str, maker_id: str, body: sc.Quality, a: Actor = Depends(actor), k: str = Depends(idem),
            s: Sangama = Depends(svc)):
    return s.qc_result(a, order_id, maker_id, body.result, body.notes, body.check_id, idem_key=k)


@router.post("/orders/{order_id}/start-production")
def start_production(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.start_production(a, order_id, idem_key=k)


@router.post("/orders/{order_id}/replan")
def replan(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.replan(a, order_id, idem_key=k)


@router.post("/orders/{order_id}/start-qc")
def start_qc(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.start_qc(a, order_id, idem_key=k)


@router.post("/orders/{order_id}/adjustments", status_code=201)
def propose_adjustment(order_id: str, body: sc.ProposeAdjustment, a: Actor = Depends(actor), k: str = Depends(idem),
                       s: Sangama = Depends(svc)):
    return s.propose_adjustment(a, order_id, body.maker_id, body.amount_paise, body.reason, idem_key=k)


@router.post("/orders/{order_id}/adjustments/{adj_id}/decision")
def decide_adjustment(order_id: str, adj_id: str, body: sc.DecideAdjustment, a: Actor = Depends(actor),
                      k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.decide_adjustment(a, order_id, adj_id, body.approve, idem_key=k)


@router.post("/orders/{order_id}/settle")
def settle(order_id: str, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.settle(a, order_id, idem_key=k)


@router.get("/board")
def board(state: str | None = Query(None, max_length=16), cursor: str | None = Query(None, max_length=200),
          limit: int = Query(50, ge=1, le=100), a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.board(a, state, cursor, limit)


@router.get("/board/summary", summary="Coordinator dashboard KPIs")
def board_summary(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.board_summary(a)


@router.get("/board/{order_id}")
def board_detail(order_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.order_detail(a, order_id)


# ------------------------------------------------------------------ live streams (SSE)
@router.get("/stream/orders/{order_id}", summary="Live status for one order (buyer or coordinator)")
async def stream_order(order_id: str, request: Request, max_events: int | None = Query(None, ge=1, le=1000),
                       a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    if a.role is Role.BUYER:
        await run_in_threadpool(s.buyer_view, a, order_id)  # 404 unless it is hers
    else:
        await run_in_threadpool(s.order_detail, a, order_id)  # role + cluster scope; 404 otherwise
    gen = request.app.state.broadcaster.subscribe(lambda e: e.get("order_id") == order_id, max_events=max_events)
    return StreamingResponse(gen, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/stream/board", summary="Live order board for coordinators")
async def stream_board(request: Request, max_events: int | None = Query(None, ge=1, le=1000),
                       a: Actor = Depends(actor)):
    require(a, "order.read_board")
    gen = request.app.state.broadcaster.subscribe(lambda e: in_scope(a, e), max_events=max_events)
    return StreamingResponse(gen, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
