# Order mandate (signed order agreement) and reviews: limits and assumptions

Named "order mandate" in code (`order_mandates`) so it does not clash with the existing capacity "mandate".

## What it is
Each maker in an accepted plan gets a versioned agreement for their own share. Signing = the maker reads the read-back text (Kannada first, English on a switch, optional audio), types the 4-digit code at the end of it and ticks "I agree". Signing performs the existing line approval. `core/guard.py` is untouched; `core/order_mandate.py::check_share` is a separate fixed-code check. AI never fills in, signs or changes a figure.

## Hard limits
- **Simulated signature.** HMAC stand-in plus read-back code. Labelled "Demo signature (simulated)" on screen and in the PDF. Not a legally binding e-signature.
- **Immutable.** DB triggers (SQLite and PostgreSQL) block changes to terms, hash and signature and block deletes. Changes are a new version that needs a new signature.
- **No sensitive data.** No Aadhaar, PAN, bank or card details. Payments are test money.
- **Server-side roles.** Makers see only their own; coordinators are cluster-scoped; other records answer 404.
- **Privacy deviation.** Staff and buyers do not see pay, minimum price or capacity (the request said staff could see everything).

## ASSUMED values (change in code or env)
| Value | Where |
|---|---|
| Start date at least 5 days after acceptance | `START_LEAD_DAYS` in `core/order_mandate.py` |
| Agreement expires after 48 hours unsigned | `SANGAMA_ORDER_MANDATE_TTL_S` |
| Review edit window 7 days | `SANGAMA_REVIEW_EDIT_DAYS` |
| Products rank by rating after 3 real reviews | `MIN_TO_RANK` in `core/review_filter.py` |
| Review filter word list (small, English only) | `core/review_filter.py` |

## Needs a human
- Kannada read-back templates and all new Kannada UI strings are marked `[needs-review]` (see `docs/TRANSLATIONS_REVIEW.md`).
- Terms text (payment, quality checklist, packing) is stored in English.
- Native-device text-to-speech is UNVERIFIED (only the browser voice was tried; with no Kannada voice the page says so and reads English).
- Reference photos on order requests were not built (notes were).

## PDF
`fpdf2` with `uharfbuzz` shaping and Noto Sans Kannada (SIL OFL, `core/fonts/`). Every page carries the demo label and the document hash. Staff copy omits money and capacity. Buyers get no PDF.

## Reviews notes
- Averages are computed on read from PUBLISHED, non-demo rows; nothing is stored.
- A held review's photos show broken to its own buyer until a coordinator publishes it.
- Catalogue products with no seller cannot receive maker replies.
- Persistence across restarts is tested on a file database; the hosted demo uses an in-memory DB until the Neon database (priority 2) is set up.
