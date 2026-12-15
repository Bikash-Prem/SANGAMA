# SANGAMA API 1.0.0

Generated from `docs/openapi.json` by `scripts/export_openapi.py`. Do not edit by hand.

Signed Capacity Mandates for artisan clusters. Every offer passes a deterministic guard. Payments are sandbox-only in this build; SANGAMA never holds funds.

## Conventions

- Base path `/v1`. Breaking changes ship as `/v2`; `/v1` stays supported for 12 months after.
- Auth: `Authorization: Bearer <access token>` (15 min). Refresh with `POST /v1/auth/refresh`.
- Every mutating call needs `Idempotency-Key` (<=120 chars). A retry with the same key and body returns the first response with `idempotent_replay: true`; the same key with a different body is `409`.
- Errors are RFC 9457 `application/problem+json`: `type`, `title`, `status`, `detail`, `code`, `trace_id`, `instance`.
- Lists use cursor pagination: `?limit=` and `?cursor=` from `next_cursor`.
- `GET /v1/orders/{id}` returns a weak `ETag`; send `If-None-Match` for `304`, and `If-Match` on `accept` for optimistic concurrency (`412` if stale).
- Live updates: `GET /v1/stream/orders/{id}` and `/v1/stream/board` (Server-Sent Events).
- Webhooks: `POST /v1/webhooks/{telephony|whatsapp|payments}` with `X-Sangama-Timestamp`, `X-Sangama-Signature: v1=<hmac>`, `X-Sangama-Event-Id`; 300 s replay window.
- Rate limits: token bucket per IP and per user; `429` with `Retry-After`.

## ops

| Method | Path | Summary |
|---|---|---|
| `GET` | `/healthz` | Liveness: the process is up |
| `GET` | `/readyz` | Readiness: dependencies reachable |
| `GET` | `/v1/meta` | Public deployment facts the web apps need |

## passport

| Method | Path | Summary |
|---|---|---|
| `GET` | `/p/{passport_id}` | Public craft passport page |
| `GET` | `/p/{passport_id}.json` | Public craft passport (JSON) |
| `GET` | `/p/{passport_id}/qr.svg` | QR code for the printed tag |
| `GET` | `/p/{passport_id}/voice/{n}` | Consented voice clip |
| `POST` | `/v1/makers/{maker_id}/story` | Her story in her words (shown only with consent) |
| `POST` | `/v1/makers/{maker_id}/story/audio` | Voice clip of her story (raw audio body) |
| `POST` | `/v1/orders/{order_id}/passport` | Issue |

