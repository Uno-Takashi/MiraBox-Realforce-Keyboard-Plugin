"""The ports: what the application needs from the outside, as protocols the adapters implement."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from ..domain.devices import Discovery, KeyboardInfo
from ..domain.settings import DeviceInfo, KeyboardState
from ..domain.writes import Write


class KeyboardSession(Protocol):
    """One open keyboard. Every request passes the write gate in the adapter."""

    info: DeviceInfo

    def read_state(self) -> KeyboardState: ...

    def write(self, write: Write) -> None: ...

    def save(self) -> None: ...

    def close(self) -> None: ...


class KeyboardGateway(Protocol):
    def discover(self) -> Discovery:
        """The supported keyboards plugged in (and other Topre devices); nothing is opened or sent."""

    def connect(self, keyboard: KeyboardInfo) -> KeyboardSession:
        """Open the keyboard and read its device info."""


class VendorWatch(Protocol):
    def running(self) -> str | None:
        """The vendor program that runs (REALFORCE CONNECT or one it starts), or None."""


class Scheduler(Protocol):
    def set_interval(self, key: str, delay_ms: float, callback: Callable[[], None]) -> None: ...

    def clear_interval(self, key: str) -> None: ...


class Log(Protocol):
    def info(self, message: str) -> None: ...

    def warning(self, message: str) -> None: ...

    def error(self, message: str) -> None: ...


class NullLog:
    def info(self, message: str) -> None:
        pass

    def warning(self, message: str) -> None:
        pass

    def error(self, message: str) -> None:
        pass


TaskRunner = Callable[[Callable[[], None]], None]  # runs a job off the caller's thread (or later, in tests)
Clock = Callable[[], float]  # monotonic seconds
