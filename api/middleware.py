"""HTTP middleware as pure ASGI (no BaseHTTPMiddleware: the load test showed its per-layer
task/stream hop dominated request cost). Trace IDs, secure headers, timeouts, body limits,
rate limiting."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Callable

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from api.observability import info, new_trace_id, trace_id_var
from api.ratelimit import RateLimiter

# The accounts.google.com/gsi entries are what "Sign in with Google" needs, and nothing wider.
CSP = ("default-src 'self'; script-src 'self' https://accounts.google.com/gsi/client; "
       "style-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/style; img-src 'self' data: blob:; "
       "media-src 'self' blob:; connect-src 'self' https://accounts.google.com/gsi/; "
       "frame-src https://accounts.google.com/gsi/; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; "
       "object-src 'none'; upgrade-insecure-requests")


async def _problem(send: Send, status: int, title: str, detail: str, code: str, path: str,
                   extra_headers: list[tuple[bytes, bytes]] | None = None) -> None:
    body = json.dumps({"type": f"https://sangama.example/problems/{code}", "title": title, "status": status,
                       "detail": detail, "code": code, "trace_id": trace_id_var.get() or None,
                       "instance": path}).encode()
    headers = [(b"content-type", b"application/problem+json"), (b"content-length", str(len(body)).encode())]
    await send({"type": "http.response.start", "status": status, "headers": headers + (extra_headers or [])})
    await send({"type": "http.response.body", "body": body})


class TraceMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        hdrs = Headers(scope=scope)
        incoming = hdrs.get("x-trace-id", "") or hdrs.get("x-request-id", "")
        tid = incoming if incoming.isalnum() and len(incoming) <= 64 else new_trace_id()
        token = trace_id_var.set(tid)
        start = time.perf_counter()
        status = {"code": 500}

        async def wrapped(msg: Message) -> None:
            if msg["type"] == "http.response.start":
                status["code"] = msg["status"]
                h = MutableHeaders(scope=msg)
                h["X-Trace-Id"] = tid
                h["X-Request-Id"] = tid  # same id under the name many clients and proxies use
                h["Server-Timing"] = f"app;dur={(time.perf_counter() - start) * 1000:.1f}"
            await send(msg)

        try:
            await self.app(scope, receive, wrapped)
        finally:
            trace_id_var.reset(token)
            elapsed = time.perf_counter() - start
            from api import metrics_prom

            metrics_prom.observe_scope(scope, status["code"], elapsed)
            if elapsed > 1.0 and not scope["path"].startswith("/v1/stream"):
                info("slow request", path=scope["path"], ms=round(elapsed * 1000))


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp, hsts: bool = True):
        self.app, self.hsts = app, hsts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path, method = scope["path"], scope["method"]

        async def wrapped(msg: Message) -> None:
            if msg["type"] == "http.response.start":
                h = MutableHeaders(scope=msg)
                h.setdefault("X-Content-Type-Options", "nosniff")
                h.setdefault("X-Frame-Options", "DENY")
                h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
                h.setdefault("Permissions-Policy", "camera=(self), microphone=(self), geolocation=()")
                h.setdefault("Cross-Origin-Opener-Policy", "same-origin-allow-popups")
                if not path.startswith(("/docs", "/redoc")):
                    h.setdefault("Content-Security-Policy", CSP)
                if self.hsts:
                    h.setdefault("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload")
                if path.startswith("/v1/") and method == "GET" and "cache-control" not in h:
                    h["Cache-Control"] = "private, no-cache"
            await send(msg)

        await self.app(scope, receive, wrapped)


class TimeoutMiddleware:
    """Bound every request. Streaming endpoints (SSE) are exempt; they have their own heartbeat."""

    def __init__(self, app: ASGIApp, timeout_s: float = 10.0, exempt: tuple[str, ...] = ("/v1/stream",)):
        self.app, self.timeout_s, self.exempt = app, timeout_s, exempt

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"].startswith(self.exempt):
            return await self.app(scope, receive, send)
        started = {"v": False}

        async def wrapped(msg: Message) -> None:
            if msg["type"] == "http.response.start":
                started["v"] = True
            await send(msg)

        try:
            await asyncio.wait_for(self.app(scope, receive, wrapped), timeout=self.timeout_s)
        except TimeoutError:
            if not started["v"]:
                await _problem(send, 504, "Timeout", f"request exceeded {self.timeout_s:.0f}s", "timeout", scope["path"])


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int = 1_000_000, media_max_bytes: int = 8_000_000):
        self.app, self.max_bytes, self.media_max = app, max_bytes, media_max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        limit = self.media_max if ("/photos" in path or "/story/audio" in path) else self.max_bytes
        cl = Headers(scope=scope).get("content-length")
        if cl and cl.isdigit() and int(cl) > limit:
            return await _problem(send, 413, "Payload too large", f"limit is {limit} bytes", "payload_too_large", path)
        return await self.app(scope, receive, send)


class RateLimitMiddleware:
    """Token bucket per client IP, and per authenticated principal (decoded lazily)."""

    def __init__(self, app: ASGIApp, limiter: RateLimiter, principal: Callable[[Headers], str | None],
                 order_limiter: RateLimiter | None = None):
        self.app, self.limiter, self.principal, self.order_limiter = app, limiter, principal, order_limiter

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in ("/healthz", "/readyz", "/metrics"):
            return await self.app(scope, receive, send)
        client = scope.get("client")
        keys = [f"ip:{client[0] if client else 'unknown'}"]
        who = self.principal(Headers(scope=scope))
        if who:
            keys.append(f"user:{who}")
        for k in keys:
            ok, retry = self.limiter.allow(k)
            if not ok:
                return await _problem(send, 429, "Rate limited", "too many requests; slow down", "rate_limited",
                                      scope["path"], [(b"retry-after", str(max(1, int(retry))).encode())])
        # New orders reserve makers' capacity and people's time: a much smaller allowance.
        if self.order_limiter and scope["method"] == "POST" and scope["path"] == "/v1/orders":
            ok, retry = self.order_limiter.allow(f"order:{who or keys[0]}")
            if not ok:
                return await _problem(send, 429, "Rate limited", "too many new orders; try again shortly",
                                      "rate_limited", scope["path"],
                                      [(b"retry-after", str(max(1, int(retry))).encode())])
        return await self.app(scope, receive, send)
