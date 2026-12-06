# BUG-013: kanban cards fail axe label-content-name-mismatch

- Screen: `/coordinator` at 360 and 1440
- Severity: serious (axe)
- Status: OPEN
- Test: `web/e2e/web/a11y.spec.ts` > `axe @360 > kanban @360` and `axe @1440 > kanban @1440`
- Finding: each card is `role="button"` with `aria-label="Order <REF>, <design>, <state>. Press Enter to open, Space to move."`. The visible text (quantity, "Firm", "Needed by" ...) is not part of that name, so axe reports `label-content-name-mismatch` on every card (`#card-<order_id>`).
- Expected: accessible name contains the visible label text, with the long instructions moved to `aria-describedby`.
- Evidence: `qa/results/axe/kanban-360.json`, `qa/results/axe/kanban-1440.json`; `qa/results/run1.txt`.
