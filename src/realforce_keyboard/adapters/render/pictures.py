"""The pictures the plugin shows, in the layouts the user chose (design.md, 2026-12-23):

- knob: one N4 Pro control-bar segment, 176 x 112, layout B "depth ladder": a keycap and three depth rungs on the
  left (the current one lit), "APC" and the Key Lock on top, the level large ("2.2 mm"), a status caption below, the
  unsaved marker beside the value;
- key: a key face, 144 x 144, layout A "icon and caption": the icon on top, the state in words below.

Both take plain view models (strings and flags, no domain objects) and a theme (mono or level). Drawn at 4x and
scaled down; Pillow's built-in font (ASCII only).
"""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from .icons import draw_icon
from .themes import Colour, theme

S = 4
KNOB_SIZE = (176, 112)
KEY_SIZE = (144, 144)


@dataclass(frozen=True)
class KnobPicture:
    value: str  # "2.2", "Per key", "--"
    unit: str = "mm"
    rung: int | None = None  # 0, 1, 2: the lit depth rung (1.5, 2.2, 3.0 mm)
    tone: str = "l22"  # the theme colour of the value and the rung (l15, l22, l30, perkey, offline)
    locked: bool = False  # the Key Lock is on
    marker: bool = False  # the plugin's last change is unsaved
    caption: str = ""  # "UNSAVED", "SAVING...", "VENDOR APP OPEN", ...
    caption_tone: str = "tone"  # "tone" (as the value), "mark" or "busy"
    dimmed: bool = False  # not connected, vendor software open, nothing read yet
    theme: str = "mono"


@dataclass(frozen=True)
class KeyPicture:
    icon: str  # an icon of adapters.render.icons
    caption: str = ""
    tone: str = "neutral"  # the theme colour of the icon's accent parts
    dimmed: bool = False  # inactive or stood down: the icon and the caption in grey
    marker: bool = False  # the unsaved marker (the save key)
    theme: str = "mono"


def _font(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.load_default(size=size * S)


class _Canvas:
    def __init__(self, size: tuple[int, int], background: Colour):
        self.size = size
        self.img = Image.new("RGBA", (size[0] * S, size[1] * S), background)
        self.d = ImageDraw.Draw(self.img)

    def width_of(self, text: str, size: float) -> float:
        return self.d.textlength(text, font=_font(size)) / S

    def fit(self, text: str, size: float, max_width: float) -> tuple[str, float]:
        """Shrink to 60 % until the text fits, then cut it with "..."."""
        s = size
        while s > size * 0.6 and self.width_of(text, s) > max_width:
            s -= 0.5
        while len(text) > 1 and self.width_of(text, s) > max_width:
            text = text[:-4] + "..." if len(text) > 4 else text[:-1]
        return text, s

    def text(self, x: float, baseline: float, text: str, size: float, fill: Colour, anchor: str = "ls") -> None:
        self.d.text((x * S, baseline * S), text, font=_font(size), fill=fill, anchor=anchor)

    def rrect(self, x: float, y: float, w: float, h: float, r: float, fill: Colour) -> None:
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=r * S, fill=fill)

    def done(self) -> Image.Image:
        return self.img.resize(self.size, Image.LANCZOS)


def _lock_glyph(c: _Canvas, locked: bool, colour: Colour, faded: Colour) -> None:
    """The Key Lock top right: a closed padlock and "LOCK", or an open one in grey."""
    d = c.d
    if locked:
        c.text(141, 31, "LOCK", 12, colour, anchor="rs")
        d.arc([149.5 * S, 15.5 * S, 156.5 * S, 22.5 * S], 180, 360, fill=colour, width=2 * S)
        d.line([149.5 * S, 19 * S, 149.5 * S, 22 * S], fill=colour, width=2 * S)
        d.line([156.5 * S, 19 * S, 156.5 * S, 22 * S], fill=colour, width=2 * S)
        c.rrect(146, 22, 14, 10, 2, colour)
    else:
        d.arc([149.5 * S, 14 * S, 156.5 * S, 21 * S], 180, 360, fill=faded, width=2 * S)
        d.line([156.5 * S, 17.5 * S, 156.5 * S, 22 * S], fill=faded, width=2 * S)
        d.line([149.5 * S, 17.5 * S, 149.5 * S, 18.5 * S], fill=faded, width=2 * S)
        d.rounded_rectangle([146 * S, 22 * S, 160 * S, 32 * S], radius=2 * S, outline=faded, width=2 * S)


def draw_knob(p: KnobPicture) -> Image.Image:
    t = theme(p.theme)
    c = _Canvas(KNOB_SIZE, t.bg)
    tone = t.faded if p.dimmed else t.tone(p.tone)
    value_colour = t.faded if p.dimmed else tone
    # the keycap and its travel
    c.d.polygon([(24 * S, 14 * S), (40 * S, 14 * S), (44 * S, 24 * S), (20 * S, 24 * S)], fill=t.fg)
    c.d.line([32 * S, 28 * S, 32 * S, 92 * S], fill=t.dim, width=2 * S)
    for i, y in enumerate((38, 60, 82)):
        if i == p.rung:
            c.rrect(16, y - 1, 32, 10, 2, tone)
        else:
            c.rrect(20, y + 2, 24, 4, 2, t.dim)
    c.text(62, 31, "APC", 14, t.fg)
    _lock_glyph(c, p.locked, t.tone("lock"), t.faded)
    unit_room = c.width_of(p.unit, 13) + 5 if p.unit else 0
    value, size = c.fit(p.value, 30, 176 - 62 - 6 - unit_room)
    c.text(62, 71, value, size, value_colour)
    if p.unit:
        c.text(62 + c.width_of(value, size) + 5, 71, p.unit, 13, t.fg)
    if p.marker:
        c.d.ellipse([156 * S, 58 * S, 164 * S, 66 * S], fill=t.tone("mark"))
    if p.caption:
        colour = {"mark": t.tone("mark"), "busy": t.tone("busy")}.get(p.caption_tone, tone)
        text, size = c.fit(p.caption, 12, 176 - 62 - 6)
        c.text(62, 95, text, size, colour)
    return c.done()


def draw_key(p: KeyPicture) -> Image.Image:
    t = theme(p.theme)
    c = _Canvas(KEY_SIZE, t.bg)
    main = t.faded if p.dimmed else t.fg
    accent = t.faded if p.dimmed else t.tone(p.tone)
    draw_icon(c.d, p.icon, 30 * S, 6 * S, 84 * S, main, accent)
    if p.caption:
        text, size = c.fit(p.caption, 15, 136)
        c.text(72, 128, text, size, main, anchor="ms")
    if p.marker:
        c.d.ellipse([122 * S, 10 * S, 134 * S, 22 * S], fill=t.tone("mark"))
    return c.done()


def data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
