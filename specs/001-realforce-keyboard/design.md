# Design: MiraBox Realforce Keyboard Plugin

<!-- specs/001-realforce-keyboard/design.md: the icon, colour, control-bar and key-face rounds (steps 3 and 4) and
     the user's picks. Sheets live next to it in design/; plan.md will link this file; the state names become the
     states of data-model.md. -->

Status: round 1 prepared on 2026-12-22, **nothing chosen yet**. Every sheet is a candidate set for the user. No
Topre or REALFORCE logo is used; the keycap, padlock, keyboard and arrow shapes are drawn from scratch.

Sheets are PNG renders of each folder's `sheet.html` (headless Chrome on the Windows host); open `sheet.html` for
the same page in a browser. Letters run left to right, top to bottom; `labels.json` in each folder maps every
letter to its file.

## Icons

Round 1 (monochrome, 2026-12-22): [design/icons-round-1/sheet.png](design/icons-round-1/sheet.png)

One row per icon and state, one column per family. Each cell shows the 144x144 key size and the 72x72
actions-list size below it.

| Row | Icon (file in `design/icons/`) | outline | filled | rounded | keycap |
|---|---|---|---|---|---|
| 1 | plugin icon (`plugin/*-main`) | A | B | C | D |
| 2 | APC knob, actions-list icon (`apc/*-adjust`) | E | F | G | H |
| 3 | APC 1.5 mm (`apc-level/*-1-5mm`) | I | J | K | L |
| 4 | APC 2.2 mm (`apc-level/*-2-2mm`) | M | N | O | P |
| 5 | APC 3.0 mm (`apc-level/*-3-0mm`) | Q | R | S | T |
| 6 | Key Lock on (`keylock/*-locked`) | U | V | W | X |
| 7 | Key Lock off (`keylock/*-unlocked`) | Y | Z | AA | AB |
| 8 | Caps / Ctrl swapped (`swap/*-swapped`) | AC | AD | AE | AF |
| 9 | Caps / Ctrl normal (`swap/*-normal`) | AG | AH | AI | AJ |
| 10 | device info (`info/*-main`) | AK | AL | AM | AN |
| 11 | app-linked APC (`applink/*-main`) | AO | AP | AQ | AR |

| Family | Description |
|---|---|
| outline | 7 px strokes, square ends, small corner radii: crisp and light |
| filled | solid shapes with cut-outs (evenodd), heavy at 72x72 |
| rounded | 12 px strokes, round ends, large radii: the most legible at 72x72 |
| keycap | every symbol inside a keycap seen from above (outer outline and dished top face); the symbol is smaller |

What the pictures mean: the APC icons show a keycap above a travel scale with three depths; the lit line is
the actuation point and the arrow the travel to it (1.5 mm shallow, 3.0 mm deep). The swap icons show a Caps Lock
key and a Ctrl key with straight arrows (normal) or crossed arrows (swapped). App-linked APC is a window with an
arrow to a key. Parts marked `class="accent"` (the lit depth line, the keyhole, the swap arrows, the info glyph)
take the second colour in the duotone treatment.

Not drawn yet: the 56x56 category icon (a simplified plugin icon, drawn after the family is chosen).

Chosen: **(waiting for the user)**.

Round 2 (colour, 2026-12-22): [design/colour-round-1/sheet.png](design/colour-round-1/sheet.png)

Made from the **provisional** family `rounded` (picked only to show the treatments; the user's family choice
replaces it). One row per icon, one column per treatment:

| Row | Icon | Accent (to accent2) | mono | flat | duotone | gradient | pastel | neon |
|---|---|---|---|---|---|---|---|---|
| 1 | APC 1.5 mm | #3b82f6 blue (to #22d3ee) | A | B | C | D | E | F |
| 2 | APC 2.2 mm | #22c55e green (to #a3e635) | G | H | I | J | K | L |
| 3 | APC 3.0 mm | #ef4444 red (to #f97316) | M | N | O | P | Q | R |
| 4 | Key Lock on | #f5a623 amber (to #ef4444) | S | T | U | V | W | X |
| 5 | Caps / Ctrl swapped | #22d3ee cyan (to #60a5fa) | Y | Z | AA | AB | AC | AD |
| 6 | plugin icon | #60a5fa blue (to #22c55e) | AE | AF | AG | AH | AI | AJ |

