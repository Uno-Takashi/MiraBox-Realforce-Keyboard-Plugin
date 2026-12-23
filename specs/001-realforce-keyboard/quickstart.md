# Quickstart: REALFORCE keyboard controls

## Prerequisites

- uv and Python 3.12; Node.js 18+ for the skill's checks; set-up in `docs/development.md`.
- No keyboard, network or vendor software for scenarios 1 to 4.

## 1. Tests (no keyboard, no network)

    uv run pytest -q
    uv run ruff check . && uv run ruff format --check .

Expected: all pass, branch coverage at least 90 %, the architecture test passes (domain and application import
no hid, Pillow or websocket).

## 2. The plugin folder

    node <skill folder>/scripts/check-plugin.mjs com.unotakashi.realforcekeyboard.sdPlugin

Expected: no errors (six actions, images at their sizes).

## 3. The command line on the simulator

    uv run python cli.py --simulator list
    uv run python cli.py --simulator status
    uv run python cli.py --simulator set apc 1.5
    uv run python cli.py --simulator save

Expected: one simulated keyboard; the status shows 2.2 mm, Key Lock off, swap off; the change reads back as
1.5 mm; the save is accepted (a second save within 10 s is refused).

## 4. The plugin against a fake Stream Dock and the simulator

    uv run pytest tests/e2e -q
    REALFORCE_KEYBOARD_SIMULATOR=1 node <skill folder>/scripts/fake-streamdock.mjs --plugin-dir com.unotakashi.realforcekeyboard.sdPlugin -- uv run python main.py

Expected: the plugin registers; every image is 176x112 (knob) or 144x144 (keys); a knob turn shows the new level
at once and the simulator receives one `0x20` after the knob stops; a knob press sends one `0x04`.

## 5. The keyboard itself (with the user, in order)

Follow `docs/hardware-check.md` step by step, with the user present and agreeing to each step: install hidapi for
the Windows Python (consent), list the keyboard (nothing sent), the first reads (device info, APC), the APC key's
four states, then the writes one at a time with read-back, the stand-down with REALFORCE CONNECT open, timing.
Record every result in `research.md` ("Probes", "Verified and unverified") and `docs/protocol.md`.

## 6. On the device (with the user)

1. Quit Stream Dock completely (tray icon, Quit).
2. Install the build: unzip the plugin folder into `%APPDATA%\HotSpot\StreamDock\plugins\`.
3. Start Stream Dock; place the APC knob and the five keys; try the mono and level themes.
4. Check each user story's acceptance scenarios in `spec.md`: turn the knob (the level follows, stops at the
   ends, the keyboard's indicator changes), press it (saved; a second press within 10 s says wait), the keys,
   REALFORCE CONNECT open (every control stands down), unplug and replug.

Record what was seen (keyboard, firmware, Stream Dock version, OS, date) in `research.md`, "Verified and
unverified". macOS: `docs/testing-macos.md`.
