"""HTTP middleware: trace IDs, secure headers, request timeouts, body limits, rate limiting."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

from api.observability import info, new_trace_id, trace_id_var
from api.problems import problem
from api.ratelimit import RateLimiter

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; "
       "object-src 'none'; upgrade-insecure-requests")


class TraceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get("X-Trace-Id", "")
        tid = incoming if incoming.isalnum() and len(incoming) <= 64 else new_trace_id()
        token = trace_id_var.set(tid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            trace_id_var.reset(token)
        elapsed = time.perf_counter() - start
        response.headers["X-Trace-Id"] = tid
        response.headers["Server-Timing"] = f"app;dur={elapsed * 1000:.1f}"
        from api import metrics_prom

        metrics_prom.observe_request(request, response.status_code, elapsed)
        if elapsed > 1.0:
            info("slow request", path=request.url.path, ms=round(elapsed * 1000))
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, hsts: bool = True):
        super().__init__(app)
        self.hsts = hsts

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        h = response.headers
        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("X-Frame-Options", "DENY")
        h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        h.setdefault("Permissions-Policy", "camera=(self), microphone=(self), geolocation=()")
        h.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        if not request.url.path.startswith(("/docs", "/redoc")):
            h.setdefault("Content-Security-Policy", CSP)
        if self.hsts:
            h.setdefault("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload")
        if request.url.path.startswith("/v1/") and request.method == "GET" and "Cache-Control" not in h:
            h["Cache-Control"] = "private, no-cache"
        return response


class TimeoutMiddleware(BaseHTTPMiddleware):
    """Bound every request. Streaming endpoints (SSE) are exempt; they have their own heartbeat."""

    def __init__(self, app: ASGIApp, timeout_s: float = 10.0, exempt: tuple[str, ...] = ("/v1/stream",)):
        super().__init__(app)
        self.timeout_s, self.exempt = timeout_s, exempt

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith(self.exempt):
            return await call_next(request)
        try:
            return await asyncio.wait_for(call_next(request), timeout=self.timeout_s)
        except TimeoutError:
            return problem(504, "Timeout", f"request exceeded {self.timeout_s:.0f}s", "timeout", request)


class BodyLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, max_bytes: int = 1_000_000, media_max_bytes: int = 8_000_000):
        super().__init__(app)
        self.max_bytes, self.media_max = max_bytes, media_max_bytes

    async def dispatch(self, request: Request, call_next):
        limit = self.media_max if "/media" in request.url.path or "/quality" in request.url.path else self.max_bytes
        cl = request.headers.get("content-length")
        if cl and cl.isdigit() and int(cl) > limit:
            return problem(413, "Payload too large", f"limit is {limit} bytes", "payload_too_large", request)
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Token bucket per client IP, and per authenticated principal (decoded lazily)."""

    def __init__(self, app: ASGIApp, limiter: RateLimiter, principal: Callable[[Request], str | None]):
        super().__init__(app)
        self.limiter, self.principal = limiter, principal

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/healthz", "/readyz", "/metrics"):
            return await call_next(request)
        ip = request.client.host if request.client else "unknown"
        keys = [f"ip:{ip}"]
        who = self.principal(request)
        if who:
            keys.append(f"user:{who}")
        for k in keys:
            ok, retry = self.limiter.allow(k)
            if not ok:
                return problem(429, "Rate limited", "too many requests; slow down", "rate_limited", request,
                               headers={"Retry-After": str(max(1, int(retry)))})
        return await call_next(request)
