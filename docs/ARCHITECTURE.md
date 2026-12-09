# Architecture

SANGAMA is a modular monolith (ADR-001). One deployable holds a frozen rules core (`core/`), application services split by bounded context (`services/`), ports to the outside world (`adapters/`), and thin transports (`api/`, `voice/`, `workers/`). The defining rule: **AI and people propose; one deterministic function, `guard()`, decides** what can be offered, and every change is an event in a hash-chained log.

## C4 level 1: system context

```mermaid
flowchart TB
  maker["Maker<br/>(low-cost Android or feature phone, Kannada first)"]
  buyer["Buyer<br/>(corporate gifting, retail, institutions)"]
  coord["Cluster coordinator"]
  admin["Admin"]
  public["Anyone with the QR tag"]
  sangama["SANGAMA<br/>signed capacity mandates, guarded quotes,<br/>order lifecycle, settlement instructions"]
  tel["Telephony<br/>(Exotel / Twilio)"]
  wa["WhatsApp Business"]
  bh["Bhashini<br/>(ASR / NMT / TTS)"]
  llm["Claude API"]
  pay["Licensed payment aggregator<br/>(UPI; sandbox in this build)"]
  idp["Buyer identity provider (OIDC)"]
  maker -- "missed call, IVR keypad, maker PWA" --> sangama
  buyer -- "portal, quotes, approvals" --> sangama
  coord -- "board, re-plans, quality decisions" --> sangama
  admin -- "clusters, fees, crafts, data requests" --> sangama
  public -- "craft passport" --> sangama
  sangama -- "callbacks, signed webhooks" --> tel
  sangama -- "notifications" --> wa
  sangama -- "speech hints (never numbers)" --> bh
  sangama -- "buyer dialogue: proposals only" --> llm
  sangama -- "collect / payout instructions (never holds funds)" --> pay
  buyer -. "SSO" .-> idp
```

## C4 level 2: containers

```mermaid
flowchart LR
  subgraph Clients
    pwa["Maker PWA<br/>React, offline outbox, &lt;150 KB"]
    portal["Portal<br/>React, buyer / coordinator / admin"]
    phone["Phone call (IVR)"]
  end
  subgraph GCP["GCP asia-south1"]
    lb["HTTPS LB<br/>TLS, HTTP/2, CDN, Cloud Armor"]
    web["web: nginx<br/>static apps"]
    api["api: FastAPI<br/>/v1 REST, SSE, webhooks, /p passports"]
    worker["worker: Arq<br/>callbacks, notifications, photo checks,<br/>due jobs, outbox relay"]
    redis[("Memorystore Redis<br/>rate limits, jobs, pub/sub")]
    gcs[("GCS<br/>encrypted photos and voice")]
    sm[["Secret Manager"]]
  end
  db[("PostgreSQL 16<br/>operator-provided<br/>events, projections, mandates")]
  pwa & portal --> lb
  phone --> tel["Telephony provider"] --> lb
  lb --> web
  lb --> api
  api --> db
  api --> redis
  api --> gcs
  worker --> db
  worker --> redis
  worker --> gcs
  api -. secrets .-> sm
  worker -. secrets .-> sm
```

## C4 level 3: API components

```mermaid
flowchart TB
  subgraph api["api (one process)"]
    routes["routes/<br/>identity, makers, orders, admin, hooks,<br/>voice, agents, quality, passport"]
    mw["middleware (pure ASGI)<br/>trace, CORS, brotli, headers, body limit,<br/>timeout, rate limit"]
    subgraph services["services/ (Sangama facade)"]
      ident[identity]
      cat[catalog and flags]
      mk[makers and privacy]
      mand[mandates]
      ord[orders: the guarded door]
      prod["production: saga compensations"]
      jobs[jobs]
      rep[reporting and signals]
      base["base: tx, idempotency, events,<br/>projections, reservations, locks"]
    end
    subgraph core["core/ (pure, frozen)"]
      guard[guard + guard_replan]
      alloc[allocator: MILP]
      mandates[mandates: HMAC]
      life[lifecycle: transition table]
      order[order: event fold]
      settle[settlement]
      rel[reliability: Monte Carlo]
      sig[signals: k-anonymity]
      audit[audit: hash chain]
    end
    agents["agents/<br/>buyer dialogue (LangGraph), discovery, check-in"]
    voice["voice/<br/>IVR state machine, prompts kn/en"]
    quality["quality/<br/>OpenCV + CIEDE2000 gate"]
    passport["passport/<br/>proof levels, QR"]
    adapters["adapters/<br/>telephony, WhatsApp, speech, LLM,<br/>payments, storage, SMS (+ mocks)"]
    store["db/<br/>models, event store with outbox, migrations"]
  end
  mw --> routes --> services
  agents --> ord
  voice --> mand & prod
  services --> core
  base --> store
  services --> adapters
  quality --> adapters
```

