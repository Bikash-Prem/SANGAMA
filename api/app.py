"""FastAPI routes: a thin shell over api.service.Sangama.

Run:  uvicorn api.app:app --reload
Env:  SANGAMA_SIGNING_KEY (required outside dev), DATABASE_URL, SANGAMA_DEV_CLOCK=1
"""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from adapters.payments_sandbox import SandboxPayments
from api import schemas as sc
from api.auth import Actor, Forbidden, Role, actor_from_headers
from api.observability import info, new_trace_id, trace_id_var
from api.service import Clock, FakeClock, Sangama, ServiceError
from db.session import make_sessionmaker


def default_service() -> Sangama:
    key = os.environ.get("SANGAMA_SIGNING_KEY", "").encode()
    if not key:
        key = secrets.token_bytes(32)
        info("SANGAMA_SIGNING_KEY not set; using an ephemeral dev key (mandates will not verify after restart)")
    clock: Clock = FakeClock(datetime.now(timezone.utc)) if os.environ.get("SANGAMA_DEV_CLOCK") else Clock()
    return Sangama(make_sessionmaker(), key, SandboxPayments(), clock)


def create_app(service: Sangama | None = None) -> FastAPI:
    svc = service or default_service()
    app = FastAPI(title="SANGAMA", version="0.2.0",
                  description="Signed Capacity Mandates for artisan clusters. Pilot API; sandbox payments only.")
    app.state.svc = svc

    @app.middleware("http")
    async def trace(request: Request, call_next):
        tid = request.headers.get("X-Trace-Id") or new_trace_id()
        token = trace_id_var.set(tid)
        try:
            response = await call_next(request)
        finally:
            trace_id_var.reset(token)
        response.headers["X-Trace-Id"] = tid
        return response

    @app.exception_handler(ServiceError)
    async def service_error(_: Request, exc: ServiceError):
        return JSONResponse({"error": str(exc)}, status_code=exc.status)

    @app.exception_handler(Forbidden)
    async def forbidden(_: Request, exc: Forbidden):
        return JSONResponse({"error": str(exc)}, status_code=403)

    def actor(x_role: str | None = Header(None), x_actor_id: str | None = Header(None)) -> Actor:
        return actor_from_headers(x_role, x_actor_id)

    def idem(idempotency_key: str | None = Header(None)) -> str:
        if not idempotency_key:
            raise HTTPException(400, "Idempotency-Key header is required on every mutating call")
        return idempotency_key

    A = Depends(actor)
    K = Depends(idem)

    @app.get("/health")
    def health():
        return {"ok": True}

    # makers & mandates
    @app.post("/makers")
    def register_maker(body: sc.RegisterMaker, a: Actor = A, k: str = K):
        return svc.register_maker(a, body.maker_id, body.display_name, body.cluster, body.language,
                                  body.consents.model_dump(), idem_key=k)

    @app.post("/mandates/drafts")
    def draft(body: sc.DraftMandate, a: Actor = A, k: str = K):
        return svc.draft_mandate(a, body.maker_id, body.design_class, body.qty, body.ready_by,
                                 body.floor_paise, body.valid_days, idem_key=k)

    @app.post("/mandates/drafts/{draft_id}/confirm")
    def confirm(draft_id: str, body: sc.ConfirmMandate, a: Actor = A, k: str = K):
        return svc.confirm_mandate(a, draft_id, body.digit, body.call_ref, idem_key=k)

    @app.post("/mandates/{mandate_id}/revoke")
    def revoke(mandate_id: str, body: sc.Revoke, a: Actor = A, k: str = K):
        return svc.revoke_mandate(a, mandate_id, body.reason, idem_key=k)

    @app.get("/makers/{maker_id}/mandates")
    def my_mandates(maker_id: str, a: Actor = A):
        return svc.my_mandates(a, maker_id)

    @app.get("/makers/{maker_id}/pending")
    def pending(maker_id: str, a: Actor = A):
        return svc.maker_pending(a, maker_id)

    # buyer
    @app.post("/orders")
    def request_order(body: sc.RequestOrder, a: Actor = A, k: str = K):
        return svc.request_order(a, body.design_class, body.qty, body.deadline, body.sourcing_days, idem_key=k)

    @app.get("/orders/{order_id}")
    def buyer_view(order_id: str, a: Actor = A):
        return svc.buyer_view(a, order_id)

    @app.post("/orders/{order_id}/accept")
    def accept(order_id: str, a: Actor = A, k: str = K):
        return svc.accept_quote(a, order_id, idem_key=k)

    @app.post("/orders/{order_id}/revise")
    def revise(order_id: str, body: sc.Revise, a: Actor = A, k: str = K):
        return svc.revise_order(a, order_id, body.qty, body.deadline, body.split, idem_key=k)

    # quoting
    @app.post("/orders/{order_id}/quote")
    def quote(order_id: str, body: sc.Quote, a: Actor = A, k: str = K):
        return svc.quote(a, order_id, body.price_paise, idem_key=k)

    # maker actions on an order
    @app.post("/orders/{order_id}/makers/{maker_id}/approve")
    def approve(order_id: str, maker_id: str, a: Actor = A, k: str = K):
        return svc.maker_approve(a, order_id, maker_id, idem_key=k)

    @app.post("/orders/{order_id}/makers/{maker_id}/decline")
    def decline(order_id: str, maker_id: str, a: Actor = A, k: str = K):
        return svc.maker_decline(a, order_id, maker_id, idem_key=k)

    @app.post("/orders/{order_id}/makers/{maker_id}/checkin")
    def checkin(order_id: str, maker_id: str, body: sc.Checkin, a: Actor = A, k: str = K):
        return svc.checkin(a, order_id, maker_id, body.stages, idem_key=k)

    @app.post("/orders/{order_id}/makers/{maker_id}/withdraw")
    def withdraw(order_id: str, maker_id: str, a: Actor = A, k: str = K):
        return svc.withdraw(a, order_id, maker_id, idem_key=k)

    @app.post("/orders/{order_id}/makers/{maker_id}/quality")
    def quality(order_id: str, maker_id: str, body: sc.Quality, a: Actor = A, k: str = K):
        return svc.qc_result(a, order_id, maker_id, body.result, body.notes, idem_key=k)

    # coordinator
    @app.post("/orders/{order_id}/start-production")
    def start_production(order_id: str, a: Actor = A, k: str = K):
        return svc.start_production(a, order_id, idem_key=k)

    @app.post("/orders/{order_id}/replan")
    def replan(order_id: str, a: Actor = A, k: str = K):
        return svc.replan(a, order_id, idem_key=k)

    @app.post("/orders/{order_id}/start-qc")
    def start_qc(order_id: str, a: Actor = A, k: str = K):
        return svc.start_qc(a, order_id, idem_key=k)

    @app.post("/orders/{order_id}/adjustments")
    def propose_adjustment(order_id: str, body: sc.ProposeAdjustment, a: Actor = A, k: str = K):
        return svc.propose_adjustment(a, order_id, body.maker_id, body.amount_paise, body.reason, idem_key=k)

    @app.post("/orders/{order_id}/adjustments/{adj_id}/decision")
    def decide_adjustment(order_id: str, adj_id: str, body: sc.DecideAdjustment, a: Actor = A, k: str = K):
        return svc.decide_adjustment(a, order_id, adj_id, body.approve, idem_key=k)

    @app.post("/orders/{order_id}/settle")
    def settle(order_id: str, a: Actor = A, k: str = K):
        return svc.settle(a, order_id, idem_key=k)

    @app.get("/board")
    def board(a: Actor = A):
        return svc.board(a)

    @app.get("/board/{order_id}")
    def board_detail(order_id: str, a: Actor = A):
        return svc.order_detail(a, order_id)

    # jobs, audit, metrics
    @app.post("/jobs/run-due")
    def run_due(a: Actor = A):
        return svc.run_due_jobs(a)

    @app.get("/audit/verify")
    def audit(a: Actor = A):
        return svc.verify_audit(a)

    @app.get("/metrics")
    def metrics(a: Actor = A):
        return svc.metrics_snapshot(a)

    # dev only: move a fake clock forward to demo lapses and check-ins
    @app.post("/dev/clock/advance")
    def advance(body: sc.AdvanceClock, a: Actor = A):
        if a.role is not Role.ADMIN or not isinstance(svc.clock, FakeClock):
            raise HTTPException(404, "not available")
        svc.clock.advance(days=body.days, hours=body.hours)
        return {"now": svc.clock.now().isoformat()}

    return app


app = create_app() if os.environ.get("SANGAMA_NO_DEFAULT_APP") is None else None
