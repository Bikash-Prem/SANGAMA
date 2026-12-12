# SANGAMA

A voice-first virtual workshop. Many small artisans fulfil one bulk order together, under **Signed Capacity Mandates**: each maker states how many pieces she can make, by when, the least she accepts and until when, hears it read back, and confirms with keypad 1. Nothing and no one, AI included, can commit her beyond it.

- **Pilot:** Channapatna wood and lacquer toys. Craft schemas cover weaving, wood, clay and metal.
- **It is not a marketplace.** It sells reliable, accountable capacity from a cluster.
- **The AI never decides.** The buyer-dialogue agent proposes; one deterministic function, `guard()`, decides; buyers see only what the guard returned.

> **All data in this repository, demo and reports is synthetic.** See `docs/LIMITS.md` before showing it as working.

## Start in one command (demo, no database needed)

```bash
docker compose up
```

- Portal (buyer / coordinator / admin): http://localhost:8380 (use "Demo sign-in")
- Maker app (Kannada first, works offline): http://localhost:8381 (use "ಡೆಮೊ")
- API and OpenAPI docs: http://localhost:8000/docs

The demo API keeps everything **in memory**: it creates no database and forgets everything when stopped. It is seeded with **synthetic** craft schemas and four makers who have each signed 60 pieces, so you can reproduce the "only 240 of 300" refusal.

The 5-minute story in the terminal: a 300-piece order, the 240/300 refusal, a fifth maker signing by (mock) phone call in Kannada, the quote, a withdrawal and re-plan, the quality check, sandbox settlement, and the craft passport QR:

```bash
bash scripts/demo.sh
```

## Run with your own database

SANGAMA never creates a database (ADR-003). Bring PostgreSQL 16, then:

```bash
cp .env.example .env              # put your DATABASE_URL and secrets in .env (never commit it)
docker compose run --rm migrate   # alembic upgrade head against YOUR database
docker compose --profile app up   # API on :8001 + worker + Redis
```

Without Docker: Python 3.11 and Node 22.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-runtime.txt && .venv/bin/pip install -e ".[dev]"
alembic upgrade head                                   # uses DATABASE_URL from .env
uvicorn api.app:app --port 8000                        # API
arq workers.arq_worker.WorkerSettings                  # worker (needs REDIS_URL), or: python -m workers.local
cd web && npm ci && npm run dev:portal                 # and npm run dev:maker
```

Every external service is behind a port with a mock, so it all runs with no API keys. To use the real ones, set `SANGAMA_TELEPHONY=exotel|twilio`, `SANGAMA_WHATSAPP=meta`, `SANGAMA_SPEECH=bhashini`, `SANGAMA_LLM=anthropic` (Claude Opus 5.5) or `SANGAMA_PAYMENTS=razorpay` (test keys only) and supply their keys (`.env.example`).

## Tests

```bash
pytest                                     # unit, property, integration (in-memory), chaos, adversarial, calibration
TEST_DATABASE_URL=postgresql+psycopg://... pytest tests/integration   # against YOUR empty test database
cd web && npm test && npm run e2e          # component + a11y, Playwright e2e (portal desktop, maker 360 px, offline)
locust -f sim/locustfile.py ...            # load (see reports/load.md)
python -m sim.adversarial                  # 100 scripted buyers vs the agent and guard
python -m sim.calibration                  # predicted vs simulated on-time outcomes
```

## Deploy free (Render)

Follow [docs/DEPLOY_RENDER.md](docs/DEPLOY_RENDER.md). Environment variables (names only):
`SANGAMA_ENV`, `SANGAMA_SIGNING_KEY`, `SANGAMA_FIELD_KEY`, `SANGAMA_PII_PEPPER`, `SANGAMA_JWT_SECRET`,
`SANGAMA_METRICS_TOKEN`, `SANGAMA_SMS`, `SANGAMA_DEMO_LOGINS`, `SANGAMA_BOOTSTRAP_STAFF`,
`SANGAMA_BUYER_PHONE_SIGNUP`, `SANGAMA_GOOGLE_CLIENT_ID`.

Optional GitHub settings: the variable `APP_URL` turns on the keep-warm ping, and the secret
`RENDER_DEPLOY_HOOK_URL` deploys `main` after the Python tests pass. `/health` reports whether the
database answers.

## Known free-tier limits

Check each against the provider's current terms.

- **Data is not yet permanent.** The hosted demo keeps its database in memory: a restart, redeploy or
  sleep erases accounts, orders and sign-ins. There is no backup or restore yet.
- Render free web service: sleeps after about 15 minutes idle and has a monthly allowance of instance hours.
- GitHub scheduled workflows can run late, and stop after 60 days without repository activity.

## What is simulated

Phone calls, WhatsApp, speech, the AI model, payments and SMS. Test phone numbers sign in with a fixed
code and nothing is texted. All makers, orders and prices are synthetic; no real artisan or buyer has used it.

## Security notes

- `guard()` alone approves or refuses offers. AI output is a suggestion.
- Roles are checked on the server (`tests/test_access_matrix.py`).
- Admins can export or delete a maker's or a buyer's data.
- Known open item: `orjson` has advisories with no fixed release. The app no longer calls it, but
  `langgraph` still installs it, so `pip-audit` reports it.

## Repository map

| Path | What |
|---|---|
| `core/` | Frozen pure rules: mandates (HMAC), allocator (MILP), guard, lifecycle, event fold, settlement, reliability, signals, audit chain |
| `services/` | Application services by bounded context behind the `Sangama` facade |
| `api/` | FastAPI `/v1`, auth, RBAC, middleware, SSE, webhooks, metrics |
| `adapters/` | Telephony, WhatsApp, speech, LLM, payments, storage, SMS: real plus mock |
| `agents/` | Buyer dialogue (LangGraph, guarded), discovery, check-in |
| `voice/` | IVR state machine and Kannada and English prompts, simulator |
| `quality/` | OpenCV + CIEDE2000 photo gate (flags only) |
| `passport/` | Public craft passport and QR |
| `workers/` | Task runtime (retries, DLQ), outbox relay, Arq worker |
| `db/` | Models, event store, Alembic migrations, synthetic seed |
| `web/` | Design system, portal, maker PWA, Playwright e2e |
| `infra/` | Dockerfiles, Helm chart, Terraform (GCP), observability as code |
| `sim/`, `reports/` | Adversarial suite, calibration, load tests, and their results |
| `docs/` | Architecture (C4), API, decisions (ADRs), threat model, SLOs, runbooks, privacy (DPDP), UX, limits |

## Documentation

`docs/ARCHITECTURE.md` · `docs/API.md` · `docs/DECISIONS.md` · `docs/THREAT_MODEL.md` · `docs/SLO.md` · `docs/RUNBOOKS.md` · `docs/PRIVACY.md` · `docs/UX.md` · `docs/LIMITS.md` · `infra/README.md`
