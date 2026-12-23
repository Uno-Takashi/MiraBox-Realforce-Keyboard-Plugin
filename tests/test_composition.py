"""The composition roots: the library facade (realforce_keyboard, library) and the plugin (realforce_keyboard.main)."""

import threading

import pytest

import realforce_keyboard
from realforce_keyboard import library
from realforce_keyboard import main as plugin_main
from realforce_keyboard.adapters.hid.gateway import HidapiBackend, HidGateway
from realforce_keyboard.adapters.simulator import SimulatedBus, SimulatedKeyboard, SimulatedVendorWatch, shared_bus
from realforce_keyboard.adapters.streamdock.runtime.plugin import Plugin
from realforce_keyboard.adapters.vendor import NoVendorWatch
from realforce_keyboard.domain.settings import ApcLevel

FAST = {"timeout": 0.02, "long_timeout": 0.04, "read_timeout_ms": 1}


def bus(*keyboards) -> SimulatedBus:
    b = SimulatedBus(*(keyboards or (SimulatedKeyboard(),)))
    b.timing = FAST
    return b


def test_the_public_api():
    for name in ("discover", "open_keyboard", "Keyboard", "ApcLevel", "KeyboardState", "NoKeyboard", "SIMULATOR_ENV"):
        assert name in realforce_keyboard.__all__ and hasattr(realforce_keyboard, name)
    b = bus(SimulatedKeyboard(apc=2))
    [info] = realforce_keyboard.discover(b)
    with realforce_keyboard.open_keyboard(info.id, b, SimulatedVendorWatch()) as keyboard:
        assert isinstance(keyboard.gateway, HidGateway)
        assert keyboard.read_state().apc.level is ApcLevel.MM_3_0
        assert keyboard.info.model_code == "AGAZ07"


def test_the_backend_and_watch_choice():
    assert isinstance(library.default_backend({}), HidapiBackend)
    assert library.default_backend({library.SIMULATOR_ENV: "multi"}) is shared_bus("multi")
    assert library.default_backend({library.SIMULATOR_ENV: "hid-only"}) is shared_bus("hid-only")
    assert library.default_watch({library.SIMULATOR_ENV: "vendor-app"}).running() == "REALFORCE CONNECT.exe"
    assert isinstance(library.default_watch({library.SIMULATOR_ENV: "1"}), SimulatedVendorWatch)
    assert isinstance(library.default_watch({}, "linux"), NoVendorWatch)
    assert isinstance(library.default_watch({library.SIMULATOR_ENV: "hid-only"}, "darwin"), NoVendorWatch)


def test_only_known_scenario_names_turn_the_simulator_on():
    for off in ("", "0", "false", "no", "off", " OFF "):
        assert isinstance(library.default_backend({library.SIMULATOR_ENV: off}), HidapiBackend), off
    for on in ("1", "perkey", " Multi "):
        assert isinstance(library.default_backend({library.SIMULATOR_ENV: on}), SimulatedBus), on
    with pytest.raises(library.SimulatorSetting, match="neither"):
        library.default_backend({library.SIMULATOR_ENV: "yes please"})


def test_the_defaults_come_from_the_environment(monkeypatch):
    monkeypatch.setenv(library.SIMULATOR_ENV, "1")
    assert isinstance(library.gateway().backend, SimulatedBus)
    assert [k.name for k in library.discover()] == ["REALFORCE 112JP"]
    keyboard = library.open_keyboard()
    assert keyboard.name == "REALFORCE 112JP"
    keyboard.close()


def test_build_wires_the_monitor_into_the_actions():
    b = bus()
    plugin, monitor = plugin_main.build(
        0, "uuid", "registerPlugin", backend=b, watch=SimulatedVendorWatch(), connect=False
    )
    assert isinstance(plugin, Plugin)
    action = plugin._create_action("com.unotakashi.realforcekeyboard.apc", "k", {}, plugin)
    assert action.monitor is monitor and monitor.gateway.backend is b
    assert plugin._create_action("com.unotakashi.realforcekeyboard.nope", "x", {}, plugin) is None


def test_parse_args():
    args = plugin_main.parse_args(["-port", "1", "-pluginUUID", "u", "-registerEvent", "r", "-info", "{}"])
    assert (args.port, args.pluginUUID, args.registerEvent) == (1, "u", "r")


def test_main_runs_until_the_connection_ends(monkeypatch):
    stopped = threading.Event()
    stopped.set()
    closed = []

    class FakeMonitor:
        def close(self):
            closed.append(True)

    class FakePlugin:
        def __init__(self):
            self.stopped = stopped

    monkeypatch.setattr(plugin_main, "build", lambda *a, **k: (FakePlugin(), FakeMonitor()))
    plugin_main.main(["-port", "1", "-pluginUUID", "u", "-registerEvent", "r", "-info", "{}"], startup_delay=0)
    assert closed == [True]


def test_main_refuses_an_unknown_simulator_value(monkeypatch):
    monkeypatch.setenv(library.SIMULATOR_ENV, "typo")
    with pytest.raises(SystemExit) as e:
        plugin_main.main(["-port", "1", "-pluginUUID", "u", "-registerEvent", "r", "-info", "{}"], startup_delay=0)
    assert e.value.code == 2


def test_the_self_test_loads_the_native_modules_and_touches_no_device(capsys, monkeypatch):
    import sys

    import hid

    monkeypatch.setattr(hid, "enumerate", lambda *a: (_ for _ in ()).throw(AssertionError("enumerated")))
    assert plugin_main.self_test() == 0
    out = capsys.readouterr().out
    assert "hid" in out and "PIL" in out and "websocket" in out and "self-test: OK" in out
    with pytest.raises(SystemExit) as e:
        plugin_main.main(["--self-test"])
    assert e.value.code == 0
    assert "realforce_keyboard.adapters.vendor.windows_api" in sys.modules
