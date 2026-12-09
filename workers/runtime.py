"""Task runtime: retries with jittered exponential backoff, per-attempt timeouts,
and a dead-letter table for tasks that keep failing. Transport-agnostic: the same
``execute`` runs inside Arq (Redis) or the in-process runner.

Tasks must be idempotent: a task may run more than once (worker crash after the
side effect but before the ack). Every task passes an idempotency key to the
port it calls, so a re-run never places a second call or payment.
"""

from __future__ import annotations

import concurrent.futures
import time
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from api.observability import info
from common.resilience import backoff_delays
from db.models import DeadLetter


class PermanentError(Exception):
    """Do not retry (bad input, refused by policy). Goes straight to the dead-letter table."""


@dataclass
class TaskSpec:
    name: str
    fn: Callable[[dict], Any]
    attempts: int = 5
    timeout_s: float = 30.0
    base_backoff_s: float = 1.0
    cap_backoff_s: float = 60.0


@dataclass
class Outcome:
    ok: bool
    attempts: int
    result: Any = None
    error: str = ""
    dead_lettered: bool = False
    delays: list[float] = field(default_factory=list)


_pool = concurrent.futures.ThreadPoolExecutor(max_workers=8, thread_name_prefix="task")


def _call_with_timeout(fn: Callable[[dict], Any], payload: dict, timeout_s: float) -> Any:
    fut = _pool.submit(fn, payload)
    return fut.result(timeout=timeout_s)  # raises concurrent.futures.TimeoutError


def execute(spec: TaskSpec, payload: dict, sm=None, sleep: Callable[[float], None] = time.sleep) -> Outcome:
    delays = backoff_delays(spec.attempts, spec.base_backoff_s, spec.cap_backoff_s)
    last = ""
    for i in range(spec.attempts):
        try:
            result = _call_with_timeout(spec.fn, payload, spec.timeout_s)
            return Outcome(True, i + 1, result, delays=delays[:i])
        except PermanentError as exc:
            last = f"permanent: {exc}"
            break
        except concurrent.futures.TimeoutError:
            last = f"timeout after {spec.timeout_s}s"
        except Exception as exc:  # noqa: BLE001 - every failure is retried or dead-lettered
            last = f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}"
        info("task attempt failed", task=spec.name, attempt=i + 1, error=last.splitlines()[0])
        if i < spec.attempts - 1:
            sleep(delays[i])
    dead = False
    if sm is not None:
        with sm() as s:
            s.add(DeadLetter(task=spec.name, payload=payload, error=last[:4000], attempts=spec.attempts,
                             at=datetime.now(timezone.utc)))
            s.commit()
        dead = True
        from api import metrics_prom

        metrics_prom.DEAD_LETTERS.inc()
    return Outcome(False, spec.attempts if not last.startswith("permanent") else 1, error=last,
                   dead_lettered=dead, delays=delays)
