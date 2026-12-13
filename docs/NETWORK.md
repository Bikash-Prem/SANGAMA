# Network, latency and edge security

How a request reaches SANGAMA, where it is answered, and what stops one user from touching
another's data. Numbers are measured on a laptop (see "Measured" below), not promised.

## Path of a request

```
phone / browser
   |  HTTPS (TLS certificate managed by the platform; HTTP is redirected)
   v
platform edge / load balancer  (Render: onrender.com; compose: none)
   |  HTTP/1.1, X-Forwarded-For + X-Forwarded-Proto appended
   v
nginx  (infra/docker/nginx.conf.template)
   |-- /assets/*, /, /orders ...   -> static files from disk (SPA), no API call
   |-- /v1/public/*                -> 2 s micro-cache, then API
   |-- /v1/auth/*                  -> strict per-IP rate limit, then API
   |-- /v1/stream/*  /v1/ws/*      -> unbuffered SSE / WebSocket upgrade, 1 h timeout
   |-- /v1/*, /p/*, /healthz       -> API over a kept-alive upstream connection
   v
FastAPI (uvicorn, one process)  ->  the operator's PostgreSQL (Render free database for the demo; in-memory SQLite if unset)
```

The web app and the API share one origin. The browser never sends a CORS preflight
(`OPTIONS`) and CSP can stay at `connect-src 'self'`. That saves one round trip on every
non-simple request.

## Latency: where time is saved

| Layer | Technique | Effect |
|---|---|---|
| Edge to browser | Hashed assets get `Cache-Control: public, max-age=31536000, immutable` | Repeat visits load JS/CSS from the device, zero requests |
| Edge to browser | HTML and `sw.js` get `no-cache` | A deploy is picked up on the next visit, never stale |
| Edge to browser | Service worker precache (web only, not in the Android app) | App shell opens offline |
| Bytes | `.gz` and `.br` written at build time (`web/scripts/precompress.mjs`), `gzip_static on` | No compression CPU per request; 1876 KB of text ships as 448 KB (brotli) |
| Bytes | First-load JS trimmed: zod/mini, lazy tooltip, lazy order drawer, no openapi-fetch runtime | Entry chunk 136 to 116 KB gzip |
| Edge | `/v1/public/*` micro-cache, 2 s, `proxy_cache_lock`, `use_stale updating` | However many visitors arrive, the API computes the public aggregate at most once per 2 s; concurrent misses wait for one call |
| Edge to API | `upstream keepalive 64` | No TCP handshake per proxied request |
| HTTP | ETag + `If-None-Match` on public capacity | Unchanged data answers `304` with no body |
| HTTP | `s-maxage=2, stale-while-revalidate=10` on public data | A CDN in front can serve it too |
| API | orjson responses (`api/fastjson.py`) bypass `jsonable_encoder` | Serialisation is no longer the hot path |
| API | Read model snapshot cache keyed by (order, projection version), batched event reads | Board, buyer list and summary avoid re-folding every event stream |
| API | Shared single-flight cache invalidated by a write generation counter | Concurrent identical reads compute once; any write invalidates immediately |
| Live updates | SSE and WebSocket, `proxy_buffering off` | Changes arrive as they happen, no polling |

### Measured (laptop, 200 orders, 32 concurrent clients, `scripts/loadtest.py`)

| Scenario | Before rps / p50 | After rps / p50 |
|---|---|---|
| Coordinator board | 44 / 742 ms | 190 / 116 ms |
| Buyer order list | 57 / 529 ms | 227 / 137 ms |
| Public capacity | 193 / 155 ms | 415 / 50 ms |

Single request, no load: board 22 to 5.9 ms, public capacity 17 to 1.75 ms.
The Python load client tops out near 420 rps, so the higher numbers are client-bound.
Raw data: `reports/perf/baseline.json`, `reports/perf/after.json`.

### Region

The Render blueprint pins `region: singapore`, the closest Render region to India. Expect roughly
50 to 80 ms network round trip from Indian cities; that, not the server, dominates every API call.
A paid plan with a region in India, or a CDN in front, is the next step if that matters.

