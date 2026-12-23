"""The knob and key controllers, dispatched through the plugin runtime, on the whole stack: the keyboard monitor ->
the HID gateway -> the simulated keyboard (and a simulated vendor-software watch)."""

import json

import pytest

from realforce_keyboard.adapters.hid.gateway import HidGateway
from realforce_keyboard.adapters.simulator import SimulatedBus, SimulatedKeyboard, SimulatedVendorWatch
from realforce_keyboard.adapters.streamdock.actions import ACTIONS, action_factory
from realforce_keyboard.adapters.streamdock.runtime.plugin import Plugin
from realforce_keyboard.application.monitor import KeyboardMonitor
from realforce_keyboard.domain import protocol as p

PREFIX = "com.unotakashi.realforcekeyboard."
FAST = {"timeout": 0.02, "long_timeout": 0.04, "read_timeout_ms": 1}


class FakeWS:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(json.loads(message))

    def of(self, context, event):
        return [m for m in self.sent if m.get("context") == context and m["event"] == event]

    def images(self, context):
        return [m["payload"]["image"] for m in self.of(context, "setImage")]


class FakeTimer:
    def __init__(self):
        self.intervals = {}

    def set_interval(self, key, delay, callback):
        self.intervals[key] = (delay, callback)

    def clear_interval(self, key):
        self.intervals.pop(key, None)

    def fire(self, part):
        for key, (_, callback) in list(self.intervals.items()):
            if part in key:
                callback()


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Launcher:
    def __init__(self, ok=True):
        self.ok = ok
        self.launched = 0

    def launch(self):
        self.launched += 1
        return self.ok


class Rig:
    def __init__(self, kb: SimulatedKeyboard | None = None, launcher: Launcher | None = None):
        self.kb = kb or SimulatedKeyboard()
        bus = SimulatedBus(self.kb)
        bus.timing = FAST
        self.watch = SimulatedVendorWatch()
        self.jobs = []
        self.clock = Clock()
        self.monitor = KeyboardMonitor(
            HidGateway(bus), self.watch, run_in_background=self.jobs.append, clock=self.clock, sleep=self.clock.sleep
        )
        self.launcher = launcher or Launcher()
        self.plugin = Plugin(0, "uuid", "registerPlugin", action_factory(self.monitor, self.launcher), connect=False)
        self.ws = FakeWS()
        self.plugin.ws = self.ws
        self.plugin.timer = FakeTimer()

    def run(self):
        while self.jobs:
            self.jobs.pop(0)()

    def send(self, event, action, context, **payload):
        self.plugin.handle({"event": event, "action": PREFIX + action, "context": context, "payload": payload})
        self.run()

    def appear(self, action, context, controller="Keypad", **settings):
        self.send("willAppear", action, context, settings=settings, controller=controller)
        return self.plugin.actions[context]

    def writes(self):
        return [(f[3], f[6]) for f in self.kb.sent if f[3] in (0x20, 0x82, 0x84, 0x04)]

    def alerts(self, context):
        return len(self.ws.of(context, "showAlert"))


def test_the_actions_by_uuid():
    assert sorted(ACTIONS) == ["apc", "apckey", "info", "keylock", "save", "swap"]
    rig = Rig()
    rig.send("willAppear", "nope", "x", settings={}, controller="Keypad")
    assert "x" not in rig.plugin.actions


def test_the_knob_draws_turns_and_saves():
    rig = Rig(SimulatedKeyboard(apc=1))
    knob = rig.appear("apc", "k", controller="Knob")
    assert rig.ws.of("k", "setTitle")[0]["payload"]["title"] == ""
    first = rig.ws.images("k")
    assert first and first[-1].startswith("data:image/png;base64,")
    rig.send("dialRotate", "apc", "k", ticks=1)
    assert rig.writes() == [(0x20, 2)]
    assert knob.picture().value == "3.0" and knob.picture().marker
    rig.send("dialUp", "apc", "k")
    assert rig.writes()[-1][0] == 0x04 and rig.kb.saves == 1
    assert not knob.picture().marker


def test_identical_pictures_are_not_resent():
    rig = Rig()
    rig.appear("apc", "k", controller="Knob")
    sent = len(rig.ws.images("k"))
    rig.plugin.timer.fire("poll")
    rig.run()
    assert len(rig.ws.images("k")) == sent


def test_a_second_save_within_ten_seconds_waits():
    rig = Rig()
    knob = rig.appear("apc", "k", controller="Knob")
    rig.send("dialRotate", "apc", "k", ticks=-1)
    rig.send("dialUp", "apc", "k")
    rig.send("dialRotate", "apc", "k", ticks=1)
    rig.clock.now += 3
    rig.send("dialUp", "apc", "k")
    assert rig.kb.saves == 1 and knob.picture().caption == "WAIT"


def test_a_tap_above_the_knob_reads_again():
    rig = Rig()
    knob = rig.appear("apc", "k", controller="Knob")
    rig.kb.press_fn("F12")
    rig.send("touchTap", "apc", "k", tapPos=[10, 10])
    assert knob.picture().locked


def test_the_knob_alerts_when_nothing_can_change():
    rig = Rig()
    rig.appear("apc", "k", controller="Knob")
    rig.kb.unplug()
    rig.plugin.timer.fire("poll")
    rig.run()
    rig.send("dialRotate", "apc", "k", ticks=1)
    rig.send("dialUp", "apc", "k")
    assert rig.alerts("k") == 2
    rig.send("dialRotate", "apc", "k", ticks=0)
    assert rig.alerts("k") == 2


