"""realforce-keyboard: the REALFORCE keyboard from a terminal (used for the hardware session, docs/hardware-check.md).

    python cli.py [--simulator [--scenario NAME]] [--keyboard ID] [--timing] <command>

    list                      the keyboards plugged in (nothing is opened or sent)
    info                      the device info (model code, firmware; whether writes are allowed)
    status                    the APC, Key Lock and Caps Lock / Ctrl swap
    set apc 1.5|2.2|3.0       all keys to that actuation point (applied, read back; lost when unplugged)
    set keylock on|off        the Key Lock
    set swap on|off           the Caps Lock / left Ctrl swap
    save                      save the applied settings to the keyboard (at most once every 10 s, across runs)

Every request passes the write gate; nothing is sent while REALFORCE CONNECT runs. Exit codes: 0 done, 1 keyboard
error, 2 usage or simulator setting, 3 the vendor software runs, 4 a save too soon. Imports neither Pillow nor
websocket-client.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, TextIO

from ...application.keyboard import Keyboard
from ...domain.errors import InvalidValue, KeyboardError, TooSoon, VendorAppRunning
from ...domain.settings import KeyboardState
from ... import library

LAST_SAVE_FILE = "realforce-keyboard-last-save"
STATE_DIR_ENV = "REALFORCE_KEYBOARD_STATE_DIR"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="realforce-keyboard", description="REALFORCE R2A / R2SA 112JP (unofficial)")
    parser.add_argument("--simulator", action="store_true", help="a simulated keyboard instead of the real one")
    parser.add_argument(
        "--scenario", default="1", help="the simulator's scenario (1, multi, perkey, unknown-model, ...)"
    )
    parser.add_argument("--keyboard", default="", metavar="ID", help="a keyboard id from `list` (default: the first)")
    parser.add_argument("--timing", action="store_true", help="print how long the command took")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("list", "info", "status"):
        c = commands.add_parser(name)
        c.add_argument("--json", action="store_true")
    s = commands.add_parser("set")
    what = s.add_subparsers(dest="what", required=True)
    what.add_parser("apc").add_argument("value")
    what.add_parser("keylock").add_argument("value", choices=("on", "off"))
    what.add_parser("swap").add_argument("value", choices=("on", "off"))
    commands.add_parser("save")
    return parser


def _on(value: bool) -> str:
    return "on" if value else "off"


def _apc_text(state: KeyboardState) -> str:
    if state.apc.level is not None:
        return f"{state.apc.level.text} mm"
    if state.apc.per_key:
        return f"per key (code {state.apc.code})"
    return f"unknown (code {state.apc.code})"


def _print_state(state: KeyboardState, out: TextIO, as_json: bool = False) -> None:
    if as_json:
        level = state.apc.level.text if state.apc.level else None
        data = {"apc": level, "apc_code": state.apc.code, "key_lock": state.key_lock, "swap": state.swap}
        out.write(json.dumps(data) + "\n")
        return
    out.write(f"APC        {_apc_text(state)}\nKey Lock   {_on(state.key_lock)}\nSwap       {_on(state.swap)}\n")


def _last_save(state_dir: Path) -> float | None:
    try:
        return float((state_dir / LAST_SAVE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _save(keyboard: Keyboard, state_dir: Path, out: TextIO) -> None:
    keyboard.clock = time.time  # wall-clock time, so the limit holds across runs
    keyboard.last_save = _last_save(state_dir)
    keyboard.save()
    (state_dir / LAST_SAVE_FILE).write_text(str(keyboard.last_save), encoding="utf-8")
    out.write("Saved to the keyboard.\n")


def main(
    argv: list[str] | None,
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
    backend: Any = None,
    watch: Any = None,
    state_dir: Path | None = None,
) -> int:
    args = _parser().parse_args(argv)
    start = time.monotonic()
    try:
        environ = dict(os.environ)
        if args.simulator:
            environ[library.SIMULATOR_ENV] = args.scenario
        backend = backend if backend is not None else library.default_backend(environ)
        watch = watch if watch is not None else library.default_watch(environ)
    except library.SimulatorSetting as e:
        err.write(f"realforce-keyboard: {e}\n")
        return 2
    folder = state_dir or Path(os.environ.get(STATE_DIR_ENV) or tempfile.gettempdir())
    try:
        if args.command == "list":
            keyboards = library.discover(backend)
            if not keyboards:
                err.write("realforce-keyboard: no REALFORCE R2A / R2SA 112JP found\n")
                return 1
            if args.json:
                out.write(json.dumps([{"id": k.id, "name": k.name} for k in keyboards]) + "\n")
            else:
                out.writelines(f"{k.id}  {k.name}\n" for k in keyboards)
            return 0
        with library.open_keyboard(args.keyboard, backend, watch) as keyboard:
            if args.command == "info":
                info = keyboard.info
                allowed = "in the model table: writes allowed" if info.known else "not in the model table: no writes"
                out.write(f"Keyboard   {keyboard.name} ({keyboard.keyboard.id})\n")
                out.write(f"Model code {info.model_code} ({allowed})\nFirmware   {info.firmware_text}\n")
            elif args.command == "status":
                _print_state(keyboard.read_state(), out, args.json)
            elif args.command == "set":
                if args.what == "apc":
                    state = keyboard.set_apc(args.value)
                elif args.what == "keylock":
                    state = keyboard.set_key_lock(args.value == "on")
                else:
                    state = keyboard.set_swap(args.value == "on")
                out.write("Applied and read back (lost when the keyboard is unplugged; `save` keeps it).\n")
                _print_state(state, out)
            else:
                _save(keyboard, folder, out)
    except InvalidValue as e:
        err.write(f"realforce-keyboard: {e}\n")
        return 2
    except VendorAppRunning as e:
        err.write(f"realforce-keyboard: {e}\n")
        return 3
    except TooSoon as e:
        err.write(f"realforce-keyboard: {e}\n")
        return 4
    except KeyboardError as e:
        err.write(f"realforce-keyboard: {e}\n")
        return 1
    finally:
        if args.timing:
            out.write(f"took {time.monotonic() - start:.3f} s\n")
    return 0


def run() -> None:  # pragma: no cover - the entry point
    sys.exit(main(sys.argv[1:]))
