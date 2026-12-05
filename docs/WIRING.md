# UI wiring: every action, its endpoint, and what the UI shows

The web app (`web/apps/web`) calls the API only through `src/api/endpoints.ts` (typed, Zod-validated) and `src/api/useAction.ts`.
The typed path client is generated from `docs/openapi.json` with `npm run gen:api` (openapi-typescript + openapi-fetch). OpenAPI declares most responses as untyped JSON, so the runtime contract is `src/api/schemas.ts`. These schemas were written from live payloads of the real API and use `.passthrough()`.

## Cross-cutting rules (implemented once, in `src/api`)

| Concern | Rule | Where |
|---|---|---|
| Idempotency | One `Idempotency-Key` per user action. It is created when the control mounts and reused for every retry. It rotates only after the server accepts the action. | `useAction` |
| Re-entrancy | A second call while one is pending is ignored. The button shows a pending state and sets `aria-busy`. | `useAction` + `Button` |
| 422 | Problem `errors[].loc` becomes per-field messages (`action.fieldErrors`) next to the inputs. | `ApiError.fieldErrors` |
| 409 / 412 | Toast "This changed while you were looking. Refreshing to the latest state." The listed queries are invalidated. | `useAction` |
| 401 | Refresh the token once (OTP provider). If that fails, sign out and go to `/signin?next=…`. | `client.call`, `useAction` |
| 403 | Toast with the server reason, then go to the role's home. | `useAction` |
| 5xx | Retry banner on the screen with the problem `detail` and trace id. | screens via `action.error` / query error |
| Retries | GET: up to 3 retries with exponential backoff and full jitter, on network, 429 or 5xx. Mutations: only on network, 502, 503 or 504, with the same key. | `query.ts`, `useAction` |
| Optimistic | Maker check-in only. | maker screen |
| Live | SSE (fetch stream with auth headers), then WebSocket, then polling every 10 s. The UI shows `LiveIndicator` (live / polling / offline). | `useLive` |
| Guard refusals | `SHORT`, `DATE_TOO_EARLY` and `PRICE_TOO_LOW` are results, not errors. `GuardResultCard` renders `reason` verbatim. | buyer, coordinator, demo |

## Actions

