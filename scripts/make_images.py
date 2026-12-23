"""Draw the plugin's static images into com.unotakashi.realforcekeyboard.sdPlugin/static/img.

    uv run python scripts/make_images.py

The icons are the rounded family with the level colours the user chose (design.md; reference SVGs in
design/final/), drawn by adapters/render:

- plugin.png        144 x 144  the keyboard on a dark tile, its accent key blue
- category.png       56 x 56   the keyboard in white
- icon-<action>.png  72 x 72   the action icons: white lines, the accent in the level theme's colour
- knob.png          176 x 112  what the APC knob shows before the first reading
- key-<action>.png  144 x 144  what each key shows before the plugin draws it
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from realforce_keyboard.adapters import render  # noqa: E402
from realforce_keyboard.adapters.render import KeyPicture, KnobPicture, hexc  # noqa: E402

OUT = ROOT / "com.unotakashi.realforcekeyboard.sdPlugin" / "static" / "img"
WHITE = hexc("#ffffff")
BLUE, GREEN, AMBER, CYAN = hexc("#60a5fa"), hexc("#34c759"), hexc("#f5a623"), hexc("#22d3ee")
TILE = hexc("#111418")
# action -> (icon, accent) for the action list, and the icon its key shows before the plugin draws it
ACTION_ICONS = {
    "apc": ("apc-adjust", BLUE),
    "apckey": ("apc-2-2mm", GREEN),
    "keylock": ("keylock-locked", AMBER),
    "swap": ("swap-swapped", CYAN),
    "info": ("info", BLUE),
    "save": ("save", BLUE),
}
KEY_FACES = {
    "keylock": "keylock-unlocked",
    "apckey": "apc-2-2mm",
    "swap": "swap-normal",
    "info": "info",
    "save": "save",
}


def images() -> dict:
    out = {
        "plugin.png": render.icon_image("plugin", 144, WHITE, BLUE, background=TILE),
        "category.png": render.icon_image("plugin", 56),
        "knob.png": render.draw_knob(KnobPicture("--", "", None, "offline", dimmed=True)),
    }
    for action, (icon, accent) in ACTION_ICONS.items():
        out[f"icon-{action}.png"] = render.icon_image(icon, 72, WHITE, accent)
    for action, icon in KEY_FACES.items():
        out[f"key-{action}.png"] = render.draw_key(KeyPicture(icon, "", "neutral"))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    made = images()
    for name, img in made.items():
        img.save(OUT / name, optimize=True)
    print(f"wrote {len(made)} images to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
