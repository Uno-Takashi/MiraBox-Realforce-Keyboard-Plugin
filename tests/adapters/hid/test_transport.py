"""The wire: one request at a time, every frame through the gate, the answer matched to the request."""

import sys

import pytest

from realforce_keyboard.adapters.hid.transport import Transport
from realforce_keyboard.adapters.simulator import SimulatedBus, SimulatedKeyboard
from realforce_keyboard.domain import protocol as p
from realforce_keyboard.domain.errors import BadAnswer, NoAnswer, Refused  # noqa: F401

FAST = {"timeout": 0.02, "long_timeout": 0.04, "read_timeout_ms": 1}


def transport(kb: SimulatedKeyboard, model_known: bool = True) -> Transport:
    t = Transport(SimulatedBus(kb).open(kb.vendor_path), **FAST)
    t.model_known = model_known
    return t


def test_a_read_returns_the_answer():
    kb = SimulatedKeyboard(apc=2)
    assert transport(kb).request(p.CMD_GET_APC).data == (2,)
    assert kb.sent == [p.request(p.CMD_GET_APC)]


def test_answers_meant_for_another_request_are_skipped():
    kb = SimulatedKeyboard(apc=0)
    kb.chatter = 3
    assert transport(kb).request(p.CMD_GET_APC).data == (0,)


def test_queued_reports_are_drained_first():
    kb = SimulatedKeyboard(apc=0)
    t = transport(kb)
    kb.queue.append(p.request(0x00)[1:])  # leftovers
    kb.queue.append([0x55, 0x55, p.CMD_GET_APC, 0, 0, 1, 2] + [0] * 57)  # a stale answer to an older request
    assert t.request(p.CMD_GET_APC).data == (0,)


def test_the_gate_is_asked_before_anything_is_written():
    kb = SimulatedKeyboard()
    t = transport(kb, model_known=False)
    with pytest.raises(Refused, match="model"):
        t.request(p.CMD_SET_APC, [0])
    with pytest.raises(Refused, match="never sent"):
        t.request(0x03)
    assert not kb.sent and kb.refused == 0  # refused before reaching the device


def test_a_refusal_is_a_bad_answer():
    kb = SimulatedKeyboard()
    kb.statuses[p.CMD_SET_KEY_LOCK] = 0x02
    with pytest.raises(BadAnswer, match="0x02"):
        transport(kb).request(p.CMD_SET_KEY_LOCK, [1], tries=1)


def test_reads_are_tried_three_times():
    kb = SimulatedKeyboard()
    kb.silent.add(p.CMD_GET_SWAP)
    with pytest.raises(NoAnswer):
        transport(kb).request(p.CMD_GET_SWAP)
    assert len(kb.sent) == 3


def test_writes_are_sent_once():
    kb = SimulatedKeyboard()
    kb.silent.add(p.CMD_SET_SWAP)
    with pytest.raises(NoAnswer):
        transport(kb).request(p.CMD_SET_SWAP, [1], tries=1)
    assert len(kb.sent) == 1


def test_a_failed_write_is_an_os_error():
    class Broken:
        def write(self, data):
            return -1

        def read(self, size, timeout):
            return []

    t = Transport(Broken(), **FAST)
    with pytest.raises(OSError):
        t.request(p.CMD_GET_APC)


def test_the_long_timeout():
    t = Transport(None, timeout=0.3, long_timeout=1.5)
    assert t.timeout_for(p.CMD_SAVE) == 1.5 and t.timeout_for(p.CMD_DEVICE_INFO) == 1.5
    assert t.timeout_for(p.CMD_GET_APC) == 0.3


def test_saves_are_limited_for_the_whole_process(tmp_path):
    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import TooSoon

    kb = SimulatedKeyboard()
    first = transport(kb)
    first.request(p.CMD_SAVE, tries=1)
    second = transport(SimulatedKeyboard())  # another handle in the same process
    with pytest.raises(TooSoon):
        second.request(p.CMD_SAVE, tries=1)
    assert kb.saves == 1
    assert float((tmp_path / "state" / t.SAVE_FILE).read_text()) > 0  # shared with the command line


def test_a_lost_save_answer_still_counts(tmp_path):
    from realforce_keyboard.domain.errors import TooSoon

    kb = SimulatedKeyboard()
    kb.silent.add(p.CMD_SAVE)
    with pytest.raises(NoAnswer):
        transport(kb).request(p.CMD_SAVE, tries=1)
    with pytest.raises(TooSoon):
        transport(kb).request(p.CMD_SAVE, tries=1)
    assert len([f for f in kb.sent if f[3] == p.CMD_SAVE]) == 1


def test_the_save_limit_comes_from_the_file_of_another_process(tmp_path):
    import time

    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import TooSoon

    (tmp_path / "state").mkdir()
    (tmp_path / "state" / t.SAVE_FILE).write_text(str(time.time()))
    with pytest.raises(TooSoon):
        transport(SimulatedKeyboard()).request(p.CMD_SAVE, tries=1)
    (tmp_path / "state" / t.SAVE_FILE).write_text("0")
    transport(SimulatedKeyboard()).request(p.CMD_SAVE, tries=1)


@pytest.mark.parametrize("content", ["not a number", "nan", "inf", ""])
def test_a_damaged_save_record_blocks_ten_seconds_from_when_it_was_written(tmp_path, content):
    import os
    import time

    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import TooSoon

    record = tmp_path / "state" / t.SAVE_FILE
    record.parent.mkdir()
    record.write_text(content)
    kb = SimulatedKeyboard()
    with pytest.raises(TooSoon):  # written just now: fail closed for 10 s
        transport(kb).request(p.CMD_SAVE, tries=1)
    assert not kb.sent
    old = time.time() - 20
    os.utime(record, (old, old))
    transport(kb).request(p.CMD_SAVE, tries=1)  # 20 s later: allowed, and the record is a time again
    assert float(record.read_text()) > old and kb.saves == 1


