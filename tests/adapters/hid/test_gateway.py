"""The HID gateway: discovery (nothing opened), the session (device info first, then reads and writes)."""

import sys
import types

import pytest

from realforce_keyboard.adapters.hid.gateway import HidapiBackend, HidGateway
from realforce_keyboard.adapters.simulator import SimulatedBus, SimulatedKeyboard
from realforce_keyboard.domain import protocol as p
from realforce_keyboard.domain.errors import BadAnswer, NoKeyboard, Refused
from realforce_keyboard.domain.settings import ApcLevel
from realforce_keyboard.domain.writes import plan_apc, plan_key_lock, plan_swap

FAST = {"timeout": 0.02, "long_timeout": 0.04, "read_timeout_ms": 1}


def gateway(*keyboards, others=()) -> HidGateway:
    bus = SimulatedBus(*keyboards, others=list(others))
    bus.timing = FAST
    return HidGateway(bus)


def test_discovery_lists_the_vendor_collection_and_opens_nothing():
    kb = SimulatedKeyboard()
    found = gateway(kb, others=[(0x0148, "REALFORCE 108US")]).discover()
    assert [k.path for k in found.keyboards] == [kb.vendor_path]
    assert found.others == ("REALFORCE 108US",)
    assert kb.opened == 0 and not kb.sent


def test_discovery_finds_nothing():
    found = gateway().discover()
    assert found.keyboards == () and found.others == ()


def test_discovery_drops_duplicate_paths_and_foreign_devices():
    kb = SimulatedKeyboard()
    bus = SimulatedBus(kb)
    entries = bus.enumerate()
    bus.enumerate = lambda: (
        entries + [entries[-1], {"vendor_id": 0x1234, "product_id": 1, "path": b"x"}, {"vendor_id": 0x0853}]
    )
    found = HidGateway(bus).discover()
    assert len(found.keyboards) == 1 and found.others == ()


def test_a_session_reads_the_device_info_then_the_state():
    kb = SimulatedKeyboard(apc=0, key_lock=True, swap=True, model=b"AGAZJ7  ", firmware=(1, 2, 3, 4))
    g = gateway(kb)
    session = g.connect(g.discover().keyboards[0])
    assert session.info.model_code == "AGAZJ7" and session.info.known
    state = session.read_state()
    assert state.apc.level is ApcLevel.MM_1_5 and state.key_lock and state.swap
    assert [f[3] for f in kb.sent] == [p.CMD_DEVICE_INFO, p.CMD_GET_APC, p.CMD_GET_KEY_LOCK, p.CMD_GET_SWAP]
    session.close()
    assert kb.closed == 1


def test_writes_and_save():
    kb = SimulatedKeyboard(apc=1)
    g = gateway(kb)
    session = g.connect(g.discover().keyboards[0])
    state = session.read_state()
    session.write(plan_apc(state, ApcLevel.MM_3_0))
    session.write(plan_key_lock(state, True))
    session.write(plan_swap(state, True))
    session.save()
    assert kb.applied == {"apc": 2, "key_lock": True, "swap": True} and kb.saves == 1


def test_writes_to_an_unknown_model_are_refused_before_sending():
    kb = SimulatedKeyboard(model=b"ZZZZ0000")
    g = gateway(kb)
    session = g.connect(g.discover().keyboards[0])
    assert not session.info.known
    with pytest.raises(Refused):
        session.write(plan_apc(session.read_state(), ApcLevel.MM_1_5))
    with pytest.raises(Refused):
        session.save()
    assert kb.refused == 0 and all(f[3] in (0x02, 0x23, 0x83, 0x85) for f in kb.sent)


def test_an_unplugged_keyboard_is_no_keyboard():
    kb = SimulatedKeyboard()
    g = gateway(kb)
    info = g.discover().keyboards[0]
    session = g.connect(info)
    kb.unplug()
    with pytest.raises(NoKeyboard):
        session.read_state()
    with pytest.raises(NoKeyboard):
        g.connect(info)


def test_a_refused_device_info_closes_the_handle():
    kb = SimulatedKeyboard()
    kb.statuses[p.CMD_DEVICE_INFO] = 0x01
    g = gateway(kb)
    with pytest.raises(BadAnswer):
        g.connect(g.discover().keyboards[0])
    assert kb.closed == 1


def test_an_undecodable_model_code_is_an_unknown_model():
    kb = SimulatedKeyboard(model=bytes([0x01, 0x02, 0x03, 0x04, 0, 0, 0, 0]))
    g = gateway(kb)
    session = g.connect(g.discover().keyboards[0])
    assert not session.info.known
    assert session.read_state().apc.code == 1  # reads still work


def test_connect_opens_only_a_path_discovery_allows():
    from realforce_keyboard.domain.devices import KeyboardInfo

    kb = SimulatedKeyboard()
    g = gateway(kb)
    typing = KeyboardInfo(kb.paths[(0, 0x0001, 0x06)], 0x0140, "REALFORCE 112JP")
    with pytest.raises(NoKeyboard, match="not the vendor collection"):
        g.connect(typing)
    with pytest.raises(NoKeyboard):
        g.connect(KeyboardInfo(b"elsewhere", 0x0140, ""))
    assert kb.opened == 0


def test_an_odd_state_answer_is_a_bad_answer():
    kb = SimulatedKeyboard()
    g = gateway(kb)
    session = g.connect(g.discover().keyboards[0])
    kb.answer_values[p.CMD_GET_SWAP] = 5
    with pytest.raises(BadAnswer):
        session.read_state()
    kb.answer_values.clear()
    kb.empty.add(p.CMD_GET_APC)
    with pytest.raises(BadAnswer):
        session.read_state()


def test_an_enumerate_error_is_no_keyboard():
    class Failing:
        def enumerate(self):
            raise OSError("usb")

    with pytest.raises(NoKeyboard):
        HidGateway(Failing()).discover()


def test_the_hidapi_backend_without_the_library(monkeypatch):
    monkeypatch.setitem(sys.modules, "hid", None)
    with pytest.raises(NoKeyboard, match="hid library"):
        HidapiBackend().enumerate()


def test_the_hidapi_backend_calls(monkeypatch):
    calls = []

    class Device:
        def open_path(self, path):
            calls.append(("open", path))

    fake = types.SimpleNamespace(enumerate=lambda vid, pid: calls.append((vid, pid)) or [], device=Device)
    monkeypatch.setitem(sys.modules, "hid", fake)
    assert HidapiBackend().enumerate() == []
    assert isinstance(HidapiBackend().open(b"p"), Device)
    assert calls == [(0x0853, 0), ("open", b"p")]
