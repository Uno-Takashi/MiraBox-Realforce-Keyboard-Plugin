"""The keys (layout A: the icon and the state in words).

- Key Lock (com.unotakashi.realforcekeyboard.keylock): shows and switches the Key Lock.
- Actuation point (...apckey): settings.level "1.5" | "2.2" | "3.0" applies that point (lit while the keyboard uses
  it), "step" steps 1.5 -> 2.2 -> 3.0 -> 1.5.
- Caps Lock / Ctrl swap (...swap): shows and switches the swap.
- Keyboard info (...info): the model code and firmware; a press starts REALFORCE CONNECT (the plugin then stands
  down while it runs).
- Save to keyboard (...save): saves the applied settings (only when something is unsaved, at most once every
  10 seconds, shared with the knob).

Every key acts on release (keyUp) and takes {"theme": "mono" | "level"}.
"""

from __future__ import annotations

from ....application.monitor import UNAVAILABLE
from ....domain.errors import InvalidValue
from ....domain.settings import ApcLevel, parse_level
from .base import KeyboardAction


class KeyLockKey(KeyboardAction):
    kind = "keylock"

    def on_key_up(self, payload: dict) -> None:
        self.require(self.monitor.toggle_key_lock(self.result))


class SwapKey(KeyboardAction):
    kind = "swap"

    def on_key_up(self, payload: dict) -> None:
        self.require(self.monitor.toggle_swap(self.result))


class ApcKey(KeyboardAction):
    kind = "apckey"

    def on_key_up(self, payload: dict) -> None:
        settings = payload.get("settings") or self.settings
        if settings.get("level") == "step":
            self.require(self.monitor.step_level(self.result))
            return
        try:
            level = parse_level(settings.get("level"))
        except InvalidValue:
            level = ApcLevel.MM_1_5
        self.require(self.monitor.set_level(level, self.result))


class InfoKey(KeyboardAction):
    kind = "info"

    def on_key_up(self, payload: dict) -> None:
        if self.launcher.launch():
            self.monitor.vendor_launched("REALFORCE CONNECT.exe")  # step aside before the watch sees it
        else:
            self.show_alert()


class SaveKey(KeyboardAction):
    kind = "save"

    def on_key_up(self, payload: dict) -> None:
        self.require(self.monitor.save(self.result) != UNAVAILABLE)
