# Public craft passport, round 2
Shots: passport, passport-404 at round2-{360,768,1440} (404 is viewport only).

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 4 | passport 1440: H1 craft name, status pill, sections "Who made this", "Materials and process", "What this passport claims", "Verify". |
| Spacing | 4 | Even 48px section rhythm at 360 and 1440; narrow reading column. |
| Typography | 4 | Fraunces headings, tabular navy numerals (5, 3, dates); proof badges 11-12px small but readable. |
| Colour contrast | 4 | Rust headings and navy values clear; mint only on "Delivered and settled"; peach badges with rust text ok. |
| Polish of states | 4 | 404 is a proper designed empty state with action (404 1440/360); "No story recorded yet" empty state is explained; loading and focus not captured. |
| Motion restraint | n/j | Static; WaveSurfer or reveal not visible. |
| Brand fit | 4 | Lathe-ring motif in "Made together", cream paper, labelled placeholder photo. |

## Polish items (not blocking)
1. Hero placeholder block is ~350px tall at 1440 and the largest element; reduce to 240px so the title is in the first 600px.
2. Proof-badge text min 12px.
3. "How claims are proven" lists a "Credential-verified" legend while no claim has it; fine, but add "(none on this passport)".
4. Capture a focus-visible ring on QR/links in round 3. Console shows 3 handled 404 errors (BUG-003) on passport-404; fix by not logging expected 404.

## Honesty
Good: "No GI or craft-mark claim appears unless a credential is verified", "Maker-stated: nobody else checked it", names only with consent. No violations seen.

VERDICT: PASS
