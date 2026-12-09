# SANGAMA shared components

Tokens: `design/tokens.css`; rules and contrast: `design/tokens.md`. Primitives: Radix (Dialog, Popover, Select, Tooltip, Toast, ToggleGroup, Tabs). Icons: lucide only, stroke 1.75, sizes 16/20/24 (32/48 on maker). Motion: `--duration-fast` 150 / `--duration-base` 200 / `--duration-slow` 300, always `ease-out`. "RM" = behaviour under `prefers-reduced-motion` (CSS collapses to 1 ms; JS springs and count-ups must also jump to the final value: read `matchMedia('(prefers-reduced-motion: reduce)')`).

## 0. Shared state rules (apply to every component unless overridden)

| State | Treatment |
|---|---|
| hover | 150 ms colour change only (no movement except cards: `shadow-sm`→`shadow-md`, translateY(-1px)) |
| focus-visible | Global ring from tokens.css (3px accent + 2px halo). Never removed or restyled |
| active | Darker fill (`*-hover`) + translateY(1px), 150 ms. RM: no translate |
| disabled | `ink-disabled` text, `surface-sunken` fill, `line` border, `cursor: not-allowed`, `aria-disabled="true"` (keeps it focusable so the reason tooltip works). Never opacity alone |
| loading | Shaped Skeleton or inline spinner **with text** ("Checking with the guard…"); container gets `aria-busy="true"`; a polite live region announces start and end |
| empty | EmptyState: what is missing + one action. Never a blank box |
| error | `danger` icon + text saying what happened and what to do + trace id (`ink-muted`, mono, copy button) + "Try again". Field errors: `aria-invalid`, `aria-describedby` |
| offline | Interactive writes queue; Banner(offline); buttons stay enabled but label "Save (will send when online)" |
| success | `live-ink` icon + text; mint fill only for LiveIndicator, seal and SETTLED pill |

Sizes: control heights sm 32 (desktop dense tables only; hit area padded to 44 with a pseudo-element), md 44, lg 52, maker 64. Horizontal padding sm 12, md 16, lg 24, maker 24. Gap icon-label 8.

---

## 1. Button

| Part | Spec |
|---|---|
| Anatomy | `<button>`: [leading icon] label [trailing icon]; radius `md`; font Inter 600, `text-sm` (sm), `text-body` (md/lg/maker 18) |
| primary | `bg-brand text-on-brand`; hover `brand-hover`; one per view |
| secondary | `bg-surface text-brand border border-line-strong`; hover `bg-brand-soft` |
| ghost | transparent, `text-ink`; hover `bg-surface-sunken` |
| danger | `bg-danger text-on-danger`; hover `danger-hover`. Destructive actions confirm in a Dialog |
| Sizes | sm 32 / md 44 / lg 52 / maker 64 (full width on maker) |
| pending | Label stays, spinner (16px, `animate-spin`, `currentColor`) replaces leading icon; text changes to the verb in progress ("Sending…"); `aria-busy="true"`, `aria-disabled="true"`, clicks ignored; width locked to avoid jump. RM: spinner replaced by static `loader` icon + same text |
| disabled-with-reason | `aria-disabled="true"` + Tooltip with the reason ("Sign in to approve", "Guard has not approved this quote"); reason also in `aria-describedby`. Never a disabled button with no reason |
| success | For async commits: 1.5 s `check` icon + "Sent" in `live-ink` on secondary/ghost; primary keeps colour. Then reverts |
| error | Button returns to idle; error shown next to it (inline text, not a toast) |
| offline | Label suffix "(will send when online)"; queue indicator in Banner |
| Motion | colour 150 ms; press translateY(1px) 150 ms. RM: colour only |
| A11y | Native `<button type>`; link-looking navigation uses `<a>`; icon-only buttons use IconButton |

## 2. IconButton

| Part | Spec |
|---|---|
| Anatomy | Square, radius `md` (or `full` for round), icon 20 (sm 16, maker 32) centred |
| Variants | ghost (default), secondary, primary, danger, same colours as Button |
| Sizes | 32 (padded hit 44) / 44 / 52 / 64 maker |
| States | as Button; pending swaps icon for spinner |
| A11y | `aria-label` required (lint rule); Tooltip shows the same label on hover/focus after 400 ms; toggles use `aria-pressed` |

## 3. Input, Textarea, Select, Combobox

