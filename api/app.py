"""FastAPI application factory.

    uvicorn api.app:app --host 0.0.0.0 --port 8000 --proxy-headers --timeout-graceful-shutdown 20

Config comes from the environment / .env (common/config.py). The database must
already exist and be migrated (``alembic upgrade head``); the app never creates it.
TLS and HTTP/2 terminate at the load balancer / ingress (see infra/).
"""

from __future__ import annotations

import hmac
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from api import metrics_prom, problems
from api.middleware import (
    BodyLimitMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
    TimeoutMiddleware,
    TraceMiddleware,
)
from api.ratelimit import MemoryRateLimiter, RedisRateLimiter
from api.routes import (
    admin,
    advance,
    dev,
    hooks,
    identity,
    live,
    makers,
    order_mandates,
    orders,
    portal,
    radio,
    reviews,
    sell,
    seller,
    shop,
)
from api.stream import Broadcaster
from common import crypto
from common.config import Settings
from common.config import settings as load_settings
from services import Clock, FakeClock, Sangama

API_VERSION = "1.0.0"


def default_service(cfg: Settings) -> Sangama:
    from db.session import make_sessionmaker

    crypto.configure(cfg.field_key, cfg.pii_pepper)
    from adapters.registry import build_adapters

    ad = build_adapters(cfg)
    clock: Clock = FakeClock(Clock().now()) if cfg.dev_clock else Clock()
    from datetime import timedelta

    svc = Sangama(make_sessionmaker(cfg.database_url), cfg.signing_key, ad.payments, clock, sms=ad.sms,
                  jwt_secret=cfg.jwt_secret, access_ttl_s=cfg.access_token_ttl_s,
                  refresh_ttl_s=cfg.refresh_token_ttl_s, quote_ttl=timedelta(seconds=cfg.quote_ttl_s))
    svc.order_mandate_ttl = timedelta(seconds=cfg.order_mandate_ttl_s)
    svc.review_edit_window = timedelta(days=cfg.review_edit_days)
    svc.advance_bps = cfg.advance_bps
    svc.adapters = ad
    return svc


