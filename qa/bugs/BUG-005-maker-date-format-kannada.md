# BUG-005: maker date renders as "ಜನ 5,2027"

- Screen: maker (`/maker`, maker1, Kannada UI)
- Severity: low
- Status: CLOSED
- Actual: deadline shows "ಜನ 5,2027" (month abbreviation, no space after comma, no Kannada-style day/month/year order). Elsewhere (en) the format is "5 Jan 2027".
- Expected: consistent, readable date (for example "5 ಜನ 2027").
- Evidence: `screenshots/maker-active/round2-360.png`.

## Closure (QA round 3, 2026-12-06)
`screenshots/maker-active/round3-360.png` and `-1440.png` (opened by QA): deadline renders "5 ಜನವರಿ 2027" (full month name, space after day, comma-free). Also in `maker-approval/round3-*` and the earnings screens no longer show the abbreviation form. Re-run via `web/e2e/r3e.mjs`. Closed.
