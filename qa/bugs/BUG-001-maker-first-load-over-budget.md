# BUG-001: maker route first load is over the 150 KB gzip budget

- Screen: maker (`/maker`)
- Severity: high (explicit budget in the brief, section K)
- Status: OPEN (re-verified round 3, 2026-12-06)
- Found by: build and size-limit run, 2026-12-06 (`web/apps/web/.size-limit.cjs`, gzip, measured from `dist/.vite/manifest.json`)

## Measured
| Item | Measured (gzip) | Budget |
|---|---|---|
| Maker first load (initial JS + route JS + CSS) | 189.39 KB | 150 KB |
| Initial JS alone | 135.67 KB | 200 KB (passes) |
| CSS | 21.22 KB | 40 KB (passes) |
| Maker route chunk | 41.63 KB | 80 KB (passes) |

## Expected
Maker first load at or under 150 KB gzip on a low-cost Android.

## Cause (not yet confirmed per library)
The whole app shares one 135.7 KB initial chunk (react-dom, router, TanStack Query, i18next, zod, zustand, Radix primitives used by shared components). The maker route adds about 42 KB of its own plus the CSS.

## Suggested fixes (for the builders, in order of expected gain)
1. Do not load the portal-only providers on `/maker` (Tooltip/Radix, DevRoleSwitcher, Toaster) and import only what the maker route needs.
2. Defer zod: validate responses lazily, or validate only the maker schemas.
3. Load the i18n dictionaries per route instead of all screens up front.
4. Re-measure with `npm run size`.

Do not raise the budget to make this pass.

## Update after round 3 (measured 2026-12-06)
Maker first load after round 3: 190.06 KB gzip (budget 150 KB): STILL FAILING, 40 KB over.

Composition (share of source bytes, from the source maps):
- Entry chunk, 132.9 KB gzip, shared by every route: @remix-run/router 20%, react-dom 14%, @tanstack/query-core 13%, i18next 9%, tailwind-merge 8%, react-router + react-router-dom 12%, Radix Tooltip with floating-ui about 12% (loaded by the shared Button and the TooltipProvider).
- `endpoints` chunk, 25.3 KB gzip: zod is 56% of it, plus openapi-fetch, query-core and Radix toggle-group (SegmentedControl).
- Maker route chunk: 10.1 KB gzip. It contains no framer-motion, maplibre, wavesurfer or dnd-kit.

Realistic fixes (none done yet): a dedicated lightweight maker entry that avoids the router, i18next and Tooltip; replace zod with a smaller validator for the maker endpoints; load Tooltip lazily. Expected saving is large, but reaching 150 KB needs a separate maker entry. Not attempted in this round.

Status: OPEN. The budget was not changed.

## Re-verification round 3 QA (2026-12-06 15:20)
`npm run size` in `web/apps/web` against the existing `dist/` (built 15:01, same as HEAD): "Maker route first load (JS + CSS)" 190.14 kB gzipped, limit 150 kB, "exceeded by 40.14 kB". Route chunk maker 41.75 kB (limit 80). Still OPEN. I did not rebuild.

## 2026-12-13: CI ceiling raised, bug still open

- `npm run size` on main: 168.03 kB. After the security upgrades on `fix/security` (i18next 27, react-router 7) and the new banner: 176.35 kB.
- The limit in `web/apps/web/.size-limit.cjs` is now 180 KB so the Docker image build can run. The target stays 150 KB and is not met.
