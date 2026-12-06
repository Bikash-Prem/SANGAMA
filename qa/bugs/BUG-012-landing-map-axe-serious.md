# BUG-012: landing cluster map has two serious axe violations

- Screen: `/` at 360 and 1440
- Severity: serious (axe)
- Status: OPEN
- Test: `web/e2e/web/a11y.spec.ts` > `axe @360 > landing @360` and `axe @1440 > landing @1440`
- Findings:
  1. `nested-interactive`: `<div role="img" aria-label="Map of clusters" class="... maplibregl-map">` has focusable descendants (the marker buttons).
  2. `label-content-name-mismatch` (2 nodes): marker `<button aria-label="Map marker">` shows the cluster name as text, but its accessible name is the generic "Map marker", so voice-control users cannot say the visible name.
- Expected: map container is not `role="img"` when it holds buttons; marker buttons are named by their visible text (or aria-label starts with it).
- Evidence: `qa/results/axe/landing-360.json`, `qa/results/axe/landing-1440.json`; run output in `qa/results/run1.txt`.
