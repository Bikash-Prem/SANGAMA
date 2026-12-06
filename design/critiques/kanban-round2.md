# Coordinator kanban, round 2
Shots: kanban, kanban-drawer at round2-{360,768,1440}.

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 4 | 1440: H1, four navy stats, filter chips, five columns; drawer 1440 puts Next step first. |
| Spacing | 3 | 1440 board and stats start at x=48 while header nav content and footer sit in the 1104px container (x=168), so the page has two different left edges; empty columns leave ~400px dead space. |
| Typography | 4 | Serif column heads, tabular navy numerals, mono ids; card text 12-13px is small but legible. |
| Colour contrast | 4 | Navy on cream, rust pills legible; drawer scrim darkens the page well. |
| Polish of states | 3 | Drawer 1440/360: "Start quality check" is disabled with no reason given; kanban 360 shows only the "Mandate pending" column, the In production card is not visible at all (clipped or hidden); chips "Needs attention 0 / Lapsed 0" look like active buttons at zero; empty columns have a clean dashed empty state (good). |
| Motion restraint | n/j | Drag, card-to-drawer transition not visible statically. |
| Brand fit | 4 | Ledger-like columns, hatched sourcing bar; consistent with system. |

## Fixes
1. Kanban at 360: render columns as horizontal snap-scroll with column header chips, or an accordion per column including In production (1); the single in-production order must be reachable.
2. Align the board and stats to the same max-width container as header and footer (1280 with 24px gutters) or make the header full width too.
3. Drawer "Start quality check": add helper text under disabled button ("Needs every maker line approved" or the actual reason) and aria-disabled description.
4. Hide or mute zero-count chips (opacity, no amber fill when 0).
5. Drawer maker lines show raw ids (maker1, maker4): show first name plus village or "Synthetic maker 1".
6. Document the card hover/focus state with a capture (elevation level 2, 3px accent ring).

## Bugs / honesty
- Hidden column at 360 (data not reachable).
- Copy honest; "Firm 300", "Being sourced 0" used correctly.

VERDICT: FIX
