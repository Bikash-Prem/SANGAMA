# Round 2 summary
Scale 1-5; n/j = not judged from static images (motion). Pass needs every judged line >= 4.

| Screen | Hierarchy | Spacing | Typography | Contrast | States | Motion | Brand | Verdict |
|---|---|---|---|---|---|---|---|---|
| landing | 4 | 4 | 4 | 4 | 3 | n/j | 4 | FIX |
| buyer-wizard | 4 | 3 | 4 | 4 | 4 | n/j | 4 | FIX |
| tracker | 3 | 4 | 3 | 4 | 4 | n/j | 4 | FIX |
| maker (360) | 4 | 4 | 3 | 4 | 3 | n/j | 4 | FIX |
| kanban | 4 | 3 | 4 | 4 | 3 | n/j | 4 | FIX |
| passport | 4 | 4 | 4 | 4 | 4 | n/j | 4 | PASS |
| admin | 4 | 3 | 4 | 4 | 3 | n/j | 4 | FIX |
| demo | 3 | 3 | 3 | 4 | 4 | n/j | 4 | FIX |

## Prioritised fixes by screen
Landing
1. Replace blank map grid with real muted basemap or ring-dot field, filled markers.
2. Provide focus-visible captures; raise 12px grey captions to a >= 4.5:1 token.
Buyer wizard
1. Review rows stack label over value at <= 480px.
2. Header/eyebrow clearance; step1 placeholder height 120px, full-width Next on mobile.
3. Rename preview "Firm 120" (not firm before quote); capture disabled and loading states.
Tracker
1. Mobile: quote card / refusal options directly under header.
2. On-time "3%" shown with 0 deliveries: show "not enough history yet"; single ASSUMED label.
3. Remove duplicate status text; minimum 12px caption text; style "Show names" as button.
Maker
1. Sticky action bar must not cover content (padding-bottom >= 96px).
2. Kannada date format (BUG-005); translate coordinator tile text.
3. Toggle and logout >= 56-64px; Listen button 64px filled.
4. Explain earnings figure (60 x 201 = 12,060 vs 12,054).
Kanban
1. 360: all columns reachable (In production card currently not visible).
2. Align board container to header/footer width.
3. Disabled "Start quality check" must state reason; hide zero chips; real names in maker lines.
Passport
1. Optional: shorter hero placeholder; 12px badge text; fix console 404 log (BUG-003).
Admin
1. 360 overflow 508px (BUG-002): stacked table cards.
2. Replace six "No data yet" display tiles with muted compact tiles; check "0 s" median.
3. Privacy rows at 360 laid out in two lines; show Erase confirm and Verify chain result.
Demo
1. Sticky Steps rail beside Results; done state must not drop Steps to the bottom.
2. Min 12px text in results; collapse steps at 360.
3. Capture failure and running states; on-time chance rule as tracker.
