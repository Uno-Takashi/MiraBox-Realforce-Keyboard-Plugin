# MiraBox Realforce Keyboard Plugin Constitution

## Core Principles

### I. The real keyboard is protected (NON-NEGOTIABLE)

The plugin talks to a REALFORCE keyboard over Topre's undocumented vendor HID protocol. Every frame passes one
write gate in the domain layer before an adapter may send it, and the gate refuses everything it does not know.

- **Device allow-list.** Only vendor ID `0x0853`, product ID `0x0140` (REALFORCE R2A / R2SA, 112-key JIS),
  USB interface 2, usage page `0xFF00`, usage `0x01` is ever opened. The keyboard and multimedia collections
  (interfaces 0 and 1) are never opened. Before the first write of a session the device info is read and the
  model code must be one listed in `docs/protocol.md`.
- **Frame shape.** Only 64-byte output reports of the documented shape are sent (with the leading report ID
  `0x00` that hidapi needs on Windows): `AA AA <command> <flag> <length> <payload>`, `length` equal to the
  payload's length, zero padding. `flag` is `0x00` for a single frame; the multi-frame flags are used only by a
  command the allow-list marks as multi-frame, with exactly its documented frame count and lengths. Nothing
  else is ever written: no feature reports, no other report sizes.
- **Command allow-list.** Reads: `0x02` device info, `0x23` APC for all keys, `0x83` Key Lock, `0x85`
  Caps Lock / Ctrl swap. Writes: `0x20` APC for all keys (values 0-2: 1.5 / 2.2 / 3.0 mm), `0x82` Key Lock
  (0 or 1), `0x84` Caps Lock / Ctrl swap (0 or 1), `0x04` save to the keyboard. The session command `0x01`,
  the per-key APC read `0x22` and write `0x21` and any further value join only by an amendment (Governance),
  after the hardware checks in `specs/001-realforce-keyboard/research.md` have shown what they do.
- **Never sent.** `0x03` factory reset; `0xE0`-`0xE3` bootloader and firmware transfer; `0x40`, `0x41` and
  `0x60`-`0x69` per-key RGB and lighting effects; `0x80` the per-key lock map; any code not in the allow-list,
  unknown codes included. The plugin never opens firmware files or the vendor software's firmware folder.
- **One request at a time.** A process-wide lock serialises requests; each waits for the `55 55 <command>`
  answer with status 0, with at most 3 tries. After a write whose answer was lost, the value is read back
  before anything is written again. Every write is read back, and a value that did not stick is shown as an
  error.
- **Flash wear.** Changes go to the keyboard's working memory. A save (`0x04`, a flash write) happens only on
  an explicit press by the user and at most once per 10 seconds; knob turns, app-linked switching and polling
  never save.
- **The vendor software comes first.** While REALFORCE CONNECT runs (`REALFORCE CONNECT.exe`,
  `REALFORCE R2 Software.exe`, `REALFORCE Software.exe`, or the mutexes `RFSW0.Mutex`, `RFSW2.Mutex`,
  `RFSW3.Mutex` exist) the plugin closes the device, sends and reads nothing, and shows that it stood down.
- **Fail soft.** On an unexpected answer the plugin stops writing to that keyboard, keeps the last reading and
  says so on the control.
- **People present.** Tests, CI and development runs never open a real HID device: they use the keyboard
  simulator, fakes and a fake Stream Dock. Any request to the real keyboard, a read included, happens only with
  the user's consent; a write to the real keyboard only with the user present and agreeing, in the order of
  the hardware checks in `research.md`.

Rationale: the protocol is reverse engineered by others and partly untested; a wrong frame could reset the
keyboard, start its bootloader or wear its flash.

### II. Local only, nothing private

