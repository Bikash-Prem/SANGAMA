# BUG-005: maker date renders as "ಜನ 5,2027"

- Screen: maker (`/maker`, maker1, Kannada UI)
- Severity: low
- Status: OPEN
- Actual: deadline shows "ಜನ 5,2027" (month abbreviation, no space after comma, no Kannada-style day/month/year order). Elsewhere (en) the format is "5 Jan 2027".
- Expected: consistent, readable date (for example "5 ಜನ 2027").
- Evidence: `screenshots/maker-active/round2-360.png`.