def test_a_change_that_does_not_stick_alerts():
    rig = Rig()
    knob = rig.appear("apc", "k", controller="Knob")
    rig.kb.ignore_writes.add(p.CMD_SET_APC)
    rig.send("dialRotate", "apc", "k", ticks=1)
    assert rig.alerts("k") == 1 and knob.picture().caption == "NOT APPLIED"


def test_the_key_lock_key():
    rig = Rig()
    key = rig.appear("keylock", "y")
    assert key.picture().icon == "keylock-unlocked"
    rig.send("keyUp", "keylock", "y")
    assert rig.writes() == [(0x82, 1)] and key.picture().icon == "keylock-locked"
    rig.send("keyDown", "keylock", "y")  # acts on release only
    assert rig.writes() == [(0x82, 1)]


def test_favourite_keys():
    rig = Rig(SimulatedKeyboard(apc=1))
    game = rig.appear("apckey", "g", level="1.5")
    typing = rig.appear("apckey", "t", level="2.2", theme="level")
    assert game.picture().dimmed and not typing.picture().dimmed
    rig.send("keyUp", "apckey", "g")
    assert rig.writes() == [(0x20, 0)]
    assert not game.picture().dimmed and typing.picture().dimmed
    rig.send("keyUp", "apckey", "g")  # already there
    assert rig.writes() == [(0x20, 0)]


def test_the_stepping_key_wraps():
    rig = Rig(SimulatedKeyboard(apc=2))
    rig.appear("apckey", "s", level="step")
    rig.send("keyUp", "apckey", "s")
    assert rig.writes() == [(0x20, 0)]


def test_the_swap_key():
    rig = Rig()
    rig.appear("swap", "w")
    rig.send("keyUp", "swap", "w")
    assert rig.writes() == [(0x84, 1)] and rig.kb.applied["swap"]


def test_the_save_key_shares_the_limit_with_the_knob():
    rig = Rig()
    save = rig.appear("save", "v")
    rig.appear("keylock", "y")
    rig.send("keyUp", "save", "v")  # nothing unsaved: nothing sent
    assert rig.kb.saves == 0 and rig.alerts("v") == 0
    rig.send("keyUp", "keylock", "y")
    assert save.picture().caption == "UNSAVED" and save.picture().marker
    rig.send("keyUp", "save", "v")
    assert rig.kb.saves == 1 and save.picture().caption == "SAVE"
    rig.send("keyUp", "keylock", "y")
    rig.appear("apc", "k", controller="Knob")
    rig.send("dialUp", "apc", "k")
    assert rig.kb.saves == 1 and save.picture().caption == "WAIT"


def test_the_info_key():
    rig = Rig()
    info = rig.appear("info", "i")
    assert info.picture().caption == "AGAZ07  1.0.0.0"
    rig.send("keyUp", "info", "i")
    assert rig.launcher.launched == 1 and rig.alerts("i") == 0
    assert info.picture().caption == "VENDOR APP"  # the plugin stepped aside at once
    rig.launcher.ok = False
    rig.send("keyUp", "info", "i")
    assert rig.alerts("i") == 1


def test_every_control_stands_down_while_the_vendor_software_runs():
    rig = Rig()
    knob = rig.appear("apc", "k", controller="Knob")
    key = rig.appear("keylock", "y")
    rig.watch.name = "REALFORCE CONNECT.exe"
    rig.plugin.timer.fire("watch")
    rig.run()
    assert knob.picture().caption == "VENDOR APP OPEN" and key.picture().caption == "VENDOR APP"
    sent = len(rig.kb.sent)
    rig.send("keyUp", "keylock", "y")
    rig.send("dialRotate", "apc", "k", ticks=1)
    assert len(rig.kb.sent) == sent and rig.alerts("y") == 1 and rig.alerts("k") == 1
    rig.watch.name = None
    rig.plugin.timer.fire("watch")
    rig.run()
    assert knob.picture().caption == ""


def test_settings_change_the_theme_and_the_level():
    rig = Rig()
    key = rig.appear("apckey", "g", level="1.5")
    before = rig.ws.images("g")[-1]
    rig.send("didReceiveSettings", "apckey", "g", settings={"level": "2.2", "theme": "level"})
    assert key.picture().icon == "apc-2-2mm" and key.picture().theme == "level"
    assert rig.ws.images("g")[-1] != before
    rig.send("keyUp", "apckey", "g", settings={"level": "3.0"})
    assert rig.writes() == [(0x20, 2)]


def test_disappearing_controls_stop_the_polling():
    rig = Rig()
    rig.appear("apc", "k", controller="Knob")
    rig.appear("keylock", "y")
    rig.send("willDisappear", "apc", "k")
    assert rig.plugin.timer.intervals
    rig.send("deleteAction", "keylock", "y")
    assert list(rig.plugin.timer.intervals) == ["realforce-keyboard:watch"]  # polling stopped; the handle is watched
    assert rig.plugin.actions == {}


def test_a_late_view_after_leaving_is_dropped():
    rig = Rig()
    key = rig.appear("swap", "w")
    rig.send("willDisappear", "swap", "w")
    images = len(rig.ws.images("w"))
    key.show(rig.monitor.view())
    assert len(rig.ws.images("w")) == images


@pytest.mark.parametrize("action", ["keylock", "swap", "apckey", "save", "info"])
def test_every_key_draws_on_appear(action):
    rig = Rig()
    rig.appear(action, "x")
    assert rig.ws.images("x")
