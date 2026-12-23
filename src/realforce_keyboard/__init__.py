"""The Topre REALFORCE R2A / R2SA 112JP keyboard (USB 0853:0140): its actuation point, Key Lock and Caps Lock / Ctrl
swap over the vendor HID interface, with every frame checked by a write gate. Unofficial; not affiliated with Topre.

    from realforce_keyboard import discover, open_keyboard

    for info in discover():                  # nothing is opened or sent
        print(info.id, info.name)            # "0140-1a2b3c4d", "REALFORCE 112JP"
    with open_keyboard() as keyboard:        # the first one ("") or open_keyboard(info.id)
        print(keyboard.info.model_code)      # the device info (writes need a known model code)
        state = keyboard.read_state()        # KeyboardState(apc=Apc(code=1), key_lock=False, swap=False)
        keyboard.set_apc("1.5")              # applied (lost when unplugged), read back
        keyboard.save()                      # saved to the keyboard (at most once every 10 s)

Nothing is sent while REALFORCE CONNECT runs (VendorAppRunning). Layers (each imports only the ones before it):
`domain`, `application`, `adapters` (hid, simulator, vendor, render, streamdock, cli). This module and `library`
wire them for library users; `main` wires the MiraBox Stream Dock plugin. See docs/protocol.md.
"""

from ._version import VERSION as __version__
from .application.keyboard import Keyboard
from .domain.devices import KeyboardInfo
from .domain.errors import (
    BadAnswer,
    InvalidValue,
    KeyboardError,
    KeyboardNotFound,
    NoAnswer,
    NoKeyboard,
    NotApplied,
    Refused,
    TooSoon,
    VendorAppRunning,
)
from .domain.settings import Apc, ApcLevel, DeviceInfo, KeyboardState
from .library import SIMULATOR_ENV, discover, open_keyboard

__all__ = [
    "SIMULATOR_ENV",
    "Apc",
    "ApcLevel",
    "BadAnswer",
    "DeviceInfo",
    "InvalidValue",
    "Keyboard",
    "KeyboardError",
    "KeyboardInfo",
    "KeyboardNotFound",
    "KeyboardState",
    "NoAnswer",
    "NoKeyboard",
    "NotApplied",
    "Refused",
    "TooSoon",
    "VendorAppRunning",
    "__version__",
    "discover",
    "open_keyboard",
]
