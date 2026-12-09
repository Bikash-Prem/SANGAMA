# Round 3 interactions (live API :8000, dev server :5175, 2026-12-06)

Driven by Playwright scripts in `web/e2e/r3p.mjs`, `r3i1.mjs` to `r3i22.mjs` (ad-hoc node scripts, not a spec suite). Console errors/warnings and non-GET responses were logged per run. Evidence is script stdout (captured in this session) plus screenshots in `screenshots/_i/`. Not recorded as a pass/fail suite run: no `playwright test` counts exist for this round.

Result key: PASS / FAIL. Totals are at the bottom of the table (17 rows, numbered 1 to 16 with 2a and 2b).

| # | Action | Expected | Actual | Result | Evidence |
|---|---|---|---|---|---|
| 1 | buyer1 submits wizard (Lacquered rattle, 120 pcs, 15 Feb 2027, 7 days) | POST /v1/orders 201, redirect to tracker | `201 POST /v1/orders`, URL `/buyer/orders/ord_f3610060cbf3`, state SOURCING, no console errors | PASS | `r3p.mjs` |
| 2a | coord1 quotes from drawer, refusal path (typed 1) | guard refusal shown | `200 POST .../quote`, card "Price below what makers accept / PRICE_TOO_LOW", no errors | PASS | `r3i1.mjs`, `screenshots/_i/quote-refuse.png` |
| 2b | coord1 quotes from drawer, approval path (typed 250 per piece as labelled, 120 pcs) | APPROVED | PRICE_TOO_LOW (body `price_paise` 25000, total not per piece). Typing the order total 15000 for 60 pcs: APPROVED, state QUOTED (`r3i11.mjs`) | FAIL for the labelled input, PASS only with total | BUG-006, `r3i2.mjs` |
| 3 | buyer1 clicks "Accept quote" on tracker | 200 /accept, makers' lines pending | `200 POST /accept`, state QUOTED, lines maker4 24, maker3 48, maker2 48 not approved | PASS | `r3i4.mjs` |
| 4 | maker3 approves (Kannada UI, "ಹೌದು") | 200 approve | `200 POST .../makers/maker3/approve`, no errors | PASS | `r3i6.mjs` |
| 5 | Offline queue: maker4 offline in Playwright (`setOffline`), click approve; go online | no request offline, banner "saved, will send (1 pending)"; replay on reconnect | offline: 0 requests, banner shown, line says "saved on phone, waiting to send"; online: `200 POST .../maker4/approve`, board maker4 approved true, banner "1 saved answer went" | PASS | `r3i5.mjs`, `screenshots/_i/m4-offline.png`, `m4-online.png` |
| 6 | maker2 approves | (done via API, not UI) | `200` via API; not a UI interaction | not run in UI | `r3i6.mjs` |
| 7 | coord1 "Start production" in drawer (order APPROVED) | 200 start-production, IN_PRODUCTION | `200 POST .../start-production`, board IN_PRODUCTION | PASS | `r3i7.mjs` |
| 8 | maker3 check-in: +2 turning, "save count" | optimistic saved count, 200 checkin | counter shows "saved: 2" immediately, `200 POST .../checkin`, board `stages_done` maker3 turning 2, no errors | PASS | `r3i7.mjs`, `screenshots/_i/m3-checkin.png` |
| 9 | coord1 "Start quality check" while makers had not reported | control disabled with reason | disabled (aria-disabled, text "3 makers have not reported"); enabled after all three reported (check-ins posted via API) | PASS (gating correct) | `r3i8.mjs`, `r3i9.mjs` |
| 10 | coord1 "Start quality check" after all reported | 200 start-qc, QUALITY_CHECK | `200 POST .../start-qc`, state QUALITY_CHECK, Pass/Rework/Replace per maker | PASS | `r3i9.mjs` |
| 11 | coord1 Pass for each maker lot, then "Settle and dispatch" | 200 quality x3, 200 settle, SETTLED | maker4 lot passed in an earlier script slip (a 3x click on the same maker), maker3 and maker2 `200 quality`, `200 POST /settle`, state SETTLED. A console error `404` appeared (passport lookup, BUG-003) | PASS with 1 console error (BUG-003) | `r3i10.mjs` |
| 12 | Drag card from Confirmed to In production on the board (dnd-kit, mouse down/move/up) | 200 start-production | `200 POST /v1/orders/ord_7f03867f7ba9/start-production`, state IN_PRODUCTION, no errors | PASS | `r3i13.mjs`, `screenshots/_i/drag-mid.png`, `drag-after.png` |
| 13 | maker decline: "ಇಲ್ಲ" then "back" | no request, returns to job | no request, job still shown | PASS | `r3i16.mjs` |
| 14 | maker3 decline confirm ("ಬೇಡ ಎನ್ನಿ") | 200 decline | `200 POST .../maker3/decline`, page shows "You said no / no job today"; order back to SOURCING with no lines | PASS | `r3i16.mjs`, `screenshots/_i/declined.png` |
| 15 | admin edits channapatna fee: 5000 bps then 1200 bps | 5000 rejected (limit 3000), 1200 saved | 5000: "Enter whole basis points from 0 to 3000", no request; 1200: `200 PUT /v1/admin/clusters/channapatna`, table shows 12%; reset restores 10% | PASS | `r3i18.mjs`, `screenshots/_i/admin-saved.png` |
| 16 | admin "Verify chain" on /admin/audit | 200 verify, result shown | result "Chain intact: 13 events", note "API does not report the head hash yet", no errors | PASS | `r3i18.mjs`, `screenshots/_i/admin-verify.png` |

Counts: 17 rows. 15 passed (14 clean, plus row 11 with a tracked console error from BUG-003), 1 FAIL (row 2b, BUG-006), 1 not run in UI (row 6, done via API).

## Not reachable or not done
- Dead-control sweep (round2-controls.json style) was not re-run in round 3: not run.
- Quote refusal via drawer for a SHORT result (not enough capacity): hit only via API (row output "SHORT" in `r3i14.mjs`), not via UI.
- Maker "I cannot finish" (withdraw) from the maker screen: not run (withdrawal was driven by the demo step in the capture phase).
- Buyer revise (Split delivery / Later date / Smaller order buttons on a refused tracker): not run.
- Playwright `test` run counts (passed/failed/flaky/skipped): not run this round; the existing specs `web/e2e/portal.spec.ts` and `maker.spec.ts` were not executed.
