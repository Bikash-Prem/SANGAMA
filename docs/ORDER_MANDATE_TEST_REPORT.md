# TEST REPORT: order agreement and reviews

## Changed
Backend: `core/order_mandate.py`, `core/order_mandate_pdf.py`, `core/review_filter.py`, `services/order_mandates.py`, `services/reviews.py`, `services/shop.py`, `services/production.py`, `services/base.py`, `services/jobs.py`, `services/orders.py`, `services/demo_scenario.py`, `db/models.py`, `db/order_mandate_triggers.py`, migrations 0007 and 0008, `api/routes/order_mandates.py`, `api/routes/reviews.py`, `api/routes/shop.py`, `api/schemas.py`, `api/auth.py`, `api/app.py`, `common/config.py`, `scripts/dev_server.py`, `scripts/serve_demo.py`, dependencies (`pyproject.toml`, `requirements-runtime.txt`, `requirements.lock`), font `core/fonts/`.
Web: `screens/orderMandate/*`, `screens/reviews/*`, maker/tracker/kanban/shop/sell wiring, `App.tsx`, i18n, `.size-limit.cjs`, e2e specs.
Docs: README, `docs/ORDER_MANDATE.md`, `docs/API.md`, `docs/openapi.json`, `docs/TRANSLATIONS_REVIEW.md`.

## Verified (run locally)
- Full Python suite (minus the two exclusions below): passes after fixing one test that expected the old public capacity (the seeded DEMO order now promises 180 pieces).
- Migration/ORM parity, immutability triggers, audit entries, access matrix, idempotency, PDF text (via pypdf), EXIF stripping, demo seed (one SIGNED, one SENT, one DECLINED v1; demo review labelled and not counted).
- Browser (Edge): maker signs (wrong code refused), staff and buyer views, product page with demo review, moderation queue; axe: 0 critical or serious at 360 and 1440 px on the new screens.
- `tsc` clean; production build within the size budgets (maker 186 KB, tracker 81 KB, raised with reasons).
- Two bugs found by running it: two service mixins shared helper names (`_mine`, `_scope`); fixed by renaming.

## UNVERIFIED
- GitHub CI (including Trivy and pip-audit on the new dependencies).
- Native-device text-to-speech and a real Kannada voice.
- Kannada wording (templates and UI strings are `[needs-review]`).
- Persistence across restart on the live demo (in-memory until the Neon database).
- Write-review form in a browser (covered by API tests only; no delivered order exists for a fresh buyer in the e2e data).

## Not run / known failures not caused by this work
- `tests/test_properties.py` (hypothesis DLL blocked locally).
- `test_redis_rate_limiter_with_fakeredis` fails locally on untouched code.
- `npx vitest run` fails 6 tests locally with "location/localStorage is not defined"; the same failures occur with my changes stashed.
- Pre-existing: maker header sign-out button label vs visible text (axe `label-content-name-mismatch`); local `demo.full` first test and `roles.smoke` shop-home (shared sign-in session); neither is in CI.