The plugin needs no account, token or credential and makes no network requests. It never opens `.env` files,
other applications' token stores or the user's documents. Logs hold device state and errors, not typed text or
key events (the plugin never opens the keyboard's typing interface). App-linked APC looks only at the
executable name of the application that started or came to the front, keeps the names the user chose in the
action's settings on the user's machine, and logs no other application names.

### III. Test-first against fakes

Tests are written before the code they cover and fail first. Every user story has unit tests (domain and
application, with in-memory fakes), adapter tests against the keyboard simulator, and an end-to-end test that
starts the plugin between a fake Stream Dock and the simulator. The write gate has a test for every refused
command, value and frame shape. The suite passes with the network off and no keyboard plugged in. The test bar
is the MiraBox Corsair Headset Plugin's: tests organised by layer (`tests/domain`, `tests/application`,
`tests/adapters/*`, `tests/e2e`) plus repository tests (architecture, versions, workflows, packaging,
licences); branch coverage at or above 90 %; ruff lint and format (line length 120) in CI.

### IV. Clean Architecture

`domain <- application <- adapters <- composition roots`. The domain is pure (no I/O, threads, clocks, hid,
Pillow or sockets) and holds the models, the frame codec, the write gate and the change plans; the application
reaches time and I/O only through ports; HID, the simulator, the vendor-software watch, rendering and Stream
Dock code live in adapters; concrete adapters are wired only in a composition root. `tests/test_architecture.py`
fails when an inner layer imports an outer one. Keyboard I/O runs off the WebSocket thread.

### V. Verified facts only

Every statement about Stream Dock, REALFORCE CONNECT or the keyboard says how it is known: checked on the
user's hardware (device, firmware, OS and versions), "upstream" with its source (rf_rgb, toprelinux, Topre's
manual), or "simulator only". `docs/protocol.md` lists each command with its source and whether it was tried on
this keyboard. Documents and specs match the code; unverified behaviour is written down as unverified.

### VI. Clean provenance

rf_rgb (MIT) may be adapted with its notice in `THIRD_PARTY_NOTICES.md`. toprelinux has no licence: it is read
as information only, no code is copied from it, and each command it describes is verified independently.
REALFORCE CONNECT and its libraries are not decompiled. Topre's profile and model files (`.key`, `.r3k`),
firmware and images are never committed or published; key-number tables come from the public IBM key-position
numbering or are read from the user's installed files at run time.

## Product Constraints

- Unofficial: the README's first paragraph says the plugin is not affiliated with or endorsed by MiraBox or
  Topre. "REALFORCE", "Topre" and "REALFORCE CONNECT" are used only to say what the plugin works with; no Topre or
  REALFORCE logos appear in icons, images or documents.
- The user makes every user-facing choice: the spec, go / no-go, icons, colours, the control-bar layout and
  releases. The control bar defaults to mono (white on black, like Stream Dock's built-in knobs); colour
  themes are optional.
- Supported keyboard: REALFORCE R2A / R2SA 112-key JIS with APC (`0853:0140`). Another model is added only with a
  source, simulator support, tests and a tested report.
- Supported host: MiraBox Stream Dock 3.10.206 or later on Windows 11 (the user's N4 Pro). macOS builds are made
  and smoke-tested by CI only and ship with `docs/testing-macos.md`.
- Action UUIDs never change after a release; versions agree in `pyproject.toml`, `manifest.json` and the
  version module.
- Public repository, MIT licence; code, comments, documents, UI strings and commit messages in English.

## Development Workflow

- Spec Kit flow per feature: specify, clarify, plan, tasks, analyze, implement, converge. The feasibility
  verdict (go / no-go) is approved by the user before any design or code.
- Default stack: Python 3.12, hidapi, websocket-client, Pillow, PyInstaller, built per OS in CI; dependencies
  managed with uv.
- Conventional Commits. Nothing is pushed, tagged or published without the user.
- Installing anything outside the project (hidapi in the Windows Python, for example), quitting Stream Dock,
  copying into its plugins folder, tagging and publishing happen only with the user's consent.

## Governance

This constitution overrides other practices in this repository; `AGENTS.md` repeats its rules for coding
agents. Amendments go through `speckit-constitution` with a version bump (MAJOR for removing or redefining a
principle, MINOR for a new principle or a widened allow-list of devices, commands or values, PATCH for wording)
and a note in the pull request. Widening an allow-list also needs the command's source in `docs/protocol.md`,
simulator support, tests, and a check on the real keyboard with the user present. Plans re-check the gates
after each amendment.

**Version**: 1.0.0 | **Ratified**: 2026-12-22 | **Last Amended**: 2026-12-22
