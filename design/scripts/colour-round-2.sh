#!/bin/bash
# Colour round 2 for the chosen rounded family: treatments into design/colour-round-2/<variant>/<icon>/, the sheet
# order into design/colour-round-2/sheet-order.txt, and the round-2 control-bar and key-face mockups.
# Usage (from the repository root): bash design/scripts/colour-round-2.sh <folder of the building-streamdock-integrations skill>
set -euo pipefail
skill=${1:?usage: colour-round-2.sh <skill folder>}
tools="node $skill/scripts/svg-tools.mjs"
out=design/colour-round-2
rm -rf "$out"
# icon:state  level-accent  neon-level-accent
rows=(
  "plugin:main #60a5fa #3d8bff"
  "apc:adjust #60a5fa #3d8bff"
  "apc-level:1-5mm #4c8dff #3d8bff"
  "apc-level:2-2mm #34c759 #2bff88"
  "apc-level:3-0mm #ff4d4d #ff3355"
  "keylock:locked #f5a623 #ffb21f"
  "keylock:unlocked #f5a623 #ffb21f"
  "swap:swapped #22d3ee #00e5ff"
  "swap:normal #22d3ee #00e5ff"
  "info:main #60a5fa #3d8bff"
  "applink:main #60a5fa #3d8bff"
)
order=()
for row in "${rows[@]}"; do
  read -r id level neonlevel <<<"$row"
  icon=${id%%:*}
  state=${id#*:}
  src=design/icons/$icon/rounded-$state.svg
  name=rounded-$state
  $tools treat "$src" --treatment mono --out "$out/mono/$icon" >/dev/null
  $tools treat "$src" --treatment duotone --accent "$level" --out "$out/level/$icon" >/dev/null
  $tools treat "$src" --treatment neon --accent "#00e5ff" --accent2 "#ff2bd6" --out "$out/cyan-magenta/$icon" >/dev/null
  $tools treat "$src" --treatment neon --accent "#b8ff1f" --accent2 "#a66bff" --out "$out/lime-violet/$icon" >/dev/null
  $tools treat "$src" --treatment neon --accent "#eef6ff" --accent2 "$neonlevel" --out "$out/neon-level/$icon" >/dev/null
  order+=("$out/mono/$icon/$name-mono.svg" "$out/level/$icon/$name-duotone.svg" "$out/cyan-magenta/$icon/$name-neon.svg"
    "$out/lime-violet/$icon/$name-neon.svg" "$out/neon-level/$icon/$name-neon.svg")
done
printf '%s\n' "${order[@]}" >"$out/sheet-order.txt"

node design/scripts/gen-round-2.mjs .
rm -rf design/round-2/knob design/round-2/key
$tools mockup design/round-2/control-bar-b.svg --states design/round-2/states.json --out design/round-2/knob/mockups >/dev/null
$tools mockup design/round-2/key-face-a.svg --states design/round-2/key-states.json --out design/round-2/key/mockups >/dev/null

sheets=specs/001-realforce-keyboard/design
$tools sheet --size key --columns 5 --title "Colour round 2" --out "$sheets/colour-round-2" $(cat "$out/sheet-order.txt") >/dev/null
$tools sheet --size knob --columns 5 --title "Control bar round 2 - layout B" --out "$sheets/control-bar-round-2-b" \
  $(ls design/round-2/knob/mockups/*.svg | sort) >/dev/null
$tools sheet --size key --columns 5 --title "Key faces round 2 - layout A" --out "$sheets/key-faces-round-2-a" \
  $(ls design/round-2/key/mockups/*.svg | sort) >/dev/null
echo "colour round 2: sheets in $sheets/{colour-round-2,control-bar-round-2-b,key-faces-round-2-a}"
