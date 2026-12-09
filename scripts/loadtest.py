"""Latency load test against a running SANGAMA API (dev server: dev header auth, synthetic data).

    python scripts/loadtest.py --base http://127.0.0.1:8000 --orders 200 --concurrency 32 --seconds 10

1. Seeds ``--orders`` orders through the public API (spread over 20 synthetic buyers).
2. For each scenario, runs ``--concurrency`` keep-alive workers for ``--seconds`` and reports
   requests/s and p50/p95/p99 latency in milliseconds. Writes JSON to ``--out`` when given.

Numbers are client-observed on one machine (client and server share CPU), so compare runs on the
same machine only.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time
import uuid
from datetime import date, timedelta

import httpx

DESIGN = "channapatna-rattle-v1"


def H(role: str, who: str, write: bool = False) -> dict:
    h = {"X-Role": role, "X-Actor-Id": who, "Accept-Encoding": "br, gzip"}
    if write:
        h["Idempotency-Key"] = uuid.uuid4().hex
    return h


async def seed(c: httpx.AsyncClient, n: int) -> list[tuple[str, str]]:
    deadline = (date.today() + timedelta(days=40)).isoformat()
    sem = asyncio.Semaphore(16)
    out: list[tuple[str, str]] = []

    async def one(i: int):
        buyer = f"lbuyer{i % 20}"
        async with sem:
            r = await c.post("/v1/orders", headers=H("buyer", buyer, True),
                             json={"design_class": DESIGN, "qty": 30 + i % 50, "deadline": deadline, "sourcing_days": 7})
            if r.status_code == 201:
                out.append((buyer, r.json()["order_id"]))

    await asyncio.gather(*(one(i) for i in range(n)))
    return out


def pct(xs: list[float], p: float) -> float:
    if not xs:
        return float("nan")
    xs = sorted(xs)
    k = min(len(xs) - 1, max(0, round(p / 100 * (len(xs) - 1))))
    return xs[k]


async def run(c: httpx.AsyncClient, name: str, make, concurrency: int, seconds: float) -> dict:
    lat: list[float] = []
    errors: dict[int, int] = {}
    stop = time.perf_counter() + seconds
    i = 0

    async def worker():
        nonlocal i
        while time.perf_counter() < stop:
            i += 1
            method, path, headers, body = make(i)
            t = time.perf_counter()
            try:
                r = await c.request(method, path, headers=headers, json=body)
                code = r.status_code
            except httpx.HTTPError:
                code = 0
            dt = (time.perf_counter() - t) * 1000
            if 200 <= code < 400:
                lat.append(dt)
            else:
                errors[code] = errors.get(code, 0) + 1

    t0 = time.perf_counter()
    await asyncio.gather(*(worker() for _ in range(concurrency)))
    wall = time.perf_counter() - t0
    res = {"scenario": name, "requests": len(lat), "rps": round(len(lat) / wall, 1),
           "p50_ms": round(pct(lat, 50), 2), "p95_ms": round(pct(lat, 95), 2), "p99_ms": round(pct(lat, 99), 2),
           "mean_ms": round(statistics.fmean(lat), 2) if lat else None, "errors": errors}
    print(f"{name:<28} {res['rps']:>8} rps  p50 {res['p50_ms']:>7} ms  p95 {res['p95_ms']:>7} ms  "
          f"p99 {res['p99_ms']:>7} ms  errors {errors or '-'}")
    return res


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--orders", type=int, default=200)
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--seconds", type=float, default=10)
    ap.add_argument("--only", default="", help="comma-separated scenario names")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    limits = httpx.Limits(max_connections=a.concurrency, max_keepalive_connections=a.concurrency)
    async with httpx.AsyncClient(base_url=a.base, limits=limits, timeout=30) as c:
        orders = await seed(c, a.orders) if a.orders else []
        print(f"seeded {len(orders)} orders\n")
        if not orders:
            r = await c.get("/v1/board", headers=H("coordinator", "coord1"))
            orders = [("buyer1", o["order_id"]) for o in r.json().get("items", [])] or [("buyer1", "none")]
        n = len(orders)
        deadline = (date.today() + timedelta(days=40)).isoformat()
        scenarios = {
            "public_capacity": lambda i: ("GET", "/v1/public/capacity", {}, None),
            "meta": lambda i: ("GET", "/v1/meta", {}, None),
            "buyer_order_list": lambda i: ("GET", "/v1/orders", H("buyer", orders[i % n][0]), None),
            "buyer_order_detail": lambda i: ("GET", f"/v1/orders/{orders[i % n][1]}", H("buyer", orders[i % n][0]), None),
            "board_list": lambda i: ("GET", "/v1/board", H("coordinator", "coord1"), None),
            "board_summary": lambda i: ("GET", "/v1/board/summary", H("coordinator", "coord1"), None),
            "board_detail": lambda i: ("GET", f"/v1/board/{orders[i % n][1]}", H("coordinator", "coord1"), None),
            "maker_pending": lambda i: ("GET", f"/v1/makers/maker{1 + i % 4}/pending", H("maker", f"maker{1 + i % 4}"), None),
            "catalog": lambda i: ("GET", "/v1/catalog", H("buyer", "buyer1"), None),
            "create_order": lambda i: ("POST", "/v1/orders", H("buyer", f"wbuyer{i % 50}", True),
                                       {"design_class": DESIGN, "qty": 30, "deadline": deadline, "sourcing_days": 7}),
        }
        only = {s for s in a.only.split(",") if s}
        results = []
        for name, make in scenarios.items():
            if only and name not in only:
                continue
            results.append(await run(c, name, make, a.concurrency, a.seconds))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"concurrency": a.concurrency, "seconds": a.seconds, "orders": a.orders, "results": results}, f, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
