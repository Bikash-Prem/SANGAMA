# Sell on SANGAMA: test report

## What changed
Server: `services/onboarding.py`, `services/listings.py`, `api/routes/sell.py`, migration `0005`, models, schemas, permissions, catalog photo field, erasure hook, demo seed, `maker:` bootstrap role.
Web: `screens/sell/*` (explainer, wizard, My shop, listing form, coordinator queue, admin sellers, messages, bell), entry points (landing, shop header and footer, Account, maker home), `components/BellSlot`.
Size budgets raised by measured amounts (reasons in `.size-limit.cjs`): maker first load 184 KB, kanban 83 KB, buyer-wizard 81.5 KB.

## How verified
- Backend: full suite passes; `tests/test_sell_onboarding.py` (33 tests): roles (buyer cannot list, maker cannot touch another's listing, unverified cannot publish, only a coordinator verifies, only an admin suspends); guard (weekly capacity, no double counting, price below minimum refused, plain refusals, nothing half-created); flow (apply, verify, list, approve, buyer sees it, orders within capacity, "240 of 300", pause hides, suspend and reinstate); photos (EXIF removed, spoofed files refused, public only when approved and consented, owner and rate checks); audit events present; notifications; admin export leaves out private prices; erasure clears the application; restart persistence on a database file; demo seed.
- Migration parity test passes (`0005` matches the models).
- Web: eslint, prettier, typecheck clean; unit tests 29; build and size budgets pass; default e2e 11/11; accessibility (axe, 360 and 1440) 72/72 including every new screen.
- Real browser run (Playwright, 420 px): visitor reads the explainer, new email applicant completes the wizard, coordinator verifies (refused without the in-person tick), maker signs in again as a maker, adds a product with a photo and signs capacity, coordinator approves photo and listing, buyer sees it in the picker with the approved photo, Kannada My shop and messages render.

## UNVERIFIED
- Kannada wording is machine-written and marked `[needs-review]`; staff and admin screens are English only.
- Real identity checking is not done: the coordinator compares the ID photo with the person by eye. There is no automated document or Aadhaar verification.
- Speech-to-text for the story depends on the phone browser; only the typed fallback was exercised.
- Not exercised: PostgreSQL migration of `0005` on a real database (the parity test uses SQLite), the Android app, real email delivery, upload of very large phone photos on a slow link.
- The guard rule change for listing designs (no per-maker share cap) is a product decision, see README.
- A verified maker must sign out and in again to receive a maker session.
- Orders on listings use the existing custom-order flow (quote, accept, production); shop-product stock (`/sell`) is a separate, older feature and is not linked to listings.
