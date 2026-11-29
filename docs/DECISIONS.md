# Architecture Decision Records

Format: Context, Decision, Consequences. Status is Accepted unless noted. Newest last.

---

## ADR-001: Modular monolith, split by bounded context
**Context.** One pilot cluster, a small team, strict consistency needs (capacity can never be sold twice).
**Decision.** A single deployable with modules: `core/` (pure rules), `services/` (one module per context: catalog, makers, mandates, orders, production, jobs, reporting), `api/` (HTTP), `adapters/` (ports to the outside), `workers/`, `agents/`, `voice/`, `quality/`, `passport/`. Modules talk through the `Sangama` facade, never through each other's tables.
**Consequences.** Clusters are mostly independent, so the first split, if one is ever needed, is by cluster (shard key `cluster_id`), not by module. Split only on a measured bottleneck.

## ADR-002: `core/` is frozen pure logic
**Context.** The guard, allocator and settlement rules are the product's safety case.
**Decision.** `core/` stays free of I/O and its behaviour changes only to fix a proven bug, with a test. Extensions are additive with unchanged defaults. The only change so far is an optional `stages` parameter on `settlement.stage_value` (default unchanged), so registered craft schemas can supply stage weights.
**Consequences.** All 57 Phase 1 tests keep passing unchanged.

## ADR-003: The operator owns the database; the app never creates one
**Context.** The owner will provision PostgreSQL and supply the connection string in `.env`.
**Decision.** `DATABASE_URL` is required and has no default. The app never calls `create_all` against a real database. The schema is applied with `alembic upgrade head`. File-based SQLite is refused. docker-compose contains no Postgres service, and no Testcontainers are used. Unit tests use in-memory SQLite (`sqlite://`), which lives in process memory and writes nothing to disk. PostgreSQL integration tests are opt-in through `TEST_DATABASE_URL`, pointing at a test database the operator created.
**Consequences.** Concurrency and trigger tests need the operator's test database. Without it they are skipped, and this is reported, not hidden.

## ADR-004: Event sourcing with projections in the same transaction
**Context.** Every state change must be traceable and tamper-evident.
**Decision.** Events form a single global SHA-256 hash chain (`events`). `order_projections` (lists, paging, ETags) and `reservations` (capacity) are pure functions of an order's events, re-derived in the same transaction as each event. A transactional outbox row is written with every event. Its payload is a pointer only, so it never carries personal data.
**Consequences.** Projections can be rebuilt from events at any time. Reads of a single order replay its stream, which is cheap because streams are short. Lists use the projection.

## ADR-005: Capacity reservations with TTL and advisory locks
**Context.** Two concurrent quotes must not sell the same signed pieces.
**Decision.** QUOTED lines create HELD reservations that expire at `min(sourcing deadline, now + 72h)` (ASSUMED TTL, configurable). Approved lines become COMMITTED, and settled lines CONSUMED. Every capacity decision (quote, re-plan) takes `pg_advisory_xact_lock(hashtext('capacity:<design>'))` on PostgreSQL. An expired hold stops blocking immediately. A background job then lapses the order.
**Consequences.** Capacity decisions are serialised per design. This is fine at pilot scale and shards naturally by cluster.

## ADR-006: Field-level encryption and peppered lookup hashes
**Decision.** Floors, phone numbers, names, voice-clip keys, transcripts and prior income use AES-256-GCM (`v1:` key-versioned ciphertext). Phones and emails get an HMAC-SHA256 lookup hash with a separate pepper. Keys come from the secret manager. Every decrypting read of personal data writes a `data_access_log` row.
**Consequences.** Floors cannot be filtered in SQL. This is intended: only the allocator reads them.

## ADR-007: Consent is a ledger, not a flag
**Decision.** `consents` is append-only per (maker, item) with purpose text and evidence (call or form reference). The latest row wins. Withdrawal stops the covered processing: uncommitted mandates are revoked, the phone is deleted, photos are deleted, and public passport content stops rendering. Approved contracts continue, because DPDP s.7 legitimate use covers performance of a contract the maker entered. Coordinators may record assisted consent only with evidence.

## ADR-008: The coordinator fee is the re-planning risk buffer
**Context.** When a maker withdraws after starting, her finished stages are paid. The replacement must also be paid.
**Decision.** The re-plan budget is `price - kept makers' agreed pay - pay owed for finished stages`. That consumes the fee first. Kept makers' agreed pay is never reduced. If the budget does not fit, the guard refuses and a human negotiates with the buyer.

## ADR-009: No label without a credential
**Decision.** "GI", "Handloom" and "Handmade" render only when a `credentials` row with a registry reference exists for the design. Seed data contains no credentials, even where a real GI exists, because we have not verified a registration ourselves.
