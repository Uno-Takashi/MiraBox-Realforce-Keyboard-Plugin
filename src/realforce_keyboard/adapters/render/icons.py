"""The icons of the rounded family the user chose (design.md), drawn with Pillow.

The shapes are those of `design/scripts/gen-icons.mjs` (the ROUNDED style: 12 px strokes with round ends on a 144 px
grid); `design/final/` holds the SVG reference. Each icon has a main colour and an accent colour (the parts marked
`class="accent"` in the SVGs: the lit depth line, the arrowheads, the keyhole, the swap arrows, the info glyph, the
save arrow). Drawn at 4x and scaled down for smooth edges.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw

from .themes import Colour

S = 4  # supersampling
W = 12  # stroke width on the 144 grid
WHITE: Colour = (255, 255, 255, 255)
Point = tuple[float, float]


class Pen:
    """Strokes and fills on a 144-unit grid scaled to `k` pixels per unit, with round ends and joins."""

    def __init__(self, d: ImageDraw.ImageDraw, k: float, ox: float = 0, oy: float = 0):
        self.d, self.k, self.ox, self.oy = d, k, ox, oy

    def p(self, x: float, y: float) -> Point:
        return (self.ox + x * self.k, self.oy + y * self.k)

    def _cap(self, x: float, y: float, w: float, fill: Colour) -> None:
        cx, cy = self.p(x, y)
        r = w * self.k / 2
        self.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)

    def line(self, points: Sequence[Point], fill: Colour, w: float = W) -> None:
        pts = [self.p(x, y) for x, y in points]
        self.d.line(pts, fill=fill, width=max(1, round(w * self.k)), joint="curve")
        for x, y in points:
            self._cap(x, y, w, fill)

    def polygon(self, points: Sequence[Point], fill: Colour, w: float = W) -> None:
        """A closed outline with round joins."""
        self.line([*points, points[0]], fill, w)

    def fill(self, points: Sequence[Point], fill: Colour) -> None:
        self.d.polygon([self.p(x, y) for x, y in points], fill=fill)

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill: Colour) -> None:
        a, b = self.p(x0, y0), self.p(x1, y1)
        self.d.rectangle([a, b], fill=fill)

    def rrect(self, x: float, y: float, w: float, h: float, r: float, fill: Colour, sw: float = W) -> None:
        """A rounded rectangle outline centred on the rectangle (like an SVG stroke)."""
        a = self.p(x - sw / 2, y - sw / 2)
        b = self.p(x + w + sw / 2, y + h + sw / 2)
        self.d.rounded_rectangle([a, b], radius=(r + sw / 2) * self.k, outline=fill, width=max(1, round(sw * self.k)))

    def circle(self, cx: float, cy: float, r: float, fill: Colour, sw: float = W) -> None:
        a, b = self.p(cx - r - sw / 2, cy - r - sw / 2), self.p(cx + r + sw / 2, cy + r + sw / 2)
        self.d.ellipse([a, b], outline=fill, width=max(1, round(sw * self.k)))

    def dot(self, cx: float, cy: float, r: float, fill: Colour) -> None:
        a, b = self.p(cx - r, cy - r), self.p(cx + r, cy + r)
        self.d.ellipse([a, b], fill=fill)

    def arc(self, cx: float, cy: float, r: float, start: float, end: float, fill: Colour, w: float = W) -> None:
        """An arc centred on radius r from `start` to `end` degrees (clockwise from 3 o'clock), round ends."""
        a, b = self.p(cx - r - w / 2, cy - r - w / 2), self.p(cx + r + w / 2, cy + r + w / 2)
        self.d.arc([a, b], start, end, fill=fill, width=max(1, round(w * self.k)))
        for angle in (start, end):
            t = math.radians(angle)
            self._cap(cx + r * math.cos(t), cy + r * math.sin(t), w, fill)


def chevron(x1: float, y1: float, x2: float, y2: float, length: float, half: float) -> list[Point]:
    """An arrowhead at (x2, y2) pointing from (x1, y1), as in gen-icons.mjs."""
    n = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / n, (y2 - y1) / n
    bx, by = x2 - ux * length, y2 - uy * length
    px, py = -uy, ux
    return [(bx + px * half, by + py * half), (x2, y2), (bx - px * half, by - py * half)]


def _plugin(pen: Pen, main: Colour, accent: Colour) -> None:
    pen.rrect(18, 34, 108, 76, 16, main)
    keys = (42, 62, 82, 102)
    for row, y in enumerate((56, 74)):
        for i, x in enumerate(keys):
            last = row == 0 and i == len(keys) - 1
            pen.dot(x, y, 7.5 if last else 6, accent if last else main)
    pen.line([(54, 92), (90, 92)], main)


def _apc(level: int | None) -> Callable[[Pen, Colour, Colour], None]:
    def draw(pen: Pen, main: Colour, accent: Colour) -> None:
        pen.polygon([(46, 20), (98, 20), (108, 46), (36, 46)], main)
        levels = (78, 100, 122)
        for i, y in enumerate(levels):
            if i == level:
                pen.line([(24, y), (120, y)], accent)
            else:
                pen.line([(24, y), (38, y)], main)
                pen.line([(106, y), (120, y)], main)
        if level is None:  # the knob's icon: a double arrow
            pen.line([(72, 62), (72, 112)], main)
            pen.line(chevron(72, 80, 72, 58, 10, 10), accent)
            pen.line(chevron(72, 94, 72, 116, 10, 10), accent)
        else:
            tip = levels[level] - W / 2 - 6
            pen.line([(72, 54), (72, tip)], main)
            pen.line(chevron(72, 54, 72, tip, 10, 10), main)

    return draw


def _keylock(locked: bool) -> Callable[[Pen, Colour, Colour], None]:
    def draw(pen: Pen, main: Colour, accent: Colour) -> None:
        if locked:
            pen.line([(50, 64), (50, 46)], main)
            pen.arc(72, 46, 22, 180, 360, main)
            pen.line([(94, 46), (94, 64)], main)
        else:
            pen.line([(94, 64), (94, 42)], main)
            pen.arc(72, 42, 22, 180, 360, main)
            pen.line([(50, 42), (50, 48)], main)
        pen.rrect(36, 64, 72, 56, 12, main)
        pen.dot(72, 86, 7, accent)
        pen.rect(68.5, 90, 75.5, 104, accent)

    return draw


def _swap(swapped: bool) -> Callable[[Pen, Colour, Colour], None]:
    def draw(pen: Pen, main: Colour, accent: Colour) -> None:
        pen.rrect(20, 22, 44, 44, 12, main)
        pen.rrect(80, 22, 44, 44, 12, main)
        pen.fill([(42, 32), (54, 45), (30, 45)], main)  # Caps Lock
        pen.rect(33, 50, 51, 56, main)
        pen.line([(90, 50), (102, 37), (114, 50)], main, 8)  # Ctrl
        lines = ((42, 80, 102, 118), (102, 80, 42, 118)) if swapped else ((42, 80, 42, 118), (102, 80, 102, 118))
        for x1, y1, x2, y2 in lines:
            pen.line([(x1, y1), (x2, y2)], accent)
            pen.line(chevron(x1, y1, x2, y2, 10, 9), accent)

    return draw


def _info(pen: Pen, main: Colour, accent: Colour) -> None:
    pen.circle(72, 72, 54, main)
    pen.dot(72, 46, 8, accent)
    pen.line([(72, 66), (72, 100)], accent, 13)


def _save(pen: Pen, main: Colour, accent: Colour) -> None:
    pen.rrect(18, 74, 108, 48, 14, main)
    for x in (40, 56, 72, 88, 104):
        pen.dot(x, 91, 5, main)
    pen.line([(54, 106), (90, 106)], main)
    pen.line([(72, 20), (72, 58)], accent)
    pen.line(chevron(72, 20, 72, 58, 12, 12), accent)


_DRAW: dict[str, Callable[[Pen, Colour, Colour], None]] = {
    "plugin": _plugin,
    "apc-adjust": _apc(None),
    "apc-1-5mm": _apc(0),
    "apc-2-2mm": _apc(1),
    "apc-3-0mm": _apc(2),
    "keylock-locked": _keylock(True),
    "keylock-unlocked": _keylock(False),
    "swap-swapped": _swap(True),
    "swap-normal": _swap(False),
    "info": _info,
    "save": _save,
}
ICONS: tuple[str, ...] = tuple(_DRAW)


def draw_icon(d: ImageDraw.ImageDraw, name: str, x: float, y: float, size: float, main: Colour, accent: Colour) -> None:
    """Draw icon `name` into the box (x, y, size x size) of a drawing (pixel units of that drawing)."""
    _DRAW[name](Pen(d, size / 144, x, y), main, accent)


def icon_image(
    name: str, size: int, main: Colour = WHITE, accent: Colour = WHITE, background: Colour | None = None
) -> Image.Image:
    """One icon at `size` x `size` on transparent (or on a rounded tile of `background`, scaled 0.8 inside it)."""
    if name not in _DRAW:
        raise KeyError(f"no icon {name!r}")
    img = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if background is not None:
        d.rounded_rectangle([0, 0, size * S - 1, size * S - 1], radius=size * S * 28 / 144, fill=background)
        inner = size * S * 0.8
        draw_icon(d, name, size * S * 0.1, size * S * 0.1, inner, main, accent)
    else:
        draw_icon(d, name, 0, 0, size * S, main, accent)
    return img.resize((size, size), Image.LANCZOS)