## admin

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/admin/audit/verify` | Audit |
| `POST` | `/v1/admin/buyers/erase` | DPDP right to erasure for a buyer |
| `POST` | `/v1/admin/buyers/export` | DPDP right to information: everything held about one buyer |
| `PUT` | `/v1/admin/clusters/{cluster_id}` | Cluster settings, including the coordinator fee |
| `PUT` | `/v1/admin/crafts/{craft_id}` | Craft |
| `POST` | `/v1/admin/credentials` | Credential |
| `GET` | `/v1/admin/data-requests` | Data Requests |
| `GET` | `/v1/admin/dead-letters` | Dead Letters |
| `PUT` | `/v1/admin/designs/{design_class}` | Design |
| `GET` | `/v1/admin/flags` | Flags |
| `PUT` | `/v1/admin/flags/{key}` | Set Flag |
| `POST` | `/v1/admin/jobs/run-due` | Run Due |
| `GET` | `/v1/admin/metrics/pilot` | Pilot stop-criteria metrics from persisted analytics |
| `GET` | `/v1/admin/metrics/process` | Process Metrics |
| `POST` | `/v1/admin/users` | Staff User |
| `POST` | `/v1/admin/users/{user_id}/deactivate` | Deactivate |

## agents

| Method | Path | Summary |
|---|---|---|
| `POST` | `/v1/agent/orders/{order_id}/dialogue` | Talk to the quoting assistant; replies come from the guard |
| `GET` | `/v1/agent/orders/{order_id}/discovery` | Who to call to close a sourcing gap (suggestions only) |

## auth

| Method | Path | Summary |
|---|---|---|
| `POST` | `/v1/auth/logout` | Logout |
| `GET` | `/v1/auth/me` | Me |
| `POST` | `/v1/auth/oidc` | Buyer single sign-on with an OIDC ID token |
| `POST` | `/v1/auth/otp` | Send a one-time code by SMS (phone) or email |
| `POST` | `/v1/auth/refresh` | Rotate the refresh token |
| `POST` | `/v1/auth/token` | Exchange a one-time code for tokens |

## orders

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/board` | Board |
| `GET` | `/v1/board/summary` | Coordinator dashboard KPIs |
| `GET` | `/v1/board/{order_id}` | Board Detail |
| `POST` | `/v1/orders` | Request Order |
| `GET` | `/v1/orders` | My Orders |
| `GET` | `/v1/orders/{order_id}` | Buyer View |
| `POST` | `/v1/orders/{order_id}/accept` | Accept |
| `POST` | `/v1/orders/{order_id}/adjustments` | Propose Adjustment |
| `POST` | `/v1/orders/{order_id}/adjustments/{adj_id}/decision` | Decide Adjustment |
| `POST` | `/v1/orders/{order_id}/makers/{maker_id}/approve` | Approve |
| `POST` | `/v1/orders/{order_id}/makers/{maker_id}/checkin` | Checkin |
| `POST` | `/v1/orders/{order_id}/makers/{maker_id}/decline` | Decline |
| `POST` | `/v1/orders/{order_id}/makers/{maker_id}/quality` | Quality |
| `POST` | `/v1/orders/{order_id}/makers/{maker_id}/withdraw` | Withdraw |
| `POST` | `/v1/orders/{order_id}/quote` | Propose a price; the guard decides |
| `POST` | `/v1/orders/{order_id}/replan` | Replan |
| `POST` | `/v1/orders/{order_id}/revise` | Revise |
| `POST` | `/v1/orders/{order_id}/settle` | Settle |
| `POST` | `/v1/orders/{order_id}/start-production` | Start Production |
| `POST` | `/v1/orders/{order_id}/start-qc` | Start Qc |
| `GET` | `/v1/stream/board` | Live order board for coordinators |
| `GET` | `/v1/stream/orders/{order_id}` | Live status for one order (buyer or coordinator) |

