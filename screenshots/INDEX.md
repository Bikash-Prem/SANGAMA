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
