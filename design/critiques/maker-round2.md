# Maker mobile, round 2 (360 primary)
Shots: maker, maker-approval, maker-active, maker-earnings at round2-{360,768,1440}.

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 4 | maker-approval 360: play, quantity 60, rate ₹201 and sticky ಇಲ್ಲ / ಹೌದು give one decision above the fold; maker-active has one primary play. |
| Spacing | 4 | 16px side padding, ~80px nav tiles, consistent card radius; earnings card spacing even. |
| Typography | 3 | Date renders "ಜನ 5,2027" (malformed, BUG-005); English strings "Channapatna rattle", "coordinator desk (synthetic) . +91*****500" at body size inside Kannada UI; header logout label ("ಹೊರಗೆ") about 12px; page title ಇಂದಿನ ಕೆಲಸ ~20px with tiny weight. |
| Colour contrast | 4 | Navy numerals and rust on cream clear; mint banner uses dark green text and passes visually. |
| Polish of states | 3 | maker-approval 360: sticky action bar covers the date row of the card and has no bottom padding offset, content hidden behind it; EN/ಕನ್ನಡ toggle ~36px high (< 64px target); no disabled/loading/error/offline capture. |
| Motion restraint | n/j | Static only; pulsing sun or play animation not visible. |
| Brand fit | 4 | Warm cream, big rust play disc, sound buttons per figure; header shows icon only, no wordmark, acceptable for maker. |

## Fixes
1. MakerShell page padding-bottom: >= sticky bar height + 16px (approx 96px) so the date row is never covered; capture scrolled state.
2. Language toggle and logout: min height 56px (maker target 64px preferred), logout label 14px minimum.
3. Date formatter for Kannada: render "5 ಜನವರಿ 2027" (day, month name, year, no comma between month digits); BUG-005.
4. Coordinator tile: show phone number on its own line, translate "coordinator desk"; keep numbers in tabular figures. Tile must not wrap title to 2 lines ("ಸಂಯೋಜಕರಿಗೆ ಕರೆ ಮಾಡಿ" max 6 words ok but font-size 18 causes wrap; allow).
5. maker empty state: "Listen" button needs 64px height and filled variant; currently outline and small (~60x44).
6. Earnings: ₹12,054 for 60 pcs at ₹201 = ₹12,060; show a line "after fee" or the breakdown so the number is explainable.
7. Remove duplicate heading ಇಂದಿನ ಕೆಲಸ above a tile with same name.

## Bugs / honesty
- Date malformation (BUG-005), covered date row at approval.
- Honesty ok: approval shows quantity and rate to the maker only; no promises; no exclamation. Banner "ನೀವು ಒಪ್ಪಿದ್ದೀರಿ" confirmed after approval. [needs-review] marker not visible in UI (fine for maker).

VERDICT: FIX
