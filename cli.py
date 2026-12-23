"""Entry point of the `realforce-keyboard` command line, run from source: `python cli.py ...`.

The command line itself is src/realforce_keyboard/adapters/cli/app.py. It imports neither Pillow nor
websocket-client, so on the Windows side it needs only hidapi (see docs/hardware-check.md).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from realforce_keyboard.adapters.cli.app import run  # noqa: E402

if __name__ == "__main__":
    run()
