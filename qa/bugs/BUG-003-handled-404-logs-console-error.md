# BUG-003: handled 404 responses still produce a console error

- Screens: passport-404 (`/passport/doesnotexist`) and tracker for a SETTLED order with no passport yet
- Severity: low (UI handles the 404 correctly; the spec rule fails on any console error)
- Status: OPEN
- Steps: (a) open `/passport/doesnotexist` signed out. (b) After `settle` and before `passport`, open `/buyer/orders/<id>` as buyer1.
- Expected: no console error (for example probe with a call that does not 404, or the API returns 200 with empty body for "no passport").
- Actual: Chromium logs `Failed to load resource: the server responded with a status of 404 (Not Found)` for `GET /p/doesnotexist.json` (a) and `GET /v1/orders/ord_5ec0768639f6/passport` (b), 3 of 3 widths each.
- Evidence: `web/e2e/round2-results.json` records "passport-404" and the first "tracker" run; `screenshots/passport-404/round2-*.png`. (a) is a legitimate 404 page, so a console error there may be accepted by the Design Director; (b) is an expected state and should not log.