Row 7, the dim `off` treatment (#5a5a5a on #111418) for inactive keys: AK Key Lock off, AL Caps / Ctrl normal,
AM APC 1.5 mm, AN APC 2.2 mm, AO APC 3.0 mm, AP app-linked. Row 8, duotone with #60a5fa: AQ app-linked, AR
device info.

The colour idea from REALFORCE itself: Topre's REALFORCE Software shows the three actuation points as blue
(1.5 mm), green (2.2 mm) and red (3.0 mm) (REALFORCE Software User's Manual, August 2018, section 3). Rows 1 to 3
use those hues, so a key's colour says its depth the way the vendor app does. The keyboard's own APC indicator
colours were not checked (they are not in the manual or the Fn key sheet). Amber for the Key Lock avoids the red
of 3.0 mm.

Chosen: **(waiting for the user)**. Off state: **(waiting)**.

## Control bar

Mockups (176x112, 2026-12-22), one sheet per layout; one row per state, columns mono / level / accent:

- Layout A: [design/control-bar-round-1-a/sheet.png](design/control-bar-round-1-a/sheet.png)
- Layout B: [design/control-bar-round-1-b/sheet.png](design/control-bar-round-1-b/sheet.png)
- Layout C: [design/control-bar-round-1-c/sheet.png](design/control-bar-round-1-c/sheet.png)

| Layout | Description |
|---|---|
| A (gauge bar) | "APC" and the Key Lock top, the level large with "mm", the status caption top right, a three-step gauge along the bottom that fills as the point gets deeper |
| B (depth ladder) | a small keycap and three depth rungs on the left (the current one lit, like the icons), label, value and status caption on the right |
| C (centred) | "APC" and the Key Lock top, the status caption above the centred value, one dot per level below with the current one filled |

Letters (the same on every layout's sheet):

| Row | State (`design/states.json`) | Sample | mono | level | accent |
|---|---|---|---|---|---|
| 1 | `normal` | 2.2 mm, saved | A | B | C |
| 2 | `light-locked` | 1.5 mm, Key Lock on | D | E | F |
| 3 | `deep` | 3.0 mm | G | H | I |
| 4 | `unsaved` | 1.5 mm applied, not saved (marker and "UNSAVED") | J | K | L |
| 5 | `saving` | "SAVING..." after a knob press | M | N | O |
| 6 | `perkey` | the keyboard in per-key mode | P | Q | R |
| 7 | `vendor-app` | REALFORCE CONNECT open, the plugin stood down (last value dimmed) | S | T | U |
| 8 | `not-connected` | keyboard unplugged (last value dimmed) | V | W | X |
| 9 | `not-applied` | a change did not stick; the real value with "NOT APPLIED" | Y | Z | AA |
| 10 | `unread` | nothing read yet (`--`, "READING") | AB | AC | AD |

Default theme: **mono** (white on black, like Stream Dock's built-in knobs and the user's other plugins). Colour
themes offered as candidates for the `theme` setting:

| Part | mono | level | accent |
|---|---|---|---|
| value and gauge at 1.5 / 2.2 / 3.0 mm | white | #4c8dff / #34c759 / #ff4d4d (Topre's blue, green, red, lightened for a black screen) | #2dd4bf |
| per key | white | #e5e7eb | #2dd4bf |
| unsaved marker, "UNSAVED", "NOT APPLIED" | white | #f5a623 | #f5a623 |
| "SAVING..." | white | #60a5fa | #2dd4bf |
| Key Lock on | white | #f5a623 | #2dd4bf |
| vendor app open, not connected, unread | #5a5a5a | #5a5a5a | #5a5a5a |

Chosen layout: **(waiting for the user)**. Colour themes besides mono: **(waiting: level, accent, none)**.

## Key faces

Mockups (144x144, 2026-12-22), one sheet per layout; one row per state, columns mono / level / accent; each cell
also shows the 72x72 size. The icons are the provisional `rounded` family and follow the user's family choice.

- Layout A: [design/key-faces-round-1-a/sheet.png](design/key-faces-round-1-a/sheet.png)
- Layout B: [design/key-faces-round-1-b/sheet.png](design/key-faces-round-1-b/sheet.png)
- Layout C: [design/key-faces-round-1-c/sheet.png](design/key-faces-round-1-c/sheet.png)

| Layout | Description |
|---|---|
| A (icon and caption) | the icon on top, the state in words below, both drawn by the plugin |
| B (icon only) | a large icon, a dot in the corner while active and a cross while stood down; Stream Dock's title carries any text |
| C (words first) | the control's name, the state in large type ("ON", "1.5"), a detail line and a small icon |

| Row | State (`design/key-states.json`) | mono | level | accent |
|---|---|---|---|---|
| 1 | `keylock-on` | A | B | C |
| 2 | `keylock-off` | D | E | F |
| 3 | `apc-fav-active` (a "1.5 mm" key while the keyboard uses 1.5 mm) | G | H | I |
| 4 | `apc-fav-inactive` (a "2.2 mm" key while it does not) | J | K | L |
| 5 | `swap-on` | M | N | O |
| 6 | `swap-off` | P | Q | R |
| 7 | `info` (sample model code "AGAZ05"; the real code and firmware are not read yet) | S | T | U |
| 8 | `vendor-app` (shown on the Key Lock key) | V | W | X |
| 9 | `not-connected` | Y | Z | AA |

Chosen layout: **(waiting for the user)**.

## Questions for the user

1. Icon family: outline, filled, rounded or keycap (letters in the icon table), and any mix ("rounded, but the
   swap arrows from outline").
2. Colour treatment for the keys (letters in the colour table), and whether the APC icons should use Topre's
   blue / green / red.
3. Control-bar layout: A, B or C.
4. Colour themes to offer besides mono: level, accent, both or none.
5. Key-face layout: A, B or C.

## Regenerating

Run from the repository root; `<skill>` is the folder of the building-streamdock-integrations skill.

- Source SVGs: `design/icons/` (written by `node design/scripts/gen-icons.mjs .`, which also writes the sheet
  order `design/icons-sheet-order.txt`), `design/colour/` (`svg-tools.mjs treat`), control-bar layouts
  `design/control-bar-{a,b,c}.svg` with `design/states.json`, key-face layouts `design/key-face-{a,b,c}.svg` with
  `design/key-states.json` (written by `node design/scripts/gen-templates.mjs .`, which embeds the `rounded` icons
  in the key faces). The chosen icons will go to `design/final/`.
- Lint: `node <skill>/scripts/svg-tools.mjs check design/icons`
- Icon sheet: `node <skill>/scripts/svg-tools.mjs sheet --size key --columns 4 --title "Icons round 1" --out specs/001-realforce-keyboard/design/icons-round-1 $(cat design/icons-sheet-order.txt)`
- Colour treatments, for example: `node <skill>/scripts/svg-tools.mjs treat design/icons/apc-level/rounded-1-5mm.svg --treatment all --accent "#3b82f6" --accent2 "#22d3ee" --out design/colour/apc-level`
  (the accents per row are in the colour table; `--treatment off` for row 7), then the sheet with the files in
  the table's order and `--columns 6 --title "Colour round 1"`.
- Control-bar mockups: for each layout `node <skill>/scripts/svg-tools.mjs mockup design/control-bar-a.svg --states design/states.json --out design/knob/mockups`,
  then `node <skill>/scripts/svg-tools.mjs sheet --size knob --columns 3 --title "Control bar round 1 - layout A" --out specs/001-realforce-keyboard/design/control-bar-round-1-a $(ls design/knob/mockups/control-bar-a-*.svg | sort)`.
- Key-face mockups: the same with `design/key-face-*.svg`, `--states design/key-states.json`,
  `--out design/key/mockups` and `sheet --size key --columns 3`.
- PNGs of the sheets: the PNG renderer (`@resvg/resvg-js`) is not installed, so `sheet --png` was not used; each
  `sheet.html` was screenshotted with headless Chrome at the page's own size
  (`chrome --headless=new --hide-scrollbars --window-size=<w>,<h> --screenshot=sheet.png sheet.html`).
- Mockups in `design/knob/mockups/` and `design/key/mockups/` are generated and not committed.
- Device pictures will be rendered by the plugin's renderer (step 12) to match the chosen mockups.
