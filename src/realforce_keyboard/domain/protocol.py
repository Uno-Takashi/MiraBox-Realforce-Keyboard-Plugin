"""Topre's vendor HID frames, as described by rf_rgb (MIT) and toprelinux (information only); see docs/protocol.md.

Request (what hidapi writes): the report ID 0x00, then 64 bytes `AA AA <command> <flag> <length> <payload...>`,
zero padded. Answer (an input report): `55 55 <command> <status> <flag> <length> <data...>`; status 0x00 is OK.
No code was copied from either project.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

REPORT_ID = 0x00
FRAME_SIZE = 64  # bytes after the report ID
REQUEST_PREFIX = (0xAA, 0xAA)
ANSWER_PREFIX = (0x55, 0x55)
SINGLE_FRAME = 0x00
STATUS_OK = 0x00
HEADER = 5  # prefix, command, flag, length
MAX_PAYLOAD = FRAME_SIZE - HEADER - 1  # 58: keep the last byte zero

# The requests the plugin sends (domain.gate allows exactly these).
CMD_DEVICE_INFO = 0x02
CMD_SAVE = 0x04
CMD_SET_APC = 0x20
CMD_GET_APC = 0x23
CMD_SET_KEY_LOCK = 0x82
CMD_GET_KEY_LOCK = 0x83
CMD_SET_SWAP = 0x84
CMD_GET_SWAP = 0x85

_NAMES: dict[int, str] = {
    0x01: "session",
    CMD_DEVICE_INFO: "device info",
    0x03: "factory reset",
    CMD_SAVE: "save to the keyboard",
    CMD_SET_APC: "set APC (all keys)",
    0x21: "set APC per key",
    0x22: "get APC per key",
    CMD_GET_APC: "get APC (all keys)",
    0x40: "per-key RGB colours",
    0x41: "per-key RGB colours",
    0x42: "indicator brightness",
    0x43: "indicator brightness",
    0x44: "indicator colours",
    0x45: "indicator colours",
    0x80: "per-key lock map",
    0x81: "per-key lock map",
    CMD_SET_KEY_LOCK: "set Key Lock",
    CMD_GET_KEY_LOCK: "get Key Lock",
    CMD_SET_SWAP: "set Caps Lock / Ctrl swap",
    CMD_GET_SWAP: "get Caps Lock / Ctrl swap",
    0xE0: "reboot to the bootloader",
    0xE1: "firmware transfer",
    0xE2: "firmware transfer",
    0xE3: "firmware transfer",
}


def command_name(command: int) -> str:
    if 0x60 <= command <= 0x69:
        return "lighting effect"
    return _NAMES.get(command, "unknown")


def request(command: int, payload: Sequence[int] = ()) -> list[int]:
    """The 65 bytes hidapi writes for one single-frame request."""
    if len(payload) > MAX_PAYLOAD:
        raise ValueError(f"a payload has at most {MAX_PAYLOAD} bytes, not {len(payload)}")
    frame = [REPORT_ID, *REQUEST_PREFIX, command, SINGLE_FRAME, len(payload), *payload]
    return frame + [0] * (1 + FRAME_SIZE - len(frame))


@dataclass(frozen=True)
class Answer:
    command: int
    status: int
    flag: int
    data: tuple[int, ...]

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    def answers(self, command: int) -> bool:
        return self.command == command


def parse_answer(report: Sequence[int]) -> Answer | None:
    """The answer in an input report, or None when the report is not an answer (some platforms put the report ID
    0x00 first; it is skipped)."""
    r = list(report)
    if len(r) > 2 and r[0] == REPORT_ID and tuple(r[1:3]) == ANSWER_PREFIX:
        r = r[1:]
    if len(r) < 6 or tuple(r[:2]) != ANSWER_PREFIX:
        return None
    length = r[5]
    return Answer(command=r[2], status=r[3], flag=r[4], data=tuple(r[6 : 6 + length]))
