"""The keyboards discovery found, with stable ids, and picking one by id."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass

from .errors import KeyboardNotFound, NoKeyboard
from .models import MODELS, PID_R2_112JP


@dataclass(frozen=True)
class KeyboardInfo:
    """One keyboard's vendor collection, as discovery lists it (nothing is sent to find it)."""

    path: bytes  # the HID path of the vendor collection
    pid: int
    product: str = ""

    @property
    def id(self) -> str:
        """Stable while the keyboard stays on the same USB port (it has no serial number)."""
        return f"{self.pid:04x}-{hashlib.sha1(self.path).hexdigest()[:8]}"

    @property
    def name(self) -> str:
        return self.product or MODELS.get(self.pid, MODELS[PID_R2_112JP])


def resolve(keyboards: Sequence[KeyboardInfo], keyboard_id: str = "") -> KeyboardInfo:
    """The keyboard `keyboard_id` names ("" = the first one)."""
    if not keyboards:
        raise NoKeyboard("no REALFORCE R2A / R2SA 112JP found")
    if not keyboard_id:
        return keyboards[0]
    for k in keyboards:
        if k.id == keyboard_id:
            return k
    raise KeyboardNotFound(f"keyboard {keyboard_id} is not connected")


@dataclass(frozen=True)
class Discovery:
    """What discovery found: the supported keyboards, and the names of other Topre devices (never opened)."""

    keyboards: tuple[KeyboardInfo, ...] = ()
    others: tuple[str, ...] = ()
