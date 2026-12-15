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

- **Free database.** The hosted demo stores accounts and orders in Render's free PostgreSQL: 1 GB, no
  backups, and it expires 30 days after creation unless upgraded (see docs/DEPLOY_RENDER.md).
- Render free web service: sleeps after about 15 minutes idle and has a monthly allowance of instance hours.
- GitHub scheduled workflows can run late, and stop after 60 days without repository activity.

## Sell on SANGAMA

A maker onboarding and listing flow, like a marketplace's "sell with us", under SANGAMA's rules. Nothing about the guard changes: only fixed code approves or refuses offers.

**The flow.** Landing page, shop header and footer, and the Account page have **Sell on SANGAMA** (`/become-a-seller`: who can sell, how it works, what is simulated). Sign in, then `/seller/apply`: four short steps (about you, story, three separate consents, send), Kannada first, saved at each step so you can leave and resume. A coordinator verifies you at `/coordinator/sellers`. Then **My shop** (`/seller/shop`): add a product with 1 to 6 photos, sign capacity, pause with "I'm full". A coordinator approves each listing and each photo. Buyers see LIVE listings in the custom-order picker with the guard's signed, unreserved capacity.

**States.** Maker: `DRAFT, SUBMITTED, VERIFIED, REJECTED (reason shown, can reapply), SUSPENDED`. Listing: `DRAFT, PENDING_REVIEW, LIVE, PAUSED, REJECTED, ARCHIVED`. Photo: `PENDING, APPROVED, REJECTED` (public only when approved and the maker agreed to show photos; otherwise the "Photo not licensed for display" placeholder stays).

**Rules (fixed code, plain-language refusals).** Pieces 1 to 100000; ready-by date in the future and within 90 days; lowest price at least Rs 1; made-to-order pieces cannot exceed pieces a week times weeks; two listings cannot sell the same pieces twice (sum of signed pieces by each date must fit the maker's weekly capacity); a maker must be VERIFIED; the maker must confirm a plain read-back. Editing capacity signs a new version and retires the old one (refused while part of it is promised to an order). Roles are enforced on the server, with 404 for other people's records. Every change is in the hash-chained audit log. Uploads: JPEG, PNG or WebP only, 2 MB, structure checked, EXIF/XMP/IPTC/text chunks stripped, rate limited (30 photos and 10 listings an hour).

**Proof before selling.** Signing in is not enough: a maker cannot list or sign capacity until a coordinator has verified them (proof above, then an in-person check).

**What is simulated (labelled on screen).** Verification is a demo check: the applicant adds 2 to 4 work photos, one ID photo (Aadhaar, PAN, voter ID or other, with their separate consent), a reference person and an optional craft credential number; a coordinator checks them, meets the person and ticks "met in person" and "proof checked". The ID photo is stored encrypted, only the verifying coordinator of that cluster can open it (each open is audited), and it is deleted the moment a decision is made (also on erasure). No bank account or card is ever collected. Payments are test money. Calls and WhatsApp are simulated. In-app messages are real. Speaking the story uses the phone browser's speech-to-text; no audio is sent to or kept by us.

**Demo (local).** `python scripts/dev_server.py` seeds two labelled demo makers: **Demo maker (verified)** with a live listing and signed capacity (dev id `demo-verified`), and **Demo maker (waiting for verification)**. Use the dev role switcher: coordinator opens *Seller approvals* and verifies or rejects; maker opens *My shop*. To walk the whole flow: sign in with a new email address as a buyer, open *Sell on SANGAMA*, apply, switch to coordinator and open the proof and verify (tick the three boxes), sign in again as that maker, add a product, switch to coordinator and approve the photo and the listing, then open *New custom order* as a buyer.

**Hosted demo.** Demo logins `+919800000101` (verified) and `+919800000102` (waiting) are seeded; add them to `SANGAMA_DEMO_LOGINS` with codes of your choice to sign in. With free email codes (`SANGAMA_MAIL=smtp`) any email address can apply.

**Decision to review.** The "no maker above 40% of an order" cap is lifted for listing designs only, because a listing is one maker's product the buyer chose (otherwise one maker could never cover more than 40% of an order). Signed capacity and every price rule are unchanged. To restore the cap, remove the `_is_listing_design` branch in `guard_config` (`services/base.py`).

See `docs/SELL_TEST_REPORT.md` for what was tested and what is UNVERIFIED.

## What is simulated

Phone calls, WhatsApp, speech, the AI model, payments and SMS. Test phone numbers sign in with a fixed
code and nothing is texted. All makers, orders and prices are synthetic; no real artisan or buyer has used it.

## Security notes

- `guard()` alone approves or refuses offers. AI output is a suggestion.
- Roles are checked on the server (`tests/test_access_matrix.py`).
- Admins can export or delete a maker's or a buyer's data.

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
