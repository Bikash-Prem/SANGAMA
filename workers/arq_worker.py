"""Arq worker (Redis). Start with:  arq workers.arq_worker.WorkerSettings

Arq handles transport, scheduling and graceful shutdown (SIGTERM: stop taking
jobs, finish running ones up to ``job_timeout``). Our ``execute`` wrapper adds
retries with backoff and the dead-letter table, identical to the in-process queue.
"""

from __future__ import annotations

import os

from arq import cron
from arq.connections import RedisSettings

from workers.runtime import execute
from workers.tasks import Context, build_tasks


async def startup(ctx: dict) -> None:
    from adapters.registry import build_adapters
    from api.app import default_service
    from common.config import settings
    from workers.outbox import RedisBus

    cfg = settings()
    svc = default_service(cfg)
    import redis

    ctx["tasks"] = build_tasks(Context(svc, build_adapters(cfg), RedisBus(redis.from_url(cfg.redis_url))))
    ctx["sm"] = svc.sm


async def run(ctx: dict, name: str, payload: dict) -> dict:
    import asyncio

    out = await asyncio.to_thread(execute, ctx["tasks"][name], payload, ctx["sm"])
    return {"ok": out.ok, "attempts": out.attempts, "error": out.error[:500], "dead_lettered": out.dead_lettered}


async def due_jobs(ctx: dict) -> dict:
    return await run(ctx, "due_jobs", {})


async def relay_outbox(ctx: dict) -> dict:
    return await run(ctx, "relay_outbox", {})


class WorkerSettings:
    functions = [run]
    cron_jobs = [cron(due_jobs, minute=set(range(0, 60, 5))),        # every 5 minutes
                 cron(relay_outbox, second={0, 10, 20, 30, 40, 50})]  # every 10 seconds
    on_startup = startup
    redis_settings = RedisSettings.from_dsn(os.environ.get("REDIS_URL", "redis://localhost:6379/0"))
    job_timeout = 120
    max_jobs = 20
    keep_result = 3600
    health_check_interval = 30
