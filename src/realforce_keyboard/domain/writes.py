"""Planning a change: what to write, and how to check the state read back. Pure: the application runs the plan."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .protocol import CMD_SET_APC, CMD_SET_KEY_LOCK, CMD_SET_SWAP
from .settings import ApcLevel, KeyboardState


@dataclass(frozen=True)
class Write:
    """One single-frame write request and the check of the state read back after it."""

    command: int
    payload: tuple[int, ...]
    what: str  # for messages: "APC 1.5 mm"
    verify: Callable[[KeyboardState], bool]


def _on(value: bool) -> str:
    return "on" if value else "off"


def plan_apc(state: KeyboardState, level: ApcLevel) -> Write | None:
    """All keys to `level`; None when the keyboard already uses it."""
    if state.apc.level is level:
        return None
    return Write(CMD_SET_APC, (level.code,), f"APC {level.text} mm", lambda s: s.apc.level is level)


def plan_key_lock(state: KeyboardState, on: bool) -> Write | None:
    if state.key_lock is on:
        return None
    return Write(CMD_SET_KEY_LOCK, (int(on),), f"Key Lock {_on(on)}", lambda s: s.key_lock is on)


def plan_swap(state: KeyboardState, on: bool) -> Write | None:
    if state.swap is on:
        return None
    return Write(CMD_SET_SWAP, (int(on),), f"Caps Lock / Ctrl swap {_on(on)}", lambda s: s.swap is on)
