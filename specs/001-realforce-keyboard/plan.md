# Implementation Plan: REALFORCE keyboard controls for MiraBox Stream Dock

**Branch**: `001-realforce-keyboard` (git branch `feat/initial`) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Note**: written by following `speckit-plan` by hand (Spec Kit 1.5.1), with the skill's Stream Dock additions.

## Summary

A MiraBox Stream Dock plugin for the REALFORCE R2SA-JP3-BK (R2A / R2SA 112-key JIS with APC, USB `0853:0140`):
an APC knob (control-bar layout B, depth ladder), a Key Lock key, favourite APC keys, a Caps Lock / Ctrl swap key,
an info key and a save key (key-face layout A), white on black by default with a "level" colour theme. The
feasibility verdict is **go with limits** (approved 2026-12-23, `research.md`): the plugin speaks Topre's
undocumented vendor HID protocol on interface 2 (64-byte output reports `AA AA cmd flag len data`, answers
`55 55 cmd status ...`), through one write gate in the domain that allows four reads and four writes and refuses
everything else. Nothing has been tried on the user's keyboard yet: the reads, what closing the device does to an
applied change and the per-key APC code are checked in the first hardware session with the user (research.md,
"Verify with the user present"); until then everything runs against the keyboard simulator. Changes are applied
(temporary) and saved only by an explicit press of the knob or the save key, at most once every 10 seconds. The
plugin stands down while REALFORCE CONNECT runs.

## Technical Context

**Language/Version**: Python 3.12 (`.python-version` 3.12.16), packaged per OS with PyInstaller in CI.

**Primary Dependencies**: hidapi (the `hid` module), websocket-client, Pillow; development: pytest, pytest-cov,
ruff, websockets (the fake Stream Dock), PyInstaller. uv with a lockfile and `exclude-newer = "1 day"`.

**Storage**: action settings in Stream Dock (`setSettings`); nothing else. No credentials (the keyboard is local
USB HID).

