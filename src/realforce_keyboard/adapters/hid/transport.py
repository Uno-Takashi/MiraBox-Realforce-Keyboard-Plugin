"""The wire: one request and its answer over an open handle of the vendor collection.

Every frame goes through `Transport.send`, which asks the domain's write gate first (writes need a known model
code, set by the session after the device info). Before each request, reports still queued (late answers) are
drained; an input report counts only when it answers the request's command. A refusal (status other than 0x00) is
a `BadAnswer`; no answer in time is `NoAnswer`. Reads are tried three times; writes once (the application reads the
value back before anything is written again). One request at a time for the whole process.

Saves (0x04, a flash write) pass `save_guard` here too, the one choke point every frame passes: at most one per
SAVE_INTERVAL for the whole process, recorded before the frame is sent (a lost or refused answer still counts), and
shared with the user's other processes (the plugin and the command line) through a file holding the wall-clock time
of the last save, in a per-user folder (`SaveGuard.path`), written atomically under a lock file. It fails closed
(see `SaveGuard`).
"""

from __future__ import annotations

import math
import os
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from ...domain.errors import BadAnswer, NoAnswer, Refused, TooSoon
from ...domain.gate import SAVE_INTERVAL, frame_verdict, save_seconds_left, save_verdict
from ...domain.protocol import CMD_DEVICE_INFO, CMD_SAVE, FRAME_SIZE, Answer, command_name, parse_answer, request

lock = threading.RLock()
DRAIN_LIMIT = 64
LONG_COMMANDS = frozenset({CMD_DEVICE_INFO, CMD_SAVE})
STATE_DIR_ENV = "REALFORCE_KEYBOARD_STATE_DIR"
SAVE_FILE = "realforce-keyboard-last-save"


class SaveGuard:
    """The save limit of this process and of the user's other processes (see the module docstring).

    It fails closed. A record that cannot be read refuses the save; a record that holds no time (a damaged file)
    counts from when it was written (its modification time), so it blocks for SAVE_INTERVAL; a save time that
    cannot be written refuses the save. A record from the future (the clock went back) restarts the interval from
    now: it blocks for SAVE_INTERVAL once. The record is written atomically (a temporary file and a rename) under a
    lock file, so a plugin press and a command-line save at the same instant cannot both pass. The record lives in a
    folder of the user's own: REALFORCE_KEYBOARD_STATE_DIR, else %TEMP% on Windows (per user), else
    $XDG_RUNTIME_DIR or ~/.cache, in a "realforce-keyboard" folder.
    """

    lock_timeout = 10.0  # seconds to wait for the lock file (Windows' msvcrt.locking gives up after about 10 s too)

    def __init__(self, clock: Callable[[], float] = time.time):
        self.clock = clock
        self._last: float | None = None

    def path(self, platform: str | None = None) -> Path:
        override = os.environ.get(STATE_DIR_ENV)
        if override:
            return Path(override) / SAVE_FILE
        if (platform or sys.platform) == "win32":
            return Path(tempfile.gettempdir()) / SAVE_FILE
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        base = Path(runtime) if runtime else Path.home() / ".cache"
        return base / "realforce-keyboard" / SAVE_FILE

    def _recorded(self, path: Path) -> float | None:
        """The time of the last save in the record (None when there is none). Refused when it cannot be read."""
        try:
            text = path.read_text(encoding="utf-8")
        except (FileNotFoundError, NotADirectoryError):
            return None
        except UnicodeDecodeError:  # not UTF-8 (UTF-16 from PowerShell 5.1, stale data): damaged
            text = ""
        except OSError as e:
            raise Refused(f"cannot read the last-save record {path}: {e}; refusing to save") from e
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if math.isfinite(value):
            return value
        try:  # damaged: count from when it was written
            return path.stat().st_mtime
        except OSError as e:
            raise Refused(f"cannot read the last-save record {path}: {e}; refusing to save") from e

    @staticmethod
    def _write(path: Path, value: float) -> None:
        """Write the record atomically: a temporary file in the same folder, then a rename."""
        temporary = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        try:
            temporary.write_text(str(value), encoding="utf-8")
            os.replace(temporary, path)
        except OSError as e:
            try:
                temporary.unlink()
            except OSError:
                pass
            raise Refused(f"cannot record the save time in {path}: {e}; refusing to save") from e

    @contextmanager
    def _locked(self, path: Path) -> Iterator[None]:
        """An exclusive lock on the record's lock file, between processes and threads (Refused if it fails)."""
        lock_path = path.with_name(path.name + ".lock")
        try:
            handle = open(lock_path, "a+b")  # closed in the finally below
        except OSError as e:
            raise Refused(f"cannot record the save time: cannot open {lock_path}: {e}; refusing to save") from e
        try:
            try:
                if sys.platform == "win32":  # pragma: no cover - Windows only (CI runs the tests there)
                    import msvcrt

                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
                else:
                    import fcntl

                    deadline = time.monotonic() + self.lock_timeout
                    while True:  # never wait forever: the caller holds transport.lock
                        try:
                            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                            break
                        except BlockingIOError:
                            if time.monotonic() >= deadline:
                                raise
                            time.sleep(0.05)
            except OSError as e:
                raise Refused(f"cannot lock the last-save record {lock_path}: {e}; refusing to save") from e
            yield
        finally:
            if sys.platform == "win32":  # pragma: no cover - Windows only
                import msvcrt

                try:
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            handle.close()  # releases flock on POSIX

    def admit(self) -> None:
        """Allow one save now and record it before it is sent (TooSoon within SAVE_INTERVAL of the last one)."""
        path = self.path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise Refused(f"cannot record the save time in {path}: {e}; refusing to save") from e
        with self._locked(path):
            now = self.clock()
            times = [t for t in (self._last, self._recorded(path)) if t is not None]
            last = max(times) if times else None
            if last is not None and last > now:  # the clock went back: restart the interval from now, once
                self._write(path, now)
                self._last = now
                raise TooSoon(
                    f"the last save is recorded in the future (the clock went back): wait {SAVE_INTERVAL:.0f} s",
                    SAVE_INTERVAL,
                )
            left = save_seconds_left(now, last)
            if left > 0:
                raise TooSoon(save_verdict(now, last) or "too soon", left)
            self._write(path, now)
            self._last = now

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