| Part | Spec |
|---|---|
| Anatomy | Label (above, `text-sm` 600 `ink`) · control · helper (`text-sm ink-muted`) · error (`text-sm danger` + `alert-circle` 16) |
| Control | height 44 (maker 64), radius `sm`, `bg-surface`, `border border-line-strong`, padding-x 12, text `text-body ink`, placeholder `ink-muted` (never a label substitute) |
| Select | Radix Select: trigger looks like Input with `chevrons-up-down` 16; content `surface-raised`, `shadow-md`, radius `md`, item 40 (maker 64), selected item `bg-brand-soft` + `check` |
| Combobox | Radix Popover + listbox; typeahead filters; "No match for 'xyz'" row; loading row with Skeleton line; `role="combobox"`, `aria-expanded`, `aria-controls`, `aria-activedescendant` |
| Numeric | `inputmode="numeric"`, tabular, suffix unit inside right ("pcs", "₹") in `ink-muted`; value in `data` once valid |
| hover | border `ink-muted` |
| focus-visible | global ring; border `brand` |
| disabled / read-only | `bg-surface-sunken`, text `ink-disabled` / read-only keeps `ink`, no border, `aria-readonly` |
| error | border `danger` 2px, `aria-invalid="true"`, message linked by `aria-describedby`; message says the fix ("Enter a quantity from 1 to 5000") |
| loading | (async validate) 16px spinner inside right + helper "Checking…" |
| success | `check` 16 `live-ink` inside right (only for server-verified values) |
| Motion | border/colour 150 ms; Select content fade+scale(.98→1) 200 ms. RM: fade only |
| A11y | `<label for>` always; required marked with text "(required)", not just `*`; Kannada labels get 1.7 line-height automatically |

## 4. DatePicker field

| Part | Spec |
|---|---|
| Anatomy | Input (type text, `dd mmm yyyy`, e.g. "14 Feb 2027") + IconButton `calendar` opening Radix Popover with a month grid |
| Grid | 7 cols, cell 40 (44 touch), today ring `line-strong`, selected `bg-brand text-on-brand`, disabled dates (before earliest likely) `ink-disabled` strike-free with tooltip reason |
| Copy | Label "Needed by"; helper "Earliest likely: 3 Mar 2027" (`data` date) until approved |
| States | as Input; error "Pick a date on or after 3 Mar 2027" |
| Motion | popover 200 ms fade. RM: instant |
| A11y | Typing always works (calendar optional); grid `role="grid"`, arrow keys move day, PgUp/PgDn month, Home/End week, Enter selects, Esc closes and returns focus |

## 5. SegmentedControl

| Part | Spec |
|---|---|
| Anatomy | Radix ToggleGroup (single); track `bg-surface-sunken` radius `md` padding 4; items 36 tall (track 44), selected item `bg-surface shadow-sm text-ink` |
| States | hover `text-ink`; unselected `ink-muted`; disabled item `ink-disabled` |
| Motion | selected pill slides 200 ms (shared layout). RM: jump |
| A11y | `role="radiogroup"` semantics via ToggleGroup; arrow keys move; each item has a text label (icons optional) |

## 6. Stepper

| Variant | Spec |
|---|---|
| Horizontal wizard (buyer: Product, Quantity and date, Specs, Review) | Row of nodes (24 circle) joined by 2px line. Done: `bg-brand` + `check` `on-brand`, line `brand`. Current: 2px `brand` ring, number `brand`, label 600 `ink`. Upcoming: `line-strong` ring, `ink-muted`. Under 768px: shows "Step 2 of 4 · Quantity and date" + thin progress bar instead of all labels |
| Vertical tracker (Mandates, Production, Quality, Dispatch) | Nodes 32 on a 2px rail, label `text-h3` + sub-line (date in `data`, state copy). Done `live-ink` `check-circle-2`; current `brand` ring + LiveIndicator if live; blocked/RE_PLANNING `warn` `refresh-ccw` + `warn-ink` text; LAPSED replaces rail with Banner |
| States | loading: Skeleton nodes; error: node `danger` `x-circle` + reason |
| Motion | node fill and line grow 300 ms. RM: instant |
| A11y | `<ol>`; current item `aria-current="step"`; each node text includes state ("Production, in progress"); wizard steps are not clickable ahead of current |

## 7. Card

