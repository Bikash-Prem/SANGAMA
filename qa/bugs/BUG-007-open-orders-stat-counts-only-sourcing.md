# BUG-007: board stat "Open orders" shows 0 while orders are quoted, approved, in production or in QC

- Screen: kanban (`/coordinator`), role coord1
- Severity: low to medium (headline number contradicts the board below it)
- Status: OPEN
- Found: round 3 screenshots, 2026-12-06
- Steps: reset, run steps request_300, fifth_maker_signs, quote, buyer_accept, maker_approvals. Open `/coordinator`.
- Expected: "Open orders" is at least 1 (one order is in the Confirmed column).
- Actual: "Open orders 0 orders". `GET /v1/board/summary` returns `open_orders` 1 for SOURCING only, then 0 as soon as state is QUOTED, APPROVED (same 0 for IN_PRODUCTION and QC in the screenshots), with `total_orders` 1. The UI shows `open_orders` under a label that reads as "all not finished".
- Evidence: `screenshots/kanban-confirmed/round3-1440.png`, `screenshots/kanban-production/round3-1440.png`, `screenshots/kanban-qc/round3-1440.png` (card in column, stat 0); API output of `web/e2e/r3i21.mjs`.

## Fix applied 2026-12-06 (awaiting QA re-verification; status stays OPEN until QA closes it)
- UI now computes open orders from by_state (everything except SETTLED and LAPSED). The API field open_orders still means "being sourced"; unchanged.
