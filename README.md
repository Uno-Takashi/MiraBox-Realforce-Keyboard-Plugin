# Realforce Keyboard Plugin for MiraBox Stream Dock

[![CI](https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/actions/workflows/ci.yml/badge.svg)](https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/actions/workflows/ci.yml)
[![Coverage](https://raw.githubusercontent.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/python-coverage-comment-action-data/badge.svg)](https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/tree/python-coverage-comment-action-data)
[![Release](https://img.shields.io/github/v/release/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin)](https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/releases/latest)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20(untested)-informational)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Spec Kit](https://img.shields.io/badge/docs-GitHub%20Spec%20Kit-6f42c1)](specs/001-realforce-keyboard/spec.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A [MiraBox Stream Dock](https://www.mirabox.com/) plugin for the **Topre REALFORCE R2A / R2SA 112-key JIS keyboard
with APC** (USB `0853:0140`, for example the R2SA-JP3-BK): **turn a knob to change the actuation point** (1.5, 2.2
or 3.0 mm for all keys), switch the **Key Lock** and the **Caps Lock / Ctrl swap** with keys, put **favourite
actuation points** on keys, and **save** the settings to the keyboard when you want to keep them, without opening
REALFORCE CONNECT.

**Unofficial**: this project is not affiliated with, endorsed by or supported by MiraBox or Topre. "REALFORCE",
"Topre" and "REALFORCE CONNECT" are used only to say what it works with.

> **Status: not yet tried on a real keyboard.** The plugin speaks Topre's undocumented vendor HID protocol as
> described by two open-source projects, and everything is tested against a simulated keyboard. The first session
> with the real keyboard follows [docs/hardware-check.md](docs/hardware-check.md), step by step, with its owner
> present. Until it is done, do not install the plugin.

## Features

- **APC knob** (N4 Pro control bar): the actuation point in large type with a depth ladder (the current depth lit),
  the Key Lock state, and the status. Turn right for a deeper point, left for a lighter one; it stops at 1.5 and
  3.0 mm. The change shows at once and is applied when the knob stops. **Press to save** to the keyboard.
- **Key Lock key**: shows and switches the Key Lock (by default it locks the Windows and Hankaku/Zenkaku keys).
- **Actuation point keys**: one key per favourite point (lit while the keyboard uses it), or one key that steps
  through 1.5, 2.2 and 3.0 mm.
- **Caps Lock / Ctrl swap key**: shows and switches the swap.
- **Info key**: the keyboard's model code and firmware; press to open REALFORCE CONNECT.
- **Save to Keyboard key**: saves the applied settings, for a Stream Dock without knobs.
- **Changes are temporary until you save**: unplugging the keyboard returns it to its saved settings, so nothing
  sticks by accident. Saves write the keyboard's flash: at most one every 10 seconds, and only when you press.
- **REALFORCE CONNECT comes first**: while it runs, the plugin closes the keyboard, sends nothing and says so.
- White on black by default, like Stream Dock's own knobs; a **level** colour theme (blue 1.5 mm, green 2.2 mm,
  red 3.0 mm, the colours Topre's software uses) can be chosen per control.
- A **write gate** checks every frame: only four reads and four writes are ever sent, and never a factory reset,
  a firmware or bootloader request, lighting, or anything unknown. No network, no account.

### Knob

![The APC knob in its states, white on black and in the level theme](docs/images/knob-states.png)

### Keys

![The keys in their states, white on black and in the level theme](docs/images/key-states.png)

## Requirements

- A REALFORCE R2A or R2SA, 112-key JIS, with APC (USB `0853:0140`, product "REALFORCE 112JP"). Other REALFORCE
  models (R3, R3S, GX1, R2 RGB, other layouts) are not supported and are never opened.
- MiraBox Stream Dock 3.10.206 or later on Windows 10 or 11 (an N4 Pro for the knob; the keys work on any Stream
  Dock). macOS 11 or later is built but untested on hardware ([docs/testing-macos.md](docs/testing-macos.md)).
  Stream Dock has no Linux version.
- Nothing else: no vendor software, no driver, no account.

## Install

Only after the hardware check ([docs/hardware-check.md](docs/hardware-check.md)).

1. Download `com.unotakashi.realforcekeyboard.sdPlugin.zip` from the
   [latest release](https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/releases/latest) and check it
   against `SHA256SUMS.txt` (and its build provenance: `gh attestation verify <zip> --repo
   Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin`).
2. Quit Stream Dock completely (tray icon, Quit).
3. Unzip the folder into `%APPDATA%\HotSpot\StreamDock\plugins\` (macOS:
   `~/Library/Application Support/HotSpot/StreamDock/plugins/`).
4. Start Stream Dock. The actions are under "REALFORCE Keyboard".

## Usage

- Drag "Actuation Point (knob)" onto a knob, and any of the keys onto keys. Each action's settings choose the
  colours (white on black or the level colours); the actuation point key also chooses its point or stepping.
- Turn the knob or press a key: the change applies at once and lasts until the keyboard is unplugged. Press the knob
  or the "Save to Keyboard" key to keep it (the keyboard's own Fn+F9 also saves).
- In per-key mode (the keyboard's fourth APC state) the knob shows "Per key": the first detent asks to turn again,
  the second sets all keys to 2.2 mm.
- Everything the plugin changes can also be changed back on the keyboard itself: its APC key, Fn+F12 (Key Lock),
  Fn+F11 (swap).

## How it works

The keyboard has a vendor HID interface (interface 2, usage page `FF00`). The plugin opens only that interface and
sends 64-byte requests `AA AA <command> 00 <length> <payload>`, answered by `55 55 <command> <status> ...`. It
reads the device info when it connects, then the actuation point, the Key Lock and the swap every 5 seconds while
one of its controls is visible, and writes only what you ask for, reading each change back. The commands and their sources are in
[docs/protocol.md](docs/protocol.md).

## Command line

`cli.py` runs the same library from a terminal (from source; it needs only hidapi). It is the tool of the hardware
check:

```bash
uv run python cli.py --simulator list       # a simulated keyboard; without --simulator: the real one
uv run python cli.py --simulator info
uv run python cli.py --simulator status
uv run python cli.py --simulator set apc 1.5
uv run python cli.py --simulator save
```

### As a Python library

```python
from realforce_keyboard import open_keyboard

with open_keyboard() as keyboard:
    print(keyboard.info.model_code, keyboard.read_state())
    keyboard.set_apc("1.5")
```

## Troubleshooting

- Every control says "VENDOR APP OPEN": REALFORCE CONNECT (or its R2 program) runs; quit it.
- "UNKNOWN MODEL": the keyboard's model code is not in the plugin's table, so nothing is written (reads still
  work); please open an issue with the code the info key shows.
- "NOT APPLIED": the keyboard did not take a change; the real value is shown. "WAIT": a save less than 10 seconds
  after the last one.
- The plugin's log: `logs/plugin.log` next to `RealforceKeyboard.exe`.

## Development

See [docs/development.md](docs/development.md) and [AGENTS.md](AGENTS.md). The feature is documented the
[GitHub Spec Kit](https://github.com/github/spec-kit) way in [specs/001-realforce-keyboard/](specs/001-realforce-keyboard/)
(specification, research, design, plan, contracts, tasks) under the project's
[constitution](.specify/memory/constitution.md).

```bash
uv sync
uv run pytest -q          # no keyboard needed: everything runs on the simulator
```

## Credits

- The protocol facts come from [xxx/rf_rgb](https://github.com/xxx/rf_rgb) (MIT) and
  [st0nie/toprelinux](https://github.com/st0nie/toprelinux) (read as information only); no code was copied.
- The plugin runtime is derived from the [MiraboxSpace StreamDock-Plugin-SDK](https://github.com/MiraboxSpace/StreamDock-Plugin-SDK)
  (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE).
