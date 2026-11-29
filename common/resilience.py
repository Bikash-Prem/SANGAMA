"""Retries with exponential backoff and full jitter, timeouts, circuit breakers.

Every adapter that calls an external service wraps the call in
``resilient(...)``. When the breaker is open, callers fail fast and the
caller's fallback (keypad menu, SMS, human coordinator) takes over.
"""

from __future__ import annotations

import random
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TypeVar

T = TypeVar("T")


class CircuitOpen(RuntimeError):
    pass


class RetryableError(RuntimeError):
    """Raise (or map to) this for transient failures: timeouts, 429, 5xx."""


@dataclass
class CircuitBreaker:
    name: str
    failure_threshold: int = 5
    reset_after_s: float = 30.0
    clock: Callable[[], float] = time.monotonic
    _failures: int = 0
    _opened_at: float | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def state(self) -> str:
        with self._lock:
            if self._opened_at is None:
                return "closed"
            if self.clock() - self._opened_at >= self.reset_after_s:
                return "half_open"
            return "open"

    def before(self) -> None:
        if self.state == "open":
            raise CircuitOpen(f"circuit {self.name} is open")

    def success(self) -> None:
        with self._lock:
            self._failures = 0
            self._opened_at = None

    def failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._failures >= self.failure_threshold or self._opened_at is not None:
                self._opened_at = self.clock()


_breakers: dict[str, CircuitBreaker] = {}
_blk = threading.Lock()


def breaker(name: str, **kw) -> CircuitBreaker:
    with _blk:
        if name not in _breakers:
            _breakers[name] = CircuitBreaker(name, **kw)
        return _breakers[name]


def all_breakers() -> dict[str, str]:
    return {n: b.state for n, b in _breakers.items()}


def backoff_delays(attempts: int, base_s: float = 0.2, cap_s: float = 5.0, rng: random.Random | None = None) -> list[float]:
    """Full-jitter exponential backoff (AWS architecture blog), one delay per retry."""
    r = rng or random.Random()  # noqa: S311  # nosec B311 - retry jitter, not a security use
    return [r.uniform(0, min(cap_s, base_s * (2 ** i))) for i in range(max(0, attempts - 1))]


def resilient(
    fn: Callable[[], T],
    *,
    name: str,
    attempts: int = 3,
    base_s: float = 0.2,
    cap_s: float = 5.0,
    retry_on: tuple[type[BaseException], ...] = (RetryableError, TimeoutError, ConnectionError),
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    cb = breaker(name)
    cb.before()
    delays = backoff_delays(attempts, base_s, cap_s)
    last: BaseException | None = None
    for i in range(attempts):
        try:
            out = fn()
            cb.success()
            return out
        except retry_on as exc:
            last = exc
            cb.failure()
            if cb.state == "open" or i == attempts - 1:
                break
            sleep(delays[i])
    if last is None:  # unreachable: the loop either returned or recorded an error
        raise RuntimeError(f"{name}: no attempts were made")
    raise last
