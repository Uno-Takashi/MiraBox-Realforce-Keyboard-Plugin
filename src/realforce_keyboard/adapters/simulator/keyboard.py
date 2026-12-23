"""A simulated REALFORCE R2 112JP behind hidapi's shape, and a bus of several devices.

- `SimulatedKeyboard`: applied and saved settings (the APC code, the Key Lock, the swap), its device info, and the
  three interfaces Windows lists (typing, multimedia, the vendor collection). It answers the frames the write gate
  allows the way rf_rgb and toprelinux describe the real keyboard: `55 55 <command> <status> 00 <length> <data>`.
  An unplug drops the applied settings back to the saved ones (as Topre's manual says the keyboard does).
- Faults for the tests: `statuses` (refusals), `silent` (lost answers), `ignore_writes` (changes that do not stick),
  `answer_values` (odd values), `empty` (answers without data) and `chatter` (foreign reports before each answer).
- `SimulatedBus`: hidapi's `enumerate()` / `open()` over several keyboards and other Topre devices (listed, never
  opened).

Any frame the write gate refuses raises OSError, and so does opening any collection but the vendor one, so a test
fails if the library ever builds such a frame or opens such an interface.
"""

from __future__ import annotations

import time
from itertools import count
from typing import Any

from ...domain import protocol as p
from ...domain.gate import frame_verdict
from ...domain.models import INTERFACE, PID_R2_112JP, USAGE, USAGE_PAGE, VID, model_known

_ids = count(1)
COLLECTIONS = ((0, 0x0001, 0x06), (1, 0x000C, 0x01), (INTERFACE, USAGE_PAGE, USAGE))


def answer(command: int, status: int = p.STATUS_OK, data: list[int] | tuple[int, ...] = ()) -> list[int]:
    report = [0x55, 0x55, command, status, 0x00, len(data), *data]
    return report + [0] * (p.FRAME_SIZE - len(report))


class SimulatedKeyboard:
    def __init__(
        self,
        apc: int = 1,
        key_lock: bool = False,
        swap: bool = False,
        model: bytes = b"AGAZ07  ",
        firmware: tuple[int, int, int, int] = (1, 0, 0, 0),
        pid: int = PID_R2_112JP,
        product: str = "REALFORCE 112JP",
    ):
        self.applied: dict[str, Any] = {"apc": apc, "key_lock": key_lock, "swap": swap}
        self.saved = dict(self.applied)
        self.model = model
        self.firmware = firmware
        self.pid = pid
        self.product = product
        self.plugged = True
        n = next(_ids)
        self.paths = {
            c: f"\\\\?\\HID#VID_{VID:04X}&PID_{pid:04X}&MI_{c[0]:02d}#sim&{n}#{{4d1e55b2}}".encode()
            for c in COLLECTIONS
        }
        self.sent: list[list[int]] = []  # every frame written, in order
        self.queue: list[list[int]] = []
        self.saves = 0
        self.refused = 0
        self.opened = 0
        self.closed = 0
        self.statuses: dict[int, int] = {}
        self.silent: set[int] = set()
        self.ignore_writes: set[int] = set()
        self.answer_values: dict[int, int] = {}
        self.empty: set[int] = set()
        self.chatter = 0

    @property
    def vendor_path(self) -> bytes:
        return self.paths[COLLECTIONS[2]]

    # --- the keyboard's own keys and cable ---
    def unplug(self) -> None:
        self.plugged = False
        self.applied = dict(self.saved)

    def plug(self) -> None:
        self.plugged = True

    def press_apc_key(self) -> None:
        """The keyboard's APC key: 1.5 -> 2.2 -> 3.0 -> per key -> 1.5 (the order is assumed)."""
        self.applied["apc"] = (self.applied["apc"] + 1) % 4

    def press_fn(self, key: str) -> None:
        if key == "F12":
            self.applied["key_lock"] = not self.applied["key_lock"]
        elif key == "F11":
            self.applied["swap"] = not self.applied["swap"]

    # --- the wire ---
    def handle(self, frame: list[int]) -> None:
        if not self.plugged:
            raise OSError("the keyboard is unplugged")
        reason = frame_verdict(frame, model_known(self.model.decode("ascii", "replace")))
        if reason:
            self.refused += 1
            raise OSError(f"refused by the write gate (the library must never build this frame): {reason}")
        self.sent.append(list(frame))
        command, length = frame[3], frame[5]
        payload = frame[6 : 6 + length]
        for _ in range(self.chatter):
            self.queue.append(answer(0x7F, data=[0x11]))
        if command in self.silent:
            return
        status = self.statuses.get(command, p.STATUS_OK)
        if status != p.STATUS_OK:
            self.queue.append(answer(command, status))
            return
        self.queue.append(answer(command, data=self._data(command, payload)))

    def _data(self, command: int, payload: list[int]) -> list[int]:
        writes = {p.CMD_SET_APC: "apc", p.CMD_SET_KEY_LOCK: "key_lock", p.CMD_SET_SWAP: "swap"}
        if command in writes:
            if command not in self.ignore_writes:
                key = writes[command]
                self.applied[key] = payload[0] if key == "apc" else bool(payload[0])
            return []
        if command == p.CMD_SAVE:
            self.saved = dict(self.applied)
            self.saves += 1
            return []
        if command in self.empty:
            return []
        if command == p.CMD_DEVICE_INFO:
            if command in self.answer_values:
                return [self.answer_values[command]] * 12
            return list(self.model[:8].ljust(8, b" ")) + list(self.firmware)
        reads = {p.CMD_GET_APC: "apc", p.CMD_GET_KEY_LOCK: "key_lock", p.CMD_GET_SWAP: "swap"}
        value = self.answer_values.get(command, int(self.applied[reads[command]]))
        return [value]


