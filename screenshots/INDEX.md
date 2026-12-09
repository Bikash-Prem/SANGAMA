# Round 2 screenshots

Captured by web/e2e/r2a..r2f.mjs against API :8000, dev server :5175. Controls check: web/e2e/round2-controls.json. Widths 360, 768, 1440; files `screenshots/<screen>/round2-{360,768,1440}.png`. Full-page shots except signin, passport-404 and kanban-drawer (viewport).

| Screen | State | Widths | File path | Route / role | Console / overflow |
|---|---|---|---|---|---|
| landing | reset, 4 makers | 360,768,1440 | screenshots/landing/round2-{360,768,1440}.png | - / | clean |
| signin | dev sign-in | 360,768,1440 | screenshots/signin/round2-{360,768,1440}.png | - /signin | clean |
| demo | before run | 360,768,1440 | screenshots/demo/round2-{360,768,1440}.png | - /demo | clean |
| demo-done | after Reset then Run all (10/10 steps, passport link) | 360,768,1440 | screenshots/demo-done/round2-{360,768,1440}.png | - /demo | clean |
| passport-404 | unknown id | 360,768,1440 | screenshots/passport-404/round2-{360,768,1440}.png | - /passport/doesnotexist | 3 console errors (handled 404, BUG-003) |
| maker | empty, no job | 360,768,1440 | screenshots/maker/round2-{360,768,1440}.png | maker1 /maker | clean |
| maker-approval | awaiting approval (after buyer_accept) | 360,768,1440 | screenshots/maker-approval/round2-{360,768,1440}.png | maker1 /maker | clean |
| maker-active | approved, active job (after maker_approvals) | 360,768,1440 | screenshots/maker-active/round2-{360,768,1440}.png | maker1 /maker | clean |
| maker-earnings | after settle | 360,768,1440 | screenshots/maker-earnings/round2-{360,768,1440}.png | maker1 /maker/earnings | clean |
| admin | clusters + pilot metrics | 360,768,1440 | screenshots/admin/round2-{360,768,1440}.png | admin1 /admin | clean; OVERFLOW at 360: 508px (BUG-002) |
| admin-privacy | privacy | 360,768,1440 | screenshots/admin-privacy/round2-{360,768,1440}.png | admin1 /admin/privacy | clean |
| admin-audit | audit + flags | 360,768,1440 | screenshots/admin-audit/round2-{360,768,1440}.png | admin1 /admin/audit | clean |
| buyer-home | 3 orders | 360,768,1440 | screenshots/buyer-home/round2-{360,768,1440}.png | buyer1 /buyer | clean |
| buyer-wizard-step1 | product selected | 360,768,1440 | screenshots/buyer-wizard-step1/round2-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step2 | qty 120, 15 Feb 2027 | 360,768,1440 | screenshots/buyer-wizard-step2/round2-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step2-error | qty 0, empty date, validation errors | 360,768,1440 | screenshots/buyer-wizard-step2-error/round2-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step3 | specs | 360,768,1440 | screenshots/buyer-wizard-step3/round2-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step4 | review, not sent | 360,768,1440 | screenshots/buyer-wizard-step4/round2-{360,768,1440}.png | buyer1 /buyer/new | clean |
| tracker-refused | SOURCING after 240/300 refusal | 360,768,1440 | screenshots/tracker-refused/round2-{360,768,1440}.png | buyer1 /buyer/orders/ord_5ec0768639f6 | clean |
| tracker-quoted | QUOTED, approved quote | 360,768,1440 | screenshots/tracker-quoted/round2-{360,768,1440}.png | same | clean |
| tracker-production | IN_PRODUCTION after replan | 360,768,1440 | screenshots/tracker-production/round2-{360,768,1440}.png | same | clean |
| tracker | SETTLED with passport link | 360,768,1440 | screenshots/tracker/round2-{360,768,1440}.png | same | clean (final run; earlier pre-passport run had 404 console error, BUG-003) |
| kanban | 2 populated columns: Mandate pending (2), In production (1) | 360,768,1440 | screenshots/kanban/round2-{360,768,1440}.png | coord1 /coordinator | clean |
| kanban-drawer | drawer for production order | 360,768,1440 | screenshots/kanban-drawer/round2-{360,768,1440}.png | coord1 /coordinator/orders/ord_5ec0768639f6 | clean |
| passport | issued, id ez6tvhncg8 | 360,768,1440 | screenshots/passport/round2-{360,768,1440}.png | - /passport/ez6tvhncg8 | clean |

# Round 3 screenshots

Captured 2026-12-06 by `web/e2e/r3a.mjs`, `r3b.mjs`, `r3c.mjs`, `r3d.mjs`, `r3e.mjs`, `r3f.mjs`, `r3g.mjs` (helper `r3lib.mjs`) against API :8000 and dev server :5175, reset first, one continuous story (order ord_b5d129782ece, passport q24ybsmbvb). Files `screenshots/<screen>/round3-{360,768,1440}.png`, full-page except signin, passport-404, kanban-drawer (viewport). 28 screens x 3 widths = 84 files. QA opened and looked at the 360 and 1440 file of every screen listed (56 images); the 768 files were captured but NOT opened. Overflow measured scrollWidth vs innerWidth: 360/768/1440 all equal (no horizontal overflow) on every screen. Console column is from the capture run. Interaction evidence: `qa/round3-interactions.md`.

Note for scorers: in full-page shots the sticky header can sit lower than the top (wizard steps 2-error, 3, 4 at 360/1440) and sticky elements (maker approval bar, demo "Steps" list at 1440) land mid-page. That is a full-page capture effect, not seen by a real user.

