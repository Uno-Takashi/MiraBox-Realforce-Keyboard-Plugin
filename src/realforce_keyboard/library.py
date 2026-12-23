"""The library facade: `discover()` and `open_keyboard()` wired to the real keyboard (or the simulator).

This is a composition root for library users and the command line: it picks the HID backend (hidapi, or the
simulated bus when REALFORCE_KEYBOARD_SIMULATOR names a scenario) and the vendor-software watch (the system's, or
the simulated one) and hands out application objects. It imports neither Pillow nor websocket-client.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from .adapters.hid.gateway import HidapiBackend, HidBackend, HidGateway
from .adapters.vendor import system_watch
from .application.keyboard import Keyboard
from .application.ports import VendorWatch
from .application.use_cases import find_keyboard
from .domain.devices import KeyboardInfo

# Scenario names (see adapters.simulator.scenarios). Unset, "", "0", "false", "no" or "off" mean the real keyboard;
# anything else is refused (a typo must not silently reach the real hardware).
SIMULATOR_ENV = "REALFORCE_KEYBOARD_SIMULATOR"
SCENARIOS = ("1", "multi", "perkey", "unknown-model", "vendor-app", "hid-only")
REAL = ("", "0", "false", "no", "off")


class SimulatorSetting(ValueError):
    """REALFORCE_KEYBOARD_SIMULATOR names no scenario and does not say "off"."""


def scenario(environ: Mapping[str, str] | None = None) -> str:
    """The simulator scenario asked for, or "" for the real keyboard. Raises SimulatorSetting for anything else."""
    value = (os.environ if environ is None else environ).get(SIMULATOR_ENV, "").strip().lower()
    if value in REAL:
        return ""
    if value not in SCENARIOS:
        raise SimulatorSetting(
            f"{SIMULATOR_ENV}={value!r} is neither a simulator scenario ({', '.join(SCENARIOS)}) "
            f"nor off ({', '.join(REAL[1:])})"
        )
    return value


def default_backend(environ: Mapping[str, str] | None = None) -> HidBackend:
    """hidapi, or the shared simulated bus when REALFORCE_KEYBOARD_SIMULATOR names a scenario."""
    name = scenario(environ)
    if name:
        from .adapters.simulator import shared_bus

        return shared_bus(name)
    return HidapiBackend()


def default_watch(environ: Mapping[str, str] | None = None, platform: str | None = None, log=None) -> VendorWatch:
    """The system's vendor-software watch, or the simulated one for every scenario but "hid-only"."""
    name = scenario(environ)
    if name and name != "hid-only":
        from .adapters.simulator import shared_watch

        return shared_watch(name)
    return system_watch(platform, log)


def gateway(backend: HidBackend | None = None) -> HidGateway:
    return HidGateway(backend or default_backend())


def discover(backend: HidBackend | None = None) -> list[KeyboardInfo]:
    """Every REALFORCE R2A / R2SA 112JP plugged in (nothing is opened or sent)."""
    return list(gateway(backend).discover().keyboards)


def open_keyboard(
    keyboard_id: str = "", backend: HidBackend | None = None, watch: VendorWatch | None = None
) -> Keyboard:
    """The keyboard `keyboard_id` names ("" = the first one). NoKeyboard when none is plugged in."""
    g = gateway(backend)
    return Keyboard(find_keyboard(g, keyboard_id), g, watch or default_watch())
