# Advance payment (simulated test money): limits and assumptions

## What it is
A buyer pays part of a quoted price early to hold the order. Everything is SIMULATED: the "payment" is a button and a made-up reference (`SIM-ADV-XXXXXXXX`). No money moves, and no card, bank, UPI, Aadhaar or PAN detail is asked for or stored (a test checks the ledger table has no such column).

## Rules (fixed code, `core/advance.py`)
| When | What happens |
|---|---|
| Order has a quoted price and is not yet approved (state QUOTED) | The buyer may pay the advance, once. |
| Before approval (QUOTED or back to SOURCING) | The buyer may take it back, in full. |
| Makers approve and the order is APPROVED | The advance can no longer be taken back. The simulated balance collected is the price less the advance. |
| Order delivered and settled | The advance is APPLIED to the price. |
| Order lapses | The advance is REFUNDED in full. |

The advance never reaches a maker early and never changes any maker's pay. `core/guard.py` is untouched.

## Ledger
`advance_entries` (migration 0009): kinds PAID, APPLIED, REFUNDED, at most one of each per order. Database triggers (SQLite and PostgreSQL) forbid updates and deletes. The status is derived from the rows. The audit log holds the order id, the amount and the reference only.

## Roles
The buyer who owns the order pays and takes it back. Coordinators (their cluster) and admins can read it. Makers get 403. Another buyer gets 404.

## ASSUMED and UNVERIFIED
- 25% advance (`SANGAMA_ADVANCE_BPS`), and the refund and apply rules above, are assumptions to confirm with a real payment partner.
- A part refund after production starts is not modelled: an order that has been approved cannot be refunded here.
- Kannada wording is `[needs-review]`.
- Real payments (a gateway, UPI, escrow) are not built and would need money and compliance work outside this free build.
