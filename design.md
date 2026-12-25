# Omni Design System

Single design system for all 135 Omni modules and for Omni Studio screens (spec section 16).
Structure, metrics and component rules are derived from the   web client
(`addons/web/static/src/scss/primary_variables.scss`, `secondary_variables.scss`,
`bootstrap_overridden.scss`, branch `master`). **All fundamental colors are Omni's own**;
only the proportions and densities are inherited.

Target: WCAG 2.1 AA. Every text pair below was checked (contrast ratio in brackets).

---

## 1. Principles

1. **Dense but calm**: an ERP shows a lot of data. Base text is 14 px, spacing is tight in lists and forms, generous around pages.
2. **One accent per screen**: the primary blue marks the main action. Everything else is neutral.
3. **Color carries meaning, never alone**: status uses color + icon + label.
4. **Same gestures everywhere**: list, record, form and dashboard pages are standard templates (section 7).
5. **Web only, responsive**: no native app; touch sizes switch on at the `md` breakpoint.
6. **RTL ready**: use logical properties (`margin-inline-start`, `padding-inline-end`), never `left/right`.

## 2. Colors

### 2.1 What changes from  

| Role |   | Omni |
|---|---|---|
| Brand / primary action | `#71639e` (purple) | `#1D4ED8` Omni Blue |
| Enterprise action | `#017e84` (teal) | none: one primary for both editions |
| Secondary accent | `#8f8f8f` (gray) | `#C2410C` Omni Ember |
| Grays | Bootstrap neutral grays | cool slate grays (blue tinted) |
| App background | `#f8f9fa` | `#F6F8FB` |
| Success / info / warning / danger | `#28a745` `#17a2b8` `#ffac00` `#dc3545` | `#16A34A` `#0EA5C6` `#F59E0B` `#DC2626` (fills) |
| Favorite star | `#f3cc00` | `#F5B700` |
| Code | `#d2317b` | `#9D174D` |

### 2.2 Brand

| Token | Hex | Use |
|---|---|---|
| `--omni-primary` | `#1D4ED8` | Primary buttons, links, active tab, focus ring, required-field border (6.70:1 on white) |
| `--omni-primary-hover` | `#1A3FA8` | Hover (9.05:1) |
| `--omni-primary-active` | `#162F7D` | Pressed |
| `--omni-primary-subtle` | `#E8EEFC` | Selected rows, active list group, highlighted cards |
| `--omni-accent` | `#C2410C` | Rare emphasis: onboarding, new features, marketing (5.18:1). Never for errors |
| `--omni-accent-subtle` | `#FDEDE3` | Accent backgrounds |

Primary scale (for charts and states): `50 #EEF3FE`, `100 #DCE6FD`, `200 #B9CCFB`, `300 #8BAAF7`, `400 #5C85F0`, `500 #3466E6`, `600 #1D4ED8`, `700 #1A3FA8`, `800 #162F7D`, `900 #111F52`.

### 2.3 Neutrals (slate)

| Token | Hex | Use |
|---|---|---|
| `--omni-white` | `#FFFFFF` | Views, cards, sheets |
| `--omni-gray-50` | `#F6F8FB` | Web client background (`body-bg`) |
| `--omni-gray-100` | `#EEF1F6` | Hover on rows, kbd background |
| `--omni-gray-200` | `#E3E8EF` | Table group separator, secondary button hover |
| `--omni-gray-300` | `#D5DBE4` | Default borders, secondary buttons |
| `--omni-gray-400` | `#B4BDCB` | Disabled borders |
| `--omni-gray-500` | `#8A94A6` | Input and checkbox borders (3.06:1, meets 1.4.11) |
| `--omni-gray-600` | `#5B6678` | Muted text, labels, placeholders (5.81:1) |
| `--omni-gray-700` | `#3F4A5C` | Secondary text |
| `--omni-gray-800` | `#283244` | Strong secondary text |
| `--omni-gray-900` | `#17202E` | Main text (15.39:1 on background) |
| `--omni-black` | `#0B111B` | Headings |

### 2.4 Semantic

Fill = icons, badges, progress bars, chart marks. Text = text on white or subtle background.

| Meaning | Fill | Text | Subtle bg |
|---|---|---|---|
| Success | `#16A34A` | `#0F7A3D` (5.42:1) | `#E7F6EC` |
| Info | `#0EA5C6` | `#0B6E8F` (5.77:1) | `#E4F5FA` |
| Warning | `#F59E0B` | `#8A5A00` (5.93:1) | `#FEF4E2` |
| Danger | `#DC2626` | `#B42318` (6.57:1) | `#FDECEC` |

Invalid input background: `--omni-danger-subtle`. Warning fill never carries white text: use `--omni-gray-900`.

### 2.5 Tag and kanban colors

Same mechanism as   `$o-colors` (12 indexed colors, `o_tag_color_N` becomes `omni-tag-N`), new hues.
Index 0 = no color. Each tag uses the bg + text pair; the fill is for kanban stripes and color dots.

