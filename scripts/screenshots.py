"""Render the documentation images into docs/images from the plugin's own drawing code.

    uv run python scripts/screenshots.py

- knob-states.png  the APC knob's control bar (2x), mono and level side by side, in every state
- key-states.png   the key faces (2x), mono and level side by side
- icons.png        the plugin, category and action icons (compare with design/final/ and
                   specs/001-realforce-keyboard/design/final-icons/sheet.png)
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from make_images import images  # noqa: E402

from realforce_keyboard.adapters import render  # noqa: E402
from realforce_keyboard.adapters.render import KeyPicture, KnobPicture  # noqa: E402

OUT = ROOT / "docs" / "images"
SCALE = 2
GAP = 20
CAPTION = 26
BACKGROUND = (24, 24, 28, 255)
TEXT = (200, 200, 205, 255)

KNOB_STATES = [
    (KnobPicture("2.2", "mm", 1, "l22"), "2.2 mm"),
    (KnobPicture("1.5", "mm", 0, "l15", locked=True), "1.5 mm, Key Lock on"),
    (KnobPicture("3.0", "mm", 2, "l30"), "3.0 mm"),
    (KnobPicture("1.5", "mm", 0, "l15", marker=True, caption="UNSAVED", caption_tone="mark"), "Turned: unsaved"),
    (KnobPicture("1.5", "mm", 0, "l15", marker=True, caption="SAVING...", caption_tone="busy"), "Pressed: saving"),
    (KnobPicture("1.5", "mm", 0, "l15", marker=True, caption="WAIT", caption_tone="mark"), "Pressed again too soon"),
    (KnobPicture("Per key", "", None, "perkey"), "Per-key mode"),
    (KnobPicture("Per key", "", None, "perkey", caption="TURN AGAIN", caption_tone="mark"), "Per key: one detent"),
    (KnobPicture("2.2", "mm", 1, "l22", caption="NOT APPLIED", caption_tone="mark"), "A change did not stick"),
    (KnobPicture("2.2", "mm", 1, "offline", dimmed=True, caption="VENDOR APP OPEN"), "REALFORCE CONNECT open"),
    (KnobPicture("2.2", "mm", 1, "offline", dimmed=True, caption="NOT CONNECTED"), "Unplugged"),
    (KnobPicture("--", "", None, "offline", dimmed=True, caption="READING"), "No reading yet"),
]
KEY_STATES = [
    (KeyPicture("keylock-locked", "LOCKED", "lock"), "Key Lock on"),
    (KeyPicture("keylock-unlocked", "UNLOCKED", "neutral"), "Key Lock off"),
    (KeyPicture("apc-1-5mm", "1.5 mm", "l15"), "Favourite: active"),
    (KeyPicture("apc-2-2mm", "2.2 mm", "l22", dimmed=True), "Favourite: inactive"),
    (KeyPicture("apc-3-0mm", "STEP 3.0", "l30"), "Stepping key"),
    (KeyPicture("swap-swapped", "SWAPPED", "swap"), "Swap on"),
    (KeyPicture("swap-normal", "NORMAL", "neutral"), "Swap off"),
    (KeyPicture("info", "AGAZ07  1.0.0.0", "info"), "Info (sample)"),
    (KeyPicture("save", "UNSAVED", "save", marker=True), "Save: unsaved"),
    (KeyPicture("save", "SAVE", "neutral"), "Save: nothing to save"),
    (KeyPicture("keylock-locked", "VENDOR APP", "offline", dimmed=True), "REALFORCE CONNECT open"),
    (KeyPicture("keylock-locked", "NO KEYBOARD", "offline", dimmed=True), "Unplugged"),
]


def caption(d: ImageDraw.ImageDraw, x: float, y: float, width: float, text: str) -> None:
    font = ImageFont.load_default(size=12 * SCALE)
    tw = d.textlength(text, font=font)
    d.text((x + (width - tw) / 2, y), text, font=font, fill=TEXT)


def themed_sheet(draw, size, states, name: str, columns: int) -> None:
    """Each state in mono and level, side by side; `columns` pairs per row."""
    w, h = size[0] * SCALE, size[1] * SCALE
    pair = 2 * w + GAP // 2
    rows = (len(states) + columns - 1) // columns
    sheet = Image.new(
        "RGBA", (columns * pair + (columns + 1) * GAP, rows * (h + CAPTION * SCALE + GAP) + GAP), BACKGROUND
    )
    d = ImageDraw.Draw(sheet)
    for i, (picture, label) in enumerate(states):
        x = GAP + (i % columns) * (pair + GAP)
        y = GAP + (i // columns) * (h + CAPTION * SCALE + GAP)
        for j, theme in enumerate(("mono", "level")):
            img = draw(type(picture)(**{**picture.__dict__, "theme": theme})).resize((w, h), Image.LANCZOS)
            sheet.alpha_composite(img, (x + j * (w + GAP // 2), y))
        caption(d, x, y + h + 6, pair, label)
    sheet.save(OUT / name, optimize=True)


def icons_sheet() -> None:
    made = images()
    names = ["plugin.png", "category.png"] + [n for n in made if n.startswith("icon-")]
    cell = 144 + GAP
    sheet = Image.new("RGBA", (len(names) * cell + GAP, 144 + 40 + GAP * 2), BACKGROUND)
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        img = made[name]
        x = GAP + i * cell + (144 - img.width) // 2
        sheet.alpha_composite(img, (x, GAP + (144 - img.height) // 2))
        caption(d, GAP + i * cell, GAP + 150, 144, name.removesuffix(".png"))
    sheet.save(OUT / "icons.png", optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    themed_sheet(render.draw_knob, render.KNOB_SIZE, KNOB_STATES, "knob-states.png", columns=2)
    themed_sheet(render.draw_key, render.KEY_SIZE, KEY_STATES, "key-states.png", columns=3)
    icons_sheet()
    print(f"wrote 3 images to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