| Part | Spec |
|---|---|
| Anatomy | `bg-surface`, radius `lg` (dense lists `md`), border `line` 1px, `shadow-sm`, padding 24 (16 mobile); optional header (h3 + action), body, footer (`border-t line`) |
| Variants | static; interactive (whole card is a link/button); selected (`border-brand` 2px, no shadow change); sunken (`bg-surface-sunken`, no shadow) |
| States | interactive hover `shadow-md` + translateY(-1px) 150 ms; loading → shaped Skeleton of same size; error → inline error block inside card |
| Motion | card-to-drawer shared layout 300 ms. RM: crossfade 1 ms |
| A11y | Interactive card: one `<a>`/`<button>` stretched via `::after`, secondary actions above it with `position: relative; z-index:1`; no nested interactive inside a `<button>` |

## 8. Stat (with count-up)

| Part | Spec |
|---|---|
| Anatomy | label (`text-sm ink-muted`) · value (`font-display` is NOT used: Inter 600, `text-h1`, `data`, tabular) · unit/qualifier (`text-sm ink-muted`, e.g. "pieces firm") · optional delta |
| Count-up | from previous value to new over 300 ms `ease-out` (first paint: from 0 over 300 ms); final number in DOM from the start for screen readers (`aria-label`/`<data value>`); animated digits are `aria-hidden`. RM: no count, final value |
| States | loading: Skeleton bar 120×40; empty: "—" + "No data yet"; error: value "—" + `danger` "Could not load" + retry IconButton; stale (polling/offline): `ink-muted` "as of 10:42" |
| A11y | `<dl><dt><dd>`; quantities name their state ("Firm 240"), never "guaranteed" |

## 9. CapacityBar

| Part | Spec |
|---|---|
| Anatomy | Caption row ("Firm 240 · 60 still being sourced", tabular, numbers `data`) · track (height 12, maker 16, radius `full`, `bg-cap-unsourced`, 1px `line-strong` border) · segments · legend (swatch + label + number) · optional target marker (2px `ink` tick at requested qty) |
| Segments | Firm `bg-cap-firm`; Being sourced `bg-cap-sourcing` with 45° stripes (`repeating-linear-gradient(45deg, transparent 0 4px, rgb(255 255 255 / .35) 4px 6px)`); Unsourced = remaining track. 2px `surface` gap between segments (mandatory: navy/orange adjacency fails in dark) |
| Variants | inline (12), hero card (16 + `text-h2` caption), maker (16, numbers via SpeakNumber) |
| Live | SSE update animates segment widths with spring stiffness 120, damping 18; caption numbers count up; LiveIndicator beside caption. RM: widths jump, numbers jump |
| States | loading: Skeleton track + caption line; empty (no mandates): track only + "Nothing signed yet"; error: track hidden, inline error; offline/polling: LiveIndicator shows state, caption adds "as of hh:mm" |
| A11y | `role="img"` with `aria-label` = full text summary ("Firm 240 of 300 pieces, 60 being sourced, 0 unsourced"); live updates announced politely at most once per 10 s; colour never sole carrier (legend + stripe) |

## 10. StatusPill (backend order state)

Anatomy: radius `full`, height 24 (maker 32), padding-x 8, lucide icon 14 + label `text-xs` 600 (Kannada 14). Label text always present.

| State | Label (en) | Fill | Text/icon | Icon |
|---|---|---|---|---|
| REQUESTED | Requested | `surface-sunken` | `ink-muted` | `inbox` |
| SOURCING | Sourcing | `accent-soft` | `ink` | `users` |
| QUOTED | Quoted | `data-soft` | `data` | `file-text` |
| APPROVED | Approved | `live-soft` | `live-ink` | `badge-check` |
| IN_PRODUCTION | In production | `brand-soft` | `brand` | `hammer` |
| RE_PLANNING | Re-planning | `warn-soft` | `warn-ink` | `refresh-ccw` |
| QUALITY_CHECK | Quality check | `data-soft` | `data` | `clipboard-check` |
| SETTLED | Settled | `live` | `on-live` | `check-circle-2` |
| LAPSED | Lapsed | transparent, 1px dashed `line-strong` | `ink-muted` | `timer-off` |

States: unknown state value renders neutral pill with raw value and logs a warning (never crash). Change of state: 200 ms colour crossfade; RM instant. A11y: plain text, no role; when it changes live, the parent region announces "Order is now Approved".

## 11. GuardResultCard

