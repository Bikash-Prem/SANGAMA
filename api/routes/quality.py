"""/v1 quality gate: photo upload (raw JPEG/PNG body) and the review queue."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from api.auth import Actor
from api.deps import actor, svc
from api.fastjson import FastJSONRoute
from quality.service import review_queue, submit_photo
from services import Sangama

router = APIRouter(prefix="/v1", tags=["quality"], route_class=FastJSONRoute)


@router.post("/orders/{order_id}/makers/{maker_id}/photos", status_code=202,
             summary="Upload one photo: reference piece on the left, new piece on the right")
async def upload(order_id: str, maker_id: str, request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    from starlette.concurrency import run_in_threadpool

    data = await request.body()
    r = await run_in_threadpool(submit_photo, s, s.adapters.storage, a, order_id, maker_id, data)
    request.app.state.queue.enqueue(r["task"]["name"], r["task"]["payload"])  # analysed in the background
    return {"check_id": r["check_id"], "status": "QUEUED"}


@router.get("/quality/queue", summary="Coordinator review queue (flags are hints, not verdicts)")
def queue(order_id: str | None = None, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return {"items": review_queue(s, a, order_id)}