## Security at the network edge

### Same response headers on every path

Set once by nginx (`infra/docker/security-headers.conf`); the API's own copies are hidden in
`proxy.conf` so the browser sees exactly one of each.

- `Strict-Transport-Security: max-age=63072000; includeSubDomains`: HTTPS only, for two years.
- `Content-Security-Policy`: scripts only from this origin, no inline script, no framing
  (`frame-ancestors 'none'`), no plugins, forms only post to this origin.
- `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`,
  `Cross-Origin-Opener-Policy: same-origin`, `Permissions-Policy` (camera and microphone for this origin only,
  no geolocation, no payment API).
- `server_tokens off`; uvicorn's `Server` header off.

### Rate limits

| Zone | Applies to | Limit |
|---|---|---|
| `auth` | `/v1/auth/*` (one-time codes, refresh) | 10 per minute per IP, burst 10 |
| `api` | `/v1/public/*` | 100 per second per IP, burst 200 |
| `perip` | everything | 64 open connections per IP |

Limits are per IP and generous on purpose: Indian mobile carriers put many users behind one
address (CGNAT). Per-user limits live in the API (OTP resend limit, per-minute request limit).

### The real client IP

Rate limits are only as good as the IP they count. nginx reads the client from `X-Forwarded-For`
only when the hop is trusted (`set_real_ip_from`).

- **Compose / own load balancer:** `TRUSTED_PROXY_CIDR` = the load balancer's range,
  `REAL_IP_RECURSIVE=on`.
- **Render:** the proxy's address range is not published, so every hop is trusted and
  `REAL_IP_RECURSIVE=off`. nginx then takes the **last** `X-Forwarded-For` entry, which Render's
  proxy appended. The first entry is whatever the client wrote; trusting it would let anyone rotate
  fake IPs and send unlimited sign-in codes (SMS pumping costs real money). This was checked by
  sending 14 requests with a different fake first entry each: requests 12 to 14 got `429`.
- nginx overwrites (not appends) `X-Forwarded-For` toward the API, and uvicorn trusts forwarded
  headers only from `127.0.0.1`.

### What is not public

- API docs (`/docs`, `/redoc`, `/openapi.json`) are off on hosted deployments unless
  `SANGAMA_PUBLIC_DOCS=1`.
- `/metrics` needs `SANGAMA_METRICS_TOKEN` (constant-time compare) and returns 404 without it.
- Dev sign-in headers, the dev clock and the `/demo` role picker are refused by
  `Settings.validate()` and left out of the production web build.
- Source maps are deleted from the image, so the original source is not downloadable.
- API reads default to `Cache-Control: private, no-cache` (`api/middleware.py`): no shared cache
  stores them, and the browser revalidates every time. Only `/v1/public/*` is micro-cached by
  nginx, and it holds anonymous aggregates only. Product passports (`/p/...`) are public by
  design (`public, max-age=300`): they are the shareable provenance page for a finished piece.
- `/docs`, `/redoc` and `/openapi.json` on the hosted image fall through to the web app's HTML,
  so nothing about the API's shape is served.

### Who can see what

Network rules stop floods; they do not stop a signed-in user from asking for someone else's
order. That is enforced in the services, and tested in `tests/test_access_matrix.py`
(67 cases):

- A buyer sees only their own orders; another buyer's order id answers `404`, not `403`, so ids
  cannot be probed.
- A maker sees only work assigned to them.
- A coordinator sees only orders in their own cluster, including on the live SSE/WebSocket
  board (events carry an internal cluster tag that is checked and stripped before sending).
- Every write needs an idempotency key, so a retried request on a bad network never doubles an
  order or a payment.

## What the platform does, not us

TLS termination, the certificate, the HTTP to HTTPS redirect and the HTTP version to the browser
are handled by Render's edge in front of the container. The container itself speaks plain
HTTP/1.1 on `$PORT` and never sees a private key. The image ships Brotli files but `nginx-light`
has no Brotli module, so the container serves gzip; whether the edge re-compresses is up to
the platform.
