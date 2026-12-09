# BUG-010: kanban drawer says "Waiting for the buyer to accept it" after the buyer accepted

- Screen: `/coordinator/orders/<id>` drawer
- Severity: low (contradictory copy)
- Status: OPEN
- Found by: `web/e2e/web/demo.full.spec.ts` (drawer text dump, run after step 4 `buyer_accept`)
- Steps: reset, run demo steps 1 to 4, sign in as coord1, open the order card.
- Expected: once `buyer_accepted` is true the "Next step" line says makers are approving their lines (the buyer tracker for the same order already says "Quote accepted").
- Actual: drawer text reads "Quote ready / Next step: Quote sent. Waiting for the buyer to accept it." and, in the same drawer, "Buyer accepted the quote: Yes". Board state is `QUOTED` with `buyer_accepted: true`, so the next-step copy is keyed on state only.
- Evidence: Playwright failure output of the 2nd draft of `demo.full.spec.ts` (drawer innerText); board payload `GET /v1/board/<id>` shows `"state":"QUOTED","buyer_accepted":true`.