def test_an_unreadable_save_record_refuses_the_save(tmp_path, monkeypatch):
    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import Refused

    record = tmp_path / "state" / t.SAVE_FILE
    record.parent.mkdir()
    record.write_text("1")
    real = t.Path.read_text

    def denied(self, *args, **kwargs):
        if self == record:
            raise PermissionError("denied")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(t.Path, "read_text", denied)
    kb = SimulatedKeyboard()
    with pytest.raises(Refused, match="last-save record"):
        transport(kb).request(p.CMD_SAVE, tries=1)
    assert not kb.sent


def test_a_save_that_cannot_be_recorded_is_not_sent(tmp_path, monkeypatch):
    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import Refused

    (tmp_path / "blocker").write_text("a file where the folder should be")
    monkeypatch.setenv(t.STATE_DIR_ENV, str(tmp_path / "blocker"))
    kb = SimulatedKeyboard()
    with pytest.raises(Refused, match="cannot record"):
        transport(kb).request(p.CMD_SAVE, tries=1)
    assert not kb.sent


def test_a_save_record_from_the_future_blocks_ten_seconds_at_most(tmp_path):
    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import TooSoon
    from realforce_keyboard.domain.gate import SAVE_INTERVAL

    now = [1_000_000.0]
    guard = t.SaveGuard(clock=lambda: now[0])
    record = tmp_path / "state" / t.SAVE_FILE
    record.parent.mkdir()
    record.write_text(str(now[0] + 3600))  # the clock went back an hour
    with pytest.raises(TooSoon) as e:
        guard.admit()
    assert e.value.seconds_left == SAVE_INTERVAL
    assert float(record.read_text()) == now[0]  # the interval restarts from now
    now[0] += SAVE_INTERVAL
    guard.admit()  # 10 s later, not an hour later


def test_a_record_that_cannot_be_replaced_refuses_and_leaves_the_old_one(tmp_path, monkeypatch):
    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import Refused

    record = tmp_path / "state" / t.SAVE_FILE
    record.parent.mkdir()
    record.write_text("0")

    def denied(src, dst):
        raise PermissionError("in use")

    monkeypatch.setattr(t.os, "replace", denied)
    kb = SimulatedKeyboard()
    with pytest.raises(Refused, match="cannot record"):
        transport(kb).request(p.CMD_SAVE, tries=1)
    assert record.read_text() == "0"  # the old record is untouched
    assert [x.name for x in record.parent.iterdir() if x.name.endswith(".tmp")] == []
    assert not kb.sent


def test_a_record_that_is_not_utf8_counts_as_damaged(tmp_path):
    import os
    import time

    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import TooSoon

    record = tmp_path / "state" / t.SAVE_FILE
    record.parent.mkdir()
    record.write_bytes(b"\xff\xfe1\x00")  # UTF-16 from PowerShell 5.1: "0" > file
    kb = SimulatedKeyboard()
    with pytest.raises(TooSoon):
        transport(kb).request(p.CMD_SAVE, tries=1)
    old = time.time() - 20
    os.utime(record, (old, old))
    transport(kb).request(p.CMD_SAVE, tries=1)
    assert kb.saves == 1


@pytest.mark.skipif(sys.platform == "win32", reason="flock: POSIX only (msvcrt.locking gives up after 10 s itself)")
def test_a_lock_held_too_long_refuses_instead_of_waiting_forever(tmp_path, monkeypatch):
    import fcntl

    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import Refused

    folder = tmp_path / "state"
    folder.mkdir()
    holder = open(folder / (t.SAVE_FILE + ".lock"), "a+b")  # another process holds the lock
    fcntl.flock(holder.fileno(), fcntl.LOCK_EX)
    monkeypatch.setattr(t.SaveGuard, "lock_timeout", 0.2)
    kb = SimulatedKeyboard()
    try:
        with pytest.raises(Refused, match="cannot lock"):
            transport(kb).request(p.CMD_SAVE, tries=1)
    finally:
        holder.close()
    assert not kb.sent


def test_two_processes_saving_at_once_admit_one(tmp_path, monkeypatch):
    import threading
    import time

    from realforce_keyboard.adapters.hid import transport as t
    from realforce_keyboard.domain.errors import TooSoon

    real = t.SaveGuard._recorded

    def slow(self, path):
        value = real(self, path)
        time.sleep(0.05)  # a slow read: without a lock every guard sees no record
        return value

    monkeypatch.setattr(t.SaveGuard, "_recorded", slow)
    admitted, refused = [], []
    barrier = threading.Barrier(4)

    def save():
        barrier.wait()
        try:
            t.SaveGuard().admit()  # a guard each: like separate processes
            admitted.append(1)
        except TooSoon:
            refused.append(1)

    threads = [threading.Thread(target=save) for _ in range(4)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert len(admitted) == 1 and len(refused) == 3


def test_the_save_record_lives_in_a_per_user_folder(monkeypatch, tmp_path):
    from realforce_keyboard.adapters.hid import transport as t

    monkeypatch.delenv(t.STATE_DIR_ENV)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    assert t.save_guard.path(platform="linux") == tmp_path / "run" / "realforce-keyboard" / t.SAVE_FILE
    monkeypatch.delenv("XDG_RUNTIME_DIR")
    monkeypatch.setattr(t.Path, "home", classmethod(lambda cls: tmp_path / "home"))  # HOME or USERPROFILE
    assert t.save_guard.path(platform="darwin") == tmp_path / "home" / ".cache" / "realforce-keyboard" / t.SAVE_FILE
    assert t.save_guard.path(platform="win32").name == t.SAVE_FILE
