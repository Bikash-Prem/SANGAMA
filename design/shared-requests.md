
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