| N | Name | Fill | Subtle bg | Text |
|---|---|---|---|---|
| 1 | Slate | `#7C8799` | `#E9ECF1` | `#2F3747` |
| 2 | Red | `#E5484D` | `#FDE7E8` | `#7A1A1D` |
| 3 | Orange | `#EA7A26` | `#FDEBDD` | `#6E3209` |
| 4 | Yellow | `#E5B31B` | `#FBF1CF` | `#5C4303` |
| 5 | Sky | `#2E9BE6` | `#DDF0FC` | `#0B4166` |
| 6 | Plum | `#A0569A` | `#F3E4F2` | `#4F1F4B` |
| 7 | Sand | `#B98A5E` | `#F3E9DF` | `#4E3520` |
| 8 | Teal | `#14A39A` | `#D9F4F1` | `#064A45` |
| 9 | Indigo | `#4F5BD5` | `#E4E6FA` | `#1F2668` |
| 10 | Rose | `#E0457B` | `#FCE3EC` | `#6E1534` |
| 11 | Green | `#3FAE5A` | `#E1F4E5` | `#124D22` |
| 12 | Violet | `#8B5CF6` | `#EDE6FE` | `#3B1C80` |

For charts with more than 12 series, use the primary scale or group the series: no 48 color secondary list as in  .

### 2.6 Dark mode

| Token | Light | Dark |
|---|---|---|
| Background | `#F6F8FB` | `#0F1520` |
| View / card | `#FFFFFF` | `#161E2C` |
| Border | `#D5DBE4` | `#2A3547` |
| Text | `#17202E` | `#E6EAF0` (15.14:1) |
| Muted | `#5B6678` | `#9AA4B5` (7.27:1) |
| Primary | `#1D4ED8` | `#6B93F5` (6.20:1) |

Dark mode swaps tokens only; components never hard-code a hex value.

## 3. Typography

Kept from  : system fonts (fast, no download, good coverage of scripts) and the size ratios.

| Token | Value |
|---|---|
| `--omni-font-sans` | `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Ubuntu, "Noto Sans", Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji"` |
| `--omni-font-arabic` | `"Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif` (added before the sans stack when `dir="rtl"`) |
| `--omni-font-mono` | `SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace` |
| Base size | 14 px (0.875rem); 16 px on touch screens |
| Small / smaller | 13 px / 12 px |
| Field label | 0.8 × base in compact contexts |
| H1 / H2 / H3 / H4 / H5 | 2.0 / 1.5 / 1.3 / 1.2 / 1.1 × base |
| Weights | 400 normal, 500 medium (buttons, headings, "bold" in UI), 700 only for figures and totals |
| Line height | 1.5 base, 1.25 compact (lists, badges), 2 loose |

Numbers in lists and totals use `font-variant-numeric: tabular-nums` and are aligned to the end of the cell.

## 4. Spacing, sizes, radius

| Token | Value | Origin |
|---|---|---|
| `--omni-space-unit` | 16 px |   `$o-spacer` |
| Scale | 4, 8, 12, 16, 24, 32, 48 px | |
| Form spacing unit | 5 px → **4 px** (aligned on the 4 px grid) | `$o-form-spacing-unit` |
| Horizontal page padding | 16 px | `$o-horizontal-padding` |
| Grid gutter | 32 px | `$grid-gutter-width` |
| Input padding | 4 px / 8 px | |
| Button padding | 5/10 px (md), 3/8 (sm), 6/12 (lg) | `$input-btn-padding-*` |
| Control height | 32 px desktop, **44 px touch** (WCAG 2.5.5) | |
| Table cell padding | 12 px; compact 8 px / 5 px | |
| Stat button height | 44 px, gap 6 px | `$o-statbutton-*` |
| Status bar height | 33 px → **32 px** | `$o-statusbar-height` |
| Form sheet min width | 990 px (desktop) | `$o-form-sheet-min-width` |
| Dropdown | padding 3/20 px, max height 70vh | |
| Modals | sm 460, md 620, lg 980 px; inner padding 16 px | |
| Toast | max 320 px | |
| Radius | sm 3, md 4, lg 6, xl 12 px; pills 999 px | `$o-border-radius-*` |

## 5. Elevation, focus, motion

