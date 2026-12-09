# BUG-006: coordinator quote field says "Price per piece" but the value is sent as the order total

- Screen: kanban drawer (`/coordinator/orders/<id>`), role coord1
- Severity: high (a coordinator following the label cannot get a quote approved; a wrong total could be approved)
- Status: OPEN
- Found: round 3 interactions, 2026-12-06
- Steps: reset. Buyer creates 120 pcs for 15 Feb 2027 (`POST /v1/orders`). Open the drawer as coord1. Type 250 in "Price per piece (required)" (suffix rupee). Click "Ask the guard to quote".
- Expected: 250 per piece x 120 = Rs 30,000 total is checked; guard APPROVES (makers ask about Rs 227 per piece).
- Actual: request body is `{"price_paise":25000}` (Rs 250 as the ORDER TOTAL, `OrderDrawer.tsx` QuoteForm sends `Math.round(r*100)`). Guard answers 200 `PRICE_TOO_LOW`. Same with 300 and 400 (body 30000, 40000). Only typing the order total (30000 for 120 pcs, body 3000000) is APPROVED; confirmed via UI (60 pcs, typed 15000, QUOTED) and API. The demo quote confirms the API unit: `price_paise` 6630000 for 300 pcs = Rs 221 per piece.
- Fix direction (for builders): either relabel as order total (and show per-piece preview) or multiply by qty before sending.
- Evidence: `web/e2e/r3i1.mjs`, `web/e2e/r3i2.mjs` (prints POST body and response), `qa/round3-interactions.md` rows 2a/2b.

## Fix applied 2026-12-06 (awaiting QA re-verification; status stays OPEN until QA closes it)
- Quote form now multiplies the per-piece price by the order quantity before sending (the API takes the order total), and shows "Total for N pieces: ₹X" while typing.
