"""The use cases (read, change with read-back) and the library's `Keyboard` object."""

import pytest

from realforce_keyboard.application import use_cases
from realforce_keyboard.application.keyboard import Keyboard
from realforce_keyboard.domain.errors import (
    BadAnswer,
    InvalidValue,
    KeyboardNotFound,
    NoKeyboard,
    NotApplied,
    Refused,
    TooSoon,
    VendorAppRunning,
)
from realforce_keyboard.domain.settings import ApcLevel, DeviceInfo
from realforce_keyboard.domain.writes import plan_apc, plan_key_lock

from .fakes import FakeClock, FakeGateway, FakeKeyboard, FakeSession, FakeWatch


def test_find_and_list():
    g = FakeGateway(FakeKeyboard(), FakeKeyboard())
    assert use_cases.find_keyboard(g).path == b"path-1"
    assert use_cases.find_keyboard(g, g.info(1).id).path == b"path-2"
    with pytest.raises(KeyboardNotFound):
        use_cases.find_keyboard(g, "0140-ffffffff")
    with pytest.raises(NoKeyboard):
        use_cases.find_keyboard(FakeGateway())
    listed = use_cases.list_keyboards(g)
    assert [k.name for k in listed] == ["REALFORCE 112JP", "REALFORCE 112JP"]


def test_apply_writes_and_reads_back():
    kb = FakeKeyboard(apc=1)
    s = FakeSession(kb)
    state = use_cases.apply(s, plan_apc(kb.state(), ApcLevel.MM_3_0))
    assert state.apc.level is ApcLevel.MM_3_0 and kb.writes == [(0x20, (2,))] and kb.reads == 1


def test_apply_with_nothing_to_do_only_reads():
    kb = FakeKeyboard()
    assert use_cases.apply(FakeSession(kb), None) == kb.state() and not kb.writes


def test_a_change_that_does_not_stick():
    kb = FakeKeyboard(apc=1)
    kb.ignore_writes = True
    with pytest.raises(NotApplied) as e:
        use_cases.apply(FakeSession(kb), plan_apc(kb.state(), ApcLevel.MM_1_5))
    assert e.value.state.apc.level is ApcLevel.MM_2_2


def test_a_lost_answer_is_read_back_before_anything_else():
    kb = FakeKeyboard()
    kb.lose_answer = True
    state = use_cases.apply(FakeSession(kb), plan_key_lock(kb.state(), True))
    assert state.key_lock and kb.writes == [(0x82, (1,))]
    kb.ignore_writes = True
    with pytest.raises(NotApplied, match="no answer"):
        use_cases.apply(FakeSession(kb), plan_key_lock(kb.state(), False))


def keyboard(kb: FakeKeyboard, watch: FakeWatch | None = None, clock: FakeClock | None = None) -> Keyboard:
    g = FakeGateway(kb)
    return Keyboard(g.info(), g, watch or FakeWatch(), clock=clock or FakeClock())


def test_the_keyboard_object():
    kb = FakeKeyboard(apc=1)
    k = keyboard(kb)
    assert k.info.model_code == "AGAZ07" and k.name == "REALFORCE 112JP"
    assert k.read_state() == kb.state()
    assert k.set_apc("1.5").apc.level is ApcLevel.MM_1_5
    assert k.set_apc(ApcLevel.MM_3_0).apc.level is ApcLevel.MM_3_0
    assert k.set_key_lock(True).key_lock
    assert k.set_swap(True).swap
    assert k.set_swap(True).swap and len(kb.writes) == 4  # already on: nothing written
    k.save()
    assert kb.saves == 1
    k.close()
    k.close()


def test_the_keyboard_object_refuses_while_the_vendor_software_runs():
    kb = FakeKeyboard()
    k = keyboard(kb, FakeWatch("REALFORCE CONNECT.exe"))
    with pytest.raises(VendorAppRunning):
        k.read_state()
    assert kb.reads == 0


def test_the_keyboard_object_saves_at_most_every_ten_seconds():
    clock = FakeClock()
    k = keyboard(FakeKeyboard(), clock=clock)
    k.save()
    clock.advance(4)
    with pytest.raises(TooSoon) as e:
        k.save()
    assert e.value.seconds_left == 6
    clock.advance(6)
    k.save()


def test_the_keyboard_object_with_an_unknown_model():
    kb = FakeKeyboard(info=DeviceInfo("ZZZZ0000", (0, 0, 0, 0)))
    k = keyboard(kb)
    assert not k.info.known
    with pytest.raises(Refused):
        k.set_apc("1.5")


def test_the_keyboard_object_with_bad_values_and_answers():
    kb = FakeKeyboard()
    k = keyboard(kb)
    with pytest.raises(InvalidValue):
        k.set_apc("0.8")
    kb.fail_reads.append(BadAnswer("odd"))
    with pytest.raises(BadAnswer):
        k.read_state()


def test_the_keyboard_object_as_a_context_manager():
    kb = FakeKeyboard()
    with keyboard(kb) as k:
        k.read_state()
    assert k._session is None


def test_the_keyboard_object_refuses_writes_with_an_unknown_apc_code():
    kb = FakeKeyboard(apc=9)
    k = keyboard(kb)
    assert k.read_state().apc.code == 9  # reading still works
    for change in (lambda: k.set_apc("1.5"), lambda: k.set_key_lock(True), lambda: k.set_swap(True), k.save):
        with pytest.raises(BadAnswer, match="unknown APC"):
            change()
    assert not kb.writes and kb.saves == 0
