"""The presenter: the monitor's view -> the knob's and the keys' picture models (data-model.md, states)."""

import pytest

from realforce_keyboard.adapters.render import KeyPicture, KnobPicture
from realforce_keyboard.adapters.streamdock import presenter
from realforce_keyboard.application.monitor import CONNECTED, NOT_CONNECTED, UNSUPPORTED, VENDOR_APP, View
from realforce_keyboard.domain.settings import Apc, ApcLevel, DeviceInfo, KeyboardState

INFO = DeviceInfo("AGAZ07", (1, 4, 0, 0))


def view(apc=1, key_lock=False, swap=False, **kwargs) -> View:
    base = {"connection": CONNECTED, "info": INFO, "state": KeyboardState(Apc(apc), key_lock, swap), "keyboards": 1}
    return View(**{**base, **kwargs})


def knob(v: View, theme: str = "mono") -> KnobPicture:
    return presenter.knob_picture(v, theme)


def test_the_knob_in_normal_states():
    assert knob(view(1)) == KnobPicture("2.2", "mm", rung=1, tone="l22")
    assert knob(view(0, key_lock=True), "level") == KnobPicture(
        "1.5", "mm", rung=0, tone="l15", locked=True, theme="level"
    )
    assert knob(view(2)).rung == 2 and knob(view(2)).tone == "l30"


def test_the_knob_shows_a_pending_level_at_once():
    p = knob(view(1, pending_apc=ApcLevel.MM_3_0))
    assert (p.value, p.rung) == ("3.0", 2)


@pytest.mark.parametrize(
    ("changes", "caption", "caption_tone", "marker"),
    [
        ({"unsaved": True}, "UNSAVED", "mark", True),
        ({"unsaved": True, "saving": True}, "SAVING...", "busy", True),
        ({"unsaved": True, "wait": True}, "WAIT", "mark", True),
        ({"not_applied": True}, "NOT APPLIED", "mark", False),
        ({"blocked": True}, "READ ERROR", "mark", False),
        ({"armed": True, "state": KeyboardState(Apc(3), False, False)}, "TURN AGAIN", "mark", False),
        ({"info": DeviceInfo("ZZZZ0000", (0, 0, 0, 0))}, "UNKNOWN MODEL", "mark", False),
    ],
)
def test_the_knob_captions(changes, caption, caption_tone, marker):
    p = knob(view(**changes))
    assert (p.caption, p.caption_tone, p.marker, p.dimmed) == (caption, caption_tone, marker, False)


def test_per_key_and_unknown_apc_codes():
    p = knob(view(3))
    assert (p.value, p.unit, p.rung, p.tone) == ("Per key", "", None, "perkey")
    p = knob(view(9))
    assert (p.value, p.rung, p.caption) == ("--", None, "UNKNOWN APC")


@pytest.mark.parametrize(
    ("changes", "caption"),
    [
        ({"connection": VENDOR_APP, "vendor_app": "REALFORCE CONNECT.exe"}, "VENDOR APP OPEN"),
        ({"connection": NOT_CONNECTED}, "NOT CONNECTED"),
        ({"connection": UNSUPPORTED, "state": None, "info": None}, "UNSUPPORTED"),
    ],
)
def test_dimmed_knob_states_keep_the_last_value(changes, caption):
    p = knob(view(**changes))
    assert p.dimmed and p.caption == caption and p.tone == "offline"
    if changes.get("state", True) is not None:
        assert p.value == "2.2"


def test_the_knob_before_the_first_reading():
    p = knob(View())
    assert (p.value, p.unit, p.caption, p.dimmed) == ("--", "", "READING", True)


def key(kind: str, v: View, **settings) -> KeyPicture:
    return presenter.key_picture(kind, v, settings)


def test_the_key_lock_key():
    assert key("keylock", view(key_lock=True)) == KeyPicture("keylock-locked", "LOCKED", tone="lock")
    assert key("keylock", view(key_lock=False), theme="level") == KeyPicture(
        "keylock-unlocked", "UNLOCKED", tone="neutral", theme="level"
    )
    assert key("keylock", view(pending_key_lock=True)).caption == "LOCKED"


def test_the_swap_key():
    assert key("swap", view(swap=True)) == KeyPicture("swap-swapped", "SWAPPED", tone="swap")
    assert key("swap", view(swap=False)).icon == "swap-normal"


def test_favourite_keys_are_active_on_their_level():
    assert key("apckey", view(0), level="1.5") == KeyPicture("apc-1-5mm", "1.5 mm", tone="l15")
    inactive = key("apckey", view(0), level="2.2")
    assert inactive == KeyPicture("apc-2-2mm", "2.2 mm", tone="l22", dimmed=True)
    assert key("apckey", view(2), level="3.0").tone == "l30"
    assert key("apckey", view(0), level="nonsense").icon == "apc-1-5mm"


def test_the_stepping_key_shows_the_keyboards_level():
    p = key("apckey", view(1), level="step")
    assert (p.icon, p.caption, p.dimmed) == ("apc-2-2mm", "STEP 2.2", False)
    assert key("apckey", view(3), level="step").icon == "apc-adjust"


def test_the_info_key():
    assert key("info", view()) == KeyPicture("info", "AGAZ07  1.4.0.0", tone="info")
    assert key("info", view(keyboards=2)).caption == "2 KEYBOARDS"
    assert key("info", view(info=DeviceInfo("ZZZZ0000", (0, 0, 0, 0)))).caption == "UNKNOWN MODEL"
    assert key("info", view(connection=UNSUPPORTED, others=("REALFORCE 108US",))).caption == "REALFORCE 108US"
    assert key("info", view(connection=VENDOR_APP)).caption == "VENDOR APP"


def test_the_save_key():
    assert key("save", view()) == KeyPicture("save", "SAVE", tone="neutral")
    assert key("save", view(unsaved=True)) == KeyPicture("save", "UNSAVED", tone="save", marker=True)
    assert key("save", view(unsaved=True, saving=True)).caption == "SAVING..."
    assert key("save", view(unsaved=True, wait=True)).caption == "WAIT"


@pytest.mark.parametrize("kind", ["keylock", "apckey", "swap", "save"])
def test_keys_in_dimmed_states(kind):
    assert key(kind, view(connection=VENDOR_APP)).caption == "VENDOR APP"
    p = key(kind, view(connection=NOT_CONNECTED))
    assert p.dimmed and p.caption == "NO KEYBOARD"
    p = key(kind, View())
    assert p.dimmed and p.caption == "--"
    assert key(kind, view(connection=UNSUPPORTED)).caption == "UNSUPPORTED"


def test_keys_keep_showing_the_keyboards_state_after_a_failed_change():
    # the pressed key gets showAlert; only the knob writes "NOT APPLIED" (the view does not say which change failed)
    assert key("keylock", view(not_applied=True)).caption == "UNLOCKED"


def test_a_failed_save_reads_not_applied_on_the_knob():
    p = knob(view(unsaved=True, not_applied=True, blocked=True))
    assert p.caption == "NOT APPLIED"
