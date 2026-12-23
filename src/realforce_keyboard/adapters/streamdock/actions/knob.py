"""The APC knob: the actuation point in the control bar (layout B); turn to change it, press to save.

UUID: com.unotakashi.realforcekeyboard.apc
settings: {"theme": "mono" | "level"}

Turning right goes deeper (1.5 -> 2.2 -> 3.0 mm), left shallower; it stops at the ends. The level shows at once and
is applied 0.3 s after the knob stops (only the last level is written). Pressing saves the applied settings to the
keyboard (only when something is unsaved, at most once every 10 seconds). A tap above the knob reads it again.
"""

from __future__ import annotations

from ....application.monitor import UNAVAILABLE
from ...render import draw_knob
from .. import presenter
from .base import KeyboardAction


class ApcKnob(KeyboardAction):
    kind = "apc"

    def picture(self):
        return presenter.knob_picture(self.monitor.view(), presenter.theme_of(self.settings))

    def render(self, picture):
        return draw_knob(picture)

    def on_dial_rotate(self, payload: dict) -> None:
        ticks = int(payload.get("ticks") or 0)
        if ticks:
            self.require(self.monitor.turn(ticks, self.result))

    def on_dial_up(self, payload: dict) -> None:  # pressed and released
        self.require(self.monitor.save(self.result) != UNAVAILABLE)

    def on_touch_tap(self, payload: dict) -> None:
        self.monitor.refresh()
