"""What the keyboard reports: the actuation point (APC) of all keys, the Key Lock, the Caps Lock / Ctrl swap, and
its device info; and the steps a knob or a key takes through the three actuation points."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from .errors import BadAnswer, InvalidValue
from .models import model_known

PER_KEY_CODE = 3  # assumed: the APC key's fourth state (per-key points); checked in hardware step 3


class ApcLevel(Enum):
    """The three actuation points, shallow to deep (turning a knob right goes deeper)."""

    MM_1_5 = (0, "1.5")
    MM_2_2 = (1, "2.2")
    MM_3_0 = (2, "3.0")

    @property
    def code(self) -> int:
        return self.value[0]

    @property
    def text(self) -> str:
        return self.value[1]

    @property
    def index(self) -> int:
        return self.value[0]

    @classmethod
    def from_code(cls, code: int) -> ApcLevel | None:
        for level in cls:
            if level.code == code:
                return level
        return None


LEVELS: tuple[ApcLevel, ...] = tuple(ApcLevel)


def parse_level(text: object) -> ApcLevel:
    """ "1.5", "2.2" or "3.0" (a setting or a command-line argument)."""
    for level in LEVELS:
        if isinstance(text, str) and text.strip() == level.text:
            return level
    raise InvalidValue(f"{text!r} is not an actuation point (1.5, 2.2 or 3.0)")


def step_level(level: ApcLevel, ticks: int) -> ApcLevel:
    """`ticks` steps deeper (positive) or shallower, stopping at 1.5 and 3.0 mm."""
    index = max(0, min(len(LEVELS) - 1, level.index + ticks))
    return LEVELS[index]


def next_level(level: ApcLevel | None) -> ApcLevel:
    """The next point of a stepping key, wrapping from 3.0 to 1.5 mm (1.5 mm when the keyboard has none)."""
    if level is None:
        return LEVELS[0]
    return LEVELS[(level.index + 1) % len(LEVELS)]


@dataclass(frozen=True)
class Apc:
    """The APC code the keyboard reports for all keys."""

    code: int

    @property
    def level(self) -> ApcLevel | None:
        return ApcLevel.from_code(self.code)

    @property
    def per_key(self) -> bool:
        return self.code == PER_KEY_CODE

    @property
    def known(self) -> bool:
        return self.level is not None or self.per_key


@dataclass(frozen=True)
class KeyboardState:
    apc: Apc
    key_lock: bool
    swap: bool


def decode_flag(value: int) -> bool:
    if value not in (0, 1):
        raise BadAnswer(f"0x{value:02x} is neither off (0) nor on (1)")
    return value == 1


@dataclass(frozen=True)
class DeviceInfo:
    model_code: str  # up to 8 ASCII characters ("?" for a byte that is not ASCII), "" when there is none
    firmware: tuple[int, ...]  # 4 bytes

    @property
    def known(self) -> bool:
        """Writes are allowed only for a complete answer with a model code in the table."""
        return len(self.firmware) == 4 and "?" not in self.model_code and model_known(self.model_code)

    @property
    def firmware_text(self) -> str:
        """The firmware as text when its bytes are printable ("A018"), else dotted numbers ("1.4.0.0")."""
        if all(0x21 <= b < 0x7F for b in self.firmware):
            return bytes(self.firmware).decode("ascii")
        return ".".join(str(b) for b in self.firmware)


def decode_device_info(data: Sequence[int]) -> DeviceInfo:
    """The device-info answer: up to 8 ASCII characters of model code, ending at the first byte below 0x20, then 4
    bytes of firmware (toprelinux). Never raises: an answer that cannot be decoded is an unknown model (reads are
    allowed, writes refused)."""
    chars = []
    for b in data[:8]:
        if b < 0x20:
            break
        chars.append(chr(b) if b < 0x7F else "?")
    return DeviceInfo("".join(chars).strip(), tuple(data[8:12]))
