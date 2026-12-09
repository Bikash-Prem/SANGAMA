"""/v1/dev: demo runner and mock OTP outbox. SYNTHETIC DATA ONLY.

Mounted by api/app.py only when ``settings.env in ("dev", "test")`` AND ``dev_header_auth`` is on;
in any other deployment these paths do not exist (404). The demo steps run the same code as
scripts/demo.py (services/demo_scenario.py), against this API in-process over HTTP.
"""

from __future__ import annotations

import re
import threading

from fastapi import APIRouter, Depends, Query, Request
from starlette.concurrency import run_in_threadpool

from api.auth import Actor, require
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from services import NotFound, Sangama

router = APIRouter(prefix="/v1/dev", tags=["dev"], route_class=FastJSONRoute)
_lock = threading.Lock()  # one demo action at a time


def enabled(cfg) -> bool:
    return cfg.env in ("dev", "test") and cfg.dev_header_auth


class DemoRunner:
    """Per-app demo state: the scenario (order id, board...) and replies by idempotency key."""

    def __init__(self, app) -> None:
        from fastapi.testclient import TestClient

        from services.demo_scenario import DemoScenario

        cfg = app.state.settings
        # Not used as a context manager: that would run the app's lifespan (and dispose the pool).
        client = TestClient(app, base_url="http://sangama-demo.local", raise_server_exceptions=False)
        self.scenario = DemoScenario(client, cfg.webhook_secrets.get("telephony", b""),
                                     photo_wait_s=0.0 if cfg.env == "test" else 1.0)
        self.replies: dict[str, dict] = {}


def _runner(request: Request, fresh: bool = False) -> DemoRunner:
    r = getattr(request.app.state, "demo_runner", None)
    if r is None or fresh:
        r = DemoRunner(request.app)
        request.app.state.demo_runner = r
    return r


@router.post("/demo/reset", summary="Wipe the in-memory database and re-seed the synthetic demo world")
def demo_reset(request: Request, makers: int = Query(4, ge=1, le=20), a: Actor = Depends(actor),
               k: str = Depends(idem), s: Sangama = Depends(svc)):
    require(a, "dev.demo")
    from services.demo_scenario import seed_world, wipe_in_memory

    with _lock:
        prev = getattr(request.app.state, "demo_runner", None)
        if prev is not None and k in prev.replies:
            return {**prev.replies[k], "idempotent_replay": True}
        wipe_in_memory(s)
        seeded = seed_world(s, makers, buyer=True)
        out = {"seeded": seeded, "synthetic": True}
        _runner(request, fresh=True).replies[k] = out
        return out


@router.post("/demo/step/{name}", summary="Run one named step of the demo story (same code as scripts/demo.py)")
async def demo_step(name: str, request: Request, a: Actor = Depends(actor), k: str = Depends(idem)):
    require(a, "dev.demo")
    from services.demo_scenario import STEPS, run_step

    if name not in STEPS:
        raise NotFound(f"unknown demo step {name!r}; steps: {', '.join(STEPS)}")
    runner = _runner(request)

    def work() -> dict:
        with _lock:
            if k in runner.replies:
                return {**runner.replies[k], "idempotent_replay": True}
            out = run_step(runner.scenario, name)
            runner.replies[k] = out
            return out

    # A worker thread: the step calls back into this same app over in-process HTTP.
    return await run_in_threadpool(work)


@router.get("/otp-outbox", summary="The last mock SMS one-time code sent to a phone (dev sign-in)")
def otp_outbox(phone: str = Query(..., min_length=3, max_length=254), s: Sangama = Depends(svc)):
    from services.identity import _normalise_login

    norm, _ = _normalise_login(phone)
    last = getattr(s.sms, "last_to", None)
    text = last(norm) if callable(last) else None
    m = re.search(r"\b(\d{6})\b", text or "")
    if not m:
        raise NotFound("no code has been sent to this number")
    masked = norm[:3] + "*****" + norm[-3:] if len(norm) > 6 else norm
    return {"phone_masked": masked, "code": m.group(1), "message": text, "synthetic": True}
