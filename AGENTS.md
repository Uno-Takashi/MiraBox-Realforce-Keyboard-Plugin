# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, Copilot and others) working on this repository.
Humans: see [README.md](README.md) and [docs/development.md](docs/development.md).

## What this is

A MiraBox Stream Dock plugin written in Python and packaged with PyInstaller as `RealforceKeyboard.exe` (Windows) and
`RealforceKeyboard` (macOS), plus a command line (`cli.py`, run from source) and a Python library
(`realforce_keyboard`) for the Topre REALFORCE R2A / R2SA 112-key JIS keyboard with APC (USB `0853:0140`; the user's
R2SA-JP3-BK). Over the keyboard's vendor HID interface it reads and changes the actuation point of all keys
(1.5 / 2.2 / 3.0 mm), the Key Lock and the Caps Lock / Ctrl swap, and saves them on request: an APC knob (the N4 Pro
control bar, 176x112) and five keys (144x144). Unofficial; not affiliated with MiraBox or Topre.

**Nothing has been sent to a real keyboard yet.** The protocol comes from rf_rgb (MIT) and toprelinux (no licence,
information only); see `docs/protocol.md` and `docs/hardware-check.md`.

## Commands

```bash
uv sync                          # set up
uv run pytest -q                 # tests with branch coverage (fails under 90 %); no keyboard needed
uv run ruff check . && uv run ruff format --check .
uv run python cli.py --simulator status     # the command line on a simulated keyboard
uv run python scripts/make_images.py        # after changing adapters/render
uv run python scripts/screenshots.py        # regenerate docs/images
```

Building: `uv run pyinstaller --noconfirm main.spec` (Windows or macOS), then `scripts/exe_smoke.py`,
`scripts/licenses.py` and `scripts/package.py plugin`. CI runs the checks (`.github/workflows/test.yml`) and builds
(`build.yml`) on every push; a `v*` tag publishes a release (`release.yml`). Maintenance: `/maintenance`
(`.claude/skills/maintenance/SKILL.md`); releases: `/release` (`.claude/skills/release/SKILL.md`).

## Spec Kit

The project's documents follow GitHub Spec Kit 1.5.1: the rules are in `.specify/memory/constitution.md` (read it:
it holds the write gate), the feature in `specs/001-realforce-keyboard/` (spec, research, design, plan, data model,
contracts, quickstart, tasks). Write `.specify/feature.json` (`{"feature_directory": "specs/001-realforce-keyboard"}`)
in a fresh checkout before running `speckit-plan`, `speckit-tasks`, `speckit-analyze`, `speckit-implement` or
`speckit-converge`; never run `speckit-specify` to fix a missing one. A new behaviour is a new feature folder.

## Layers (Clean Architecture)

`src/realforce_keyboard/`, with the dependency rule enforced by `tests/test_architecture.py`:

```
domain  <-  application  <-  adapters  <-  composition roots
```

- `domain/` - pure Python, no I/O, threads, clocks, hid, ctypes, PIL or websocket: `protocol` (frames, answers),
  `models` (device table, model codes), `settings` (APC levels, state, device info), `gate` (open, frame and save
  rules), `writes` (plans with their read-back check), `devices` (ids), `errors`.
- `application/` - imports only the domain (and `threading`, `time`): `ports`, `use_cases`, `keyboard` (the library
  object), `monitor` (`KeyboardMonitor`, `View`).
- `adapters/` - `hid` (`transport`: the gate for every frame, drain, the process-wide `lock`; `gateway`), `simulator`,
  `vendor` (the REALFORCE CONNECT watch: processes and mutexes on Windows through `windows_api.py`; the launcher),
  `render` (Pillow pictures from plain view models; no domain imports), `streamdock` (`runtime/` from the
  MiraboxSpace SDK, `actions/`, `presenter`), `cli`.
- Composition roots: `realforce_keyboard/__init__.py` + `library.py`, `main.py` (the plugin), `adapters/cli/app.py`.

## Rules

- **Keyboard safety (constitution Principle I).** Only the frames `domain.gate.frame_verdict` allows are ever sent,
  only through `Transport.send`, and only to the vendor collection of `0853:0140` (`open_verdict`). Never send a
  factory reset (`0x03`), bootloader or firmware requests (`0xE0`-`0xE3`), RGB or lighting (`0x40`, `0x41`,
  `0x60`-`0x69`), the per-key lock map (`0x80`), the session command (`0x01`), per-key APC (`0x21`, `0x22`) or any
  unknown code; never a frame of another shape. Saves only on an explicit press, at most once per 10 s. No I/O while
  REALFORCE CONNECT runs. Widening the gate or the model table is a constitution amendment and needs a source in
  `docs/protocol.md`, simulator support, tests and a check on the real keyboard with the user present.
- **No requests to the real keyboard** from tests, CI or development runs (the simulator only); never run `cli.py`
  without `--simulator` unless the user is present and asked for it (`docs/hardware-check.md`). Do not install
  hidapi on the Windows side without the user's consent. Never start, stop or reconfigure REALFORCE CONNECT.
- **Provenance.** Copy no code from toprelinux (no licence); do not decompile REALFORCE CONNECT; never commit
  Topre's profile, model or firmware files.
- **MiraBox Stream Dock.** Do not copy into its plugins folder, quit it or restart it unless the user asks.
- **Secrets.** There are none; never read, print or copy any `.env` file.
- **Language.** English for code, comments, docs, commit messages and UI strings. "MiraBox Stream Dock" in prose.
- **Style.** Python 3.12, ruff (line length 120), small typed modules, explicit action registration
  (`adapters/streamdock/actions/__init__.py`), lazy imports listed as hidden imports in `main.spec`.
- **Tests.** By layer (`tests/domain`, `tests/application` with `fakes.py`, `tests/adapters/*` on the simulator,
  `tests/e2e`), written before the code; coverage at least 90 % (branch) and ruff must pass.
- **Pictures.** Change drawing only in `adapters/render`; regenerate `static/img` and `docs/images` with the scripts
  and commit the PNGs. Mono (white on black) is the default; `level` is the only colour theme.
- **Versions.** `pyproject.toml`, `manifest.json` and `src/realforce_keyboard/_version.py` agree
  (`tests/test_versions.py`); add a `CHANGELOG.md` entry for user-visible changes.
- **Threads.** Keyboard I/O happens only on the monitor's worker; never call the keyboard from event handlers.

## Gotchas

- WSL cannot see USB devices; the real keyboard is reached only from the Windows side (`docs/hardware-check.md`).
- One handle receives every answer on Windows: REALFORCE CONNECT and the plugin talking at once would mix answers,
  hence the stand-down.
- The keyboard handle stays open between polls on purpose (closing it may revert an applied change; unverified).
- Stream Dock must be quit before replacing `RealforceKeyboard.exe`, and reads the manifest only at start-up.
- The packaged plugin has no console on Windows; logs go to `logs/plugin.log` next to the executable.
- `setImage` has no state field: the controls resend the whole picture when anything changes.
