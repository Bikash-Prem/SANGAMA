# SANGAMA design tokens: rationale, rules, contrast

Source of truth: `design/brief.md`. Implementation: `design/tokens.css` (Tailwind v4 `@theme static` + plain CSS; compiled clean against `web/node_modules/tailwindcss` 4.3.5). Component use: `design/components.md`.

## 1. Rationale

A workshop ledger: cream paper (`bg`), white ruled sheets (`surface`), rust ink for headings (`brand`), navy ink for every figure (`data`). Mint (`live`) is a stamp that says "live and confirmed"; it is never ink. Orange (`accent`) is the lathe's cut edge: focus rings, chart marks, the capacity bar's "Being sourced" segment. Shadows are warm umber, never grey. The lathe-ring pattern replaces rules and grey boxes.

Derived tokens (everything not fixed by the brief):

| Token | Light | Dark | Why |
|---|---|---|---|
| `ink-muted` | `#5F5668` | `#B8B0C8` | Secondary text; >=5.6:1 on every surface and tint |
| `ink-disabled` | `#8F8796` | `#6E6894` | Disabled labels only (WCAG-exempt). Never for real info |
| `line` | `#EADBD2` | `#34305A` | Decorative hairlines, card borders, table rules |
| `line-strong` | `#958278` | `#7A74A2` | Borders that define a control (input, checkbox, track): >=3:1 (1.4.11) |
| `surface-sunken` | `#FBEDE6` | `#100E24` | Wells, skeleton base, unsourced track |
| `surface-raised` | `#FFFFFF` | `#26244D` | Popover, drawer, toast |
| `brand-hover` | `#8A3420` | `#F6A38A` | Darker on light, lighter on dark |
| `on-brand` | `#FFFFFF` | `#14122B` | Text on filled brand |
| `brand` (dark) | - | `#F2896B` | `#A13E26` is 2.5:1 on dark bg; lifted rust keeps the hue |
| `data` (dark) | - | `#B3B2FF` | Navy disappears on dark; periwinkle keeps "data = blue-violet" |
| `live-ink` | `#0E6B45` | `#5EEBA8` | Text/icon meaning "confirmed" (mint itself cannot be text) |
| `warn-ink` | `#8A5A12` | `#E9B15A` | Brief `warn` is 3.37:1, too low for text |
| `danger-hover` / `on-danger` | `#931C13` / `#FFF` | `#FFA799` / `#14122B` | Danger button |
| `*-soft` tints | brand `#FBE4DC`, accent `#FFE3D1`, data `#E6E6F7`, live `#D6FFEC`, warn `#FBEFD9`, danger `#FDE5E2` | `#3A2234`, `#3D2526`, `#26265A`, `#143A35`, `#3A2F22`, `#42202A` | Pill/banner/selected backgrounds |
| `focus-halo` | `#1E1B2E` | `#14122B` | 2px inner halo: orange ring alone is 2.70:1 on cream |
| `cap-firm` / `cap-sourcing` / `cap-unsourced` | data / accent / surface-sunken | same aliases | CapacityBar segments |
| `chart-1..5` | data, brand, accent, warn, ink-muted | same aliases | Series order. Never more than 5 series |
| `--shadow-c0..c3` | umber `rgb(94 40 22 / .04-.14)` | `rgb(5 4 16 / .30-.65)` | Tailwind inlines shadows, so colours go through vars |

## 2. Usage rules (binding)