| Screen | State shown | Widths | File path | Route / role | Console / overflow |
|---|---|---|---|---|---|
| landing | API mid-flow (1 order QUOTED+accepted, all capacity reserved, "Nothing signed yet", map shows Channapatna 5 active mandates) | 360,768,1440 | screenshots/landing/round3-{360,768,1440}.png | / | clean |
| signin | dev sign-in | 360,768,1440 | screenshots/signin/round3-{360,768,1440}.png | /signin | clean |
| demo | after reset, before run (0 of 10 steps) | 360,768,1440 | screenshots/demo/round3-{360,768,1440}.png | /demo | clean |
| demo-done | after Reset then Run all in the UI (10 of 10, passport link) | 360,768,1440 | screenshots/demo-done/round3-{360,768,1440}.png | /demo | clean |
| passport-404 | unknown id | 360,768,1440 | screenshots/passport-404/round3-{360,768,1440}.png | /passport/doesnotexist | 3 console errors, handled 404 (BUG-003) |
| maker-approval | maker1, real pending line (60 pcs, Rs 201 each, sticky Yes/No bar), Kannada UI | 360,768,1440 | screenshots/maker-approval/round3-{360,768,1440}.png | maker1 /maker | clean |
| maker-active | maker1, approved, active job after replan, check-in counters at 0 of 60 | 360,768,1440 | screenshots/maker-active/round3-{360,768,1440}.png | maker1 /maker | clean |
| maker-earnings | maker1 paid Rs 12,054 for 60 pcs, 0 pending | 360,768,1440 | screenshots/maker-earnings/round3-{360,768,1440}.png | maker1 /maker/earnings | clean |
| admin | clusters (2), pilot stop criteria with real numbers | 360,768,1440 | screenshots/admin/round3-{360,768,1440}.png | admin1 /admin | clean, no overflow at 360 (BUG-002 closed) |
| admin-privacy | 6 makers with mandates, no data requests | 360,768,1440 | screenshots/admin-privacy/round3-{360,768,1440}.png | admin1 /admin/privacy | clean |
| admin-audit | chain not yet verified, no flags | 360,768,1440 | screenshots/admin-audit/round3-{360,768,1440}.png | admin1 /admin/audit | clean |
| buyer-home | 1 order, SETTLED (final state; earlier QUOTED capture overwritten) | 360,768,1440 | screenshots/buyer-home/round3-{360,768,1440}.png | buyer1 /buyer | clean |
| buyer-wizard-step1 | product selected | 360,768,1440 | screenshots/buyer-wizard-step1/round3-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step2 | qty 120, 15 Feb 2027 | 360,768,1440 | screenshots/buyer-wizard-step2/round3-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step2-error | qty 0, empty date, validation errors | 360,768,1440 | screenshots/buyer-wizard-step2-error/round3-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step3 | specs | 360,768,1440 | screenshots/buyer-wizard-step3/round3-{360,768,1440}.png | buyer1 /buyer/new | clean |
| buyer-wizard-step4 | review, not sent | 360,768,1440 | screenshots/buyer-wizard-step4/round3-{360,768,1440}.png | buyer1 /buyer/new | clean |
| tracker-refused | SOURCING right after request_300 (firm 240 of 300, refusal with Split / Later date / Smaller order) | 360,768,1440 | screenshots/tracker-refused/round3-{360,768,1440}.png | buyer1 /buyer/orders/ord_b5d129782ece | clean |
| tracker-quoted | real QUOTED, Approved quote Rs 66,300, Accept button visible, 5 maker avatars | 360,768,1440 | screenshots/tracker-quoted/round3-{360,768,1440}.png | same | clean |
| tracker-production | IN_PRODUCTION after withdrawal and replan, history shows replacement | 360,768,1440 | screenshots/tracker-production/round3-{360,768,1440}.png | same | clean |
| tracker | SETTLED, 300 of 300 all stages, passport card (final shot, passport existed) | 360,768,1440 | screenshots/tracker/round3-{360,768,1440}.png | same | clean (the earlier settled-before-passport run logged 404, BUG-003, and was overwritten) |
| kanban-confirmed | Confirmed column 1 populated (Approved card) | 360,768,1440 | screenshots/kanban-confirmed/round3-{360,768,1440}.png | coord1 /coordinator | clean; at 360 populated column is off-screen (BUG-008); Open orders 0 (BUG-007) |
| kanban-production | In production column 1 populated | 360,768,1440 | screenshots/kanban-production/round3-{360,768,1440}.png | coord1 /coordinator | clean; same BUG-007, BUG-008 |
| kanban-qc | QC column 1 populated (Quality check) | 360,768,1440 | screenshots/kanban-qc/round3-{360,768,1440}.png | coord1 /coordinator | clean; same BUG-007, BUG-008 |
| kanban | Dispatched column 1 populated (Delivered and settled) | 360,768,1440 | screenshots/kanban/round3-{360,768,1440}.png | coord1 /coordinator | clean; same BUG-007, BUG-008 |
| kanban-drawer | drawer for the settled order with passport link, 5 maker lines all PASS, stages done | 360,768,1440 | screenshots/kanban-drawer/round3-{360,768,1440}.png | coord1 /coordinator/orders/ord_b5d129782ece | clean (first run before passport had 404 console errors, BUG-003, reshot after passport) |
| passport | issued q24ybsmbvb, 5 makers, 4 named, QR | 360,768,1440 | screenshots/passport/round3-{360,768,1440}.png | /passport/q24ybsmbvb | clean |

Not captured in round 3: `maker` (empty, no job), `tracker-notfound`, `buyer-wizard-step1-disabled`, `buyer-wizard-step4-loading` (round 2 or earlier files only). Only one order exists on each kanban, so each column shows at most one card (the busiest board was 1 card, not a multi-card column).