## makers

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/catalog` | Catalog |
| `POST` | `/v1/makers` | Register Maker |
| `GET` | `/v1/makers` | Directory |
| `GET` | `/v1/makers/{maker_id}` | Profile |
| `GET` | `/v1/makers/{maker_id}/consents` | Consents |
| `POST` | `/v1/makers/{maker_id}/consents` | Change Consent |
| `POST` | `/v1/makers/{maker_id}/erase` | DPDP right to erasure |
| `GET` | `/v1/makers/{maker_id}/export` | DPDP right to information: everything held about her |
| `GET` | `/v1/makers/{maker_id}/mandates` | My Mandates |
| `GET` | `/v1/makers/{maker_id}/pending` | Pending |
| `POST` | `/v1/mandates/drafts` | Draft |
| `POST` | `/v1/mandates/drafts/{draft_id}/confirm` | Confirm |
| `POST` | `/v1/mandates/{mandate_id}/revoke` | Revoke |
| `GET` | `/v1/signals/{design_class}` | Market signals: settled only, k>=5, rounded, delayed |

## sell

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/listings` | My shop: my listings with signed, reserved and remaining capacity |
| `POST` | `/v1/listings` | Create a listing and sign its capacity |
| `POST` | `/v1/listings/photos` | Upload one photo (raw JPEG, PNG or WebP body) |
| `POST` | `/v1/listings/photos/{photo_id}/decide` | Coordinator: approve or reject a photo |
| `GET` | `/v1/listings/photos/{photo_id}/preview` | A photo before it is public (its maker or a reviewer) |
| `POST` | `/v1/listings/{listing_id}/archive` | Close the listing |
| `POST` | `/v1/listings/{listing_id}/capacity` | Sign a new capacity version (the old one is never edited) |
| `POST` | `/v1/listings/{listing_id}/pause` | I'm full: hide the listing from buyers |
| `POST` | `/v1/listings/{listing_id}/resume` | Show the listing to buyers again |
| `POST` | `/v1/listings/{listing_id}/review` | Coordinator: approve or reject a listing |
| `GET` | `/v1/notifications` | My messages |
| `POST` | `/v1/notifications/read` | Mark all my messages read |
| `GET` | `/v1/public/listing-photos/{photo_id}` | An approved listing photo (no sign-in) |
| `GET` | `/v1/sell/admin/listings` | Admin: every listing |
| `GET` | `/v1/sell/admin/makers` | Admin: every applicant and maker |
| `GET` | `/v1/sell/admin/makers/{profile_id}/export` | Admin: export what we hold about a maker |
| `PUT` | `/v1/sell/consents` | Set your consents (each one separately; change them any time) |
| `POST` | `/v1/sell/makers/{profile_id}/decide` | Verify, reject (with reason) or ask for changes |
| `POST` | `/v1/sell/makers/{profile_id}/reinstate` | Admin: reinstate a suspended maker |
| `POST` | `/v1/sell/makers/{profile_id}/suspend` | Admin: suspend a maker |
| `GET` | `/v1/sell/me` | Your application (or none yet) and the clusters and crafts to choose from |
| `PUT` | `/v1/sell/profile` | Save your answers (any step; resume later) |
| `POST` | `/v1/sell/proof` | Upload one proof photo (raw JPEG, PNG or WebP body): kind WORK or ID |
| `DELETE` | `/v1/sell/proof/{proof_id}` | Remove one of your proof photos (before you send) |
| `GET` | `/v1/sell/proof/{proof_id}/view` | Coordinator: look at a proof photo (audited; ID is deleted after the decision) |
| `GET` | `/v1/sell/queue` | Makers and listings waiting for a decision |
| `POST` | `/v1/sell/submit` | Send your application for verification |

## portal

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/makers/{maker_id}/contact` | Her cluster coordinator's helpline |
| `GET` | `/v1/makers/{maker_id}/earnings` | Her pay: settled (paid) and approved-not-settled (pending), paise |
| `GET` | `/v1/orders/{order_id}/makers` | Makers who consented to be named (first name, initials, village) |
| `GET` | `/v1/orders/{order_id}/passport` | The order's craft passport link, once issued |

## order-mandates

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/order-mandates` | A maker's own order mandates (every version) |
| `GET` | `/v1/order-mandates/{mandate_id}` | One order mandate: the maker's own full view, or staff view without money |
| `GET` | `/v1/order-mandates/{mandate_id}/check` | Run the guard for mandates now (changes nothing) |
| `POST` | `/v1/order-mandates/{mandate_id}/decline` | Decline, with a reason from the list |
| `GET` | `/v1/order-mandates/{mandate_id}/pdf` | The agreement as a PDF (maker: full; staff: without money) |
| `POST` | `/v1/order-mandates/{mandate_id}/question` | Ask the coordinator a question |
| `POST` | `/v1/order-mandates/{mandate_id}/read-back` | The terms as fixed-template text to read aloud |
| `POST` | `/v1/order-mandates/{mandate_id}/sign` | Sign with the code from the read-back (demo signature) |
| `GET` | `/v1/order-mandates/{mandate_id}/verify` | Recompute the hash and check the signature |
| `POST` | `/v1/order-mandates/{mandate_id}/withdraw` | Withdraw from a signed share; the order re-plans |
| `GET` | `/v1/orders/{order_id}/order-mandates` | Coordinator or admin: all versions. Buyer: counts and dates only |
| `POST` | `/v1/orders/{order_id}/order-mandates/issue` | Coordinator: send a maker's mandate again |