| Token | Value |
|---|---|
| Shadow color | `#0B111B` (  `#303030`) |
| `--omni-shadow-sm` | `0 1px 2px rgba(11,17,27,.06)` cards |
| `--omni-shadow-md` | `0 4px 12px rgba(11,17,27,.10)` dropdowns, popovers |
| `--omni-shadow-lg` | `0 12px 32px rgba(11,17,27,.18)` modals |
| Focus ring | `0 0 0 2px #FFFFFF, 0 0 0 4px #1D4ED8` (always visible, keyboard and mouse) |
| Backdrop | `rgba(11,17,27,.35)`, no blur |
| Easing enter / exit | `cubic-bezier(0.05,0.7,0.1,1)` / `cubic-bezier(0.3,0,0.8,0.15)` ( ) |
| Durations | 120 ms hover, 200 ms dropdown, 400 ms modal |
| Reduced motion | `prefers-reduced-motion: reduce` sets all durations to 0 |
| Opacity | disabled .5, muted .76 |
| Z-index | dropdown 1000, sticky 1020, navbar 1030, modal backdrop 1040, modal 1050, popover 1070, toast 1090 |

## 6. Components

| Component | Rule |
|---|---|
| Primary button | bg `--omni-primary`, white text, hover `--omni-primary-hover`; one per view |
| Secondary button | white bg, `--omni-gray-300` border, `--omni-gray-900` text, hover `--omni-gray-100` (  uses a filled gray-300 bg) |
| Danger button | outline danger text; filled only in a confirmation dialog |
| Links | `--omni-primary`, no underline, underline on hover and focus |
| Inputs | transparent bg, bottom border `--omni-gray-500` in forms, full border in filters; required = primary border; invalid = danger border + danger subtle bg + message |
| Checkbox | border `--omni-gray-500`, checked bg primary |
| Tabs / pills | active: primary text + 2 px primary underline (tabs), primary bg (pills) |
| Badges | radius pill, padding .25em / .8em, min width 3ch; semantic tones carry an icon (check, triangle, cross, info) so colour never carries meaning alone (`Badge`) |
| Status bar | chevron steps; current step primary, done steps gray-700 with a check, future gray-600 (`StatusBar`) |
| Stat buttons | count + label + icon, link to the related documents, top right of a record (`StatButtons`) |
| Record actions | one primary + two secondary visible; any further action goes into a "More actions" menu (`ActionButtons`) |
| List row | hover `--omni-gray-100`, selected `--omni-primary-subtle`, group header `--omni-gray-50` |
| Kanban card | white, radius md, shadow sm, left stripe in tag color |
| Toasts | white, shadow md, left 4 px semantic stripe, icon + title + text |
| Tooltip | bg `--omni-gray-900`, text `--omni-gray-100`, max 400 px |
| Empty state | icon, one sentence, an optional hint on what to do, one primary action (`EmptyState`) |

### 6.1 Rules taken from the   review (December 2026)

- **Declarative screens**: a module describes its lists, forms and filters as data; shared components render them. A module does not restyle a shared component.
- **Colour plus shape**: every coloured state (badge, row, kanban stripe, activity bar) also has an icon or a word.
- **Accessibility**: every interactive component has a role or label; focus ring always visible (§5).
- **Filters**: at most about 15 predefined filters per screen; a filter row shows 8 at once, the active one always visible, the rest under "More" (`FilterChips`). Users save the current search and filters as named favorites (`FavoriteFilters`, Alt+F), kept per browser and per list.
- **Optional features**: features a company may not use (dependencies, milestones, timesheets…) are turned on in the module settings and hidden otherwise.
- **Keyboard** (`Hotkeys`): Alt+S save (open dialog first), Alt+N new, Alt+V the record's primary action, Alt+letter for any `data-hotkey`; holding Alt shows the letters.
- **Loading**: no spinner under 400 ms; block the screen only after 3 s.

## 7. Page templates

| Template | Structure |
|---|---|
| App shell | Top bar 48 px (app switcher, module menu, global search 122, notifications, entity switcher, user) |
| Control panel | Breadcrumb, primary action, search with filters / group by / favorites, view switcher (list, kanban, calendar, map, pivot, graph) |
| List | Sticky header, selectable rows, inline totals, pager at the end of the control panel |
| Record (form) | Status bar, stat buttons, sheet (max 1140 px, centered), chatter / history panel on the side ≥ xl, below otherwise |
| Dashboard | KPI tiles row, then charts in a 12 column grid |
| Settings | Left section list, right content, sticky save bar |

## 8. Breakpoints

| Name | Min width | Behavior |
|---|---|---|
| xs | 0 | One column, bottom action bar, touch sizes |
| sm | 576 | |
| md | 768 | Touch sizes off on non-touch devices |
| lg | 992 | Form sheet at full width |
| xl | 1200 | Side history panel |
| xxl | 1400 | |

## 9. Implementation

- Tokens live in `omni/static/omni/tokens.css` as CSS custom properties, generated from `design/tokens.json`; SCSS reads the custom properties, never raw hex values.
- Bootstrap 5 is themed with these tokens (`$primary: #1D4ED8`, `$body-bg: #F6F8FB`, `$border-radius: .25rem`...), as   does in `bootstrap_overridden.scss`.
- A module may add tokens prefixed with its name (`--omni-pos-*`) but may not redefine base tokens.
- Each new color pair must pass the contrast check in CI (4.5:1 text, 3:1 UI elements).