| Part | Spec |
|---|---|
| Anatomy | Card (radius `lg`, padding 24) · seal/icon (48) · title (`text-h3`) · body · guard reason block · actions |
| Pending | Skeleton of the full card + text "Checking with the guard…" (`aria-busy`). No seal, no price shown |
| APPROVED | Border `live-ink` 1px. Seal: 48px `live` disc with `on-live` check path drawn by `animate-seal-draw` (stroke-dashoffset, 300 ms) **only after the API response says approved**. Title "Approved quote". Quoted qty/price/date in `data`, tabular. RM: seal appears complete |
| SHORT | `warn-soft` header band, `alert-triangle` `warn`. Title "Not enough signed capacity" |
| DATE_TOO_EARLY | `warn-soft` band, `calendar-x` `warn`. Title "Date earlier than makers signed for" |
| PRICE_TOO_LOW | `warn-soft` band, `indian-rupee` `warn`. Title "Price below what makers accept" |
| Guard reason | Below the title: "Guard says:" (`text-sm ink-muted`) then the API `reason` string **verbatim**, in a `<blockquote>` with 3px `line-strong` left rule, `text-body ink`. Never paraphrased, never extended with numbers the API did not send (private least prices stay private) |
| Actions | Refusals offer the next safe step: SHORT "Wait for more makers" / "Lower quantity"; DATE_TOO_EARLY "Use earliest likely date"; PRICE_TOO_LOW "Review price". Approved: primary "Accept quote" |
| Error | Network/5xx: not a refusal. Danger inline error + trace id + Try again. Never show the seal |
| A11y | Result container `role="status"` `aria-live="polite"`; heading level fits page; seal `aria-hidden`, title carries meaning; refusal uses `role="status"` not `alert` (not an error) |

## 12. Timeline (event log)

| Part | Spec |
|---|---|
| Anatomy | `<ol>`; each item: time (`text-xs ink-muted`, tabular, `<time datetime>`) · 8px dot on a 1px `line` rail · icon 16 · text (`text-sm ink`) · actor ("Guard", "Coordinator Shobha", "Maker Lakshmi") |
| Variants | compact (tracker sidebar), full (order desk); dot colour = event family (guard `data`, maker `brand`, system `ink-muted`, warning `warn`) + icon |
| States | new event: slides in from -8px + fade 200 ms with a 2 s `accent-soft` wash; RM: appears, wash kept. loading: 3 Skeleton rows; empty: "No events yet"; error inline |
| A11y | New items announced in a polite region; newest first, "Show older" button (not infinite scroll) |

## 13. AvatarStack

| Part | Spec |
|---|---|
| Anatomy | Circles 32 (lg 40), initials only (Inter 600 `text-xs`), fills rotate `brand-soft`/`data-soft`/`accent-soft`/`live-soft` with `ink` text, 2px `surface` ring, overlap -8; "+N" bubble `surface-sunken` `ink-muted` |
| Content | First name + village in Tooltip and in a visible list on expand; no photos, no surnames |
| States | loading: 3 Skeleton circles; empty: "Makers appear here when they sign" |
| A11y | `<ul aria-label="Makers on this order: Lakshmi (Channapatna), …">`; "+N" is a button that expands the list |

## 14. Drawer (right)

| Part | Spec |
|---|---|
| Anatomy | Radix Dialog; panel right, width 480 (≥1024) / 100% (<768), `bg-surface-raised`, `shadow-lg`, radius `lg` on left corners; header (title h2 + close IconButton) sticky; body scroll; footer actions sticky |
| Overlay | `rgb(30 27 46 / .32)` (ink at 32%), no blur |
| States | loading body Skeleton; error inline; unsaved changes prompt on close |
| Motion | slide from 24px + fade 300 ms; card-to-drawer shared layout when opened from a KanbanCard. RM: fade 1 ms |
| A11y | Focus trapped, initial focus on title, Esc closes, focus returns to the trigger card; `aria-labelledby` title |

## 15. Tooltip

Radix Tooltip. `bg-ink text-bg` (light) / `bg-surface-raised text-ink border-line` (dark), radius `sm`, padding 8×12, `text-sm`, max-width 280, arrow. Delay 400 ms open, 0 close. Fade 150 ms (RM instant). Never holds essential info alone on touch: the same text must exist on tap (disabled-reason also in `aria-describedby`). Not on maker surface.

## 16. Toast

Radix Toast, bottom-right (desktop) / bottom full width above YesNoBar (mobile). `surface-raised`, `shadow-lg`, radius `md`, 4px left bar in status colour (live-ink / warn / danger / data), icon + one sentence + optional action. Auto-dismiss 5 s (info/success), errors stay until dismissed. Max 3 stacked. Slide-up 8px + fade 200 ms; RM fade. `role="status"` (polite) for info/success, `role="alert"` for errors. Never used for the guard result or field errors.

