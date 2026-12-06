# BUG-001: maker route first load is over the 150 KB gzip budget

- Screen: maker (`/maker`)
- Severity: high (explicit budget in the brief, section K)
- Status: OPEN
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
