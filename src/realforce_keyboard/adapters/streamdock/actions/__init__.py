"""The controllers: the knob and the keys, by the last part of their manifest UUID."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ....application.monitor import KeyboardMonitor
from .base import KeyboardAction
from .keys import ApcKey, InfoKey, KeyLockKey, SaveKey, SwapKey
from .knob import ApcKnob

ACTIONS: dict[str, type[KeyboardAction]] = {
    "apc": ApcKnob,
    "keylock": KeyLockKey,
    "apckey": ApcKey,
    "swap": SwapKey,
    "info": InfoKey,
    "save": SaveKey,
}

ActionFactory = Callable[[str, str, dict, object], "KeyboardAction | None"]


def action_factory(monitor: KeyboardMonitor, launcher: Any) -> ActionFactory:
    """`create_action(uuid, context, settings, plugin)` for the plugin runtime, with the monitor injected."""

    def create_action(uuid: str, context: str, settings: dict, plugin) -> KeyboardAction | None:
        cls = ACTIONS.get(uuid.rsplit(".", 1)[-1])
        return cls(uuid, context, settings, plugin, monitor, launcher) if cls else None

    return create_action
