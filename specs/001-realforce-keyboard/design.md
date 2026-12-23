# Design: MiraBox Realforce Keyboard Plugin

<!-- specs/001-realforce-keyboard/design.md: the icon, colour, control-bar and key-face rounds (steps 3 and 4) and
     the user's picks. Sheets live next to it in design/; plan.md will link this file; the state names become the
     states of data-model.md. -->

Status: decided on 2026-12-23 (icon family, layouts, colours and themes). The final icons are in `design/final/`;
the plugin draws every picture with Pillow from the same geometry (see "Final icons"). No Topre or REALFORCE logo is used; the keycap,
padlock, keyboard and arrow shapes are drawn from scratch.

## Decisions

| Date | Decision | Choice | Sheet and letters |
|---|---|---|---|
| 2026-12-23 | Icon family | **rounded** (12 px strokes, round ends) | icons round 1, column C, G, K, O, S, W, AA, AE, AI, AM, AQ |
| 2026-12-23 | APC knob control bar | **layout B, depth ladder** | control bar round 1, layout B |
| 2026-12-23 | Key faces | **layout A, icon and caption** | key faces round 1, layout A |
| 2026-12-23 | Control-bar default theme | **mono** (white on black); the level theme stays a candidate as in round 1 | control bar round 2, column 1 |
| 2026-12-23 | Icon and control-bar colours | **level** (duotone: white lines, the accent in blue 1.5 mm / green 2.2 mm / red 3.0 mm; Key Lock amber, swap cyan, others blue) | colour round 2, column B, G, L, Q, V, AA, AF, AK, AP, AU, AZ |
| 2026-12-23 | Themes of the control bar and the key faces | **mono** (default) and **level**, chosen per control in the property inspector | control bar round 2 and key faces round 2, columns 1 and 2 |
| 2026-12-23 | Save key icon | an arrow down into the keyboard, drawn after the rounds in the rounded style (for review with the final icons) | final icons, H |
| 2026-12-23 | Category icon (56x56) | the rounded plugin icon in white | final icons, B |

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

Chosen on 2026-12-23: **rounded** (C, G, K, O, S, W, AA, AE, AI, AM, AQ), unchanged.

Colour round 1 (2026-12-22): [design/colour-round-1/sheet.png](design/colour-round-1/sheet.png)

Made from the family `rounded`, picked provisionally on 2026-12-22 and chosen by the user on 2026-12-23. One row
per icon, one column per treatment:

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

Not chosen; superseded by colour round 2 below. Off state for inactive keys: the dim `off` treatment (row 7), not
chosen yet.

Colour round 2 (2026-12-23): [design/colour-round-2/sheet.png](design/colour-round-2/sheet.png)

The chosen rounded icons in the candidate themes. One row per icon, one column per theme. The fluorescent themes
are two-colour (the user liked fluorescent, multi-colour looks in earlier plugins) and glow; neon-level keeps the
APC level colours.

| Row | Icon | mono | level (duotone) | cyan-magenta (neon) | lime-violet (neon) | neon-level (neon) |
|---|---|---|---|---|---|---|
| 1 | plugin icon | A | B | C | D | E |
| 2 | APC knob, actions-list icon | F | G | H | I | J |
| 3 | APC 1.5 mm | K | L | M | N | O |
| 4 | APC 2.2 mm | P | Q | R | S | T |
| 5 | APC 3.0 mm | U | V | W | X | Y |
| 6 | Key Lock on | Z | AA | AB | AC | AD |
| 7 | Key Lock off | AE | AF | AG | AH | AI |
| 8 | Caps / Ctrl swapped | AJ | AK | AL | AM | AN |
| 9 | Caps / Ctrl normal | AO | AP | AQ | AR | AS |
| 10 | device info | AT | AU | AV | AW | AX |
| 11 | app-linked APC | AY | AZ | BA | BB | BC |

| Theme | Lines | Accent parts (depth line, keyhole, swap arrows, info glyph) |
|---|---|---|
| mono | white on black | white |
| level | white | APC #4c8dff / #34c759 / #ff4d4d (Topre's blue, green, red); Key Lock #f5a623; swap #22d3ee; others #60a5fa |
| cyan-magenta | #00e5ff with a glow | #ff2bd6 |
| lime-violet | #b8ff1f with a glow | #a66bff |
| neon-level | #eef6ff with a glow | APC #3d8bff / #2bff88 / #ff3355 (fluorescent blue, green, red); Key Lock #ffb21f; swap #00e5ff; others #3d8bff |

Option: cyan-magenta or lime-violet with the APC depth line in the level colours, as neon-level does, if the user
wants the two-colour look and the level colours together.

Chosen on 2026-12-23: **level** (column 2). The fluorescent themes are not built.

## Final icons

[design/final-icons/sheet.png](design/final-icons/sheet.png) (2026-12-23), from `design/final/` (written by
`node design/scripts/gen-final.mjs .`):

| Letter | File (`design/final/`) | Plugin image | Colours |
|---|---|---|---|
| A | `plugin.svg` | `static/img/plugin.png` (144x144) | the keyboard on a #111418 tile, accent key #60a5fa |
| B | `category.svg` | `static/img/category.png` (56x56) | white |
| C | `icon-apc.svg` | `static/img/icon-apc.png` (72x72), APC knob | white, arrowheads #60a5fa |
| D | `icon-apckey.svg` | `static/img/icon-apckey.png`, favourite APC key | white, depth line #34c759 |
| E | `icon-keylock.svg` | `static/img/icon-keylock.png`, Key Lock key | white, keyhole #f5a623 |
| F | `icon-swap.svg` | `static/img/icon-swap.png`, Caps / Ctrl swap key | white, arrows #22d3ee |
| G | `icon-info.svg` | `static/img/icon-info.png`, info key | white, glyph #60a5fa |
| H | `icon-save.svg` | `static/img/icon-save.png`, save key | white, arrow #60a5fa |

