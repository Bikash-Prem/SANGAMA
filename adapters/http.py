"""Shared outbound HTTP: timeouts, retries with jittered backoff, circuit breaker per adapter."""

from __future__ import annotations

import httpx

from common.resilience import RetryableError, resilient

DEFAULT_TIMEOUT = httpx.Timeout(connect=3.0, read=10.0, write=10.0, pool=3.0)


class AdapterError(RuntimeError):
    """Non-retryable provider error (4xx other than 408/429)."""


def request(name: str, method: str, url: str, *, client: httpx.Client | None = None, attempts: int = 3,
            sleep=None, **kw) -> httpx.Response:
    c = client or httpx.Client(timeout=DEFAULT_TIMEOUT)

    def once() -> httpx.Response:
        try:
            r = c.request(method, url, **kw)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise RetryableError(f"{name}: {type(exc).__name__}") from exc
        if r.status_code in (408, 429) or r.status_code >= 500:
            raise RetryableError(f"{name}: HTTP {r.status_code}")
        if r.status_code >= 400:
            raise AdapterError(f"{name}: HTTP {r.status_code}: {r.text[:200]}")
        return r

    extra = {"sleep": sleep} if sleep else {}
    return resilient(once, name=name, attempts=attempts, **extra)
