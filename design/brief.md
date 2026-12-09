# SANGAMA web app: design brief (source of truth for all agents)

## Product in one paragraph
SANGAMA lets many small artisans fulfil one bulk order together. Each maker signs a capacity mandate by phone (quantity, date, private least price, expiry; read back; keypad 1). A deterministic guard quotes only what is signed. The AI talks to buyers but never commits anything. Roles: maker (low literacy, low-cost Android, Kannada first), buyer (corporate gifting), coordinator (cluster field lead), admin. Pilot: Channapatna wood and lacquer toys; must suit any craft.

## Visual direction
A well-made workshop ledger with Stripe-level craft: warm cream paper, rust headings, navy data, mint only as a "live and confirmed" signal. Quality bar: Linear's speed, Airbnb's photographic warmth. Subtle lathe-ring pattern (concentric thin arcs, 6% opacity) as dividers. Kannada is first-class.
Avoid: purple gradients, emoji-icon feature grids, centred text over blurred blobs, the default Vite or Tailwind look, grey placeholder boxes, unstyled native controls, emoji as icons (one SVG icon set: lucide).

## Fixed tokens
- Type: Fraunces 600 for English headings; Inter body; Noto Sans Kannada (+ Noto Serif Kannada for display). Kannada line-height 1.7, Latin 1.5. Scale 56/40/28/20/16/14/12 (mobile 36/28/22/18/16/14/12). Maker body 18px minimum. Tabular numerals for all numbers.
- Spacing: 4, 8, 12, 16, 24, 32, 48, 64, 96. Radius: 6 / 12 / 20 / 999.
- Colours: bg #FFF4EF, surface #FFFFFF, ink #1E1B2E, brand #A13E26, accent #F4702A (graphics and large text only), data #2B2A7E, live #47FFAA (fill behind dark text only, on light), warn #B7791F, danger #B42318.
- Dark mode: bg #14122B, surface #1D1B3F, ink #FFF4EF. Maker view defaults to light.
- Focus ring 3px accent. Touch targets 44px (64px on the maker view).
- Motion 150-300 ms, cubic-bezier(.2,.8,.2,1), honour prefers-reduced-motion, no confetti.

## Signature touches
Capacity bar filling live via SSE (spring stiffness 120, damping 18); cluster map (MapLibre, muted cream style, village dots pulse when a mandate lands); story player (WaveSurfer); shaped skeleton loaders; count-up numbers; shared-layout card-to-drawer transitions; a "guard seal" checkmark that draws only after the backend returns approved.

## Microcopy and honesty
Never promise in the AI's voice. "Approved quote" only after the API approved it. Quantities name their state ("Firm 240", "Being sourced 60"), never "guaranteed". Dates are "Earliest likely" until approved. Errors say what happened and what to do; no exclamation marks. Maker copy: one verb per sentence, max 6 words in Kannada. Kannada strings live in kn.json, marked [needs-review] until a native speaker checks. No lorem ipsum, invented testimonials, ratings or impact claims. Unlicensed photos get a labelled placeholder. No certification or GI claim without a source field. On-time probability hidden until makers have delivery history (N configurable, default 3); show "not enough history yet". ASSUMED values are labelled assumed.

## Screens
1. Landing  2. Buyer request wizard  3. Order tracker  4. Maker mobile (360 px, voice-first)  5. Coordinator kanban  6. Public craft passport  7. Admin  8. /demo scenario runner. Details in the task brief copied into `design/screens.md`.
