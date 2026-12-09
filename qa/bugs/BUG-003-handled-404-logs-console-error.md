# BUG-003: handled 404 responses still produce a console error

- Screens: passport-404 (`/passport/doesnotexist`) and tracker for a SETTLED order with no passport yet
- Severity: low (UI handles the 404 correctly; the spec rule fails on any console error)
- Status: OPEN (re-verified round 3, 2026-12-06)
- Steps: (a) open `/passport/doesnotexist` signed out. (b) After `settle` and before `passport`, open `/buyer/orders/<id>` as buyer1.
- Expected: no console error (for example probe with a call that does not 404, or the API returns 200 with empty body for "no passport").
- Actual: Chromium logs `Failed to load resource: the server responded with a status of 404 (Not Found)` for `GET /p/doesnotexist.json` (a) and `GET /v1/orders/ord_5ec0768639f6/passport` (b), 3 of 3 widths each.
- Evidence: `web/e2e/round2-results.json` records "passport-404" and the first "tracker" run; `screenshots/passport-404/round2-*.png`. (a) is a legitimate 404 page, so a console error there may be accepted by the Design Director; (b) is an expected state and should not log.

## Re-verification round 3 QA (2026-12-06)
Still reproduces. Console error `Failed to load resource: ... 404` plus `404 GET /v1/orders/ord_b5d129782ece/passport` at 360, 768 and 1440 on: tracker after settle before passport; kanban drawer for the same order (opened before passport, 3 of 3 widths), and the drawer Settle click in `web/e2e/r3i10.mjs` (1 console error). `/p/doesnotexist.json` 404 on passport-404 at all 3 widths. After the passport exists, the same screens are clean (kanban-drawer reshoot: 0 errors). Evidence: `screenshots/tracker/round3-*` (first run), `screenshots/passport-404/round3-*`, output of `web/e2e/r3e.mjs`.