| Screen | User action | Endpoint | Success UI | Failure UI |
|---|---|---|---|---|
| Sign in | Send code | `POST /v1/auth/otp` | Code field appears, with "We sent a code by {channel}" | 422 under the field; 429 "Too many tries. Wait a minute." |
| Sign in | Verify code | `POST /v1/auth/token` | Session stored, go to the role home | 401 "That code did not match. Check it and try again." |
| Sign in (dev) | Continue as role | none (dev header provider). The server checks `X-Role`/`X-Actor-Id` only when dev sign-in is on (`GET /v1/meta`). | Go to the role home | Hidden when `VITE_ENABLE_DEV_AUTH` is not `true` or `meta.dev_sign_in` is false |
| Buyer wizard | Load products | `GET /v1/catalog` | Product cards | Error state with Try again |
| Buyer wizard | Submit request | `POST /v1/orders` | Go to the tracker for the new order. Sourcing panel shows Firm / Being sourced | 422 field errors on Quantity and date |
| Tracker | Live status | `GET /v1/orders/{id}` + SSE `/v1/stream/orders/{id}` | Stepper, capacity bar and timeline update | Error card; LiveIndicator falls back to polling or offline |
| Tracker | Accept quote | `POST /v1/orders/{id}/accept` with `If-Match` ETag | Guard seal draws; state reads "Approved" | 409/412 refresh; 422 inline |
| Tracker | Revise (split / later date / smaller) | `POST /v1/orders/{id}/revise` | Guard result card | Refusal card with reason |
| Tracker | Makers on this order | `GET /v1/orders/{id}/makers` (gap G7) | Avatar stack: first name and village | Block hidden; no fake names |
| Tracker | Passport link | `GET /v1/orders/{id}/passport` (gap G6) | "View craft passport" link | 404: link absent |
| Maker | Today's job | `GET /v1/makers/{id}/pending` | Big job card, number read aloud | Offline: last cached copy plus offline banner |
| Maker | Yes (approve line) | `POST /v1/orders/{o}/makers/{m}/approve` | Confirmed tone + seal | Queued offline with its key (IndexedDB) and replayed online |
| Maker | No (decline line) | `POST /v1/orders/{o}/makers/{m}/decline` | "You said no." | Same as above |
| Maker | Check in stage counts | `POST /v1/orders/{o}/makers/{m}/checkin` | Optimistic count; rolled back on error | Queued offline with its key |
| Maker | My earnings | `GET /v1/makers/{id}/earnings` (gap G4) | Paid / pending in rupees, spoken | Error card |
| Maker | Call coordinator | `GET /v1/makers/{id}/contact` (gap G5) then a `tel:` link | Phone dialler opens | 404: "No helpline set for your cluster." |
| Maker | Withdraw | `POST /v1/orders/{o}/makers/{m}/withdraw` | Confirmation. Never queued offline. | Disabled offline with the reason |
| Kanban | Board | `GET /v1/board`, `GET /v1/board/summary`, SSE `/v1/stream/board` | Columns, Needs attention count | Error state |
| Kanban | Quote | `POST /v1/orders/{id}/quote` | `GuardResultCard` approved (seal) or refusal | 422 price field |
| Kanban | Start production / start QC / re-plan / settle | `POST …/start-production`, `…/start-qc`, `…/replan`, `…/settle` | Card moves column; drawer updates | 409 refresh; the action is disabled with a reason when the state does not allow it |
| Kanban | Record QC result | `POST /v1/orders/{o}/makers/{m}/quality` | QC row marked | 422 inline |
| Kanban | Issue passport | `POST /v1/orders/{id}/passport` | Link to `/passport/{pid}` | Error toast |
| Kanban | Drag card | Allowed only where a real transition endpoint exists (Confirmed to In production = start-production; In production to QC = start-qc; QC to Dispatched = settle). Other drops snap back with the reason. | Same as the button | Same as the button |
| Passport | View | `GET /p/{pid}.json`, QR `GET /p/{pid}/qr.svg`, audio `GET /p/{pid}/voice/{n}` | Passport page | 404 page "This passport does not exist or was withdrawn." |
| Admin | Clusters / crafts / designs | `GET /v1/catalog`, `PUT /v1/admin/clusters/{id}`, `PUT /v1/admin/crafts/{id}`, `PUT /v1/admin/designs/{dc}` | Saved toast, row updates | 422 inline |
| Admin | Fees | `PUT /v1/admin/clusters/{id}` (`fee_bps`, `max_share_bps`) | Saved | 422 inline |
| Admin | Flags | `GET /v1/admin/flags`, `PUT /v1/admin/flags/{key}` | Toggle state | Error toast and revert |
| Admin | Consent and data requests | `GET /v1/admin/data-requests`, `GET /v1/makers/{id}/export`, `POST /v1/makers/{id}/erase` | Table; export downloads JSON; erase asks for confirmation | Error toast |
| Admin | Audit chain | `GET /v1/admin/audit/verify` | "Chain intact: N events" | Shows the break position verbatim |
| Landing | Live capacity | `GET /v1/public/capacity` + SSE `/v1/stream/public` (gaps G11, G12) | Capacity card animates | Card shows "Live figures unavailable" |
| Landing | Cluster map | `GET /v1/public/clusters` (gap G10) | Map dots | Static list fallback |
| Demo | Reset | `POST /v1/dev/demo/reset` (gap G1) | Steps reset; seed summary | Error card with trace id |
| Demo | Run step / Run all | `POST /v1/dev/demo/step/{name}` (gap G2) | Step result card; refusals are designed cards | Run all stops at the first failure |

## Order state mapping
See `design/screens.md`.
