
## kanban (coordinator board)
- `src/api/endpoints.ts` `getBoard()` requests `/v1/board?limit=200`; the API caps `limit` at 100 and returns 422. Please change it to `limit=100` and follow `next_cursor` (or raise the API cap). Workaround: `screens/kanban/board.ts` `fetchBoard()` pages with `limit=100` for up to 200 orders.
- `useAction` shows only the generic 409 toast; the server's conflict reason (e.g. "2 maker lot(s) have not passed quality check") is lost unless the screen renders `action.error`. Consider including `err.message` in the conflict toast. Kanban drawer renders it inline meanwhile.
- `Drawer`: expose `onCloseAutoFocus` so route-driven drawers can return focus to the opener. Kanban focuses the card itself after close.
- `web/scripts/shoot.mjs` waits for `networkidle`, which never happens on pages holding an SSE stream (`/coordinator`). Please add a `--load` flag (`waitUntil: "load"`) for live screens. Kanban shots were taken with a scratch copy using `load`.

## tracker (round 1)
1. `web/scripts/shoot.mjs`: `waitUntil: "networkidle"` never settles on screens that open an SSE stream (`useLive`), so `page.goto` times out after 30 s. Request: use `waitUntil: "load"` and rely on `--wait=<css>` (or wait for `h1`). The tracker shots were taken with a scratchpad copy that makes exactly this change.
2. Shared API data: every seeded mandate for `channapatna-rattle-v1` is committed to the SETTLED order (maker3's is revoked; maker6 has 20 spare). The max-share rule needs at least 3 makers, so no new order can be quoted, and no QUOTED order exists to screenshot. Request: the integrator seeds fresh mandates (maker role or `system`) or re-seeds, so `tracker-quoted` can be shot.
3. `POST /v1/orders/{id}/revise` returns the updated buyer order (plus `child` on split), not a guard result. Errors are 422 with `detail` (for example "split needs a partial cover..."). `endpoints.reviseOrder` types it as `Record<string, unknown>`; a typed `BuyerOrder & { child?: BuyerOrder }` parse would help.

## passport

1. **Vite proxy swallows `/passport/*` (blocking).** In `web/apps/web/vite.config.ts`, the `"/p"` key in `server.proxy` and `preview.proxy` is a prefix match. It also catches `/passport/:id`, so a hard load or a QR scan of a passport URL returns the API's 404 problem+json instead of the SPA. Fix: change the key to `"^/p/"` in both places. Note that `web/scripts/shoot.mjs /passport/<id>` cannot screenshot the screen until this lands. The passport builder took round 1 screenshots by loading another route first and navigating on the client.
2. **Focus ring around the whole `<main>` after route changes.** `App.tsx` calls `#main.focus()` on navigation. Chrome then shows the global `:focus-visible` ring (3px accent + halo) around the full page column. Proposal: in tokens.css, add `main[tabindex="-1"]:focus { outline: none; box-shadow: none; }`. This keeps the programmatic focus for screen readers and drops the ring on a non-interactive landmark. The screens cannot override it locally without breaking the "never remove focus" rule.

## buyer-wizard (round 1)
- AppShell at 768 px: nav labels ("New request"), the language switch ("ಕನ್ನಡ") and "Dev role" / "Sign out" wrap onto two lines. Suggest `whitespace-nowrap` on nav links and switch items, or move to the menu drawer below 1024 px. Seen in `screenshots/buyer-wizard/round1-step4-768.png`.
- Programmatic focus on a `tabIndex={-1}` step heading shows the full 3px ring + halo box. buyer-wizard suppresses it locally with `outline-none! shadow-none!`; a shared `.focus-target` utility (no ring for `[tabindex="-1"]` headings) would keep this consistent.

## landing (round 1)

1. **`web/scripts/shoot.mjs`: `networkidle` never settles on pages with an open SSE stream.** `/` keeps `/v1/stream/public` open via `useLive`, so `page.goto(..., { waitUntil: "networkidle" })` times out after 30 s. Any screen using `useLive` will hit the same wall. Request: wait for `"load"` (or make it a `--until=load` flag) and rely on `--wait=<css>` plus the fixed delay. Round-1 landing shots were taken with a temporary copy that used `"load"`, `--wait=#cap-title` and a 2.5 s settle.
2. **`shoot.mjs` console filter:** headless Chromium's SwiftShader prints `GL Driver Message (...): GPU stall due to ReadPixels` while capturing a page with a WebGL canvas (the MapLibre cluster map). App code causes none of it. Request: ignore warnings that match `/GL Driver Message/` so WebGL screens can exit 0.

## admin (round 1)

1. **`AppShell`: the desktop header overflows at 768 px.** At `md` (768) the wordmark, nav links, language switch, dev role switcher and sign-out do not fit; nav labels and the Kannada switch wrap and the page scrolls horizontally (screenshot width 829 px at a 768 viewport). It affects any AppShell screen with 4+ nav items. Request: switch to the menu drawer below `lg`, or add `whitespace-nowrap` to links and move LanguageSwitch/DevRoleSwitcher into the drawer below `lg`. Workaround in admin: shorter nav labels ("Crafts", "Privacy"); page titles keep the full names. The overflow remains at 768.
2. **Endpoint wrappers missing from `src/api/endpoints.ts`.** Written locally in `screens/admin/api.ts` with Zod parsing; please promote: `putCluster` (PUT /v1/admin/clusters/{id}), `putCraft` (PUT /v1/admin/crafts/{id}), typed `getFlags` + `putFlag` (PUT /v1/admin/flags/{key}), typed `getDataRequests` (`{items:[{request_id, maker_id, kind, status, created_at}]}`), `listMakers` (GET /v1/makers), `getConsents` (GET /v1/makers/{id}/consents), `exportMaker` (GET /v1/makers/{id}/export), `eraseMaker` (POST /v1/makers/{id}/erase), typed `verifyAudit` (`{ok, checked, first_bad_seq, reason}`), `getPilotMetrics` (GET /v1/admin/metrics/pilot). The existing untyped `getFlags`/`getDataRequests`/`verifyAudit` return `Record<string, unknown>`.
3. **Shared `Dialog` (centred confirm modal).** Admin has a local one in `screens/admin/ui.tsx` (Radix Dialog, title, description, body, footer). Erase needs it; other screens likely will too.
4. **Shared `Switch` (role="switch").** Local in `screens/admin/ui.tsx`, used for feature flags.
5. **`useAction` 409 toast is wrong for business refusals.** `POST /v1/makers/{id}/erase` returns 409 "she has an approved order in progress; finish or withdraw from it first". `useAction` then toasts "This changed while you were looking. Refreshing to the latest state.", which misdescribes it. Admin also shows the server detail verbatim in the dialog. Request: an option such as `conflictToast: false`, or skip the generic toast when the problem `code` is not a version/ETag conflict.

## demo (round 1)

1. **`Button`: primary and danger buttons render dark ink on the filled background (contrast bug, all screens).** `cn()` runs tailwind-merge, which treats `text-on-brand` (colour) and `text-body` (size, from `sizes.md`) as the same `text-*` group, keeps the later one, and drops `text-on-brand`. Measured on `/demo`: computed colour `rgb(30, 27, 46)` on `rgb(161, 62, 38)`. Same for `text-on-danger` and `text-sm` on `sm`. Fix: configure tailwind-merge in `src/lib/cn.ts` with `extendTailwindMerge({ extend: { classGroups: { "font-size": [{ text: ["display", "h1", "h2", "h3", "body", "sm", "xs", "maker-number"] }] } } })`. Workaround in demo: pass `className="text-on-brand"` / `"text-on-danger"` when the button is enabled.
2. **`useAction` does not fit per-step keys.** Demo needs one Idempotency-Key per step, created at reset and reused on retry, and a 409 `demo_step_failed` is a designed result, not a "This changed" toast. Demo runs its own small runner (`screens/demo/useDemoRunner.ts`) with the same retry rule (network/502/503/504, same key). A `useAction` option for caller-supplied keys plus `conflictToast: false` would let it go back to the shared hook.

## tracker (round 3)
- AvatarStack "Show names" toggle: render as 44px outline button (currently bare text link). Shared component.
- Timeline: dot colours have no legend; add per-event icons or limit to 2 colours. Shared component.

## maker (round 3): first-load budget BUG-001 (190.06 KB gz vs 150 KB)
Measured: entry index chunk 135.8 KB gz (shared, loaded for every route), endpoints chunk (zod schemas) 25.9 KB gz, maker chunk 10.1 KB gz, rest icons/Banner/Wordmark. Maker folder cannot shrink the entry. Shared changes that would:
1. i18n JSON is small (maker en+kn ~3 KB gz): not the cause. Real cost is the 136 KB entry (react, router, query, i18next, openapi-fetch, shared components). Run a bundle visualizer on the entry and lazy-load what first paint does not need.
2. Split `api/schemas.ts` zod schemas per domain so maker loads only maker/earnings/contact schemas (endpoints chunk 26 KB gz now), or drop runtime zod parse on hot paths.
3. Review entry for libs not needed at first paint (Tooltip/Toaster/DevRoleSwitcher) and move them behind lazy boundaries.
4. Alternative: raise maker budget to ~195 KB gz with Integrator sign-off (repeat visits are served from the service worker cache).
