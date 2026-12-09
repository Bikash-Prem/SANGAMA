# BUG-009: demo step `maker_approvals` fails with 409 when a maker already approved in the app

- Screen: `/demo` (step 5, "Makers approve their lines") and `POST /v1/dev/demo/step/maker_approvals`
- Severity: low (dev-only demo endpoint; blocks mixing real maker clicks with the scripted demo)
- Status: OPEN
- Found by: `web/e2e/web/demo.full.spec.ts` while driving "maker approves on /maker, then continue the demo" (first draft of the full-story test)
- Steps:
  1. Reset, run steps 1 to 4 (`request_300` .. `buyer_accept`). Order is QUOTED, five unapproved lines.
  2. Sign in as maker1 on `/maker`, press Yes. `POST /v1/orders/<id>/makers/maker1/approve` returns 200.
  3. On `/demo` press Run step (step 5) or call `POST /v1/dev/demo/step/maker_approvals`.
- Expected: the step approves the lines that are still pending and skips maker1 (idempotent over already-approved lines), or the UI shows a designed refusal.
- Actual: HTTP 409 `demo_step_failed`, detail `POST /v1/orders/<id>/makers/maker1/approve -> 409: ... "nothing awaiting this maker's approval"`. Makers 2 to 5 stay unapproved.
- Evidence: curl reproduction on the QA API (:8002): the 409 body above. In the UI the failure is handled (StepFailure card) but the console logs the 409 resource error.
- Owner: API (`dev` demo router), not the web app. The web handling of the failure is correct.
