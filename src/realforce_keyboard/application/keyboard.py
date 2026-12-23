"""`Keyboard`: one keyboard for library users and the command line, with synchronous calls.

Every call first asks the vendor-software watch (VendorAppRunning while REALFORCE CONNECT runs), opens the keyboard
on first use and keeps it open until `close()`. Changes are read back; an unknown APC code blocks every write. Saves
are limited to one per SAVE_INTERVAL within this object, and the HID transport's save guard (adapters/hid/transport)
holds the same limit for the user's processes, between runs of the command line and the plugin.
"""

from __future__ import annotations

import time

from ..domain.devices import KeyboardInfo
from ..domain.errors import BadAnswer, TooSoon, VendorAppRunning
from ..domain.gate import save_seconds_left, save_verdict
from ..domain.settings import ApcLevel, DeviceInfo, KeyboardState, parse_level
from ..domain.writes import plan_apc, plan_key_lock, plan_swap
from . import use_cases
from .ports import Clock, KeyboardGateway, KeyboardSession, VendorWatch


class Keyboard:
    def __init__(
        self,
        keyboard: KeyboardInfo,
        gateway: KeyboardGateway,
        watch: VendorWatch,
        clock: Clock = time.monotonic,
        last_save: float | None = None,
    ):
        self.keyboard = keyboard
        self.gateway = gateway
        self.watch = watch
        self.clock = clock
        self.last_save = last_save
        self._session: KeyboardSession | None = None

    @property
    def name(self) -> str:
        return self.keyboard.name

    def _open(self) -> KeyboardSession:
        vendor = self.watch.running()
        if vendor:
            self.close()
            raise VendorAppRunning(vendor)
        if self._session is None:
            self._session = self.gateway.connect(self.keyboard)
        return self._session

    @property
    def info(self) -> DeviceInfo:
        return self._open().info

    def read_state(self) -> KeyboardState:
        return self._open().read_state()

    @staticmethod
    def _writable_state(session: KeyboardSession) -> KeyboardState:
        """The state before a write; an APC code that is neither a level nor per-key mode blocks every write."""
        state = session.read_state()
        if not state.apc.known:
            raise BadAnswer(f"unknown APC code {state.apc.code}: no writes until the keyboard reports a known one")
        return state

    def set_apc(self, level: ApcLevel | str) -> KeyboardState:
        target = level if isinstance(level, ApcLevel) else parse_level(level)
        session = self._open()
        return use_cases.apply(session, plan_apc(self._writable_state(session), target))

    def set_key_lock(self, on: bool) -> KeyboardState:
        session = self._open()
        return use_cases.apply(session, plan_key_lock(self._writable_state(session), on))

    def set_swap(self, on: bool) -> KeyboardState:
        session = self._open()
        return use_cases.apply(session, plan_swap(self._writable_state(session), on))

    def save(self) -> None:
        """Save the applied settings to the keyboard (TooSoon within SAVE_INTERVAL of the last save)."""
        now = self.clock()
        reason = save_verdict(now, self.last_save)
        if reason:
            raise TooSoon(reason, save_seconds_left(now, self.last_save))
        session = self._open()
        self._writable_state(session)
        self.last_save = now
        session.save()

    def close(self) -> None:
        if self._session is not None:
            session, self._session = self._session, None
            session.close()

    def __enter__(self) -> Keyboard:
        return self

    def __exit__(self, *exc) -> None:
        self.close()
