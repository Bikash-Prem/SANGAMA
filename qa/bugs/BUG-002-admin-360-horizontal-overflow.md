# BUG-002: /admin scrolls horizontally at 360 px

- Screen: admin (`/admin`), role admin1
- Severity: medium
- Status: CLOSED
- Steps: open `/admin` at viewport 360x780; evaluate `document.documentElement.scrollWidth`.
- Expected: scrollWidth <= 360.
- Actual: scrollWidth 508 vs innerWidth 360. The clusters table is clipped (FEE column visible, next column cut at the card edge) and the footer stops at 360 while the page is 508 wide.
- Evidence: `screenshots/admin/round2-360.png`, `web/e2e/round2-results.json` (overflow field of record "admin").
- Other widths: 768 and 1440 no overflow; `/admin/privacy` and `/admin/audit` no overflow at 360.

## Closure (QA round 3, 2026-12-06)
Re-ran: `/admin` as admin1 at 360x780: `[scrollWidth, innerWidth]` = `[360, 360]` (`web/e2e/r3i19.mjs`, screenshot `screenshots/_i/bug2-admin-360.png`). `screenshots/admin/round3-360.png` shows the clusters as stacked cards, no clipping (opened by QA). Round 3 capture run also logged overflow 360/360, 768/768, 1440/1440 for admin, admin-privacy, admin-audit.
