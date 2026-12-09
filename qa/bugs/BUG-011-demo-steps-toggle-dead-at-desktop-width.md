# BUG-011: demo "Steps" heading button is a focusable control that does nothing at desktop width

- Screen: `/demo` at 1440 (class `lg:pointer-events-none lg:min-h-0`)
- Severity: low (a11y and dead control)
- Status: OPEN
- Test: `web/e2e/web/roles.smoke.spec.ts` > `demo` (DEAD CONTROL "Steps")
- Steps: open `/demo` at 1440 wide. A `button[aria-expanded=false][aria-controls=demo-steps-list]` labelled "Steps" is exposed to the accessibility tree and keyboard focus.
- Expected: at `lg` the list is always shown, so the toggle is removed from the tab order and accessibility tree (not a button), or it works.
- Actual: mouse clicks are blocked by `pointer-events-none` (Playwright click times out); keyboard Enter toggles `aria-expanded` with no visible change, because the list is `lg:block` regardless of state. Screen reader users hear a button that lies.
- Evidence: `qa/results/run1.txt` (smoke, demo), failure text "DEAD CONTROL Steps: click failed ... pointer-events".
