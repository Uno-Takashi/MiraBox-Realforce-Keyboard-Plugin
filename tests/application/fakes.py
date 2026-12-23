"""In-memory fakes of the application's ports: a keyboard behind a gateway, the vendor watch, a scheduler, a manual
task runner and a clock."""

from __future__ import annotations

from collections.abc import Callable

from realforce_keyboard.domain.devices import Discovery, KeyboardInfo
from realforce_keyboard.domain.errors import BadAnswer, NoAnswer, NoKeyboard, Refused
from realforce_keyboard.domain.protocol import CMD_SET_APC, CMD_SET_KEY_LOCK, CMD_SET_SWAP
from realforce_keyboard.domain.settings import Apc, DeviceInfo, KeyboardState
from realforce_keyboard.domain.writes import Write

INFO = DeviceInfo("AGAZ07", (1, 0, 0, 0))
KEYBOARD = KeyboardInfo(b"path-1", 0x0140, "REALFORCE 112JP")


class FakeKeyboard:
    """The keyboard's applied and saved settings, and faults to inject."""

    def __init__(self, apc: int = 1, key_lock: bool = False, swap: bool = False, info: DeviceInfo = INFO):
        self.apc, self.key_lock, self.swap = apc, key_lock, swap
        self.saved = (apc, key_lock, swap)
        self.info = info
        self.plugged = True
        self.writes: list[tuple[int, tuple[int, ...]]] = []
        self.saves = 0
        self.reads = 0
        self.fail_reads: list[Exception] = []  # raised by the next reads, in order
        self.fail_writes: list[Exception] = []
        self.fail_save: list[Exception] = []
        self.fail_connect: list[Exception] = []
        self.ignore_writes = False  # acknowledged but not applied
        self.lose_answer = False  # applied, but the answer is lost (NoAnswer)

    def state(self) -> KeyboardState:
        return KeyboardState(Apc(self.apc), self.key_lock, self.swap)

    def unplug(self) -> None:
        self.plugged = False
        self.apc, self.key_lock, self.swap = self.saved

    def plug(self) -> None:
        self.plugged = True


class FakeSession:
    def __init__(self, kb: FakeKeyboard):
        self.kb = kb
        self.info = kb.info
        self.closed = False

    def _check(self) -> None:
        if not self.kb.plugged or self.closed:
            raise NoKeyboard("unplugged")

    def read_state(self) -> KeyboardState:
        self._check()
        self.kb.reads += 1
        if self.kb.fail_reads:
            raise self.kb.fail_reads.pop(0)
        return self.kb.state()

    def write(self, write: Write) -> None:
        self._check()
        if not self.info.known:
            raise Refused("model")
        if self.kb.fail_writes:
            raise self.kb.fail_writes.pop(0)
        self.kb.writes.append((write.command, write.payload))
        if not self.kb.ignore_writes:
            value = write.payload[0]
            if write.command == CMD_SET_APC:
                self.kb.apc = value
            elif write.command == CMD_SET_KEY_LOCK:
                self.kb.key_lock = bool(value)
            elif write.command == CMD_SET_SWAP:
                self.kb.swap = bool(value)
        if self.kb.lose_answer:
            raise NoAnswer("lost")

    def save(self) -> None:
        self._check()
        if not self.info.known:
            raise Refused("model")
        if self.kb.fail_save:
            raise self.kb.fail_save.pop(0)
        self.kb.saves += 1
        self.kb.saved = (self.kb.apc, self.kb.key_lock, self.kb.swap)

    def close(self) -> None:
        self.closed = True


class FakeGateway:
    def __init__(self, *keyboards: FakeKeyboard, others: tuple[str, ...] = ()):
        self.keyboards = list(keyboards)
        self.others = others
        self.sessions: list[FakeSession] = []
        self.discoveries = 0
        self.fail_discover: list[Exception] = []

    def info(self, i: int = 0) -> KeyboardInfo:
        return KeyboardInfo(f"path-{i + 1}".encode(), 0x0140, "REALFORCE 112JP")

    def discover(self) -> Discovery:
        self.discoveries += 1
        if self.fail_discover:
            raise self.fail_discover.pop(0)
        found = tuple(self.info(i) for i, kb in enumerate(self.keyboards) if kb.plugged)
        return Discovery(found, self.others)

    def connect(self, keyboard: KeyboardInfo) -> FakeSession:
        i = int(keyboard.path.decode().split("-")[1]) - 1
        kb = self.keyboards[i]
        if kb.fail_connect:
            raise kb.fail_connect.pop(0)
        if not kb.plugged:
            raise NoKeyboard("unplugged")
        session = FakeSession(kb)
        self.sessions.append(session)
        return session


class FakeWatch:
    def __init__(self, name: str | None = None):
        self.name = name
        self.calls = 0

    def running(self) -> str | None:
        self.calls += 1
        return self.name


class FakeScheduler:
    def __init__(self):
        self.intervals: dict[str, tuple[float, Callable[[], None]]] = {}

    def set_interval(self, key: str, delay_ms: float, callback: Callable[[], None]) -> None:
        self.intervals[key] = (delay_ms, callback)

    def clear_interval(self, key: str) -> None:
        self.intervals.pop(key, None)

    def fire(self, key_part: str) -> None:
        for key, (_, callback) in list(self.intervals.items()):
            if key_part in key:
                callback()


class ManualRunner:
    """Collects background jobs; `run_all()` runs them (and the ones they start) on the test's thread."""

    def __init__(self):
        self.jobs: list[Callable[[], None]] = []

    def __call__(self, job: Callable[[], None]) -> None:
        self.jobs.append(job)

    def run_all(self) -> None:
        while self.jobs:
            self.jobs.pop(0)()


class FakeClock:
    def __init__(self, now: float = 1000.0):
        self.now = now
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds

    def advance(self, seconds: float) -> None:
        self.now += seconds


class Log:
    def __init__(self):
        self.lines: list[tuple[str, str]] = []

    def info(self, m: str) -> None:
        self.lines.append(("info", m))

    def warning(self, m: str) -> None:
        self.lines.append(("warning", m))

    def error(self, m: str) -> None:
        self.lines.append(("error", m))


__all__ = [
    "INFO",
    "KEYBOARD",
    "BadAnswer",
    "FakeClock",
    "FakeGateway",
    "FakeKeyboard",
    "FakeScheduler",
    "FakeSession",
    "FakeWatch",
    "Log",
    "ManualRunner",
    "NoAnswer",
]
