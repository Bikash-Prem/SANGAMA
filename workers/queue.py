"""Queue abstraction: Arq on Redis in production, an in-process thread queue otherwise.

The API enqueues and returns immediately, so a slow phone call or photo analysis
never blocks a request. Both backends execute through workers.runtime.execute,
so retry, timeout and dead-letter behaviour is identical.
"""

from __future__ import annotations

import queue
import threading
from typing import Any

from workers.runtime import Outcome, TaskSpec, execute


class InProcessQueue:
    """Thread-backed queue for dev, tests and single-node demos (no Redis needed)."""

    def __init__(self, tasks: dict[str, TaskSpec], sm=None, sleep=None, sync: bool = False):
        self.tasks, self.sm, self.sync = tasks, sm, sync
        self.sleep = sleep or (lambda s: None if sync else __import__("time").sleep(s))
        self.results: list[tuple[str, Outcome]] = []
        self._q: "queue.Queue[tuple[str, dict] | None]" = queue.Queue()
        self._thread: threading.Thread | None = None

    def enqueue(self, name: str, payload: dict) -> Outcome | None:
        if name not in self.tasks:
            raise KeyError(f"unknown task {name}")
        if self.sync:
            out = execute(self.tasks[name], payload, self.sm, sleep=self.sleep)
            self.results.append((name, out))
            return out
        self._ensure_thread()
        self._q.put((name, payload))
        from api import metrics_prom

        metrics_prom.QUEUE_DEPTH.labels("inprocess").set(self._q.qsize())
        return None

    def _ensure_thread(self) -> None:
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._loop, daemon=True, name="inprocess-queue")
            self._thread.start()

    def _loop(self) -> None:
        while True:
            item = self._q.get()
            if item is None:
                return
            name, payload = item
            self.results.append((name, execute(self.tasks[name], payload, self.sm, sleep=self.sleep)))
            self._q.task_done()

    def drain(self, timeout: float = 10.0) -> None:
        if self._thread is not None:
            self._q.join()

    def stop(self) -> None:
        self._q.put(None)


class ArqQueue:
    """Enqueue onto Arq (Redis). The worker process is workers/arq_worker.py."""

    def __init__(self, redis_settings: Any):
        self.redis_settings = redis_settings
        self._pool = None

    async def enqueue(self, name: str, payload: dict, job_id: str | None = None):
        from arq import create_pool

        if self._pool is None:
            self._pool = await create_pool(self.redis_settings)
        # job_id de-duplicates: enqueuing the same id twice runs once.
        return await self._pool.enqueue_job("run", name, payload, _job_id=job_id)
