"""The write gate (constitution Principle I): which HID interface may be opened, which frames may be sent, and how
often the keyboard's flash may be written.

Every frame the HID adapter writes passes `frame_verdict` first. It allows exactly: the reads 0x02 (device info),
0x23 (APC), 0x83 (Key Lock), 0x85 (Caps Lock / Ctrl swap) with no payload, and the writes 0x20 (APC 0-2), 0x82
(Key Lock 0/1), 0x84 (swap 0/1) with one byte and 0x04 (save) with none, the writes only to a keyboard whose
device-info model code is known. Every frame is the report ID 0x00 and 64 bytes `AA AA cmd 00 len payload`, zero
padded. Everything else is refused, by name for the commands that must never be sent (factory reset, bootloader and
firmware, RGB and lighting, the per-key lock map, the session and per-key APC commands until an amendment).
"""

from __future__ import annotations

from collections.abc import Sequence

from .models import INTERFACE, MODELS, USAGE, USAGE_PAGE, VID
from .protocol import (
    CMD_DEVICE_INFO,
    CMD_GET_APC,
    CMD_GET_KEY_LOCK,
    CMD_GET_SWAP,
    CMD_SAVE,
    CMD_SET_APC,
    CMD_SET_KEY_LOCK,
    CMD_SET_SWAP,
    FRAME_SIZE,
    REPORT_ID,
    REQUEST_PREFIX,
    SINGLE_FRAME,
    command_name,
)

READS: frozenset[int] = frozenset({CMD_DEVICE_INFO, CMD_GET_APC, CMD_GET_KEY_LOCK, CMD_GET_SWAP})
# command -> the values its one payload byte may take (None: no payload)
WRITES: dict[int, frozenset[int] | None] = {
    CMD_SET_APC: frozenset({0, 1, 2}),
    CMD_SET_KEY_LOCK: frozenset({0, 1}),
    CMD_SET_SWAP: frozenset({0, 1}),
    CMD_SAVE: None,
}
NEVER_SENT: frozenset[int] = frozenset(
    {0x01, 0x03, 0x21, 0x22, 0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x80, 0x81}
    | set(range(0x60, 0x6A))
    | set(range(0xE0, 0xE4))
)
SAVE_INTERVAL = 10.0  # seconds between two saves (flash writes)


def frame_verdict(frame: Sequence[int], model_known: bool) -> str | None:
    """None if this frame may be written, else why not."""
    if len(frame) != 1 + FRAME_SIZE:
        return f"only {1 + FRAME_SIZE}-byte frames (report ID and 64 bytes) are sent, not {len(frame)}"
    if any(not 0 <= b <= 0xFF for b in frame):
        return "a frame holds bytes only"
    if frame[0] != REPORT_ID:
        return f"report ID 0x{frame[0]:02x} is never used"
    if tuple(frame[1:3]) != REQUEST_PREFIX:
        return "a frame starts AA AA"
    command, flag, length = frame[3], frame[4], frame[5]
    if command in NEVER_SENT:
        return f"command 0x{command:02x} ({command_name(command)}) is never sent"
    if flag != SINGLE_FRAME:
        return f"flag 0x{flag:02x}: only single frames (0x00) are sent"
    payload = list(frame[6 : 6 + length])
    if any(frame[6 + length :]):
        return "nothing may follow the payload"
    if command in READS:
        if length:
            return f"read 0x{command:02x} takes no payload"
        return None
    if command not in WRITES:
        return f"command 0x{command:02x} is not on the allow-list"
    if not model_known:
        return f"write 0x{command:02x} refused: the keyboard's model code is not in the model table"
    values = WRITES[command]
    if values is None:
        return None if length == 0 else f"command 0x{command:02x} takes no payload"
    if length != 1:
        return f"command 0x{command:02x} takes one byte, not {length}"
    if payload[0] not in values:
        return f"0x{payload[0]:02x} is not a value command 0x{command:02x} takes"
    return None


def open_verdict(vendor_id: int, product_id: int, usage_page: int, usage: int, interface: int) -> str | None:
    """None if this HID interface may be opened, else why not.

    Windows and macOS report the collection's usage page and usage (and the interface number, or -1); hidapi's
    libusb backend on Linux reports 0 for both, and then the interface number decides.
    """
    if vendor_id != VID or product_id not in MODELS:
        return f"{vendor_id:04x}:{product_id:04x} is not in the device table"
    if usage_page or usage:
        if (usage_page, usage) != (USAGE_PAGE, USAGE):
            return f"usage page 0x{usage_page:04x} usage 0x{usage:04x} is not the vendor collection"
        if interface not in (INTERFACE, -1):  # -1: the platform reports no interface number
            return f"interface {interface} is not the vendor interface"
    elif interface != INTERFACE:
        return f"interface {interface} is not the vendor interface"
    return None


def save_seconds_left(now: float, last_save: float | None) -> float:
    if last_save is None:
        return 0.0
    return max(0.0, SAVE_INTERVAL - (now - last_save))


def save_verdict(now: float, last_save: float | None) -> str | None:
    """None if a save may be sent now (at most one per SAVE_INTERVAL), else why not."""
    left = save_seconds_left(now, last_save)
    if left > 0:
        return f"the last save was less than {SAVE_INTERVAL:.0f} s ago: wait {left:.0f} s"
    return None
