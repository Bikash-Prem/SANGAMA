# Buyer wizard, round 2
Shots: buyer-home, buyer-wizard-step1, step2, step2-error, step3, step4 at round2-{360,768,1440}.

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 4 | step2 1440: stepper, H2, field, Next and preview panel read in clear order; buyer-home has one rust "New request". |
| Spacing | 3 | step4 360: label/value two-column table squeezes the value to ~120px so "Lacquered rattle (synthetic)" wraps to 3 lines and Change sits under each value; step4 1440 "New request" eyebrow touches the sticky header line. |
| Typography | 4 | Fraunces H1/H2, tabular navy numerals (120 pcs, dates) in step4 and buyer-home; mono ids fine. |
| Colour contrast | 4 | Error red on cream (step2-error 360) and rust Next button pass visually; 12px grey helper text close to limit. |
| Polish of states | 4 | step2-error shows red borders, icon plus message with no exclamation; step2 1440 shows a strong focus ring on date; disabled Next, loading submit and offline not shown. |
| Motion restraint | n/j | Static; stepper progress and skeleton in quote card cannot be judged. |
| Brand fit | 4 | Cream/rust/navy, lathe dividers; hatched orange bar for "being sourced" distinctive. |

## Fixes
1. ReviewRow (step4): stack label above value at <= 480px (single column), Change link right-aligned to row top, value min-width 0 not 120px.
2. Sticky header: add `scroll-margin`/padding-top 24px so page eyebrow does not touch the 1px header border (step4 1440).
3. Step1 product cards at 360: reduce placeholder height from ~225px to 120px (aspect 16:7) so both options and Next fit within one screen; keep the "Photo not licensed" label.
4. Step1 360: Next is right-aligned small; make it full width (48px high) on <= 480px.
5. Show a disabled-Next capture and a submit-loading capture in round 3.
6. Preview headline "Firm 120" at step2-4 states a firm number before any quote: rename "Signed now 240 of 120 needed" or "Preview: 120 of 240 signed pieces could cover this". Avoid "Firm" outside approved states.

## Bugs / honesty
- Preview card repeats "Firm" label for the buyer's own request quantity (see fix 6); otherwise "Earliest likely date comes after makers sign" and "No price is shown until the guard has checked" are correct.
- Raw order ids (ord_eee9b94c0e04) on buyer-home cards are noise for a corporate buyer; shorten or hide.

VERDICT: FIX