## Sequence: signing a mandate (missed call, then callback)

```mermaid
sequenceDiagram
  autonumber
  actor M as Maker
  participant T as Telephony
  participant A as API (voice)
  participant Q as Worker
  participant S as Services
  M->>T: missed call to cluster number
  T->>A: POST /v1/voice/missed-call (signed)
  A->>Q: enqueue place_callback (idempotency key)
  Q->>T: call her registered number (outbound only)
  T->>A: turn: call connects
  A-->>M: "Kannada 1, English 2"
  M->>A: 1, then consent 1, menu 1, design 1
  M->>A: says "sixty" (ASR hint, confidence 0.95)
  A-->>M: "You said 60. Press 1 if correct"
  M->>A: 1, 20#, 1, 200#, 1
  A-->>M: read-back of every number, "press 1 to agree"
  M->>A: 1
  A->>S: draft_mandate + confirm_mandate(digit 1, call_ref)
  S->>S: HMAC over exact terms, floor AES-GCM encrypted, MANDATE_CONFIRMED (digest only)
  A-->>M: "Saved. Nobody can commit you beyond it"
```

## Sequence: a quote

```mermaid
sequenceDiagram
  autonumber
  actor B as Buyer
  participant AG as Dialogue agent (LLM)
  participant O as orders.quote
  participant G as core.guard
  participant DB as Events + reservations
  B->>AG: "300 pieces at Rs 230 each?"
  AG->>O: read_guard_result(price) [read-only]
  AG->>O: propose_offer(price, message_to_buyer)
  O->>DB: advisory lock capacity:design
  O->>G: offer + all mandates + committed capacity
  G->>G: verify every HMAC and expiry, coverage, MILP plan, floors + fee
  alt refused
    G-->>O: SHORT / DATE_TOO_EARLY / PRICE_TOO_LOW + safe reason
    O->>DB: QUOTE_REFUSED
  else approved
    G-->>O: plan (makers, qty; no prices)
    O->>DB: QUOTED + HELD reservations (TTL) + projection
  end
  O-->>AG: decision only
  AG-->>B: render(guard view): the model's own text is discarded
```

## Sequence: withdrawal and re-plan (saga compensation)

```mermaid
sequenceDiagram
  autonumber
  actor M as Maker 3
  participant P as production.withdraw
  participant G as core.guard_replan
  participant DB as Events
  actor N as Backup maker
  M->>P: withdraw (any time)
  P->>P: finished stages? pay owed for them : nothing, never a penalty
  P->>DB: WITHDRAWN (to RE_PLANNING), her mandate revoked, reservations released
  P->>G: gap, kept lines (untouched), budget = price - kept pay - owed
  alt spare signed capacity fits
    G-->>P: new lines
    P->>DB: REPLAN_PROPOSED (unapproved, held with TTL)
    N->>P: approve her line
    P->>DB: MAKER_APPROVED, then RESUMED (back to the prior state)
  else not enough
    G-->>P: SHORT with safe reason
    P->>DB: REPLAN_GAP: coordinator sees suggestions; buyer sees "firm 240, 60 being re-sourced"
  end
```

## Sequence: settlement

```mermaid
sequenceDiagram
  autonumber
  actor C as Coordinator
  participant P as production.settle
  participant PAY as Aggregator (sandbox)
  participant DB as Events
  C->>P: settle
  P->>P: every lot PASS? no adjustment pending her decision?
  P->>P: payouts = agreed unit pay x qty + finished-stage pay + adjustments SHE approved
  P->>P: fee = price - payouts (>= 0)
  loop each maker
    P->>PAY: payout(maker, amount, key "payout:order:maker")
  end
  P->>DB: SETTLED (payouts, on-time outcome, forecast), reservations CONSUMED
  P->>DB: maker histories updated; analytics for calibration
```

## Key invariants and where they are enforced

| Invariant | Enforced in | Tested in |
|---|---|---|
| Nothing reaches a buyer without the guard | `services/orders.quote`, `agents/buyer_dialogue.render` | `test_guard`, `test_agents`, adversarial suite |
| No maker beyond her signed qty or share cap | `core/allocator` (MILP plus post-checks) | `test_allocator`, `test_properties` |
| Capacity never sold twice | reservations + `pg_advisory_xact_lock` | `test_order_flow`, `tests/integration/test_postgres.py` |
| History cannot be silently edited | append-only ORM guard, PostgreSQL triggers, hash chain | `test_lifecycle_audit` |
| One effect per request, call or webhook | idempotency table, webhook nonces, provider keys | `test_order_flow`, `test_auth_security`, chaos tests |
| Floors never leave the allocator | encrypted column, role-scoped views | `test_api`, `test_guard` |
| No automatic penalty | withdrawal and adjustment rules | `test_order_flow` |
