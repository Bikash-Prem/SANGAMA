# QA acceptance run: web app (apps/web) against real API

Setup: API `scripts/dev_server.py --port 8002 --makers 4`, vite dev server `:5177` (proxy to :8002), Chromium, 1 worker, retries 0.
Command: `cd web && node scripts/run.mjs playwright test -c playwright.web.config.ts`
Specs: `web/e2e/web/demo.full.spec.ts` (2 tests), `roles.smoke.spec.ts` (13 tests), `a11y.spec.ts` (38 tests). Total 53 tests per run.

## Raw counts (valid runs)

| Run | passed | failed | flaky | skipped | duration | raw output |
|---|---|---|---|---|---|---|
| 1 | 48 | 5 | 0 | 0 | 9.0 min | run1.txt, run1.json |
| 2 | 48 | 5 | 0 | 0 | 9.0 min | run2.txt, run2.json |
| 3 | 48 | 5 | 0 | 0 | 9.0 min | run3.txt, run3.json |

The same 5 tests fail in all 3 runs. Nothing is flaky.

## Failing tests (identical in runs 1, 2, 3)

| Test | Reason | Bug |
|---|---|---|
| a11y `axe @360 > landing @360` | serious: nested-interactive (map `role=img` holds focusable markers), serious: label-content-name-mismatch (2 marker buttons named "Map marker") | BUG-012 |
| a11y `axe @1440 > landing @1440` | same two violations | BUG-012 |
| a11y `axe @360 > kanban @360` | serious: label-content-name-mismatch on order cards (`#card-<id>`) | BUG-013 |
| a11y `axe @1440 > kanban @1440` | same | BUG-013 |
| roles.smoke `demo` | DEAD CONTROL: "Steps" button on `/demo` at 1440 (`lg:pointer-events-none`, click times out; keyboard toggles state with no visible effect) | BUG-011 |

## Passing, as required

- `demo.full.spec.ts` > full story: Reset, 10 steps through the UI, verbatim "only 240 of 300", fifth maker, "Approved quote" count 0 until step 3, buyer_accept, 5 makers approve, withdrawal -> RE_PLANNING, replan -> IN_PRODUCTION, quality -> QUALITY_CHECK (all PASS), settle -> SETTLED with 5 paid, passport link opens `/passport/<id>` showing "Made by 5 makers" and a proof chip. `GET /v1/board/<id>` checked after every step. Buyer tracker (Progress stepper, "Quote accepted", re-planning text, "Delivered and settled"), coordinator kanban card and drawer also driven.
- `demo.full.spec.ts` > maker approves on `/maker`: state built by demo API to buyer_accept, sign in as maker1 at 360 wide, press Yes, backend line approved, remaining makers approved by API, order APPROVED, tracker says so.
- No console error/warning, pageerror, unhandled rejection or unhandled 4xx/5xx in any passing test.

## Axe (critical / serious) per screen, same in all 3 runs; raw JSON in `qa/results/axe/<screen>-<width>.json` (run 3) and `axe-run1..3/`

All screens 0 critical, 0 serious at both 360 and 1440, except:
- landing: 0 critical, 2 serious (360 and 1440)
- kanban: 0 critical, 1 serious (360 and 1440)
Screens covered: landing, signin, demo, passport, passport-404, notfound, buyer-home, buyer-new, tracker-open, tracker-settled, maker-home, maker-earnings, kanban, kanban-drawer (order route), admin-clusters, admin-crafts, admin-fees, admin-privacy, admin-audit.

## Bugs filed (this task)

BUG-009 demo step maker_approvals 409 after in-app approval (API; found while writing the spec, reproduced with curl, no failing test because the spec avoids that sequence)
BUG-010 kanban drawer says "Waiting for the buyer to accept it" after the buyer accepted (observed in drawer text; no failing test)
BUG-011, BUG-012, BUG-013 as above.

## Invalid runs (not counted; kept in `invalid/`)

Infrastructure faults, not product results: the vite dev server on :5177 died mid-run twice (http-proxy ECONNRESET crash in vite's ws proxy, once during `/admin/privacy`), once after the machine slept (8.0 h), and one run overlapped with an orphaned earlier Playwright process that reset the shared API. Those runs showed ERR_CONNECTION_REFUSED / 404 on orders. A `vite_supervisor.sh` restarted vite if it died during the final runs (`vite_restarts.log` absent = it never had to).
`invalid/superseded-before-maker-fix/`: 3 earlier valid-looking runs (48/5/0/0) before the smoke spec's language handling was fixed (the maker route was only 3 of 7 controls clicked); superseded by the final runs above.

## Not run

- Kannada UI smoke (spec clears language to default each time; maker route default language is Kannada and is covered; buyer/coordinator/admin only in English).
- Offline/PWA paths, SSE/WebSocket fallback behaviour, real OTP sign-in success path (only the wrong-code path), drag-and-drop on kanban (dnd), Erase maker and Sign out clicks (skipped by design), external `tel:` link, 768 width.
- Screenshots at 360/768/1440 and `screenshots/INDEX.md`: not produced in this task.
- The existing old-portal specs (`portal.spec.ts`, `maker.spec.ts`) were not run and not touched.
