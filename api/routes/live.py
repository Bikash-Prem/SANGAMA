"""Live updates beyond the SSE routes in orders.py.

* ``WS /v1/ws/orders/{id}`` and ``WS /v1/ws/board``: WebSocket fallback for networks that break
  SSE. Same authorisation as the SSE routes; each message is the same event JSON
  ``{order_id, type, state, version}``.
* ``GET /v1/public/clusters``, ``GET /v1/public/capacity`` and ``GET /v1/stream/public``: the landing
  page. No sign-in; rate-limited per IP by the global middleware; aggregates only; village counts
  are k-anonymous (k = core.signals.K_ANON); ``synthetic`` is true on dev/test deployments.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json

from fastapi import APIRouter, Header, Query, Request, Response, WebSocket
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from api.auth import Forbidden, Role, require
from api.deps import etag_response, ws_actor
from api.fastjson import FastJSONRoute
from api.stream import in_scope, public
from services.errors import ServiceError

router = APIRouter(tags=["live"], route_class=FastJSONRoute)

WS_UNAUTHORIZED, WS_FORBIDDEN, WS_NOT_FOUND = 4401, 4403, 4404


async def _pump(websocket: WebSocket, allowed) -> None:
    """Forward broadcaster events until the client goes away."""
    await websocket.accept()
    async with websocket.app.state.broadcaster.listen(allowed) as q:
        recv = asyncio.ensure_future(websocket.receive())
        try:
            while True:
                get = asyncio.ensure_future(q.get())
                done, _ = await asyncio.wait({get, recv}, return_when=asyncio.FIRST_COMPLETED)
                if recv in done:
                    get.cancel()
                    if recv.result().get("type") == "websocket.disconnect":
                        return
                    recv = asyncio.ensure_future(websocket.receive())  # client messages are ignored
                    continue
                await websocket.send_text(json.dumps(public(get.result())))
        finally:
            recv.cancel()
            with contextlib.suppress(BaseException):
                await recv


async def _authorise(websocket: WebSocket, check) -> bool:
    try:
        a = ws_actor(websocket)
        await check(a)
        return True
    except Forbidden as exc:
        from services.identity import AuthError

        await websocket.close(code=WS_UNAUTHORIZED if isinstance(exc, AuthError) else WS_FORBIDDEN)
    except ServiceError:
        await websocket.close(code=WS_NOT_FOUND)
    return False


@router.websocket("/v1/ws/orders/{order_id}")
async def ws_order(websocket: WebSocket, order_id: str):
    s = websocket.app.state.svc

    async def check(a):
        if a.role is Role.BUYER:
            await run_in_threadpool(s.buyer_view, a, order_id)  # 404 unless it is hers
        else:
            await run_in_threadpool(s.order_detail, a, order_id)  # role + cluster scope; 404 otherwise

    if await _authorise(websocket, check):
        await _pump(websocket, lambda e: e.get("order_id") == order_id)


@router.websocket("/v1/ws/board")
async def ws_board(websocket: WebSocket):
    who: list = []

    async def check(a):
        require(a, "order.read_board")
        who.append(a)

    if await _authorise(websocket, check):
        await _pump(websocket, lambda e: in_scope(who[0], e))


# ------------------------------------------------------------------ public landing (no auth)
def _capacity(request: Request) -> dict:
    cfg = request.app.state.settings
    return {**request.app.state.svc.public_capacity(cfg.pilot_cluster), "synthetic": cfg.synthetic_data}


@router.get("/v1/public/clusters", tags=["public"], summary="Clusters and k-anonymous village pins (no sign-in)")
def public_clusters(request: Request, response: Response):
    response.headers["Cache-Control"] = "public, max-age=60"
    return request.app.state.svc.public_clusters()


@router.get("/v1/public/capacity", tags=["public"], summary="Live pilot-cluster capacity aggregate (no sign-in)")
def public_capacity(request: Request, response: Response,
                    if_none_match: str | None = Header(None, include_in_schema=False)):
    # Same numbers for every visitor: a CDN may serve them for 2 s and keep serving the last copy
    # for 10 s while it refetches. Browsers revalidate with the ETag and usually get a 304.
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=2, stale-while-revalidate=10"
    cap = _capacity(request)
    tag = '"' + hashlib.sha256(json.dumps({k: v for k, v in cap.items() if k != "as_of"}, sort_keys=True)
                               .encode()).hexdigest()[:20] + '"'
    if etag_response(response, tag, if_none_match):
        return Response(status_code=304, headers={"ETag": tag, "Cache-Control": response.headers["Cache-Control"]})
    return cap


@router.get("/v1/stream/public", tags=["public"], summary="SSE of capacity snapshots when they change (no sign-in)")
async def stream_public(request: Request, max_events: int | None = Query(None, ge=1, le=1000),
                        recheck_s: float = Query(15.0, ge=0.05, le=60.0)):
    bc = request.app.state.broadcaster

    def strip(snap: dict) -> dict:
        return {k: v for k, v in snap.items() if k != "as_of"}

    async def gen():
        sent = 0
        async with bc.listen(lambda e: True) as q:
            yield "retry: 5000\n\n"
            last = None
            while max_events is None or sent < max_events:
                snap = await run_in_threadpool(_capacity, request)
                if last is None or strip(snap) != strip(last):
                    last = snap
                    sent += 1
                    yield f"event: capacity\ndata: {json.dumps(snap)}\n\n"
                    continue
                try:  # wake on any order event; re-check periodically for new mandates too
                    await asyncio.wait_for(q.get(), timeout=recheck_s)
                except TimeoutError:
                    yield ": keep-alive\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
