# Order tracker, round 2
Shots: tracker-refused, tracker-quoted, tracker-production, tracker at round2-{360,768,1440}.

| Line | Score | Evidence |
|---|---|---|
| Hierarchy | 3 | 360 tracker-quoted: Approved quote and Accept button sit below stepper, capacity, production and history (~1250px down); tracker-refused 360: "No quote yet" and the three options also sit under History. Status shown twice ("Quote ready" pill plus plain "Quote ready"). |
| Spacing | 4 | Cards share 24px padding and 24px gaps at 1440; 360 stack is even. |
| Typography | 3 | Estimate box in tracker (settled) uses ~11px text ("ASSUMED MODEL . ASSUMED model: ...") below the 12px floor; timestamps 12px grey. |
| Colour contrast | 4 | Navy numerals, mint seal with dark check, rust Accept all fine; 11px grey-on-peach text is borderline. |
| Polish of states | 4 | Refused, quoted, in-production, settled all distinct with mint only on approved/settled; "Show names" is a bare text link with no affordance; no loading/offline capture. |
| Motion restraint | n/j | Seal draw, bar fill not visible statically. |
| Brand fit | 4 | Ledger-like cards, rust serif headings; vertical timeline with check marks strong. |

## Fixes
1. Mobile order (<= 768): move the QuoteCard / "No quote yet" options card directly under the header (above stepper). Accept quote button must be within the first 700px at 360.
2. Header: remove the duplicate plain-text status next to the StatusPill (tracker-quoted, tracker-production, tracker).
3. On-time estimate (tracker settled): brief says hide probability until N=3 deliveries. Quoted/production show "Not enough delivery history yet (0 deliveries)" but settled shows "3%". Show "not enough history yet" in all states, or if shown keep one label "ASSUMED" (currently "ASSUMED MODEL . ASSUMED" twice) at >= 12px.
4. Raise all caption text to 12px minimum; History timestamps 12px with ink-muted that measures >= 4.5:1.
5. "Show names" in Makers card: style as a 44px outline button.
6. History timeline dots use five colours with no legend (navy, grey, amber, rust); add icons or limit to 2 colours.

## Bugs / honesty
- Estimate "3%" with 0 deliveries conflicts with brief (hide until history).
- tracker-refused 360: top edge of the "No quote yet" card looks clipped (4px band above card); check overflow.
- Copy otherwise honest: "Approved quote" only in quoted state; "Firm 240, 60 still being sourced"; no exclamation marks.

VERDICT: FIX
