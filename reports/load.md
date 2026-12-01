# Load test results

**Environment (be careful reading these numbers).** One Windows laptop (12 logical cores, Intel family 6 model 154, Python 3.11.9). The load generator (Locust, one process) and the API (`scripts/dev_server.py`: **one** uvicorn process on an **in-memory SQLite** database, sessions serialised by a process lock) shared the machine. Data is synthetic. This measures single-process application overhead under a realistic request mix. It is **not** a production capacity figure: production runs several API instances on PostgreSQL (`infra/`), which was not available here (ADR-003).

**Workload** (`sim/locustfile.py`, think time 1 to 8 s per user):
- 60% buyers: create an order on start, then view the order, list orders and read the catalog.
- 20% coordinators: the board, filtered boards, and guarded quotes.
- 20% makers: pending approvals and market signals.

Each run lasted 90 s.

| Concurrent users | Requests | Failures | Throughput | p50 | p95 | p99 |
|---|---|---|---|---|---|---|
| 100 | 2,993 | 3 (0.10%) | 33.8 req/s | 8 ms | 110 ms | 220 ms |
| 500 | 13,629 | 4 (0.03%) | 153.9 req/s | 140 ms | 1,300 ms | 1,900 ms |
| 1,000 | 9,958 | 37 (0.37%) | 111.0 req/s | 6,100 ms | 8,400 ms | 9,500 ms |

Selected endpoints:

| Users | `GET /v1/orders/{id}` p50 / p95 / p99 | `GET /v1/board` p50 / p95 / p99 | `POST quote` (guard + MILP) p50 / p95 / p99 |
|---|---|---|---|
| 100 | 6 / 41 / 180 ms | 26 / 110 / 230 ms | 17 / 220 / 300 ms |
| 500 | 130 / 1,100 / 1,600 ms | 160 / 1,400 / 1,700 ms | 110 / 1,400 / 2,000 ms |
| 1,000 | 6.2 / 8.1 / 8.5 s | 6.2 / 8.1 / 8.5 s | 8.1 / 10 / 10 s |

Raw data: `reports/load_{100,500,1000}_stats.csv` and `*_failures.csv`.

## What the failures were

- **The server logged 0 unhandled errors in all three runs.**
- Most failures are Windows `ConnectionResetError(10054)` / `10053` from the client side as the single process saturated.
- A few `409 Conflict` responses: two coordinators quoting the same order at the same moment. The second is refused as an illegal `QUOTED -> QUOTED` transition. That is correct behaviour.

## Reading the results

- **At 100 users the API meets the SLO** (p95 110 ms against a 300 ms target).
- **Throughput tops out at about 150 req/s in one process.** Beyond that, requests queue. All endpoints then show the same latency, which is the signature of queueing rather than one slow handler. At 1,000 users the generator and server are also competing for the same CPU.
- **Service time is small.** A buyer order view takes 0.39 ms inside the service. Most per-request cost is the HTTP stack.

## Defects found and fixed by load testing

1. **Concurrent writes on the shared in-memory SQLite connection** caused duplicate audit-chain sequence numbers. The UNIQUE constraint caught them, so nothing was corrupted, but the requests returned 500. Cross-request rollbacks also produced spurious 404s. The fix: SQLite sessions are serialised (`db/session.py: SerializedSession`), and the chain-head row is seeded in the migration so PostgreSQL first appends lock rather than race. Regression test: `test_concurrent_requests_do_not_corrupt_the_chain`.
2. **Middleware overhead.** Five `BaseHTTPMiddleware` layers were rewritten as pure ASGI middleware. At 500 users, p50 went from 1,000 ms to 140 ms and throughput from 122 to 154 req/s.
3. **Idempotency races.** A client retry racing its own timed-out first attempt could surface as a 500. The loser now returns the winner's stored response. Regression test: `test_racing_executions_of_one_idempotency_key_return_one_result`.

## Scaling path (not measured here)

- Run several uvicorn workers per instance, plus Cloud Run or HPA horizontal scaling against PostgreSQL. Capacity decisions serialise only per design (advisory lock), and clusters are independent, so throughput should scale near-linearly until PostgreSQL write capacity is reached.
- Re-run this suite against a staging deployment on the operator's database before the pilot. That is an open item in `docs/LIMITS.md`.