## 17. Banner

Full-width strip under nav (or top of maker screen), padding 12×16, icon 20 + text + action.

| Variant | Fill / text | Icon | Copy pattern | Action |
|---|---|---|---|---|
| retry | `danger-soft` / `danger` | `alert-circle` | "Could not load the order. Check your connection." + trace id | Try again |
| offline | `warn-soft` / `warn-ink` | `wifi-off` | Portal: "You are offline. Changes will be sent when you are back." Maker: "Saved. Will send when online." + queued count | — |
| state-changed | `data-soft` / `data` | `refresh-cw` | "This order changed: now Re-planning." | Refresh / View |
| lapsed | `surface-sunken` / `ink` | `timer-off` | "This order lapsed on 3 Mar 2027." | Start a new request |
| synthetic | `accent-soft` / `ink` | `flask-conical` | "Demo data. Nothing here is real." | — |

Motion: height expand 200 ms; RM instant. A11y: offline and state-changed `role="status"`, retry `role="alert"`; dismissible variants have a close IconButton.

## 18. LiveIndicator

| State | Visual | Text |
|---|---|---|
| live (SSE open) | 8px `live` dot + `animate-live-pulse`, 1px `live-ink` ring | "Live" |
| polling (SSE failed, WS/poll fallback) | 8px `warn` dot, no pulse | "Updating every 15 s" |
| offline | 8px hollow `line-strong` ring | "Offline · as of 10:42" |

`text-xs ink-muted` label always shown. RM: no pulse. A11y: `role="status"`; announce state changes only (not each heartbeat).

## 19. Skeleton

Base `bg-surface-sunken`, shimmer `linear-gradient(90deg, transparent, rgb(255 255 255 / .6), transparent)` 200% size `animate-shimmer` (dark: `rgb(255 244 239 / .05)`). Radius matches the real element. Shaped variants: `line` (h 12/16, widths 100/80/60%), `title` (h 28, 50%), `stat` (120×40), `circle` (32/40), `bar` (capacity track), `card` (exact card footprint incl. header/footer lines), `guard` (GuardResultCard footprint), `kanban-card`, `timeline-row`. Never a plain grey rectangle for a whole region. Container `aria-busy="true"` + visually hidden "Loading order…". RM: no shimmer, static base.

## 20. EmptyState

Centred column max 360: `.lathe-rings` (160px, 96 on mobile) with a lucide icon 32 `brand` in its centre · title `text-h3` · one sentence `ink-muted` · one primary or secondary Button. Copy invites action ("No orders yet. Tell us what you need."). No grey boxes, no illustrations of people. Error-empty uses the same layout with `danger` icon and retry.

## 21. PhotoPlaceholder

Aspect box of the intended photo (16:9 hero, 4:3 card, 1:1 avatar-size never). `bg-surface-sunken` + `.lathe-rings` (40% of short side) + `image-off` icon 24 `ink-muted` + label "Photo not licensed for display" (`text-sm ink-muted`, Kannada string from kn.json). Radius matches slot. `role="img"` `aria-label="Photo not licensed for display"`.

## 22. SyntheticBadge

Pill, `bg-accent-soft`, `text-ink`, 1px `accent` border, `flask-conical` 12, label "SYNTHETIC DEMO DATA" `text-xs` 600 letter-spacing .04em (uppercase is the label, not a CSS transform, so screen readers read words). Placed top-right of every record card on /demo and in the footer of demo pages. Not dismissible.

## 23. LanguageSwitch

Two-item SegmentedControl: "EN" / "ಕನ್ನಡ" (each label in its own script with `lang` attribute). Sets `<html lang>`; persists per user (localStorage + profile). Maker surface: 64px items, first in the header. A11y: `aria-label="Language / ಭಾಷೆ"`; changing language keeps focus on the control; page title updates.

## 24. Nav (top, sticky)

Height 64, `bg-bg/90` with `backdrop-filter: saturate(1.2) blur(8px)` only when scrolled (else transparent), bottom `line` hairline when scrolled. Left: wordmark (Fraunces 600 `brand`). Centre/left: links `text-sm` 500 `ink-muted`, current `ink` + 2px `brand` underline offset 6 + `aria-current="page"`. Right: LanguageSwitch, LiveIndicator (app pages), account menu. Under 768: menu IconButton → Drawer from right. Skip link "Skip to content" first focusable. Transitions 150 ms.