## advance

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/orders/{order_id}/advance` | The advance for an order (buyer who owns it; staff of its cluster) |
| `POST` | `/v1/orders/{order_id}/advance/pay` | Pay the advance (test money; no card or bank details) |
| `POST` | `/v1/orders/{order_id}/advance/refund` | Take the advance back in full (before approval) |

## quality

| Method | Path | Summary |
|---|---|---|
| `POST` | `/v1/orders/{order_id}/makers/{maker_id}/photos` | Upload one photo: reference piece on the left, new piece on the right |
| `GET` | `/v1/quality/queue` | Coordinator review queue (flags are hints, not verdicts) |

## reviews

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/products/{product_id}/my-review` | Buyer: which delivered orders can review this, and your reviews |
| `POST` | `/v1/products/{product_id}/reviews` | Buyer: review a product from a delivered order |
| `GET` | `/v1/public/products/{product_id}/reviews` | Average, breakdown and latest reviews (no sign-in) |
| `GET` | `/v1/public/review-photos/{photo_id}` | A review photo while its review is shown (no sign-in) |
| `POST` | `/v1/review-photos` | Buyer: upload one review photo (raw JPEG, PNG or WebP body) |
| `GET` | `/v1/review-photos/{photo_id}` | A review photo before it is public: its buyer or a moderator |
| `GET` | `/v1/reviews/queue` | Coordinator or admin: held and reported reviews |
| `PATCH` | `/v1/reviews/{review_id}` | Buyer: change your review inside the edit window |
| `DELETE` | `/v1/reviews/{review_id}` | Buyer: delete your review |
| `GET` | `/v1/reviews/{review_id}/history` | Coordinator or admin: the review and what it said before each edit |
| `POST` | `/v1/reviews/{review_id}/moderate` | Coordinator or admin: approve, hide, restore or dismiss reports |
| `POST` | `/v1/reviews/{review_id}/reply` | The maker who sells the product: one public reply |
| `POST` | `/v1/reviews/{review_id}/report` | Report a review for a person to read |
| `GET` | `/v1/seller/reviews` | The maker: reviews of the products you sell |

## live

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/public/capacity` | Live pilot-cluster capacity aggregate (no sign-in) |
| `GET` | `/v1/public/clusters` | Clusters and k-anonymous village pins (no sign-in) |
| `GET` | `/v1/stream/public` | SSE of capacity snapshots when they change (no sign-in) |

## seller

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/public/product-photos/{photo_id}` | A seller's product photo (no sign-in) |
| `GET` | `/v1/seller/orders` | Shop orders that include your products |
| `POST` | `/v1/seller/photos` | Upload one product photo (raw JPEG, PNG or WebP body) |
| `GET` | `/v1/seller/products` | Products you sell (coordinator: your cluster; admin: all) |
| `POST` | `/v1/seller/products` | List a new product in the shop |
| `PATCH` | `/v1/seller/products/{product_id}` | Change price, stock, details, or hide a product |

## shop

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/public/products` | Shop catalog (no sign-in) |
| `GET` | `/v1/public/products/{product_id}` | One product (no sign-in) |
| `POST` | `/v1/shop/orders` | Place a cash-on-delivery order |
| `GET` | `/v1/shop/orders` | Your shop orders (staff: all shop orders) |
| `GET` | `/v1/shop/orders/{order_id}` | One |
| `POST` | `/v1/shop/orders/{order_id}/advance` | Cluster staff: next delivery step |
| `POST` | `/v1/shop/orders/{order_id}/cancel` | Cancel before it ships |

## radio

| Method | Path | Summary |
|---|---|---|
| `GET` | `/v1/radio/weekly` | This week's radio bulletin for a cluster (maker: hers; admin: pick one) |

## voice

| Method | Path | Summary |
|---|---|---|
| `POST` | `/v1/voice/missed-call` | Signed missed-call notification; schedules a callback |
| `POST` | `/v1/voice/session` | Generic IVR turn (signed JSON): returns the next prompt |
| `POST` | `/v1/voice/twilio` | Twilio voice webhook (TwiML) |

## webhooks

| Method | Path | Summary |
|---|---|---|
| `POST` | `/v1/webhooks/{source}` | Receive |

