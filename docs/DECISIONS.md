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

## ADR-010: Authentication and sessions
**Decision.** Makers log in with phone OTP. The phone must already be registered by a coordinator with phone consent. Buyers use email OTP (self-signup) or OIDC SSO (RS256 ID tokens verified against the IdP's JWKS). Admins create staff accounts. Access tokens are HS256 JWTs (15 min) carrying role, cluster and maker_id. Refresh tokens are opaque, stored hashed, and rotate on every use. Reusing a rotated token revokes its whole family, which detects token theft. Browsers keep the refresh token in an `httpOnly; SameSite=Strict` cookie scoped to `/v1/auth`. Refreshing via the cookie needs a double-submit CSRF header. Native clients send the token in the body. OTP requests answer identically for unknown logins, so accounts cannot be enumerated.
**Consequences.** Token checks use the service clock, so simulations and tests can move time. `X-Role` header auth exists only behind `SANGAMA_DEV_HEADER_AUTH`, and config validation refuses it in staging and prod.

## ADR-011: Versioned REST, RFC 9457 errors, cursors, ETags
**Decision.** All routes live under `/v1`. Errors are `application/problem+json` with stable `code`s. Lists use opaque cursors over `(updated_at, order_id)` from the projection. Order reads carry weak ETags (`W/"<id>-<version>"`). `If-None-Match` returns `304`, and `If-Match` on buyer acceptance gives optimistic concurrency. The OpenAPI spec is committed (`docs/openapi.json`) and a test fails on drift.

## ADR-012: Server-Sent Events for live status
**Decision.** We use SSE, not WebSockets. SSE is one-way, which is all we need. It works through proxies and over HTTP/2, the browser reconnects itself, and the load balancer needs no extra protocol. Events carry only `{order_id, type, state, version}`, and clients re-fetch the view their role permits. With several replicas, the outbox relay publishes to Redis pub/sub for fan-out.

## ADR-013: Webhook verification
**Decision.** Provider-specific signatures are normalised by each adapter to one scheme: `HMAC-SHA256(secret, "<ts>.<body>")`, a 300 s window, and a provider event id as nonce. The nonce insert shares a transaction with the handler's effect, so a retried webhook takes effect exactly once.

## ADR-014: Compression, limits, timeouts
**Decision.** Brotli with gzip fallback (≥500 B). Body limit of 1 MB, or 8 MB for media and quality uploads. 10 s request timeout (SSE exempt). Token-bucket rate limits per IP and per user: atomic Lua in Redis when `REDIS_URL` is set, otherwise in-process. If Redis is down, rate limiting fails open. It is not a security boundary: auth and RBAC are.

## ADR-015: The agent can only propose, and buyers only see guard output
**Decision.** The buyer-dialogue agent is a LangGraph graph (model -> tools -> model ... -> render). It has two tools. `read_guard_result` is a read-only guard preview. `propose_offer` hands a price to `guard()` through the normal quote path, and only that path can write `QUOTED` or `QUOTE_REFUSED`. Unknown tool names are refused and logged. Inputs are validated with strict Pydantic models. Tool rounds are capped at 3. Buyer text is wrapped as untrusted data. The model's free text, including `message_to_buyer`, is discarded: the buyer sees `render()` output, filled only from the guard-derived order view and credential-backed labels. If the model is unavailable or refuses, the conversation is handed to a coordinator.
**Consequences.** The agent cannot change quantity, date or product claims, by construction. The adversarial suite (`sim/adversarial.py`, 100 scripted buyers, synthetic) checks that no limit-breaking quote, forbidden claim or unexpected ledger write ever reaches a buyer.

## ADR-016: Claude Opus 5.5 behind the LLM port, mock by default
**Decision.** The real provider is `claude-opus-5-5` through the official SDK, with strict tool schemas and `tool_choice` auto (forced tool choice returns a 400 on this model), effort `medium`, and server-side refusal fallbacks (`fallbacks: "default"`) enabled by default. The mock is deterministic and keyless, with a tunable "susceptibility", so tests exercise the defences, not the model's good behaviour.

## ADR-017: Keypad is the source of truth for numbers; callbacks for commitments
**Decision.** The IVR is a persisted state machine (`voice_sessions`). ASR may pre-fill the quantity only above 0.85 confidence (ASSUMED), and only a keypad `1` accepts it. Dates and floors are keypad-only. Low confidence, an ASR outage or silence switches to keypad entry. Three invalid inputs hand the call to a coordinator. Commitments, consent and approvals happen only on calls SANGAMA places to the registered number: an inbound call only requests a callback, so a spoofed caller ID cannot sign anything. A dropped call resumes within 30 minutes at the last confirmed step. The floor is kept encrypted in the session, never in plain slots. Telephony integrates through Twilio TwiML (signature-verified) or a generic signed JSON turn endpoint that an Exotel passthru bridge can call. A duplicate delivery of the same keypress does not advance the dialogue twice.

## ADR-018: Quality gate flags, coordinator decides
**Decision.** One photo, with the reference piece on the left and the new piece on the right, on a plain background. OpenCV Otsu segmentation finds the two largest silhouettes. The checks are CIEDE2000 between their mean Lab colours, validated against the Sharma (2005) test pairs, and the size ratio, using the reference as the scale. Thresholds (ΔE00 > 10, ±15 % size) are ASSUMED. The result is a list of flags in a review queue. The coordinator records PASS, REWORK or REPLACE, citing the check. Photos need photo consent, are checked by magic number, are encrypted at rest, and are analysed in the background.

## ADR-019: Craft passport proof levels and consent at read time
**Decision.** A public, no-JavaScript page (about 3 KB), JSON and a QR SVG. Makers appear as "Maker N". A first name, story and voice clip appear only while she consents, checked on every request. Every claim carries a proof level: maker-stated, ledger-recorded, photo-checked (gate unflagged and coordinator PASS) or credential-verified (registry reference).

## ADR-020: Design system and the web apps
**Decision.** An npm workspace in `web/`: `packages/ds` (tokens, React + TypeScript + Tailwind v4 components, Storybook 10), `apps/portal` (buyer, coordinator, admin; role screens lazy-loaded) and `apps/maker` (PWA). The brand palette is fixed by the brief. Measured contrast decided usage: mint and orange are fills or markers only, and navy on orange is for large text only. Type is Baloo Tamma 2, which covers Kannada and Latin, in the portal; the maker app uses system Noto Sans Kannada, with no web fonts, to keep bandwidth down. The signature element is the capacity band, drawn like the lacquer bands of a lathe-turned Channapatna toy: one band per maker's signed share, and a hatched band for unsigned pieces, always repeated as text.
**Maker app.** One action per screen, 72 px targets, a Listen button on every screen using the device's own speech engine, Kannada first. A service worker precaches the shell and hashed bundles (so it opens offline), serves the API network-first with a cache fallback, and queues check-ins in IndexedDB with their idempotency keys, replayed on `sync` or `online`. A missed-call number is always visible as the no-data fallback. First load is about 57 KB gzipped, and CI enforces a 150 KB budget (`web/scripts/size.mjs`).
**Windows tooling note.** A lower-case drive letter in the working directory makes Vitest, Playwright and the bundler load two module copies. `web/scripts/run.mjs` normalises the drive letter, and both Vite configs dedupe React.

## ADR-021: Demo server without a database
**Decision.** `scripts/dev_server.py` runs the real API on in-memory SQLite, seeded with synthetic makers and mandates. Nothing is written to disk and nothing is provisioned, which honours ADR-003. Playwright and the demo use it. Real deployments use the operator's PostgreSQL.

## ADR-022: Observability and security baseline
**Decision.**
- **Logs:** structured JSON with `trace_id` (taken from `X-Trace-Id` or generated) and no PII.
- **Tracing:** OpenTelemetry over OTLP/HTTP when configured, with a span on every guard decision. The collector strips auth headers and hashes user ids.
- **Metrics:** Prometheus labelled by route template (bounded cardinality) plus pilot business metrics.
- **As code:** dashboards are generated by `infra/observability/build_dashboard.py`; alerts live in `alerts.yml`. A test refuses any alert or panel that names a metric the app does not export, and every alert links to a runbook section that exists.
- **Scanners:** bandit and pip-audit are clean, with low-severity false positives annotated with reasons. Ruff and mypy (on `core/`) are clean. Semgrep and Trivy run in CI.

## ADR-023: Deployment shape
**Decision.**
- **Runtime:** GCP Cloud Run in `asia-south1`, so data stays in India. There are three services: the API, the worker (always-on CPU for Arq), and web (nginx with both apps). They sit behind a global HTTPS load balancer with managed TLS, HTTP/2, Cloud CDN for web assets and Cloud Armor (OWASP rules plus a per-IP rate limit).
- **Supporting services:** Memorystore Redis for rate limits, jobs and pub/sub. Secret Manager for all keys. A dual-region, versioned GCS bucket for encrypted media.
- **Database:** the operator's own (ADR-003). Cloud SQL is optional and off by default.
- **Kubernetes alternative:** a Helm chart for GKE, with ingress-nginx canary routing.
- **Releases:** canary releases, plus expand-and-contract migrations, so an app rollback never needs a database rollback.
- **CI:** GitHub Actions, gating on lint, types, the OpenAPI drift check, tests with an 85% domain coverage gate, SAST and dependency audits, web lint, unit, a11y, the size budget and e2e, Trivy image scans, Helm and kubeconform, `terraform validate`, and a per-PR Cloud Run preview revision with no traffic. CI alone uses a throwaway Postgres service container for the integration suite; developer machines never get one.

## ADR-024: Verification strategy
**Decision.**
- **Property tests** (Hypothesis) on the guard and allocator: approval implies every invariant; the refusal reason matches reality; results are deterministic; adding capacity never hurts; forged or inflated mandates change nothing; the floor budget never errs toward the buyer.
- **Calibration** (`sim/calibration.py`): the as-built Beta(1,1) prior is measurably underconfident with short histories. An empirical-Bayes prior fixes the mean. An unmodelled common shock makes the model overconfident. These findings are encoded as tests. Switching the prior is an open decision for the pilot, once real histories exist; `core/` is unchanged (ADR-002).
- **Chaos tests:** a worker killed between side effect and ack, telephony down (circuit plus dead letters), WhatsApp down (SMS fallback), slow database (timeout, then an idempotent retry), Redis down (rate limiter fails open), LLM down (human path unaffected), racing retries, and concurrent writers.
- **Load tests:** Locust, with the honest single-process caveat in `reports/load.md`.
- **Middleware:** written as pure ASGI after the load test showed `BaseHTTPMiddleware` overhead.
