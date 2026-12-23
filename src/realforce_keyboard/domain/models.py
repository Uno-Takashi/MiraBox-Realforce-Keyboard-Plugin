"""The device table: the one keyboard this plugin talks to, and the model codes it writes to.

USB 0853:0140 is the REALFORCE R2A / R2SA 112-key JIS with APC ("REALFORCE 112JP"; the user's R2SA-JP3-BK). Its
vendor collection is interface 2, usage page 0xFF00, usage 0x01. The model codes are the names of the vendor
software's model files for that product ID (read from the installed REALFORCE CONNECT 4.1.1.0; no file is copied);
the device-info answer is checked against them before any write (docs/protocol.md, hardware step 2).
"""

from __future__ import annotations

VID = 0x0853
PID_R2_112JP = 0x0140
INTERFACE = 2
USAGE_PAGE = 0xFF00
USAGE = 0x01

MODELS: dict[int, str] = {PID_R2_112JP: "REALFORCE R2A / R2SA 112JP"}

KNOWN_MODEL_CODES: tuple[str, ...] = ("AGAZ05", "AGAZ06", "AGAZ07", "AGAZ08", "AGAK07", "AGAZJ5", "AGAZJ7")


def model_known(code: str) -> bool:
    """Whether a device-info model code is one this plugin writes to."""
    code = code.strip().upper()
    return bool(code) and any(code.startswith(known) for known in KNOWN_MODEL_CODES)
