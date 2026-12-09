# Threat model (STRIDE) and OWASP mapping

**Scope.** API, workers, IVR and telephony webhooks, web apps, the database, object storage and the provider adapters.
**Assets, most valuable first:** the integrity of commitments (mandates, plans and the guard's decisions); makers' private floors and pay; personal data (phones, names, voice, photos); money movement instructions; the audit log; and buyer trust in the claims shown.

## Trust boundaries

```mermaid
flowchart LR
  subgraph Public internet
    B[Buyer browser]; M[Maker phone / PWA]; P[Passport viewer]; IdP[Buyer IdP]
  end
  subgraph Telecom & providers
    T[Exotel / Twilio]; W[WhatsApp]; S[Bhashini]; R[Razorpay]; L[Claude API]
  end
  subgraph SANGAMA (GCP project)
    LB[HTTPS LB + Cloud Armor] --> API[API]; API --> DB[(PostgreSQL)]; API --> Q[(Redis)]
    WK[Workers] --> DB; WK --> Q; API --> GCS[(Object storage)]
  end
  B & M & P --> LB; T & W & R -->|signed webhooks| LB
  WK --> T & W & S & R; API --> L
```

## STRIDE

| Threat | Example | Mitigations in this build | Residual / open |
|---|---|---|---|
| **S**poofing a maker | A caller spoofs her caller ID to sign or approve | Inbound calls can only request a callback. All commitments happen on calls we place to the registered number (ADR-017). Web login uses phone OTP matched to the coordinator-registered phone. | SIM swap on her number. Pilot mitigation: the coordinator re-verifies the number at each visit. |
| Spoofing a buyer or staff member | Stolen session | 15-min JWTs and rotating refresh tokens with reuse detection (the family is revoked). OTP attempt limits. OIDC for corporate buyers. | No device binding yet. |
| Spoofing a provider | Fake payment or telephony webhook | HMAC signature, ±300 s window, nonce de-duplication in the same transaction (ADR-013). Twilio signature verified. Exotel uses a secret passthru token over HTTPS. | Exotel does not sign requests; an IP allowlist at the LB is recommended. |
| **T**ampering with commitments | Editing a mandate's qty or floor in the DB | HMAC over the exact terms, verified on every use. The guard re-derives plans and never trusts input. | The platform holds the HMAC key (see LIMITS). |
| Tampering with history | Editing or deleting events | Append-only ORM guards, PostgreSQL triggers refusing UPDATE/DELETE/TRUNCATE, a global hash chain with `verify_chain()`, outbox FK. | A DBA with superuser can disable triggers; the chain still detects it. Anchor the chain head externally (open item). |
| Tampering by the AI | The model proposes below floors, invents claims, calls write tools | Two-tool allowlist, strict schemas, guard-only quotes, model text discarded, buyer copy rendered from the guard view (ADR-015). Adversarial suite: 0 violations. | New tools must go through review; a test enforces the allowlist. |
| **R**epudiation | A maker says "I never agreed" | Read-back plus keypad 1 on our outbound call. The mandate HMAC binds the call reference. Consent evidence per item. Events record the actor and trace id. | HMAC is not third-party non-repudiation; keep call recordings with consent. |
| **I**nformation disclosure of floors | A buyer or coordinator infers floors | Floors are AES-GCM encrypted, never in events or projections, never in buyer or coordinator views. Refusal reasons carry no numbers. Per-maker pay is hidden from coordinators. | Pro-rata pay leaks floor ratios to whoever sees payouts (admin only). |
| Disclosure of personal data | Phone numbers or voice leak | Field encryption, peppered lookup hashes, a data-access log on every decrypting read, a consent check at read time on the public passport, masked phones in views, logs carry no PII. | Backups contain ciphertext; key management lives in the KMS/Secret Manager. |
| Market-signal re-identification | Inferring one maker's price | Settled orders only, k ≥ 5 distinct makers, one value per maker, middle half, rounded, 7-day delay. | Small clusters will mostly see "not enough sales", by design. |
| **D**enial of service | Flooding OTP or quote endpoints | Token buckets per IP and per user, OTP resend limits, body limits, timeouts, Cloud Armor at the edge. | A Redis outage fails rate limiting open (documented). |
| Provider outage | Telephony, ASR or LLM down | Circuit breakers, retries with jitter, keypad fallback for ASR, coordinator handoff for the LLM, WhatsApp to SMS fallback. | |
| **E**levation of privilege | A maker acts for another maker; a buyer reads another's order | RBAC table plus row-level checks (`require_self`, buyer-owns-order returns 404, coordinator scoped to cluster). Dev header auth is refused in prod. | |

## OWASP Top 10 (2021)

| Risk | Where addressed |
|---|---|
| A01 Broken access control | `api/auth.py` permission table, `require_self`, buyer ownership, cluster scoping, tests in `tests/test_api.py` and `test_auth_security.py` |
| A02 Cryptographic failures | AES-256-GCM field encryption (`common/crypto.py`), HMAC-SHA256 mandates, TLS at the LB, HSTS, no secrets in the repo |
| A03 Injection | SQLAlchemy parameterised queries only; Pydantic strict models (`extra=forbid`); prompt-injection defences in the agent; HTML escaping in the passport |
| A04 Insecure design | Guard pattern, threat model, adversarial suite, human in the loop for quality and deductions |
| A05 Security misconfiguration | `Settings.validate()` refuses dev flags, SQLite and wildcard CORS outside dev; secure headers and CSP; non-root containers |
| A06 Vulnerable components | `pip-audit` (clean at build time), `npm audit`, Trivy image scan in CI |
| A07 Identification and authentication failures | OTP limits, refresh rotation with reuse detection, no account enumeration |
| A08 Software and data integrity failures | Hash-chained audit log, signed webhooks, pinned lockfiles, CI builds images |
| A09 Logging and monitoring failures | Structured JSON logs with trace ids, Prometheus alerts, data-access log, dead letters |
| A10 SSRF | Outbound calls go only to fixed provider hosts in adapters; no user-supplied URLs are fetched |

## OWASP API Security Top 10 (2023)

| Risk | Where addressed |
|---|---|
| API1 Broken object-level authorisation | Ownership checks on every order, mandate and maker route (404 for others' objects) |
| API2 Broken authentication | See A07 |
| API3 Broken object-property-level authorisation | Role-scoped view builders (`buyer_dict`, `board_dict`); floors and pay are never serialised for the wrong role; strict input models |
| API4 Unrestricted resource consumption | Rate limits, pagination caps (100), body limits, timeouts, photo size and decode bounds |
| API5 Broken function-level authorisation | Permission per operation, checked in the service layer (not only in routes) |
| API6 Unrestricted access to sensitive business flows | The guard; idempotency keys; OTP limits; capacity locks |
| API7 SSRF | See A10 |
| API8 Security misconfiguration | See A05 |
| API9 Improper inventory management | Versioned `/v1`, committed OpenAPI with a drift test |
| API10 Unsafe consumption of APIs | Provider responses parsed defensively; timeouts and circuit breakers; ASR output is never trusted for numbers |

## Security testing in this build

- **SAST:** bandit (0 findings after triage; low-severity false positives annotated `nosec` with reasons) and semgrep in CI.
- **Dependencies:** `pip-audit` (no known vulnerabilities when run), `npm audit` in CI.
- **Containers:** Trivy in CI.
- **Tests:** auth, RBAC, CSRF, webhook replay, tamper detection, injection-style agent attacks.
