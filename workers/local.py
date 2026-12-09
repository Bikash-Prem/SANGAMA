"""Single-node worker without Redis: runs the periodic jobs on a loop.

    python -m workers.local

Handles SIGTERM/SIGINT gracefully: finishes the current tick, then exits.
"""

from __future__ import annotations

import signal
import threading

from api.observability import info


def main() -> None:  # pragma: no cover - process entrypoint
    from adapters.registry import build_adapters
    from api.app import default_service
    from common.config import settings
    from workers.outbox import MemoryBus
    from workers.runtime import execute
    from workers.tasks import Context, build_tasks

    cfg = settings()
    svc = default_service(cfg)
    tasks = build_tasks(Context(svc, build_adapters(cfg), MemoryBus()))
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    tick = 0
    info("local worker started")
    while not stop.is_set():
        execute(tasks["relay_outbox"], {}, svc.sm)
        if tick % 30 == 0:
            execute(tasks["due_jobs"], {}, svc.sm)
        tick += 1
        stop.wait(10)
    info("local worker stopped cleanly")


if __name__ == "__main__":  # pragma: no cover
    main()
