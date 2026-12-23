"""The two themes the user chose (design.md, 2026-12-23): mono (white on black, the default) and level (blue
1.5 mm, green 2.2 mm, red 3.0 mm; amber for marks and the Key Lock; cyan for the swap; blue for busy, info, save)."""

from __future__ import annotations

from dataclasses import dataclass, field

Colour = tuple[int, int, int, int]
THEMES = ("mono", "level")


def hexc(value: str) -> Colour:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), 255)


@dataclass(frozen=True)
class Theme:
    name: str
    bg: Colour = hexc("#000000")
    fg: Colour = hexc("#ffffff")
    dim: Colour = hexc("#3c3c3c")
    faded: Colour = hexc("#5a5a5a")
    tones: dict[str, Colour] = field(default_factory=dict)

    def tone(self, name: str) -> Colour:
        """A state colour by name (l15, l22, l30, perkey, busy, mark, lock, swap, info, save, neutral, offline)."""
        if name in ("offline", "faded"):
            return self.faded
        return self.tones.get(name, self.fg)


_LEVEL = {
    "l15": hexc("#4c8dff"),
    "l22": hexc("#34c759"),
    "l30": hexc("#ff4d4d"),
    "perkey": hexc("#e5e7eb"),
    "busy": hexc("#60a5fa"),
    "mark": hexc("#f5a623"),
    "lock": hexc("#f5a623"),
    "swap": hexc("#22d3ee"),
    "info": hexc("#60a5fa"),
    "save": hexc("#60a5fa"),
}
_THEMES = {"mono": Theme("mono"), "level": Theme("level", tones=_LEVEL)}


def theme(name: str | None) -> Theme:
    """The theme of that name; anything else is mono."""
    return _THEMES.get(name or "mono", _THEMES["mono"])
