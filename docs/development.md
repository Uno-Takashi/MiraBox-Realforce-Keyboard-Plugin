# Development

## Set-up

This is the Realforce Keyboard Plugin for MiraBox Stream Dock (and its command line and library). The project uses
[uv](https://docs.astral.sh/uv/) and Python 3.12 (`.python-version`).

```bash
uv sync                 # create .venv with the runtime and dev dependencies
uv run pytest -q        # all tests with branch coverage (fails under 90 %), incl. end-to-end runs
uv run ruff check .     # lint
uv run ruff format .    # format
```

The tests need no keyboard. Everything that talks to one can use the simulator
(`src/realforce_keyboard/adapters/simulator/`): `SimulatedKeyboard` (applied and saved settings, its device info,
the three interfaces Windows lists; an unplug drops back to the saved settings; faults to inject: refusals, lost
answers, changes that do not stick, odd values, foreign reports) and `SimulatedBus`, which holds several keyboards
(and other Topre devices, listed but never opened) behind hidapi's `enumerate()` / `open()`. Any frame the write
gate refuses, and opening any interface but the vendor one, raises `OSError`, so a test fails if the library ever
does either. `SimulatedVendorWatch` stands in for the REALFORCE CONNECT watch; the Windows watch is tested with a
fake process and mutex API.

The feature's documents follow [GitHub Spec Kit](https://github.com/github/spec-kit) 1.5.1:
`.specify/memory/constitution.md` (the rules, including the write gate) and `specs/001-realforce-keyboard/` (spec,
research, design, plan, data model, contracts, quickstart, tasks). A fresh clone has no `.specify/feature.json`
(local state): write `{"feature_directory": "specs/001-realforce-keyboard"}` into it before running a Spec Kit
command, and start a new feature with `/speckit-specify` (it creates `specs/002-...`).

### Dev Container

`.devcontainer/` sets up the same environment in a container (uv, Python, gh, Claude Code, rtk), with the host's
`~/.claude` and `~/.config/gh` mounted. USB devices are not passed into the container, so it sets
`REALFORCE_KEYBOARD_SIMULATOR=1`: the plugin, the command line and the tests use the simulated keyboard there.

### Maintenance and releases

`.claude/skills/maintenance/SKILL.md` (`/maintenance`) is the runbook for periodic maintenance and
`.claude/skills/release/SKILL.md` (`/release`) the one for publishing a version; both work as checklists by hand.

## Layers and the dependency rule

```
          composition roots: realforce_keyboard/__init__.py + library.py (library), main.py (plugin), adapters/cli
                                      |
adapters:  hid   simulator   vendor   render   streamdock   cli      (keyboard, REALFORCE CONNECT, pictures, Stream Dock)
                                      |
application:   ports   use_cases   keyboard   monitor                (what the program does, through ports)
                                      |
domain:   protocol  models  settings  gate  writes  devices  errors   (pure rules, no I/O)
```

- **domain** is pure Python: the frames (`protocol`), the device table and model codes (`models`), the APC levels,
  the keyboard state and the device info (`settings`), the write gate (`gate`: what may be opened and sent, the
  save interval), the write plans (`writes`), the keyboard ids (`devices`) and the errors.
- **application**: the ports, the use cases (find, change with read-back), `Keyboard` (the library object) and
  `KeyboardMonitor`, the one shared monitor behind every control (polling, the vendor stand-down, the worker that
  does all I/O, the knob's settle, the save limit, the view).
- **adapters**: `hid` (the transport asks the gate for every frame; the gateway discovers without opening and reads
  the device info first), `simulator`, `vendor` (the Windows watch over ctypes, the launcher), `render` (Pillow
  pictures from plain view models), `streamdock` (the runtime from the MiraboxSpace SDK, the controllers, the
  presenter) and `cli`.
- `tests/test_architecture.py` fails when an inner layer imports an outer one, when anything but the Windows watch
  imports ctypes, when any module imports a network library, and when the command line pulls in Pillow or
  websocket-client.

## Layout

```
main.py, cli.py, main.spec          entry points, PyInstaller build of RealforceKeyboard(.exe)
src/realforce_keyboard/             the package (layers above)
com.unotakashi.realforcekeyboard.sdPlugin/   manifest.json, propertyInspector/, static/img/
design/                             design sources: icon candidates, colour rounds, layouts, final icons, generators
specs/, .specify/                   Spec Kit documents
docs/                               protocol.md, hardware-check.md, testing-macos.md, images/
scripts/                            make_images, screenshots, licenses, package, exe_smoke
tests/                              domain/, application/, adapters/*, e2e/, repository tests
```

## Running with a simulated keyboard

```bash
REALFORCE_KEYBOARD_SIMULATOR=1 uv run python main.py -port <port> -pluginUUID x -registerEvent registerPlugin -info {}
uv run python cli.py --simulator status
uv run python cli.py --simulator --scenario perkey status
```

Scenarios: `1` (one keyboard), `multi`, `perkey`, `unknown-model`, `vendor-app` (REALFORCE CONNECT reported as
running), `hid-only` (the simulated keyboard with the system's real vendor watch). Any other value is refused, so a
typo never reaches the real keyboard. The skill's fake Stream Dock also works:
`REALFORCE_KEYBOARD_SIMULATOR=1 node <skill>/scripts/fake-streamdock.mjs --plugin-dir com.unotakashi.realforcekeyboard.sdPlugin -- uv run python main.py`.

## Talking to the real keyboard

Only with the user present and agreeing, in the order of [hardware-check.md](hardware-check.md). WSL cannot see USB
devices: the command line runs on the Windows side (`uv.exe run --no-project --python 3.12 --with hidapi==0.16.0 python
cli.py ...` in a copy of the repository). Never run the command line without `--simulator` otherwise, and never
start, stop or configure REALFORCE CONNECT for a test.

## Building

`uv run pyinstaller --noconfirm main.spec` on Windows or macOS (PyInstaller does not cross-build), then
`uv run python scripts/exe_smoke.py` (the end-to-end scenarios against the built binary), `scripts/licenses.py`
(the licence texts of everything bundled) and `scripts/package.py plugin`. CI (`.github/workflows/`) does all of it
on every push; a `v*` tag publishes the plugin zip with checksums and build provenance.

## Images

`uv run python scripts/make_images.py` writes `static/img/` and `uv run python scripts/screenshots.py` writes
`docs/images/`; CI fails when they are out of date. The icons are drawn in `adapters/render/icons.py` from the
geometry of `design/scripts/gen-icons.mjs`; `design/final/` holds the SVG reference.
