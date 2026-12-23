"""The wire: one request at a time, every frame through the gate, the answer matched to the request."""

import pytest

from realforce_keyboard.adapters.hid.transport import Transport
from realforce_keyboard.adapters.simulator import SimulatedBus, SimulatedKeyboard
from realforce_keyboard.domain import protocol as p
from realforce_keyboard.domain.errors import BadAnswer, NoAnswer, Refused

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
