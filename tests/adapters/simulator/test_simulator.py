"""The simulated keyboard: answers the allowed frames like the real one is described to, and refuses anything else."""

import pytest

from realforce_keyboard.adapters.simulator import (
    SimulatedBus,
    SimulatedKeyboard,
    SimulatedVendorWatch,
    scenario_name,
    shared_bus,
    shared_watch,
)
from realforce_keyboard.domain import protocol as p


def vendor_path(bus: SimulatedBus) -> bytes:
    return next(e["path"] for e in bus.enumerate() if e["usage_page"] == 0xFF00)


def exchange(handle, cmd, payload=()):
    assert handle.write(p.request(cmd, payload)) == 65
    return p.parse_answer(handle.read(64, 10))


def test_enumerate_lists_three_interfaces_and_opens_nothing():
    kb = SimulatedKeyboard()
    bus = SimulatedBus(kb)
    entries = bus.enumerate()
    assert [(e["interface_number"], e["usage_page"], e["usage"]) for e in entries] == [
        (0, 0x0001, 0x06),
        (1, 0x000C, 0x01),
        (2, 0xFF00, 0x01),
    ]
    assert all(e["vendor_id"] == 0x0853 and e["product_id"] == 0x0140 for e in entries)
    assert kb.opened == 0 and not kb.sent


def test_the_reads():
    kb = SimulatedKeyboard(apc=2, key_lock=True, swap=False, model=b"AGAZ07  ", firmware=(1, 4, 0, 0))
    h = SimulatedBus(kb).open(vendor_path(SimulatedBus(kb)))
    info = exchange(h, p.CMD_DEVICE_INFO)
    assert bytes(info.data[:8]) == b"AGAZ07  " and info.data[8:12] == (1, 4, 0, 0)
    assert exchange(h, p.CMD_GET_APC).data == (2,)
    assert exchange(h, p.CMD_GET_KEY_LOCK).data == (1,)
    assert exchange(h, p.CMD_GET_SWAP).data == (0,)
    assert kb.opened == 1


def test_writes_apply_and_saves_keep_until_unplugged():
    kb = SimulatedKeyboard(apc=1)
    h = SimulatedBus(kb).open(kb.vendor_path)
    assert exchange(h, p.CMD_SET_APC, [0]).ok
    assert exchange(h, p.CMD_SET_KEY_LOCK, [1]).ok
    assert kb.applied == {"apc": 0, "key_lock": True, "swap": False}
    kb.unplug()
    assert kb.applied == {"apc": 1, "key_lock": False, "swap": False}  # back to the saved settings
    kb.plug()
    h = SimulatedBus(kb).open(kb.vendor_path)
    exchange(h, p.CMD_SET_SWAP, [1])
    assert exchange(h, p.CMD_SAVE).ok and kb.saves == 1
    kb.unplug()
    kb.plug()
    assert kb.applied["swap"] is True


def test_an_unplugged_keyboard_fails_every_transfer():
    kb = SimulatedKeyboard()
    bus = SimulatedBus(kb)
    h = bus.open(kb.vendor_path)
    kb.unplug()
    assert bus.enumerate() == []
    with pytest.raises(OSError):
        h.write(p.request(p.CMD_GET_APC))
    with pytest.raises(OSError):
        h.read(64, 1)
    with pytest.raises(OSError):
        bus.open(kb.vendor_path)


def test_any_refused_frame_raises():
    kb = SimulatedKeyboard()
    h = SimulatedBus(kb).open(kb.vendor_path)
    for bad in (p.request(0x03), p.request(0xE0), p.request(p.CMD_SET_APC, [3]), [0] * 64):
        with pytest.raises(OSError, match="gate"):
            h.write(bad)
    assert kb.refused == 4 and not kb.sent


def test_writes_to_an_unknown_model_raise():
    kb = SimulatedKeyboard(model=b"XXXX0000")
    h = SimulatedBus(kb).open(kb.vendor_path)
    assert exchange(h, p.CMD_GET_APC).ok
    with pytest.raises(OSError, match="gate"):
        h.write(p.request(p.CMD_SET_APC, [0]))


def test_the_other_interfaces_may_not_be_opened():
    kb = SimulatedKeyboard()
    bus = SimulatedBus(kb)
    for e in bus.enumerate():
        if e["usage_page"] != 0xFF00:
            with pytest.raises(OSError, match="never"):
                bus.open(e["path"])
    with pytest.raises(OSError):
        bus.open(b"nothing")


def test_other_topre_devices_are_listed_but_not_opened():
    bus = SimulatedBus(others=[(0x0148, "REALFORCE 108US")])
    entries = bus.enumerate()
    assert [e["product_id"] for e in entries] == [0x0148]
    with pytest.raises(OSError):
        bus.open(entries[0]["path"])


def test_faults():
    kb = SimulatedKeyboard()
    h = SimulatedBus(kb).open(kb.vendor_path)
    kb.statuses[p.CMD_SET_APC] = 0x01
    assert not exchange(h, p.CMD_SET_APC, [0]).ok and kb.applied["apc"] == 1
    kb.statuses.clear()
    kb.silent.add(p.CMD_GET_APC)
    h.write(p.request(p.CMD_GET_APC))
    assert h.read(64, 1) == []
    kb.silent.clear()
    kb.ignore_writes.add(p.CMD_SET_APC)
    assert exchange(h, p.CMD_SET_APC, [2]).ok and kb.applied["apc"] == 1
    kb.ignore_writes.clear()
    kb.chatter = 2
    h.write(p.request(p.CMD_GET_APC))
    assert p.parse_answer(h.read(64, 1)).command != p.CMD_GET_APC
    assert p.parse_answer(h.read(64, 1)).command != p.CMD_GET_APC
    assert p.parse_answer(h.read(64, 1)).data == (1,)
    kb.chatter = 0
    kb.answer_values[p.CMD_GET_KEY_LOCK] = 7
    assert exchange(h, p.CMD_GET_KEY_LOCK).data == (7,)


def test_the_keyboards_own_keys():
    kb = SimulatedKeyboard(apc=1)
    kb.press_apc_key()
    assert kb.applied["apc"] == 2
    kb.press_apc_key()
    assert kb.applied["apc"] == 3  # per-key mode
    kb.press_apc_key()
    assert kb.applied["apc"] == 0
    kb.press_fn("F12")
    kb.press_fn("F11")
    assert kb.applied["key_lock"] and kb.applied["swap"]


def test_close_and_counts():
    kb = SimulatedKeyboard()
    h = SimulatedBus(kb).open(kb.vendor_path)
    h.close()
    assert kb.closed == 1
    with pytest.raises(OSError):
        h.write(p.request(p.CMD_GET_APC))


def test_the_vendor_watch_and_scenarios():
    w = SimulatedVendorWatch()
    assert w.running() is None
    w.name = "REALFORCE CONNECT.exe"
    assert w.running() == "REALFORCE CONNECT.exe"
    assert scenario_name("multi") == "multi" and scenario_name("x") == "1"
    assert shared_bus("1") is shared_bus("1")
    assert shared_bus("perkey").keyboards[0].applied["apc"] == 3
    assert shared_bus("unknown-model").keyboards[0].model == b"ZZZZ0000"
    assert len(shared_bus("multi").keyboards) == 2
    assert shared_watch("vendor-app").running() == "REALFORCE CONNECT.exe"
    assert shared_watch("1").running() is None
