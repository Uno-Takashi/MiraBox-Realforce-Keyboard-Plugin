"""The wire: one request and its answer over an open handle of the vendor collection.

Every frame goes through `Transport.send`, which asks the domain's write gate first (writes need a known model
code, set by the session after the device info). Before each request, reports still queued (late answers) are
drained; an input report counts only when it answers the request's command. A refusal (status other than 0x00) is
a `BadAnswer`; no answer in time is `NoAnswer`. Reads are tried three times; writes once (the application reads the
value back before anything is written again). One request at a time for the whole process.

Saves (0x04, a flash write) pass `save_guard` here too, the one choke point every frame passes: at most one per
SAVE_INTERVAL for the whole process, recorded before the frame is sent (a lost or refused answer still counts), and
shared with other processes (the plugin and the command line) through a file holding the wall-clock time of the
last save (REALFORCE_KEYBOARD_STATE_DIR, default the temporary folder).
"""

from __future__ import annotations

import os
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from ...domain.errors import BadAnswer, NoAnswer, Refused, TooSoon
from ...domain.gate import frame_verdict, save_seconds_left, save_verdict
from ...domain.protocol import CMD_DEVICE_INFO, CMD_SAVE, FRAME_SIZE, Answer, command_name, parse_answer, request

lock = threading.RLock()
DRAIN_LIMIT = 64
LONG_COMMANDS = frozenset({CMD_DEVICE_INFO, CMD_SAVE})
STATE_DIR_ENV = "REALFORCE_KEYBOARD_STATE_DIR"
SAVE_FILE = "realforce-keyboard-last-save"


class SaveGuard:
    """The save limit of this process and of the others on this machine (see the module docstring)."""

    def __init__(self, clock: Callable[[], float] = time.time):
        self.clock = clock
        self._last: float | None = None

    def path(self) -> Path:
        return Path(os.environ.get(STATE_DIR_ENV) or tempfile.gettempdir()) / SAVE_FILE

    def last(self) -> float | None:
        """The latest save known here or in the shared file."""
        times = [self._last] if self._last is not None else []
        try:
            times.append(float(self.path().read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        return max(times) if times else None

    def admit(self) -> None:
        """Allow one save now and record it (TooSoon within SAVE_INTERVAL of the last one)."""
        now = self.clock()
        last = self.last()
        left = save_seconds_left(now, last)
        if left > 0:
            raise TooSoon(save_verdict(now, last) or "too soon", left)
        self._last = now
        try:
            path = self.path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(now), encoding="utf-8")
        except OSError:  # the limit still holds for this process
            pass

    def forget(self) -> None:
        """Forget this process's last save (tests; a new process starts so)."""
        self._last = None


save_guard = SaveGuard()


class Transport:
    def __init__(self, dev: Any, timeout: float = 0.3, long_timeout: float = 1.5, read_timeout_ms: float = 20):
        self.dev = dev
        self.timeout = timeout
        self.long_timeout = long_timeout
        self.read_timeout_ms = max(1, int(read_timeout_ms))  # 0 would block in hidapi
        self.model_known = False

    def timeout_for(self, command: int) -> float:
        return self.long_timeout if command in LONG_COMMANDS else self.timeout

    def send(self, frame: list[int]) -> None:
        reason = frame_verdict(frame, self.model_known)
        if reason:
            raise Refused(reason)
        if frame[3] == CMD_SAVE:
            with lock:
                save_guard.admit()
        if self.dev.write(frame) < 0:
            raise OSError("write failed")

    def drain(self) -> None:
        for _ in range(DRAIN_LIMIT):
            if not self.dev.read(FRAME_SIZE, 1):
                return

    def request(self, command: int, payload: Sequence[int] = (), tries: int = 3) -> Answer:
        """Send one request and return its answer (BadAnswer on a refusal, NoAnswer after `tries` silent tries)."""
        frame = request(command, payload)
        with lock:
            for _ in range(max(1, tries)):
                self.drain()
                self.send(frame)
                deadline = time.monotonic() + self.timeout_for(command)
                while time.monotonic() < deadline:
                    a = parse_answer(self.dev.read(FRAME_SIZE, self.read_timeout_ms))
                    if a is not None and a.answers(command):
                        if not a.ok:
                            raise BadAnswer(f"the keyboard refused 0x{command:02x} (status 0x{a.status:02x})")
                        return a
        raise NoAnswer(f"no answer to 0x{command:02x} ({command_name(command)})")
