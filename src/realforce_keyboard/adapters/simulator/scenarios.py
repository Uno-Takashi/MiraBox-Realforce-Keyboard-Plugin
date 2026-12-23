"""Ready-made simulated desks, and the shared ones that REALFORCE_KEYBOARD_SIMULATOR selects.

- "1": one keyboard at 2.2 mm, Key Lock and swap off; REALFORCE CONNECT not running.
- "multi": two keyboards (the info key says more than one was found).
- "perkey": one keyboard in per-key APC mode.
- "unknown-model": one keyboard whose model code is not in the table (reads work, writes are refused).
- "vendor-app": one keyboard, with REALFORCE CONNECT reported as running (the plugin stands down).
- "hid-only": the keyboard of "1" with the system's real vendor-software watch (used by scripts/exe_smoke.py to show
  that a frozen build loads it; the watch only looks at processes and mutexes).
"""

from __future__ import annotations

import threading

from .keyboard import SimulatedBus, SimulatedKeyboard, SimulatedVendorWatch

SCENARIOS = ("1", "multi", "perkey", "unknown-model", "vendor-app", "hid-only")
VENDOR_APP = "REALFORCE CONNECT.exe"


def scenario_name(scenario: str) -> str:
    return scenario if scenario in SCENARIOS else "1"


def make_bus(scenario: str) -> SimulatedBus:
    name = scenario_name(scenario)
    if name == "multi":
        return SimulatedBus(SimulatedKeyboard(), SimulatedKeyboard(apc=0))
    if name == "perkey":
        return SimulatedBus(SimulatedKeyboard(apc=3))
    if name == "unknown-model":
        return SimulatedBus(SimulatedKeyboard(model=b"ZZZZ0000"))
    return SimulatedBus(SimulatedKeyboard())


_buses: dict[str, SimulatedBus] = {}
_watches: dict[str, SimulatedVendorWatch] = {}
_lock = threading.Lock()


def shared_bus(scenario: str = "1") -> SimulatedBus:
    """The simulated keyboards of this process for a scenario (so a change is seen by the next read)."""
    name = scenario_name(scenario)
    with _lock:
        if name not in _buses:
            _buses[name] = make_bus(name)
        return _buses[name]


def shared_watch(scenario: str = "1") -> SimulatedVendorWatch:
    name = scenario_name(scenario)
    with _lock:
        if name not in _watches:
            _watches[name] = SimulatedVendorWatch(VENDOR_APP if name == "vendor-app" else None)
        return _watches[name]
