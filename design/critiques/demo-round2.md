# Demo runner, round 2
Shots: demo, demo-done at round2-{360,768,1440}.

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 3 | demo 1440: Steps (small, 10 rows) and Results occupy a narrow band with a large empty area; demo-done 1440: the Steps list ends up at the very bottom-left, far from the Run controls, while Results run ~2000px down with a ~250px blank left rail. |
| Spacing | 3 | Pre-run steps list column is ~320px and results empty state is offset to the right; demo-done step cards have inconsistent inner gaps (IVR chat bubbles vs tables). |
| Typography | 3 | demo-done 1440 and 360: IVR bubbles, ids (ord_34fce721b037) and badges at ~10-11px; Kannada IVR lines at 360 look small. |
| Colour contrast | 4 | Rust and navy on cream fine; amber "Not enough signed capacity" card readable. |
| Polish of states | 4 | Pending, done (green check), added, assumed, empty ("No steps run yet") all represented; Run step/Run all disabled after finish; no loading or failed-step capture. |
| Motion restraint | n/j | Static. |
| Brand fit | 4 | Ledger cards, rust headings, SYNTHETIC DEMO DATA pill on every step; good. |

## Fixes
1. Layout: make Steps a sticky left rail (position sticky top 96px, width 280px) and Results flex-1 so at 1440 both start at the same top and use the full 1104px container; the done state must not push Steps to the bottom.
2. Step result text: min 12px (14px for IVR bubbles), ids 12px mono.
3. At 360 collapse the Steps list to a one-line progress "10 of 10 steps done" with expandable list.
4. Add captures for a failed step (error card with what happened and what to do) and a running step (shaped skeleton).
5. Pre-run empty state: reduce ring graphic and vertical offset; align with the Steps list top.

## Honesty
Good: "Runs the real API on synthetic data. Nothing here is real", "ASSUMED model", "Sandbox payments. No real money moved", "Approved quote" only after the approval step. "On-time chance 3% Assumed" is labelled but contradicts hide-until-history rule from the brief (also in tracker): use "not enough history yet".

VERDICT: FIX
