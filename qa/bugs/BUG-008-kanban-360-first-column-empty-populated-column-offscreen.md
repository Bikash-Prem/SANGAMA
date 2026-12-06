# BUG-008: kanban at 360 px opens on the empty "Mandate pending" column; the populated column is off-screen

- Screen: kanban (`/coordinator`), 360 px
- Severity: medium (the only screen a coordinator on a phone sees shows "No orders here" even when the board has orders)
- Status: OPEN
- Found: round 3 screenshots, 2026-12-06
- Steps: reset, run demo steps to maker_approvals (one order Confirmed). Open `/coordinator` at 360x780.
- Expected: the chip with a count (Confirmed 1) is selected or scrolled into view, or the first non-empty column is shown.
- Actual: first column "Mandate pending 0" with "No orders here" fills the view; the Confirmed card is cut at the right edge (only "Lac", "300" visible) and the chip row is clipped after "Confirmed 1". The same happens for In production, QC and Dispatched (those chips are fully off-screen).
- Evidence: `screenshots/kanban-confirmed/round3-360.png`, `screenshots/kanban-production/round3-360.png`, `screenshots/kanban-qc/round3-360.png`, `screenshots/kanban/round3-360.png`.

## Fix applied 2026-12-06 (awaiting QA re-verification; status stays OPEN until QA closes it)
- At widths under 1280 px the board opens once on the first column that has a card.