## 25. Footer

`bg-surface-sunken`, `.lathe-divider` on top, padding 48/96 vertical. Columns: product, privacy (DPDP, data requests), contact, language. `text-sm ink-muted`, links `ink` underline on hover. Build/version + "Pilot: Channapatna" line. No social proof, no ratings.

## 26. KanbanColumn and KanbanCard (dnd-kit)

| Part | Spec |
|---|---|
| Column | Width 296, `bg-surface-sunken` radius `lg` padding 12; header: title `text-sm` 600 + count pill (`data` tabular) + "Needs attention" count (`warn-ink` + `alert-triangle`) when >0; body vertical list gap 8; min-height for drop |
| Columns | Mandate pending, Confirmed, In production, QC, Dispatched (LAPSED filtered out, filter chip shows count) |
| Card | `bg-surface` radius `md` `shadow-sm` padding 12: order ref (mono `text-xs ink-muted`), buyer/product `text-sm` 600, StatusPill, mini CapacityBar (8px), due date (`data`), attention flag. No payouts |
| States | hover `shadow-md`; dragging: `shadow-lg`, rotate(1deg), scale(1.02), origin placeholder dashed `line-strong`; drop target column `bg-brand-soft` outline 2px dashed `brand`; invalid drop column `ink-disabled` + cursor not-allowed + Tooltip reason ("Guard must approve first"); pending move: card at new spot at 60% opacity + spinner until API confirms, revert with Toast(error) on failure; empty column "No orders here" small EmptyState (no rings) |
| Motion | reorder 200 ms; drop settle 150 ms. RM: no rotate/scale, instant |
| A11y | dnd-kit KeyboardSensor: Space to lift, arrows to move, Space to drop, Esc cancel; announcements ("Order 0042 moved to QC"); every drag action also available from the card's drawer as a Select ("Move to…") |

## 27. MakerBigButton

120×120 circle (`radius-full`), `bg-brand` `text-on-brand`, icon 48 (`mic` idle, `square` recording, `play` / `pause` for playback), label below 18px 600 `ink` (one verb: "ಮಾತನಾಡಿ" / "Speak"). States: idle `shadow-md`; pressed scale(.96) 150 ms; recording: `danger` fill + 4px `live` outer ring pulsing (RM: static ring) + elapsed time `data` 18px; processing: spinner 48 + "Sending"; offline: icon `wifi-off` badge, label "Saved on phone"; disabled: `surface-sunken` + reason line below. A11y: `aria-pressed` for record toggle, `aria-label` matches visible label; haptic `navigator.vibrate(30)` on start/stop where supported.

## 28. MakerCard

Full-width row, min-height 64 (target 72), radius `lg`, `bg-surface` `shadow-sm` border `line`, padding 16: icon 32 in a 48 `brand-soft` circle + label 18px 600 (≤6 Kannada words) + `chevron-right` 24. Three instances: Today's job (`hammer`), My earnings (`indian-rupee`), Call coordinator (`phone`, renders as `<a href="tel:">`). States: pressed `bg-brand-soft` 150 ms; loading Skeleton card; offline: earnings shows last saved + "as of" line; error: `danger` line + Try again. Icon + text always both present.

## 29. SpeakNumber

Number 48px Inter 700 `data` tabular (`text-maker-number`) + unit 18px `ink-muted` + 64px round IconButton `volume-2` (secondary). Tap speaks number + unit via Web Speech `kn-IN`; if no voice, plays pre-recorded audio clip; while speaking icon becomes `volume-2` with `aria-pressed="true"` and a 2px `brand` ring; on failure shows "Could not play sound" `danger` 18px. A11y: number in `<data value>`; button `aria-label="Listen: 240 pieces"` (localised). RM: no ring animation.

## 30. YesNoBar

Fixed bottom, full width, `bg-surface` top `line` border, `shadow-lg`, padding 12 + `env(safe-area-inset-bottom)`. Two buttons 72 tall side by side gap 12: Yes = `bg-brand text-on-brand` `check` 32 + "ಹೌದು / Yes"; No = secondary (`surface`, `line-strong` border, `ink`) `x` 32 + "ಇಲ್ಲ / No". Never green/red alone; icon + word. Pending: tapped button shows spinner + "Sending", other disabled. Offline: both enabled, result queued, Banner(offline). Page content gets bottom padding = bar height. A11y: `<div role="group" aria-label>` tied to the question heading; No is never destructive without a second confirm screen ("Declining is safe" copy).
