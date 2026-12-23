"""The simulator adapter: simulated REALFORCE keyboards that answer the same frames as the real one is described
to, behind hidapi's `enumerate()` / `open()` shape (so `HidGateway(SimulatedBus(...))` is the whole library on fake
hardware), and a simulated vendor-software watch. Used by the tests, the end-to-end test, the command line's
`--simulator` and REALFORCE_KEYBOARD_SIMULATOR."""

from .keyboard import SimulatedBus, SimulatedHandle, SimulatedKeyboard, SimulatedVendorWatch
from .scenarios import SCENARIOS, VENDOR_APP, make_bus, scenario_name, shared_bus, shared_watch

__all__ = [
    "SCENARIOS",
    "VENDOR_APP",
    "SimulatedBus",
    "SimulatedHandle",
    "SimulatedKeyboard",
    "SimulatedVendorWatch",
    "make_bus",
    "scenario_name",
    "shared_bus",
    "shared_watch",
]
