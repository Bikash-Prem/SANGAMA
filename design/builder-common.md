# Common instructions for every Frontend Builder (read fully)

Role: `.claude/agents/frontend-builder.md`. Read it, then `design/brief.md`, `design/screens.md`, `design/tokens.md`, `design/components.md`, `docs/WIRING.md` and `web/apps/web/README.md`. Skim `web/apps/web/src/components/*` and `src/api/{endpoints,schemas,useAction,live,offlineQueue}.ts` before writing.

## Environment (Windows, Git Bash)
- Already running; do not stop or restart them:
  - API (in-memory, synthetic) on http://127.0.0.1:8000
  - Vite dev server on http://127.0.0.1:5175, with HMR. It proxies /v1 and /p to :8000.
- Typecheck: `cd /d/SANGAMA/web/apps/web && npm run typecheck`. It must pass with zero errors before you finish.
- Screenshots: `cd /d/SANGAMA/web && node scripts/shoot.mjs /<route> <screen> <round> [role|-] [--wait=<css>] [--full]`.
  - It writes `screenshots/<screen>/round<N>-{360,768,1440}.png` with reduced motion.
  - It prints console errors and warnings and exits 1 if there are any.
  - Fix every console error or warning your screen causes.
  - Open the PNGs with the Read tool to look at your work.
- Dev auth: the role argument injects a dev session (buyer1, maker1, coord1, admin1).
- Probe API payloads with curl: `curl -s http://127.0.0.1:8000/v1/... -H 'X-Role: coordinator' -H 'X-Actor-Id: coord1'`. Mutations need an `Idempotency-Key` header.

## Shared API state
- Other builders use the same API on :8000 at the same time.
- NEVER call `/v1/dev/demo/reset` or the `/v1/dev/demo/step/*` routes on :8000.
- You may create new orders (buyer1) and quote them (coord1) when you need data in a given state.
- Current data:
  - One SETTLED 300-piece order with a passport (`GET /v1/orders` as buyer1 lists it; its passport id comes from `GET /v1/orders/{id}/passport`).
  - The seeded makers maker1..maker6 have signed mandates (60 each, channapatna-rattle-v1).
- Sample payloads are in `docs/WIRING.md`, `src/api/schemas.ts` and the live API.

## Code rules
- Write only in `web/apps/web/src/screens/<your-screen>/`.
  - That includes `i18n.en.json` and `i18n.kn.json` there. The namespace is the folder name: `t("<screen>.key")`.
  - Prefix every kn value with `[needs-review] `. Keep maker Kannada strings to 6 words or fewer, one verb each.
- The default export of `index.tsx` is the route component. It is already routed in `src/App.tsx`; don't edit App.tsx.
- Need a shared component change, a new endpoint wrapper or a route change? Write the request in `design/shared-requests.md` (append a section with your screen name), then work around it locally inside your folder in the meantime.
  - You may create screen-local components, wrapping or composing shared ones.
- Use only token classes (`bg-surface`, `text-ink-muted`, `text-data`, `rounded-lg`, `text-h2`, `font-display`, `shadow-sm` and so on). No hex values. No arbitrary font sizes, except the 18px maker body (`text-[18px]`).
- lucide-react icons only. No emoji.
- No dead controls. Every button or link does something real.
- Every state is designed in this first pass: loading (shaped skeleton), empty, error (with retry), offline (where relevant) and success.
- Microcopy honesty (brief):
  - Quantities name their state.
  - "Approved quote" appears only after the API approved.
  - Dates read "Earliest likely" until approved.
  - On-time probability shows only when `quote.history_deliveries >= 3`; otherwise show "Not enough delivery history yet".
  - Label ASSUMED values as assumed.
  - No exclamation marks.
  - No lorem, testimonials or impact claims.
- Visual bar: a well-made workshop ledger with Stripe-level craft. Generous whitespace, a clear hierarchy, one primary action per view, tabular numbers in `text-data`.
  - Fraunces (`font-display`) for page titles and section headings.
  - Use `.lathe-divider` or `.lathe-rings` sparingly as the signature.
  - It must not look like a default Tailwind template.
- Accessibility: one `<h1>` per page and logical heading order. Every control has a label. Focus is visible. 44px targets (64px on maker). Use `<main id="main" tabIndex={-1}>` when you are not inside AppShell.

## Deliverable for this round
Finish with typecheck passing, and with round-N screenshots taken and inspected by you.

Final message must contain:
- the files written
- the states implemented, and how you exercised each one
- the console status from shoot.mjs
- the shared requests filed
- known gaps

Be honest; write "not run" for anything you did not run.