**Testing**: pytest with branch coverage (at least 90 %), organised by layer: domain and application tests with
in-memory fakes, adapter tests on the keyboard simulator (hidapi's `enumerate()` / `open()` shape) and fakes of
the Windows process and mutex API, render tests, Stream Dock runtime and action tests, the command line, and an
end-to-end test of the plugin process between a fake Stream Dock (websockets) and the simulator; repository tests
(architecture, versions, workflows, packaging, licences). No keyboard, network or vendor software is needed.

**Target Platform**: MiraBox Stream Dock 3.10.206 or later on Windows 11 (the user's N4 Pro, Stream Dock
3.10.206.1211); macOS 11+ built and smoke-tested by CI only.

**Project Type**: desktop plugin (a Stream Dock plugin folder with a PyInstaller executable), with a command line
(`cli.py`, run from source) for the hardware session and a small Python library.

**Performance Goals**: a turn or press shows within 0.2 s (drawn from the pending value before any I/O); a
change is confirmed within 1 s of the knob stopping (settle 0.3 s, then one write and its read-back); a change
made on the keyboard shows within 10 s (state polled every 5 s while a control is visible).

**Constraints**: keys 144x144, the knob segment 176x112, PNG data URLs, never the same picture twice in a row;
one request at a time for the whole process; no I/O while the vendor software runs (watched every 2 s, so it
stops within 2 s and resumes within 5 s); at most one save per 10 s; Stream Dock reads the manifest only at
start-up; WSL cannot see USB devices.

**Scale/Scope**: 6 actions, one keyboard, a handful of placed controls.

## Constitution Check

*GATE: checked before the design and again after it (2026-12-23): passes; no deviations.*

| Principle | How this plan meets it |
|---|---|
| I. The real keyboard is protected | `domain/gate.py` holds the device allow-list (`open_verdict`), the frame shape and the command allow-list (`frame_verdict`: reads `0x02`, `0x23`, `0x83`, `0x85`; writes `0x20` 0-2, `0x82` 0/1, `0x84` 0/1, `0x04`; single frames only; writes only for a known model code) and the never-sent list; `adapters/hid/transport.py` asks it for every frame; the process-wide lock serialises requests; every write is read back (`application/use_cases.py`); `domain/gate.save_verdict` and the monitor enforce one save per 10 s and only on a press; `adapters/vendor/` stands the plugin down while REALFORCE CONNECT runs; the simulator raises on any refused frame, so a test fails if one is ever built; nothing in tests or CI opens a real device. |
| II. Local only, nothing private | no network code, no credentials; logs hold states and errors only; the vendor watch looks only for the vendor software's processes and mutexes. |
| III. Test-first against fakes | tests per layer are written before each module (tasks.md lists them first); the simulator, the fake vendor API and the fake Stream Dock replace everything real; coverage at least 90 % (branch), ruff in CI. |
| IV. Clean Architecture | `domain <- application <- adapters <- composition roots` (`main.py`, `library.py`, `adapters/cli`); `tests/test_architecture.py` enforces it; keyboard I/O runs on the monitor's threads, never on the WebSocket thread. |
| V. Verified facts only | `docs/protocol.md` marks each command upstream (rf_rgb, toprelinux) or checked on this keyboard; until the hardware session nothing is marked checked; the README and the hardware-check document say what is unverified. |
| VI. Clean provenance | rf_rgb (MIT) and toprelinux (information only) are named in `docs/protocol.md`; no code is copied from either; the key numbers and Topre's files are not used (no per-key feature). The MiraboxSpace SDK-derived runtime keeps its MIT notice in `THIRD_PARTY_NOTICES.md`. |

## Project Structure

### Documentation (this feature)

```text
specs/001-realforce-keyboard/
├── spec.md              # what and why (clarified 2026-12-23)
├── research.md          # feasibility (go with limits) and the plan decisions
├── design.md            # icons, colours, control bar and key faces chosen by the user; design/ holds the sheets
├── plan.md              # this file
├── data-model.md        # settings, keyboard state, view models, states and transitions
├── quickstart.md        # scenarios from the tests to the device
├── contracts/
│   ├── streamdock.md    # events handled, commands sent, property inspector messages
│   └── realforce-hid.md # every frame sent to the keyboard, the allow-list and the never-sent list
├── checklists/requirements.md
└── tasks.md             # the work, by phase
```

### Source Code (repository root)

```text
main.py, cli.py                     entry points (PyInstaller / python cli.py); put src/ on the path
main.spec                           PyInstaller build of RealforceKeyboard(.exe)
pyproject.toml, uv.lock             Python 3.12, dependencies, ruff, pytest, coverage
src/realforce_keyboard/
├── __init__.py, library.py         library facade and its composition root (backend, simulator choice)
├── main.py                         the plugin's composition root
├── _version.py
├── domain/                         pure: protocol (frames), models (device table, model codes), settings
│                                   (APC levels, state, device info), gate (open, frame and save rules),
│                                   writes (plans), devices (ids), errors
├── application/                    ports, use_cases (read, change with read-back, save), monitor (the shared
│                                   keyboard monitor: polling, vendor stand-down, writer, save limit, view),
│                                   keyboard (the library object)
└── adapters/
    ├── hid/                        transport (frames, gate, lock, answers), gateway (hidapi backend, session)
    ├── simulator/                  simulated keyboard and bus (hidapi's shape), scenarios
    ├── vendor/                     REALFORCE CONNECT watch (Windows processes and mutexes) and launcher
    ├── render/                     pictures (knob layout B, key layout A) and icons (rounded family), themes
    ├── streamdock/                 runtime (from the MiraboxSpace SDK), actions, presenter
    └── cli/                        realforce-keyboard: list, info, status, set, save
com.unotakashi.realforcekeyboard.sdPlugin/   manifest.json, propertyInspector/, static/img/
design/                             design sources (icons, colour rounds, layouts, final icons, generators)
docs/                               protocol.md, development.md, hardware-check.md, testing-macos.md, images/
scripts/                            make_images, screenshots, licenses, package, exe_smoke
tests/                              domain/, application/, adapters/*, e2e/, repository tests
.github/, .devcontainer/, .claude/skills/{maintenance,release}/
```

**Structure Decision**: one Python package with Clean Architecture layers, the same layout as the user's
MiraBox Corsair Headset and Pulsar Mouse plugins, so the maintenance and release runbooks carry over.

## Integration details

| Trigger | Keyboard requests (in order) | Notes |
|---|---|---|
| first control appears, or a poll while connected (every 5 s while any control is visible) | `0x23` APC, `0x83` Key Lock, `0x85` swap | after connecting: `0x02` device info first; the handle stays open between polls (closing it may revert an applied change: hardware step 4 decides) |
| not connected | discovery only (hidapi `enumerate`, nothing opened or sent) each poll | |
| vendor software found (checked every 2 s) | none; the handle is closed | all controls show "vendor app open" |
| knob turn | none at once; 0.3 s after the last detent: `0x20` with the last level, then `0x23` | only the last level is written; in per-key mode the first detent arms (3 s) and sends nothing |
| favourite APC key | `0x20`, then `0x23` | nothing when the keyboard already has that level |
| Key Lock key / swap key | `0x82` / `0x84` with the inverse, then `0x83` / `0x85` | |
| knob press / save key | `0x04` (timeout 1.5 s) | only when unsaved and at least 10 s after the last save |
| info key press | none to the keyboard; starts REALFORCE CONNECT if installed (the plugin then stands down) | |

Feedback: the pending value is drawn at once; a failure shows `showAlert` and the keyboard's real value ("NOT
APPLIED"); before the first read values show `--` ("READING"); not connected and vendor-app states keep the last
value dimmed. Request timing: 0.3 s per answer for reads and writes (toprelinux uses 120 ms), 1.5 s for the save
and the device info, 3 tries; to be measured in hardware step 8.

## Design

The user's choices (2026-12-23) are in [design.md](./design.md): the rounded icon family, control-bar layout B,
key-face layout A, themes mono (default) and level; the final icons in `design/final/`, drawn by the plugin with
Pillow from the same geometry.

## Complexity Tracking

No constitution deviations.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| none | | |
