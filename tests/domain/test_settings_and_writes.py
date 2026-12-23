"""The settings the keyboard reports, the device info, the model table, the ids and the write plans."""

import pytest

from realforce_keyboard.domain import devices, models, settings, writes
from realforce_keyboard.domain import protocol as p
from realforce_keyboard.domain.errors import BadAnswer, InvalidValue, KeyboardNotFound, NoKeyboard
from realforce_keyboard.domain.settings import Apc, ApcLevel, DeviceInfo, KeyboardState


def test_the_three_levels():
    assert [lv.code for lv in ApcLevel] == [0, 1, 2]
    assert [lv.text for lv in ApcLevel] == ["1.5", "2.2", "3.0"]
    assert ApcLevel.from_code(1) is ApcLevel.MM_2_2
    assert ApcLevel.from_code(3) is None
    assert ApcLevel.MM_2_2.index == 1


@pytest.mark.parametrize(
    ("text", "level"), [("1.5", ApcLevel.MM_1_5), ("2.2", ApcLevel.MM_2_2), (" 3.0 ", ApcLevel.MM_3_0)]
)
def test_levels_from_text(text, level):
    assert settings.parse_level(text) is level


@pytest.mark.parametrize("text", ["", "3", "0.8", None, "step"])
def test_other_text_is_not_a_level(text):
    with pytest.raises(InvalidValue):
        settings.parse_level(text)


def test_apc_codes():
    assert Apc(0).level is ApcLevel.MM_1_5 and Apc(0).known and not Apc(0).per_key
    assert Apc(3).per_key and Apc(3).level is None and Apc(3).known
    assert not Apc(9).known and Apc(9).level is None


@pytest.mark.parametrize(
    ("start", "ticks", "end"),
    [
        (ApcLevel.MM_2_2, 1, ApcLevel.MM_3_0),
        (ApcLevel.MM_2_2, -1, ApcLevel.MM_1_5),
        (ApcLevel.MM_1_5, 3, ApcLevel.MM_3_0),
        (ApcLevel.MM_3_0, 1, ApcLevel.MM_3_0),
        (ApcLevel.MM_1_5, -5, ApcLevel.MM_1_5),
        (ApcLevel.MM_2_2, 0, ApcLevel.MM_2_2),
    ],
)
def test_a_knob_steps_and_stops_at_the_ends(start, ticks, end):
    assert settings.step_level(start, ticks) is end


def test_a_stepping_key_wraps():
    assert settings.next_level(ApcLevel.MM_1_5) is ApcLevel.MM_2_2
    assert settings.next_level(ApcLevel.MM_3_0) is ApcLevel.MM_1_5
    assert settings.next_level(None) is ApcLevel.MM_1_5


def test_flags():
    assert settings.decode_flag(0) is False and settings.decode_flag(1) is True
    with pytest.raises(BadAnswer):
        settings.decode_flag(2)


def test_device_info():
    info = settings.decode_device_info(list(b"AGAZ07  ") + [1, 4, 0, 0])
    assert info == DeviceInfo("AGAZ07", (1, 4, 0, 0))
    assert info.known
    assert info.firmware_text == "1.4.0.0"
    assert settings.decode_device_info(list(b"AGAZJ5\x00\x00") + list(b"A018")).firmware_text == "A018"


def test_an_unknown_model_is_not_known():
    assert not settings.decode_device_info(list(b"XYZW0000") + [0, 0, 0, 0]).known


def test_the_model_code_stops_at_the_first_control_byte():
    info = settings.decode_device_info(list(b"AGAZ07\x00X") + [1, 0, 0, 0])
    assert info.model_code == "AGAZ07" and info.known


@pytest.mark.parametrize("data", [[], list(b"AGAZ07"), [0xFF] * 12, list(b"\x00" * 8) + [0, 0, 0, 0], [0x01] * 12])
def test_an_undecodable_device_info_is_an_unknown_model(data):
    info = settings.decode_device_info(data)
    assert not info.known


def test_the_model_table():
    assert models.model_known("AGAZ05")
    assert models.model_known("agazj7xx")
    assert not models.model_known("AGAZ09")
    assert not models.model_known("")
    assert models.MODELS[0x0140].startswith("REALFORCE")


STATE = KeyboardState(Apc(1), key_lock=False, swap=False)


def test_an_apc_plan():
    plan = writes.plan_apc(STATE, ApcLevel.MM_1_5)
    assert (plan.command, plan.payload) == (p.CMD_SET_APC, (0,))
    assert plan.verify(KeyboardState(Apc(0), False, False))
    assert not plan.verify(STATE)
    assert "1.5 mm" in plan.what
    assert writes.plan_apc(STATE, ApcLevel.MM_2_2) is None


def test_an_apc_plan_from_per_key_mode():
    plan = writes.plan_apc(KeyboardState(Apc(3), False, False), ApcLevel.MM_2_2)
    assert plan is not None and plan.payload == (1,)


def test_key_lock_and_swap_plans():
    plan = writes.plan_key_lock(STATE, True)
    assert (plan.command, plan.payload) == (p.CMD_SET_KEY_LOCK, (1,))
    assert plan.verify(KeyboardState(Apc(1), True, False)) and not plan.verify(STATE)
    assert writes.plan_key_lock(STATE, False) is None
    plan = writes.plan_swap(STATE, True)
    assert (plan.command, plan.payload) == (p.CMD_SET_SWAP, (1,))
    assert plan.verify(KeyboardState(Apc(1), False, True))
    assert writes.plan_swap(STATE, False) is None


def info(path: bytes, product: str = "REALFORCE 112JP") -> devices.KeyboardInfo:
    return devices.KeyboardInfo(path, 0x0140, product)


def test_keyboard_ids_are_stable_per_path():
    a, b = info(b"\\\\?\\hid#a"), info(b"\\\\?\\hid#b")
    assert a.id == info(b"\\\\?\\hid#a").id and a.id != b.id
    assert a.id.startswith("0140-") and len(a.id) == 13
    assert a.name == "REALFORCE 112JP"
    assert info(b"x", "").name == "REALFORCE R2A / R2SA 112JP"


def test_resolve():
    a, b = info(b"a"), info(b"b")
    assert devices.resolve([a, b], "") is a
    assert devices.resolve([a, b], b.id) is b
    with pytest.raises(KeyboardNotFound):
        devices.resolve([a], "0140-00000000")
    with pytest.raises(NoKeyboard):
        devices.resolve([], "")
