"""The HID gateway: implements the application's `KeyboardGateway` port over a HID backend.

The backend is hidapi (`HidapiBackend`) or anything with the same `enumerate()` / `open()` shape (the simulator's
`SimulatedBus`). Discovery lists the vendor collection of every keyboard in the device table and sends nothing;
`connect` opens it, reads the device info first (which decides whether writes are allowed) and returns a session
that keeps the handle open until it is closed.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from ...domain.devices import Discovery, KeyboardInfo
from ...domain.errors import BadAnswer, NoKeyboard
from ...domain.gate import open_verdict
from ...domain.models import MODELS, VID
from ...domain.protocol import CMD_DEVICE_INFO, CMD_GET_APC, CMD_GET_KEY_LOCK, CMD_GET_SWAP, CMD_SAVE
from ...domain.settings import Apc, DeviceInfo, KeyboardState, decode_device_info, decode_flag
from ...domain.writes import Write
from .transport import Transport, lock

DEFAULT_TIMING: dict[str, float] = {"timeout": 0.3, "long_timeout": 1.5, "read_timeout_ms": 20}


class HidBackend(Protocol):
    def enumerate(self) -> list[dict[str, Any]]: ...

    def open(self, path: bytes) -> Any: ...


class HidapiBackend:
    """The real USB devices, through hidapi (`pip install hidapi`)."""

    timing = DEFAULT_TIMING

    def enumerate(self) -> list[dict[str, Any]]:
        try:
            import hid  # imported here so the rest works without it
        except ImportError as e:
            raise NoKeyboard(f"hid library missing: {e}") from e
        return hid.enumerate(VID, 0)

    def open(self, path: bytes) -> Any:
        import hid

        dev = hid.device()
        dev.open_path(path)
        return dev


def _wrap[T](job: Callable[[], T], what: str) -> T:
    """Run `job`; an OSError from the HID layer (unplugged, refused) becomes NoKeyboard."""
    try:
        return job()
    except OSError as e:
        raise NoKeyboard(f"{what}: {e}") from e


def _byte(answer_data: tuple[int, ...], what: str) -> int:
    if not answer_data:
        raise BadAnswer(f"the {what} answer has no data")
    return answer_data[0]


class HidSession:
    """One open keyboard: its device info, and the reads and writes (the `KeyboardSession` port)."""

    def __init__(self, keyboard: KeyboardInfo, dev: Any, transport: Transport, info: DeviceInfo):
        self.keyboard = keyboard
        self.info = info
        self._dev = dev
        self._transport = transport

    def _request(self, command: int, payload: tuple[int, ...] = (), tries: int = 3):
        return _wrap(lambda: self._transport.request(command, payload, tries), "transfer failed")

    def read_state(self) -> KeyboardState:
        apc = _byte(self._request(CMD_GET_APC).data, "APC")
        key_lock = decode_flag(_byte(self._request(CMD_GET_KEY_LOCK).data, "Key Lock"))
        swap = decode_flag(_byte(self._request(CMD_GET_SWAP).data, "swap"))
        return KeyboardState(Apc(apc), key_lock, swap)

    def write(self, write: Write) -> None:
        self._request(write.command, write.payload, tries=1)

    def save(self) -> None:
        self._request(CMD_SAVE, tries=1)

    def close(self) -> None:
        try:
            self._dev.close()
        except OSError:  # already gone
            pass


class HidGateway:
    """The `KeyboardGateway` port over a HID backend."""

    def __init__(self, backend: HidBackend):
        self.backend = backend
        self.timing = {**DEFAULT_TIMING, **getattr(backend, "timing", {})}

    def discover(self) -> Discovery:
        """The vendor collection of every supported keyboard, and the names of other Topre devices (nothing sent)."""
        with lock:
            entries = _wrap(self.backend.enumerate, "cannot list USB devices")
        keyboards: list[KeyboardInfo] = []
        others: list[str] = []
        seen: set[bytes] = set()
        for e in entries:
            vendor, pid, path = e.get("vendor_id"), e.get("product_id", 0), e.get("path")
            if vendor != VID or not path:
                continue
            if pid not in MODELS:
                name = e.get("product_string") or f"Topre {pid:04x}"
                if name not in others:
                    others.append(name)
                continue
            verdict = open_verdict(
                vendor, pid, e.get("usage_page", 0), e.get("usage", 0), e.get("interface_number", -1)
            )
            if verdict or path in seen:
                continue
            seen.add(path)
            keyboards.append(KeyboardInfo(path, pid, e.get("product_string") or ""))
        return Discovery(tuple(keyboards), tuple(others))

    def _check_path(self, keyboard: KeyboardInfo) -> None:
        """Only a path a fresh enumeration lists as the vendor collection of a supported keyboard is opened."""
        entries = _wrap(self.backend.enumerate, "cannot list USB devices")
        entry = next((e for e in entries if e.get("path") == keyboard.path), None)
        if entry is None:
            raise NoKeyboard(f"{keyboard.name} is no longer connected")
        verdict = open_verdict(
            entry.get("vendor_id", 0),
            entry.get("product_id", 0),
            entry.get("usage_page", 0),
            entry.get("usage", 0),
            entry.get("interface_number", -1),
        )
        if verdict:
            raise NoKeyboard(f"refusing to open {keyboard.name}: {verdict} (not the vendor collection)")

    def connect(self, keyboard: KeyboardInfo) -> HidSession:
        """Open the keyboard and read its device info (NoKeyboard when it cannot be opened)."""
        with lock:
            self._check_path(keyboard)
            dev = _wrap(lambda: self.backend.open(keyboard.path), f"cannot open {keyboard.name}")
            transport = Transport(dev, **self.timing)
            try:
                answer = _wrap(lambda: transport.request(CMD_DEVICE_INFO), "transfer failed")
                info = decode_device_info(answer.data)
            except Exception:
                try:
                    dev.close()
                except OSError:
                    pass
                raise
            transport.model_known = info.known
            return HidSession(keyboard, dev, transport, info)
