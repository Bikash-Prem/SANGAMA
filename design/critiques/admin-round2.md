# Admin, round 2
Shots: admin, admin-privacy, admin-audit at round2-{360,768,1440}.

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 4 | 1440: eyebrow, rust H1, table, then stop-criteria cards; audit has one filled "Verify chain". |
| Spacing | 3 | admin 360: page measures 508px wide (BUG-002); footer is narrower than the content, table clipped at the FEE column ("M..." cut); privacy 360: Consents/Export/Erase stacked with "1 . 60 signed" floating at right of the row. |
| Typography | 4 | Serif headings, tabular numerals, uppercase table heads; "computed from..." caption starts lowercase. |
| Colour contrast | 4 | Danger red Erase on white is fine; grey captions 12px near limit. |
| Polish of states | 3 | Empty states for data requests and flags are good; six "No data yet" tiles at display size dominate admin and read as empty placeholders; no result state shown for Verify chain; Erase has no confirmation shown; clipped table has no scroll affordance at 360. |
| Motion restraint | n/j | Static. |
| Brand fit | 4 | Consistent with system, calmer admin tone. |

## Fixes
1. Admin table at 360: convert to stacked cards (name, craft, fee, share, designs, Edit) or wrap in a scroll container with fade edge; remove the 508px overflow (page must be <= 360).
2. StatTile "No data yet": reduce to 16px muted body text with an em-dash value; keep numerals only for real values (tiles at admin 1440).
3. Privacy 360: row = name + mandates on line 1, three 44px icon buttons in one row on line 2.
4. "Median time to confirm a mandate: 0 s, n = 4" looks wrong; display "under 1 s (demo)" or hide until real data; label synthetic.
5. Capitalise caption "Computed from this deployment's records...".
6. Show Erase confirmation dialog and Verify chain success/failure result in round 3 captures.

## Bugs / honesty
- Horizontal overflow at 360 (BUG-002); "0 s" median suspicious number.
- Honest labels: "ASSUMED self-reported prior income" present.

VERDICT: FIX
