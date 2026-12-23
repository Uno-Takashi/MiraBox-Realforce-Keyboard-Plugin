"""Run the end-to-end scenarios (tests/e2e/test_e2e.py) against the packaged binary instead of main.py.

    uv run python scripts/exe_smoke.py [path/to/RealforceKeyboard.exe]   (RealforceKeyboard on macOS)

1. The simulated keyboard, with the vendor-software watch simulated as not running
   (REALFORCE_KEYBOARD_SIMULATOR=1): the knob and the keys appear, turns, presses and a save reach the simulator.
2. The simulated keyboard with the real vendor-software watch (REALFORCE_KEYBOARD_SIMULATOR=hid-only): a knob
   appears and is drawn. On Windows the watch reads the process list and opens named mutexes read-only through
   ctypes (adapters/vendor/windows_api.py), so this shows that the frozen binary loads it; on macOS it is a no-op.

Needs no keyboard and sends nothing to a real one: both scenarios use the simulated keyboard. Fails if PyInstaller
left out a module the plugin loads at run time.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tests.e2e.test_e2e as e2e  # noqa: E402


def main() -> int:
    name = "RealforceKeyboard.exe" if sys.platform == "win32" else "RealforceKeyboard"
    exe = (Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / name).resolve()
    if not exe.exists():
        print(f"{exe} not found: build it first (uv run pyinstaller --noconfirm main.spec)", file=sys.stderr)
        return 2

    # The native modules load in the frozen binary (hid, Pillow's font, websocket-client, the Windows watch's ctypes
    # declarations); nothing is enumerated or opened. The windowed Windows binary has no console: the exit code tells.
    result = subprocess.run([str(exe), "--self-test"], cwd=exe.parent, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"self-test failed ({result.returncode}): {result.stdout}{result.stderr}", file=sys.stderr)
        return 1
    print("exe self-test (native modules load, nothing opened): OK")

    def command(port: int) -> list[str]:
        return [str(exe), *e2e.plugin_command(port)[2:]]

    e2e.scenario(command, cwd=exe.parent)
    print("exe end-to-end (simulated keyboard, vendor watch simulated): OK")
    e2e.vendor_watch_check(command, cwd=exe.parent)
    print("exe vendor-software watch (simulated keyboard, real watch, read only): OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
