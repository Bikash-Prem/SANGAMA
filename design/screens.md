# Screens (from the owner's brief, verbatim requirements)

1. **Landing:** sticky nav, language switch, hero 7/5 split ("One order. Many hands.") with a live capacity-bar card, 4-step how-it-works, cluster map, "AI talks. A rule-checker approves." explainer, footer.
2. **Buyer request wizard:** 4 steps (Product, Quantity and date, Specs, Review), one question per view, plus a sticky sourcing panel with a segmented bar (Firm / Being sourced / Unsourced) reading "Firm 240 · 60 still being sourced" with count-up numbers. The quote shows a skeleton until the guard approves.
3. **Order tracker:** stepper (Mandates, Production, Quality, Dispatch), event timeline, capacity bar, makers avatar stack (first name and village only).
4. **Maker mobile (360 px, voice-first):** one main action without scrolling, 120 px mic/play button, three 64 px icon cards (Today's job, My earnings, Call coordinator), numbers at 48 px with a speaker button (Web Speech kn-IN with audio fallback), fixed Yes/No pair. Text is never the only carrier of meaning.
5. **Coordinator kanban (dnd-kit):** columns Mandate pending, Confirmed, In production, QC, Dispatched; right drawer on card click; "Needs attention" count. Payouts are hidden here.
6. **Public craft passport:** 720 px column, hero photo, maker block (with consent), audio story player with synced Kannada transcript, materials and process timeline, "Made together" strip, verification footer showing proof level per claim.
7. **Admin:** clusters, craft schemas, fee settings, consent and data requests.
8. **/demo:** one-click scenario runner driving the REAL API: 300-piece order, 240/300 refusal, fifth maker signs, quote, approvals, withdrawal, re-plan, quality, sandbox settlement, passport. Run step / Run all / Reset; every record carries a "SYNTHETIC DEMO DATA" badge.

## Order-state mapping used across screens (backend states are fixed)
| Backend state | Kanban column | Tracker step |
|---|---|---|
| REQUESTED, SOURCING, QUOTED | Mandate pending | Mandates |
| APPROVED | Confirmed | Mandates (done) |
| IN_PRODUCTION, RE_PLANNING | In production | Production |
| QUALITY_CHECK | QC | Quality |
| SETTLED | Dispatched (delivered and settled) | Dispatch |
| LAPSED | not shown on the board (filter) | lapsed banner |