The PNG renderer of the skill (`@resvg/resvg-js`) is not installed (an outside install needs the user's consent),
so `svg-tools.mjs export` is not used. As in the user's other plugins, the pictures are drawn with Pillow:
`src/realforce_keyboard/adapters/render/icons.py` holds the same shapes as `design/scripts/gen-icons.mjs`
(rounded family), `scripts/make_images.py` writes the static images, and `scripts/screenshots.py` draws
`docs/images/icons.png` for comparison with this sheet.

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

Chosen on 2026-12-23: **layout B (depth ladder)**. Default theme: **mono**. Colour themes besides mono: see
round 2.

Round 2 (colour themes for layout B, 2026-12-23):
[design/control-bar-round-2-b/sheet.png](design/control-bar-round-2-b/sheet.png). One row per state, columns mono /
level / cyan-magenta / lime-violet / neon-level. In the fluorescent themes the value and the lit rung glow; dimmed
states (vendor app open, not connected, reading) have no glow.

| Row | State (`design/round-2/states.json`) | mono | level | cyan-magenta | lime-violet | neon-level |
|---|---|---|---|---|---|---|
| 1 | `normal` (2.2 mm) | A | B | C | D | E |
| 2 | `light-locked` (1.5 mm, Key Lock on) | F | G | H | I | J |
| 3 | `deep` (3.0 mm) | K | L | M | N | O |
| 4 | `unsaved` | P | Q | R | S | T |
| 5 | `saving` | U | V | W | X | Y |
| 6 | `perkey` | Z | AA | AB | AC | AD |
| 7 | `vendor-app` | AE | AF | AG | AH | AI |
| 8 | `not-connected` | AJ | AK | AL | AM | AN |
| 9 | `not-applied` | AO | AP | AQ | AR | AS |
| 10 | `unread` | AT | AU | AV | AW | AX |

| Part | mono | level | cyan-magenta | lime-violet | neon-level |
|---|---|---|---|---|---|
| value at 1.5 / 2.2 / 3.0 mm | white | #4c8dff / #34c759 / #ff4d4d | #00e5ff | #b8ff1f | #3d8bff / #2bff88 / #ff3355 |
| lit rung, status caption | white | as the value | #ff2bd6 | #a66bff | as the value |
| unsaved marker, "UNSAVED", "NOT APPLIED" | white | #f5a623 | #ffe14d | #ff9f1c | #ffb21f |
| Key Lock on | white | #f5a623 | #ff2bd6 | #a66bff | #ffb21f |
| glow (blur radius) | none | none | 2 px | 2 px | 2 px |
| vendor app, not connected, reading | #5a5a5a, no glow | same | same | same | same |

Colour themes besides mono, chosen on 2026-12-23: **level** (column 2). Both mono and level are built; the
fluorescent themes are not.

## Key faces

Mockups (144x144, 2026-12-22), one sheet per layout; one row per state, columns mono / level / accent; each cell
also shows the 72x72 size. The icons are the `rounded` family (chosen on 2026-12-23).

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

Chosen on 2026-12-23: **layout A (icon and caption)**, themes **mono** and **level** (round 2, columns 1 and 2).
The save key uses the same layout with the save icon (final icons, H).

Round 2 (colour themes for layout A, 2026-12-23):
[design/key-faces-round-2-a/sheet.png](design/key-faces-round-2-a/sheet.png). One row per state, columns mono /
level / cyan-magenta / lime-violet / neon-level (the same themes as the control bar). The icon and caption take
the first colour, the accent parts the second; inactive and stood-down keys are grey without a glow.

| Row | State (`design/round-2/key-states.json`) | mono | level | cyan-magenta | lime-violet | neon-level |
|---|---|---|---|---|---|---|
| 1 | `keylock-on` | A | B | C | D | E |
| 2 | `keylock-off` | F | G | H | I | J |
| 3 | `apc-1-5-active` | K | L | M | N | O |
| 4 | `apc-2-2-active` | P | Q | R | S | T |
| 5 | `apc-3-0-active` | U | V | W | X | Y |
| 6 | `apc-inactive` | Z | AA | AB | AC | AD |
| 7 | `swap-on` | AE | AF | AG | AH | AI |
| 8 | `swap-off` | AJ | AK | AL | AM | AN |
| 9 | `info` (sample model code) | AO | AP | AQ | AR | AS |
| 10 | `vendor-app` | AT | AU | AV | AW | AX |
| 11 | `not-connected` | AY | AZ | BA | BB | BC |

## Questions for the user

All answered on 2026-12-23: the icon family (rounded), the control-bar layout (B), the key-face layout (A), the
colours (level) and the themes (mono, the default, and level). Left to review on the device (step 16): the save
key's icon and every picture at real size.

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
- Colour round 2 (treatments, round-2 templates and states, mockups and the three sheets):
  `bash design/scripts/colour-round-2.sh <skill>`; it runs `node design/scripts/gen-round-2.mjs .`, which writes
  `design/round-2/control-bar-b.svg`, `states.json`, `key-face-a.svg` and `key-states.json`, and writes the
  treatments to `design/colour-round-2/` with the sheet order in `design/colour-round-2/sheet-order.txt`. Render
  the PNGs as above.
- Mockups (`design/**/mockups/`) are generated and not committed.
- Device pictures will be rendered by the plugin's renderer (step 12) to match the chosen mockups.
