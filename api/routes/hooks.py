"""/v1/webhooks/{source}: signed, timestamped, replay-protected inbound events.

Handlers are registered per source on ``app.state.webhook_handlers`` and run in
the same transaction as the nonce claim, so each provider event takes effect once.
"""

from __future__ import annotations

import json
from collections.abc import Callable

from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from api.fastjson import FastJSONRoute
from api.observability import current_trace_id
from api.problems import problem
from api.webhooks import WebhookRejected, claim_nonce, verify
from db import eventstore

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"], route_class=FastJSONRoute)
SOURCES = ("telephony", "whatsapp", "payments")


def payments_handler(svc, s: Session, payload: dict) -> dict:
    """Aggregator status callbacks are recorded on the order's stream (no state change)."""
    order_id = str(payload.get("order_id", ""))[:64]
    if not order_id:
        return {"ignored": "no order_id"}
    svc.order(s, order_id)  # 404 if unknown
    eventstore.append(s, f"order:{order_id}", "PAYMENT_STATUS",
                      {"ref": str(payload.get("ref", ""))[:80], "status": str(payload.get("status", ""))[:20],
                       "amount_paise": int(payload.get("amount_paise", 0))},
                      "system:payments-webhook", svc.clock.now(), current_trace_id())
    return {"recorded": True}


def default_handlers() -> dict[str, Callable]:
    return {"payments": payments_handler}


@router.post("/{source}")
async def receive(source: str, request: Request):
    if source not in SOURCES:
        return problem(404, "Not found", "unknown webhook source", "not_found", request)
    body = await request.body()
    secret = request.app.state.settings.webhook_secrets.get(source, b"")
    try:
        event_id = verify(secret, {k.lower(): v for k, v in request.headers.items()}, body)
    except WebhookRejected as exc:
        return problem(exc.status, "Webhook rejected", exc.reason, "webhook_rejected", request)
    try:
        payload = json.loads(body or b"{}")
    except ValueError:
        return problem(400, "Bad payload", "body must be JSON", "bad_request", request)
    svc = request.app.state.svc
    handler = request.app.state.webhook_handlers.get(source)

    from starlette.concurrency import run_in_threadpool

    def work() -> dict:
        with svc.tx() as s:
            if not claim_nonce(s, source, event_id):
                return {"duplicate": True, "event_id": event_id}
            result = handler(svc, s, payload) if handler else {"accepted": True}
            return {"event_id": event_id, **result}

    return await run_in_threadpool(work)