| Colour | Allowed | Forbidden |
|---|---|---|
| `brand` rust | h1-h3, links, primary button fill, selected nav item, active step | Body paragraphs; large fills behind body text |
| `accent` orange | Focus ring, chart marks, "Being sourced" segment, lathe/seal strokes, icons that are decorative or paired with a text label | **Any text, at any size, on light** (2.70 bg / 2.92 surface: fails even the 3:1 large-text bar; the brief's "large text" allowance is withdrawn). Text on orange except `ink` (5.75) |
| `data` navy | Every number (qty, price, date, count), chart series 1, "Firm" segment, Stat values | Navy text on orange |
| `live` mint | Fill behind `on-live` ink: LiveIndicator dot, "Live" pill, guard seal disc, Firm-confirmed tick backdrop | Text, icons, borders, or any mark on light without an ink label next to it (1.20:1) |
| `live-ink` | "Confirmed"/"Approved" text and icons | - |
| `warn` | Icons and graphic marks (3.37 >= 3:1) | Text. Use `warn-ink` |
| `danger` | Error text, danger button fill, error icons | Decorative use |
| `ink-muted` | Captions, helper text, metadata, placeholders | Disabled state (use `ink-disabled`) |
| `line` | Dividers, card borders | Sole boundary of an interactive control (use `line-strong`) |

Other rules:
- Colour never carries meaning alone: every status has a text label and an icon.
- Numbers: `data` colour + tabular numerals (default on `td, th, data, time, output, [data-numeric]`; else `.tabular`). Wrap figures in `<data value="240">`.
- Theme: set `data-theme="dark"` on `<html>`, not deeper. Maker surface (`data-surface="maker"`) is light unless the maker chooses dark.
- Type: Fraunces 600 for Latin h1-h3 and `font-display`; Inter for everything else. Utilities: `text-display/h1/h2/h3/body/sm/xs` (desktop 56/40/28/20/16/14/12; under 768px 36/28/22/18/16/14/12 via `:root` overrides, so the same class is responsive). Line heights 1.1-1.5 Latin.
- Kannada (`lang="kn"` on any ancestor): Noto Sans Kannada body, Noto Serif Kannada 600 headings, line-height 1.7 at every step (the `--text-*--line-height` vars are overridden so utilities obey), letter-spacing 0, `text-xs` floors at 14px. Never fake-bold or italicise Kannada. Allow 30% more width than English for Kannada strings.
- Maker surface: body 18px; `text-sm`/`text-xs` become 18px; every interactive element min 64x64. YesNoBar 72px, MakerBigButton 120px.
- Spacing: only 4, 8, 12, 16, 24, 32, 48, 64, 96 (`p-1 p-2 p-3 p-4 p-6 p-8 p-12 p-16 p-24`). No `p-5`, `p-7`, `p-10`. Card padding 24 (16 under 768px). Section gaps 64/96.
- Radius: `sm` 6 inputs/pills-in-tables, `md` 12 buttons/cards, `lg` 20 hero cards/drawers/maker cards, `full` pills/avatars/round buttons.
- Elevation: `shadow-sm` resting cards, `shadow-md` hover/raised/popover, `shadow-lg` drawer/toast/dialog. Never stack shadow and a coloured border on the same card.
- Motion: 150 ms hover/press/colour; 200 ms toggles, tooltips, toasts; 300 ms drawers, step changes, seal draw. Always `ease-out` `cubic-bezier(.2,.8,.2,1)`. Capacity bar: JS spring stiffness 120, damping 18. Reduced motion: every transition/animation collapses to 1 ms; springs jump to the final value; count-up shows the final number; live pulse stops (dot stays).
- Focus: 3px `accent` outline, 2px offset, 2px `focus-halo` box-shadow between element and ring. Do not remove; do not override box-shadow on `:focus-visible`.
- Lathe pattern: `.lathe-divider` (24px band of shallow arcs, 6% brand) between page sections; `.lathe-rings` (concentric, 6% brand) behind EmptyState and hero art. Maximum one per viewport.
- Banned: purple gradients, emoji as icons, grey placeholder boxes, unstyled native controls, centred text over blurred blobs, confetti. Icons: lucide only, 1.75px stroke, 16/20/24px.

## 3. Measured contrast (WCAG 2.1 relative luminance)

Computed by script from the hex values in `tokens.css` (not estimated). Text needs 4.5:1 (no large-text exemptions are used anywhere); non-text (borders, icons, focus, chart edges) needs 3:1.

### 3.1 Allowed pairs

| Mode | Foreground | Background | Use | Ratio | Needs | Result |
|---|---|---|---|---|---|---|
| light | ink `#1E1B2E` | bg `#FFF4EF` | body text | 15.53 | 4.5 | pass |
| light | ink `#1E1B2E` | surface `#FFFFFF` | body text | 16.78 | 4.5 | pass |
| light | ink `#1E1B2E` | surface-sunken `#FBEDE6` | text in wells | 14.67 | 4.5 | pass |
| light | ink-muted `#5F5668` | bg `#FFF4EF` | secondary text | 6.44 | 4.5 | pass |
| light | ink-muted `#5F5668` | surface `#FFFFFF` | secondary text | 6.96 | 4.5 | pass |
| light | ink-muted `#5F5668` | surface-sunken `#FBEDE6` | secondary text | 6.08 | 4.5 | pass |
| light | brand `#A13E26` | bg `#FFF4EF` | headings, links | 6.01 | 4.5 | pass |
| light | brand `#A13E26` | surface `#FFFFFF` | headings, links | 6.50 | 4.5 | pass |
| light | brand `#A13E26` | brand-soft `#FBE4DC` | selected chip | 5.33 | 4.5 | pass |
| light | on-brand `#FFFFFF` | brand `#A13E26` | primary button | 6.50 | 4.5 | pass |
| light | on-brand `#FFFFFF` | brand-hover `#8A3420` | primary hover | 8.10 | 4.5 | pass |
| light | data `#2B2A7E` | bg `#FFF4EF` | numbers | 11.20 | 4.5 | pass |
| light | data `#2B2A7E` | surface `#FFFFFF` | numbers | 12.10 | 4.5 | pass |
| light | data `#2B2A7E` | data-soft `#E6E6F7` | data chip | 9.81 | 4.5 | pass |
| light | on-data `#FFFFFF` | data `#2B2A7E` | filled data badge | 12.10 | 4.5 | pass |
| light | on-live `#1E1B2E` | live `#47FFAA` | live pill text | 12.91 | 4.5 | pass |
| light | live-ink `#0E6B45` | bg `#FFF4EF` | confirmed text | 6.06 | 4.5 | pass |
| light | live-ink `#0E6B45` | surface `#FFFFFF` | confirmed text | 6.55 | 4.5 | pass |
| light | ink `#1E1B2E` | live-soft `#D6FFEC` | live-soft banner | 15.48 | 4.5 | pass |
| light | warn-ink `#8A5A12` | bg `#FFF4EF` | warning text | 5.47 | 4.5 | pass |
| light | warn-ink `#8A5A12` | surface `#FFFFFF` | warning text | 5.91 | 4.5 | pass |
| light | warn-ink `#8A5A12` | warn-soft `#FBEFD9` | warn pill/banner | 5.19 | 4.5 | pass |
| light | danger `#B42318` | bg `#FFF4EF` | error text | 6.09 | 4.5 | pass |
| light | danger `#B42318` | surface `#FFFFFF` | error text | 6.57 | 4.5 | pass |
| light | danger `#B42318` | danger-soft `#FDE5E2` | error pill/banner | 5.47 | 4.5 | pass |
| light | on-danger `#FFFFFF` | danger `#B42318` | danger button | 6.57 | 4.5 | pass |
| light | on-danger `#FFFFFF` | danger-hover `#931C13` | danger hover | 8.69 | 4.5 | pass |
| light | ink `#1E1B2E` | accent-soft `#FFE3D1` | highlight wash | 13.71 | 4.5 | pass |
| light | ink `#1E1B2E` | brand-soft `#FBE4DC` | text on brand-soft | 13.77 | 4.5 | pass |
| light | ink-muted `#5F5668` | data-soft `#E6E6F7` | muted on data-soft | 5.64 | 4.5 | pass |
| light | ink-muted `#5F5668` | live-soft `#D6FFEC` | muted on live-soft | 6.42 | 4.5 | pass |
| light | ink-muted `#5F5668` | warn-soft `#FBEFD9` | muted on warn-soft | 6.11 | 4.5 | pass |
| light | ink-muted `#5F5668` | danger-soft `#FDE5E2` | muted on danger-soft | 5.79 | 4.5 | pass |
| light | line-strong `#958278` | bg `#FFF4EF` | control border (non-text) | 3.39 | 3.0 | pass |
| light | line-strong `#958278` | surface `#FFFFFF` | control border (non-text) | 3.66 | 3.0 | pass |
| light | line-strong `#958278` | surface-raised `#FFFFFF` | control border (non-text) | 3.66 | 3.0 | pass |
| light | warn `#B7791F` | bg `#FFF4EF` | warn icon (non-text) | 3.37 | 3.0 | pass |
| light | warn `#B7791F` | surface `#FFFFFF` | warn icon (non-text) | 3.64 | 3.0 | pass |
| light | data `#2B2A7E` | accent `#F4702A` | Firm vs Being sourced segment edge | 4.15 | 3.0 | pass |
| light | focus `#F4702A` | bg `#FFF4EF` | focus ring (non-text) | 2.70 | 3.0 | FAIL alone: allowed only with the ink halo (row below) |
| light | focus-halo `#1E1B2E` | bg `#FFF4EF` | focus halo (non-text) | 15.53 | 3.0 | pass |
| dark | ink `#FFF4EF` | bg `#14122B` | body text | 16.89 | 4.5 | pass |
| dark | ink `#FFF4EF` | surface `#1D1B3F` | body text | 15.18 | 4.5 | pass |
| dark | ink `#FFF4EF` | surface-sunken `#100E24` | text in wells | 17.51 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | bg `#14122B` | secondary text | 8.76 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | surface `#1D1B3F` | secondary text | 7.87 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | surface-sunken `#100E24` | secondary text | 9.08 | 4.5 | pass |
| dark | brand `#F2896B` | bg `#14122B` | headings, links | 7.44 | 4.5 | pass |
| dark | brand `#F2896B` | surface `#1D1B3F` | headings, links | 6.69 | 4.5 | pass |
| dark | brand `#F2896B` | brand-soft `#3A2234` | selected chip | 5.87 | 4.5 | pass |
| dark | on-brand `#14122B` | brand `#F2896B` | primary button | 7.44 | 4.5 | pass |
| dark | on-brand `#14122B` | brand-hover `#F6A38A` | primary hover | 9.14 | 4.5 | pass |
| dark | data `#B3B2FF` | bg `#14122B` | numbers | 9.32 | 4.5 | pass |
| dark | data `#B3B2FF` | surface `#1D1B3F` | numbers | 8.38 | 4.5 | pass |
| dark | data `#B3B2FF` | data-soft `#26265A` | data chip | 7.12 | 4.5 | pass |
| dark | on-data `#14122B` | data `#B3B2FF` | filled data badge | 9.32 | 4.5 | pass |
| dark | on-live `#14122B` | live `#47FFAA` | live pill text | 14.03 | 4.5 | pass |
| dark | live-ink `#5EEBA8` | bg `#14122B` | confirmed text | 12.10 | 4.5 | pass |
| dark | live-ink `#5EEBA8` | surface `#1D1B3F` | confirmed text | 10.87 | 4.5 | pass |
| dark | ink `#FFF4EF` | live-soft `#143A35` | live-soft banner | 11.53 | 4.5 | pass |
| dark | warn-ink `#E9B15A` | bg `#14122B` | warning text | 9.47 | 4.5 | pass |
| dark | warn-ink `#E9B15A` | surface `#1D1B3F` | warning text | 8.51 | 4.5 | pass |
| dark | warn-ink `#E9B15A` | warn-soft `#3A2F22` | warn pill/banner | 6.77 | 4.5 | pass |
| dark | danger `#FF8A7A` | bg `#14122B` | error text | 7.96 | 4.5 | pass |
| dark | danger `#FF8A7A` | surface `#1D1B3F` | error text | 7.16 | 4.5 | pass |
| dark | danger `#FF8A7A` | danger-soft `#42202A` | error pill/banner | 6.23 | 4.5 | pass |
| dark | on-danger `#14122B` | danger `#FF8A7A` | danger button | 7.96 | 4.5 | pass |
| dark | on-danger `#14122B` | danger-hover `#FFA799` | danger hover | 9.76 | 4.5 | pass |
| dark | ink `#FFF4EF` | accent-soft `#3D2526` | highlight wash | 13.04 | 4.5 | pass |
| dark | ink `#FFF4EF` | brand-soft `#3A2234` | text on brand-soft | 13.33 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | data-soft `#26265A` | muted on data-soft | 6.69 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | live-soft `#143A35` | muted on live-soft | 5.98 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | warn-soft `#3A2F22` | muted on warn-soft | 6.26 | 4.5 | pass |
| dark | ink-muted `#B8B0C8` | danger-soft `#42202A` | muted on danger-soft | 6.85 | 4.5 | pass |
| dark | line-strong `#7A74A2` | bg `#14122B` | control border (non-text) | 4.21 | 3.0 | pass |
| dark | line-strong `#7A74A2` | surface `#1D1B3F` | control border (non-text) | 3.78 | 3.0 | pass |
| dark | line-strong `#7A74A2` | surface-raised `#26244D` | control border (non-text) | 3.36 | 3.0 | pass |
| dark | warn `#E9B15A` | bg `#14122B` | warn icon (non-text) | 9.47 | 3.0 | pass |
| dark | warn `#E9B15A` | surface `#1D1B3F` | warn icon (non-text) | 8.51 | 3.0 | pass |
| dark | data `#B3B2FF` | accent `#F4702A` | Firm vs Being sourced segment edge | 1.49 | 3.0 | FAIL: segments must be split by a 2px surface gap |
| dark | focus `#F4702A` | bg `#14122B` | focus ring (non-text) | 6.25 | 3.0 | pass |
| dark | focus-halo `#14122B` | bg `#14122B` | focus halo (non-text) | 1.00 | 3.0 | n/a: dark ring alone passes (6.25), halo is invisible by design |

Mitigations for the three non-passing rows:
- Light focus ring: the indicator is ring + halo; the halo meets 15.53:1 against cream and the ring meets 5.75:1 against the halo.
- Capacity bar: segments are always separated by a 2px `surface` gap (data 8.38-12.10, accent 5.62 dark). On light, accent against the `surface-sunken` track is 2.55:1, so the track carries a 1px `line-strong` border, the Being sourced segment carries a 45° stripe, and the text summary ("Firm 240 · 60 still being sourced") is always visible.

### 3.2 Forbidden pairs

| Mode | Foreground | Background | Ratio | Reason |
|---|---|---|---|---|
| light | accent `#F4702A` | bg `#FFF4EF` | 2.70 | Fails text and 3:1 large-text. No accent text on light |
| light | accent `#F4702A` | surface `#FFFFFF` | 2.92 | Same |
| light | live `#47FFAA` | bg `#FFF4EF` | 1.20 | Mint is fill only |
| light | live `#47FFAA` | surface `#FFFFFF` | 1.30 | Same |
| light | white `#FFFFFF` | accent `#F4702A` | 2.92 | No white on orange |
| light | brand `#A13E26` | accent `#F4702A` | 2.23 | No rust on orange |
| light | data `#2B2A7E` | accent `#F4702A` | 4.15 | Large-only; banned to keep one rule (only `ink` on orange) |
| light | warn `#B7791F` | bg `#FFF4EF` | 3.37 | Warn text uses `warn-ink` |
| light | warn `#B7791F` | surface `#FFFFFF` | 3.64 | Same |
| light | ink-disabled `#8F8796` | bg `#FFF4EF` | 3.20 | Disabled only; never real info |
| light | line `#EADBD2` | bg `#FFF4EF` | 1.25 | Not a control boundary |
| light | accent `#F4702A` | surface-sunken `#FBEDE6` | 2.55 | Not a sole boundary (see capacity bar) |
| dark | brand `#F2896B` | accent `#F4702A` | 1.19 | Same hue family |
| dark | data `#B3B2FF` | accent `#F4702A` | 1.49 | Adjacent only with 2px gap |
| dark | ink-disabled `#6E6894` | bg `#14122B` | 3.54 | Disabled only |
| dark | line `#34305A` | bg `#14122B` | 1.49 | Not a control boundary |
| dark | accent / live as text | bg / surface | 5.62-14.03 | Ratios pass, but the role rule holds in both themes: accent and mint are never text |
