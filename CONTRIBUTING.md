# Contributing

Thanks for helping! Issues and pull requests are welcome. This plugin is unofficial: it is not affiliated with or
endorsed by Topre or MiraBox, so please report problems here rather than to their support.

## Reporting a keyboard or a problem

Open an issue (the bug report form asks for these) with:

- the keyboard's model number from the label underneath (for example `R2SA-JP3-BK`) and its USB id from Device
  Manager (for example `VID_0853&PID_0140`),
- the firmware version (from REALFORCE CONNECT or the plugin's Keyboard Info key), if you know it,
- the MiraBox Stream Dock device and software version, the operating system, and whether REALFORCE CONNECT is
  installed or running,
- what you expected and what you saw,
- the end of `%APPDATA%\HotSpot\StreamDock\plugins\com.unotakashi.realforcekeyboard.sdPlugin\logs\plugin.log`.

A report that an untested setup works (another firmware version, macOS) is just as useful as a bug report. Reports
of other REALFORCE models or firmware are welcome too: say the model number, the USB id and the model code the
Keyboard Info key shows. A model is added only with a source for its protocol (`docs/protocol.md`), simulator support,
tests and a check on that keyboard with its owner present.

## Pull requests

1. `uv sync`, then make your change with tests that run without hardware: the keyboard simulator in
   `src/realforce_keyboard/adapters/simulator/` (`REALFORCE_KEYBOARD_SIMULATOR=1` for the plugin, `--simulator` for
   the command line), the fakes of the vendor-software watch, and the in-memory fakes of the application tests. Keep
   the dependency rule of the layers (`tests/test_architecture.py`).
2. `uv run pytest -q`, `uv run ruff check .` and `uv run ruff format --check .` must pass.
3. If you changed the pictures, run `scripts/make_images.py` and `scripts/screenshots.py` and commit the PNGs.
4. Add a line to `CHANGELOG.md` under *Unreleased* for user-visible changes.
5. Write code, comments, docs, UI strings and commit messages in English. Commit messages follow
   [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:`, ...).

## The real keyboard

The protocol is reverse engineered by others and partly untested, and a wrong frame could reset the keyboard, start
its bootloader or wear its flash. So:

- Tests, CI and development runs never open a real HID device; they use the simulator and fakes.
- Any request to a real keyboard, a read included, happens only with its owner's consent, and a **write only with the
  owner present** and agreeing, in the order of `docs/hardware-check.md`.
- Every frame passes the write gate in `src/realforce_keyboard/domain/gate.py` (four reads, four writes, saves only
  on an explicit press and at most once every 10 seconds). Changes that widen it (a new command, value or frame
  shape) need a source in `docs/protocol.md`, simulator support, tests, a check on the real keyboard with its owner
  present, and an amendment of the constitution (`.specify/memory/constitution.md`). Factory reset, firmware,
  bootloader, lighting and per-key lock map commands are never accepted.
- Do not copy code from projects without a licence (toprelinux is read as information only), do not decompile
  REALFORCE CONNECT, and never commit Topre's files (profiles, firmware, images).
