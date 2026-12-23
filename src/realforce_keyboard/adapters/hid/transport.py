"""The wire: one request and its answer over an open handle of the vendor collection.

Every frame goes through `Transport.send`, which asks the domain's write gate first (writes need a known model
code, set by the session after the device info). Before each request, reports still queued (late answers) are
drained; an input report counts only when it answers the request's command. A refusal (status other than 0x00) is
a `BadAnswer`; no answer in time is `NoAnswer`. Reads are tried three times; writes once (the application reads the
value back before anything is written again). One request at a time for the whole process.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Sequence
from typing import Any

from ...domain.errors import BadAnswer, NoAnswer, Refused
from ...domain.gate import frame_verdict
from ...domain.protocol import CMD_DEVICE_INFO, CMD_SAVE, FRAME_SIZE, Answer, command_name, parse_answer, request

lock = threading.RLock()
DRAIN_LIMIT = 64
LONG_COMMANDS = frozenset({CMD_DEVICE_INFO, CMD_SAVE})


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