def create_app(service: Sangama | None = None, cfg: Settings | None = None, redis_client=None) -> FastAPI:
    cfg = cfg or load_settings()
    svc = service or default_service(cfg)
    broadcaster = Broadcaster()
    svc.notifier = broadcaster.publish

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        # Graceful shutdown: uvicorn stops accepting, drains in-flight requests, then we close the pool.
        try:
            svc.sm.kw["bind"].dispose()
        except Exception as exc:  # noqa: BLE001 - shutdown must not raise
            from api.observability import info

            info("pool dispose failed on shutdown", error=type(exc).__name__)

    app = FastAPI(
        title="SANGAMA API", version=API_VERSION, lifespan=lifespan,
        description=("Signed Capacity Mandates for artisan clusters. Every offer passes a deterministic guard. "
                     "Payments are sandbox-only in this build; SANGAMA never holds funds."),
        servers=[{"url": cfg.public_base_url}],
        # The API map is for developers: off in staging/prod unless SANGAMA_PUBLIC_DOCS=1.
        **({} if _docs_public(cfg) else {"docs_url": None, "redoc_url": None, "openapi_url": None}),
    )
    app.state.svc, app.state.settings, app.state.broadcaster = svc, cfg, broadcaster
    if getattr(svc, "adapters", None) is None:
        from adapters.registry import build_adapters

        svc.adapters = build_adapters(cfg)  # mocks unless providers are configured
    svc.buyer_phone_signup = cfg.buyer_phone_signup
    from workers.outbox import MemoryBus
    from workers.queue import InProcessQueue
    from workers.tasks import Context, build_tasks

    # Background work never blocks a request. Arq (Redis) replaces this queue in production.
    app.state.queue = InProcessQueue(build_tasks(Context(svc, svc.adapters, MemoryBus())), svc.sm,
                                     sync=cfg.env == "test")
    app.state.webhook_handlers = hooks.default_handlers()
    app.state.oidc = None  # buyer single sign-on: off unless a Google client id is configured
    if cfg.google_client_id:
        from services import OidcVerifier

        app.state.oidc = OidcVerifier(("https://accounts.google.com", "accounts.google.com"), cfg.google_client_id,
                                      jwks_url="https://www.googleapis.com/oauth2/v3/certs")

    limiter = (RedisRateLimiter(redis_client, cfg.rate_limit_per_min) if redis_client is not None
               else MemoryRateLimiter(cfg.rate_limit_per_min))
    per_order = max(10, cfg.rate_limit_per_min // 12)  # 10 a minute at the default of 120
    order_limiter = (RedisRateLimiter(redis_client, per_order) if redis_client is not None
                     else MemoryRateLimiter(per_order))

    def principal(headers) -> str | None:
        auth = headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            try:
                return svc.actor_from_token(auth[7:].strip()).actor_id
            except Exception:  # noqa: BLE001 - invalid tokens are rejected later with 401
                return None
        return headers.get("x-actor-id") if cfg.dev_header_auth else None

    # Order matters: outermost first.
    from brotli_asgi import BrotliMiddleware

    app.add_middleware(RateLimitMiddleware, limiter=limiter, principal=principal, order_limiter=order_limiter)
    # Streams have their own heartbeat; dev demo steps make many in-process calls (dev/test only).
    app.add_middleware(TimeoutMiddleware, timeout_s=cfg.request_timeout_s, exempt=("/v1/stream", "/v1/dev/"))
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(SecurityHeadersMiddleware, hsts=cfg.is_hosted)
    app.add_middleware(CORSMiddleware, allow_origins=list(cfg.cors_origins), allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT"],
                       allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "If-Match",
                                      "If-None-Match", "X-CSRF-Token", "X-Trace-Id", "X-Request-Id"]
                       # Dev header auth only: lets a cross-origin client (the Android app) send them.
                       + (["X-Role", "X-Actor-Id"] if cfg.dev_header_auth else []),
                       expose_headers=["ETag", "X-Trace-Id", "Retry-After", "X-Request-Id"], max_age=600)
    app.add_middleware(BrotliMiddleware, minimum_size=500, gzip_fallback=True)
    app.add_middleware(TraceMiddleware)
    problems.install(app)

    for r in (identity.router, makers.router, orders.router, admin.router, hooks.router, portal.router,
              live.router, shop.router, seller.router, sell.router, order_mandates.router, reviews.router, radio.router, advance.router):
        app.include_router(r)
    if dev.enabled(cfg):  # dev/test with dev sign-in only; the paths do not exist anywhere else
        app.include_router(dev.router)
    for extra in _optional_routers():
        app.include_router(extra)

    @app.get("/v1/meta", tags=["ops"], summary="Public deployment facts the web apps need")
    def meta():
        return {"version": API_VERSION, "env": cfg.env, "dev_sign_in": cfg.dev_header_auth,
                "payments": "sandbox" if cfg.payments_provider == "sandbox" else "test-mode",
                "synthetic_data": cfg.synthetic_data,
                "google_client_id": cfg.google_client_id or None,
                # Fixed sign-in codes for configured test phones: nothing is texted, and the UI says so.
                "test_codes": bool(cfg.demo_logins),
                # How sign-in codes are delivered here: the sign-in page asks for the right thing.
                "sign_in": [c for c, on in (("phone", getattr(svc.sms, "delivers_sms", True)),
                                            ("email", getattr(svc.sms, "delivers_email", False))) if on]}

    @app.get("/healthz", tags=["ops"], summary="Liveness: the process is up")
    def healthz():
        return {"ok": True, "version": API_VERSION}

    @app.get("/readyz", tags=["ops"], summary="Readiness: dependencies reachable")
    def readyz(response: Response):
        checks: dict[str, str] = {}
        try:
            with svc.sm() as s:
                s.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception as exc:  # noqa: BLE001
            checks["database"] = f"error: {type(exc).__name__}"
        if redis_client is not None:
            try:
                redis_client.ping()
                checks["redis"] = "ok"
            except Exception as exc:  # noqa: BLE001
                checks["redis"] = f"error: {type(exc).__name__}"
        ok = all(v == "ok" for v in checks.values())
        response.status_code = 200 if ok else 503
        return {"ok": ok, "checks": checks}

    @app.get("/metrics", tags=["ops"], include_in_schema=False)
    def prometheus(request: Request):
        token = os.environ.get("SANGAMA_METRICS_TOKEN")
        if not token and cfg.is_hosted:
            return Response(status_code=404)  # no scrape token configured: metrics are not exposed
        if token and not hmac.compare_digest(request.headers.get("authorization", ""), f"Bearer {token}"):
            return Response(status_code=401)
        metrics_prom.SSE_SUBSCRIBERS.set(broadcaster.subscribers)
        return Response(metrics_prom.render(), media_type="text/plain; version=0.0.4")

    from api.telemetry import setup_tracing

    setup_tracing(app, cfg)
    return app


def _docs_public(cfg) -> bool:
    return not cfg.is_hosted or os.environ.get("SANGAMA_PUBLIC_DOCS") == "1"


def _optional_routers():
    """Routers from later modules (voice, agents, quality, passport) when present."""
    out = []
    for mod in ("api.routes.voice", "api.routes.agents", "api.routes.quality", "api.routes.passport"):
        try:
            out.append(__import__(mod, fromlist=["router"]).router)
        except ModuleNotFoundError:
            continue
    return out


app = None if os.environ.get("SANGAMA_NO_DEFAULT_APP") else create_app()
