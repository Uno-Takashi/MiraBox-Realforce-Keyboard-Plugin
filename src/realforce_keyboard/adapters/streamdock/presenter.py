"""The presenter: the keyboard monitor's `View` -> the plain picture models of the knob and the keys
(data-model.md, "States and transitions")."""

from __future__ import annotations

from ...application.monitor import CONNECTED, NOT_CONNECTED, UNKNOWN, UNSUPPORTED, VENDOR_APP, View
from ...domain.errors import InvalidValue
from ...domain.settings import ApcLevel, parse_level
from ..render import KeyPicture, KnobPicture

TONES = {0: "l15", 1: "l22", 2: "l30"}
ICONS = {0: "apc-1-5mm", 1: "apc-2-2mm", 2: "apc-3-0mm"}
KNOB_DIMMED = {
    UNKNOWN: "READING",
    VENDOR_APP: "VENDOR APP OPEN",
    NOT_CONNECTED: "NOT CONNECTED",
    UNSUPPORTED: "UNSUPPORTED",
}
KEY_DIMMED = {UNKNOWN: "--", VENDOR_APP: "VENDOR APP", NOT_CONNECTED: "NO KEYBOARD", UNSUPPORTED: "UNSUPPORTED"}


def theme_of(settings: dict) -> str:
    return "level" if settings.get("theme") == "level" else "mono"


def knob_picture(view: View, theme: str = "mono") -> KnobPicture:
    level = view.apc_level
    if level is not None:
        value, unit, rung, tone = level.text, "mm", level.index, TONES[level.index]
    elif view.per_key:
        value, unit, rung, tone = "Per key", "", None, "perkey"
    else:
        value, unit, rung, tone = "--", "", None, "offline"
    locked = bool(view.key_lock)
    if view.connection != CONNECTED:
        caption = KNOB_DIMMED.get(view.connection, "")
        return KnobPicture(value, unit, rung, "offline", locked, False, caption, "tone", True, theme)
    caption, caption_tone = "", "mark"
    if view.saving:
        caption, caption_tone = "SAVING...", "busy"
    elif view.wait:
        caption = "WAIT"
    elif view.armed:
        caption = "TURN AGAIN"
    elif view.not_applied:
        caption = "NOT APPLIED"
    elif view.blocked:
        caption = "READ ERROR"
    elif not view.model_known:
        caption = "UNKNOWN MODEL"
    elif level is None and not view.per_key:
        caption = "UNKNOWN APC"
    elif view.unsaved:
        caption = "UNSAVED"
    if not caption:
        caption_tone = "tone"
    return KnobPicture(value, unit, rung, tone, locked, view.unsaved, caption, caption_tone, False, theme)


def _level_setting(settings: dict) -> ApcLevel:
    try:
        return parse_level(settings.get("level"))
    except InvalidValue:
        return ApcLevel.MM_1_5


def _info_caption(view: View) -> str:
    if view.connection == UNSUPPORTED:
        return view.others[0] if view.others else "UNSUPPORTED"
    if view.connection != CONNECTED:
        return KEY_DIMMED.get(view.connection, "--")
    if view.keyboards > 1:
        return f"{view.keyboards} KEYBOARDS"
    if not view.model_known or view.info is None:
        return "UNKNOWN MODEL"
    return f"{view.info.model_code}  {view.info.firmware_text}"


def key_picture(kind: str, view: View, settings: dict) -> KeyPicture:
    """The face of a key: `kind` is the action's suffix (keylock, apckey, swap, info, save)."""
    theme = theme_of(settings)
    dimmed, marker = False, False
    if kind == "keylock":
        on = bool(view.key_lock)
        icon, caption, tone = (
            ("keylock-locked", "LOCKED", "lock") if on else ("keylock-unlocked", "UNLOCKED", "neutral")
        )
    elif kind == "swap":
        on = bool(view.swap)
        icon, caption, tone = ("swap-swapped", "SWAPPED", "swap") if on else ("swap-normal", "NORMAL", "neutral")
    elif kind == "apckey":
        if settings.get("level") == "step":
            current = view.apc_level
            if current is None:
                icon, caption, tone = "apc-adjust", "STEP", "neutral"
            else:
                icon, caption, tone = ICONS[current.index], f"STEP {current.text}", TONES[current.index]
        else:
            level = _level_setting(settings)
            icon, caption, tone = ICONS[level.index], f"{level.text} mm", TONES[level.index]
            dimmed = view.apc_level is not level
    elif kind == "info":
        return KeyPicture("info", _info_caption(view), "info", view.connection != CONNECTED, False, theme)
    else:  # save
        icon, tone, marker = "save", "save" if view.unsaved else "neutral", view.unsaved
        caption = "SAVING..." if view.saving else "WAIT" if view.wait else "UNSAVED" if view.unsaved else "SAVE"
    if view.connection != CONNECTED:
        return KeyPicture(icon, KEY_DIMMED.get(view.connection, "--"), tone, True, False, theme)
    return KeyPicture(icon, caption, tone, dimmed, marker, theme)