class SimulatedHandle:
    """An open handle of the vendor collection (hidapi's `hid.device` shape)."""

    def __init__(self, keyboard: SimulatedKeyboard):
        self.keyboard = keyboard
        self.open = True
        keyboard.opened += 1

    def write(self, data: list[int]) -> int:
        if not self.open:
            raise OSError("the handle is closed")
        self.keyboard.handle(list(data))
        return len(data)

    def read(self, size: int, timeout_ms: int = 0) -> list[int]:
        if not self.open or not self.keyboard.plugged:
            raise OSError("read failed")
        if self.keyboard.queue:
            return self.keyboard.queue.pop(0)[:size]
        time.sleep(min(timeout_ms, 10) / 1000)  # nothing arrived within the timeout
        return []

    def close(self) -> None:
        if self.open:
            self.open = False
            self.keyboard.closed += 1


class SimulatedBus:
    """Several keyboards (and other Topre devices, which are listed but refuse to be opened), as hidapi sees them."""

    def __init__(self, *keyboards: SimulatedKeyboard, others: list[tuple[int, str]] | None = None):
        self.keyboards = list(keyboards)
        self.others = [
            {
                "vendor_id": VID,
                "product_id": pid,
                "product_string": product,
                "usage_page": USAGE_PAGE,
                "usage": USAGE,
                "interface_number": INTERFACE,
                "path": f"sim-other-{pid:04x}-{i}".encode(),
            }
            for i, (pid, product) in enumerate(others or [])
        ]

    def enumerate(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for kb in self.keyboards:
            if not kb.plugged:
                continue
            for c in COLLECTIONS:
                entries.append(
                    {
                        "vendor_id": VID,
                        "product_id": kb.pid,
                        "product_string": kb.product,
                        "serial_number": "",
                        "interface_number": c[0],
                        "usage_page": c[1],
                        "usage": c[2],
                        "path": kb.paths[c],
                    }
                )
        return entries + list(self.others)

    def open(self, path: bytes) -> SimulatedHandle:
        for kb in self.keyboards:
            if path == kb.vendor_path:
                if not kb.plugged:
                    raise OSError("the keyboard is unplugged")
                return SimulatedHandle(kb)
            if path in kb.paths.values():
                raise OSError("the typing and multimedia interfaces are never opened")
        raise OSError(f"no such device: {path!r}")


class SimulatedVendorWatch:
    """The vendor-software watch: `name` is the program reported as running (None: none)."""

    def __init__(self, name: str | None = None):
        self.name = name

    def running(self) -> str | None:
        return self.name
