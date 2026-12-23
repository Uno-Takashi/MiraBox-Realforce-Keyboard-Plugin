# Research: MiraBox Realforce Keyboard Plugin

Phase 0 of `specs/001-realforce-keyboard/`: the feasibility check (step 2 of the skill), written before
`speckit-plan`. Checked on 2026-12-22. Nothing was sent to the keyboard: no output, feature or input report, not
even a read. The first session with the keyboard happens later, with the user present ("Verify with the user
present" below).

## Feasibility verdict

- **Decision**: **Go with limits**, approved by the user on 2026-12-23 (chosen from Go / Go with limits / Stop).
- **Rationale**: the keyboard exposes a vendor HID collection that any signed-in user can open on Windows, and
  two independent open-source projects describe the same frame layout and the same write commands for the
  settings the spec needs (actuation point for all keys, Key Lock, Caps Lock / Ctrl swap, save). One of them used
  the writes on a REALFORCE RGB of the same R2 generation and the same Windows app. Every setting the plugin
  changes can also be restored on the keyboard itself.
- **Alternatives considered**: driving REALFORCE CONNECT instead of the keyboard (no command line, local API,
  hotkeys or profile switching to drive: not possible); the keyboard's own Fn combinations (act in firmware,
  cannot be sent from the PC); Topre's protocol library `RFSWLib.dll` (not documented, licence unknown, would
  need decompiling: excluded by the constitution).
- **Limits**: the reads and the session command are described only by a project that never ran them on
  hardware; whether an applied (unsaved) change lasts after the plugin closes the device is unknown; the macOS
  build cannot be tried on hardware; the keyboard has no push events, so the plugin refreshes by polling.
  Not possible on this keyboard: rapid trigger, analog depth, Dual-APC, 0.8 mm, on-board profiles, keymap
  layers, full remapping, per-key RGB, battery (see "Features").

## Summary

- Device: REALFORCE R2A / R2SA, JIS full size, 112 keys, with APC; USB `0853:0140`, product string
  "REALFORCE 112JP", REV 0001, no USB serial number; wired only.
- Interface: no official API. Topre's undocumented vendor HID protocol on USB interface 2 (usage page `0xFF00`,
  usage `0x01`): 64-byte output reports `AA AA <cmd> <flag> <len> <data>`, answered by `55 55 <cmd> <status> ...`
  input reports. Sources: [xxx/rf_rgb](https://github.com/xxx/rf_rgb) (MIT) and
  [st0nie/toprelinux](https://github.com/st0nie/toprelinux) (no licence).
- Authentication: none (local USB; no administrator rights needed to open the vendor collection).
- Limits: no push events (poll every 5 to 10 s while a control is visible); requests one at a time; real latency
  unknown (toprelinux uses 120 ms and 1200 ms timeouts with 3 tries).
- Operating systems: Windows 11 (target; Topre's software is Windows-only); macOS expected through hidapi, not
  tried.
- Stream Dock: N4 Pro (USB `5548:1021`), Stream Dock 3.10.206.1211: keys 144x144, knob segment 176x112.
- Spec Kit: 1.5.1 via `specify init` (Claude Code integration, shell scripts).

## Decisions for the user

Each changes the spec or the plan. Recommended answers first. Answered on 2026-12-23: U1 (go with limits) and U3
(a: temporary, saved by a knob press), then U2, U4, U5 and the save key, all recorded in `spec.md`
("Clarifications"). Nothing is open.

| # | Decision | Options | Recommended | Affects |
|---|---|---|---|---|
| U1 | Go / no-go | Go with limits; Go; Stop | Go with limits (the limits above). **Answered 2026-12-23: Go with limits** | everything |
| U2 | The exact model on the keyboard's label (underside), and its firmware if known | R2A-JP4-BK, R2A-JPV-IV, R2SA-JP3-BK, R2SA-JP3-IV, other | read the label; the device-info read confirms it in the first hardware session. **Answered 2026-12-23: R2SA-JP3-BK** (to confirm against the keyboard's own answer) | the model allow-list, `docs/protocol.md` |
| U3 | Changes temporary or saved by default | (a) applied only, saved by a knob press; (b) saved automatically after each change, at most once per 10 s | (a): no flash wear, an unplug undoes a mistake, matches the vendor app's "Save to keyboard". **Answered 2026-12-23: (a)** | FR-005, the knob press, the unsaved marker |
| U4 | App-linked APC | (a) later feature; (b) in this feature, following the application in front; (c) in this feature, only start and quit | (a) until the hardware checks show that an applied change lasts without a save; then (b). **Answered 2026-12-23: not built** (out of scope; no application watching) | User Story 6, FR-011, an extra adapter |
| U5 | Which features first | (a) knob + Key Lock + info, then favourite keys + swap, app-linked last; (b) all of User Stories 1 to 5 at once; (c) knob only | (a): the knob is the main value; the Key Lock key is the simplest write; info is needed for the model check. **Answered 2026-12-23: v1 = APC knob, Key Lock key, favourite APC keys, Caps/Ctrl swap key, info key and a save key** | the order of `tasks.md` phases |
| U6 | A save key for setups without a knob | build it; rely on the keyboard's Fn+F9 | build it. **Answered 2026-12-23: build it** (explicit press only, the 10 s limit shared with the knob, shows the unsaved marker) | User Story 6, FR-004, FR-011 |

Also needed before the first hardware session (consent, not a design choice): installing `hidapi` into the
Windows Python (3.11.9 is installed; hidapi is not), or using a uv-managed Python on Windows.

## Sources

| Source | Official or undocumented | What it covers | Checked |
|---|---|---|---|
| [xxx/rf_rgb](https://github.com/xxx/rf_rgb) `lib/rf_rgb/protocol.rb` | undocumented (reverse engineered, MIT, last push 2022-01-04) | frame layout; writes `0x20`, `0x21`, `0x82`, `0x84`, `0x04`, RGB; used on a REALFORCE RGB (`013A`) | 2026-12-22 |
| [st0nie/toprelinux](https://github.com/st0nie/toprelinux) `r2.py`, `protocol.py`, `hid.py`, `firmware.py` | undocumented (no licence, last push 2026-09-03, "not fully tested on real hardware") | frame and answer layout, flags, reads `0x02`, `0x22`, `0x23`, `0x43`, `0x45`, `0x81`, `0x83`, `0x85`, session `0x01`, factory reset `0x03`, bootloader and firmware `0xE0`-`0xE3`, timeouts. Information only: no code copied | 2026-12-22 |
| [REALFORCE Software User's Manual](https://images-na.ssl-images-amazon.com/images/I/C1L43Jx7dpS.pdf) (Topre, August 2018) | official | APC levels, Key Lock, Caps/Ctrl swap, "Save to keyboard", what happens without saving | 2026-12-22 |
| [REALFORCE R2 Fn key sheet](https://www.realforce.co.jp/support/files/fnc-keys-R2.pdf) (Topre) | official | the APC full-size JIS models; Fn+F9 save, Fn+F11 swap, Fn+F12 Key Lock | 2026-12-22 |
| REALFORCE CONNECT Software 4.1.1.0, installed on the user's PC | official (vendor app; not decompiled) | model table for PID `0140` from the installed profile files, process and mutex names, the HID path the app uses (MI_02) | 2026-12-22 |
| [q-p/RealforceControl](https://codeberg.org/q-p/RealforceControl) | undocumented (MIT, GX1, updated 2026-10-07) | the vendor usage page reachable on macOS without disturbing typing (on a GX1) | 2026-12-22 |
| [rocketman2654/TopreRT](https://github.com/rocketman2654/TopreRT) | custom firmware (AGPL-3.0, R3S only) | rapid trigger exists only as custom R3S firmware: out of scope | 2026-12-22 |
| Linux `drivers/hid/hid-topre.c` (torvalds/linux) | official (kernel) | fixes the report descriptor of other R2 / R3S models only; no settings | 2026-12-22 |
| Skill `references/hardware-notes.md`, `references/manifest.md`, `references/protocol.md` | verified on the N4 Pro / upstream | key and knob sizes, events; `ApplicationsToMonitor` and `applicationDidLaunch` are upstream-only | 2026-12-22 |

## Findings

| Question | Answer | Source | Checked |
|---|---|---|---|
| Interface exists and is documented | Not documented by Topre. Two independent descriptions agree on the frame layout and the writes `0x20` (APC all keys), `0x21` (APC per key, 3 frames 59/59/10), `0x82` (Key Lock), `0x84` (Caps/Ctrl swap), `0x04` (save). Only toprelinux describes reads and the session command `0x01` | rf_rgb, toprelinux | 2026-12-22 |
| The connected model | `USB\VID_0853&PID_0140`, "REALFORCE 112JP". MI_00 keyboard, MI_01 multimedia (consumer control and keyboard), **MI_02 vendor-defined (usage page `FF00`, usage `01`)**. USB only, no Bluetooth entry | `Get-PnpDevice` / `Get-PnpDeviceProperty` (the OS's device tree; nothing sent to the keyboard) | 2026-12-22 |
| The model in Topre's tables | PID `0140` = REALFORCE JP 112: APC enabled, no RGB, indicator LED settings, 112 keys and four indicators (Num, Caps, Scroll, Key Lock). Profile names for it: AGAZ05-AGAZ08, AGAK07, AGAZJ5, AGAZJ7 | installed profile files (read locally; not to be published) | 2026-12-22 |
| Authentication and credentials | None | - | 2026-12-22 |
| Elevation (administrator, driver, another app running) | None: MI_02 is a plain HID device (`HidUsb`, no exclusive owner) | PnP properties | 2026-12-22 |
| Rate limits, push or poll, latency | No push; one request at a time; latency unknown | toprelinux `hid.py`, `protocol.py` | 2026-12-22 |
| Settings storage | Changes are live in the keyboard's working memory; "Save to keyboard" (`0x04`, or Fn+F9) stores APC, Key Lock, swap and indicator settings in flash. The manual says leaving the app without saving, or unplugging, returns to the saved settings: whether closing the device handle (or `0x01` end) also reverts is **unknown** | User's Manual sections 6, 8, 10; Fn sheet note 2 | 2026-12-22 |
| Reach on Windows | hidapi can open MI_02 as the signed-in user; the Windows Python 3.11.9 is installed, hidapi is not | PnP properties; `python.exe` check | 2026-12-22 |
| Reach on macOS | Expected through hidapi on usage page `FF00` (shown for the GX1 by RealforceControl); not tried; no Topre R2 software for macOS is known | RealforceControl | 2026-12-22 |
| Stream Dock controls on the user's device | N4 Pro, Stream Dock 3.10.206.1211; keys 144x144, knob segment 176x112; `dialRotate`, `dialUp` verified by the user's other plugins; `touchTap` upstream-only | skill references | 2026-12-22 |
| Exclusive access | Every open handle receives every `55 55` answer on Windows, so the vendor app and the plugin talking at once would confuse each other: the plugin stands down while `REALFORCE CONNECT.exe`, `REALFORCE R2 Software.exe` or `REALFORCE Software.exe` runs, or `RFSW0.Mutex`, `RFSW2.Mutex`, `RFSW3.Mutex` exists. The vendor app is not resident (no service, no Run key, no task, `AutoStart` false) | vendor binaries' strings, `Win32_Service`, `Win32_Process`, the app's ini files | 2026-12-22 |
| Write risks | Factory reset (`0x03`) and bootloader / firmware transfer (`0xE0`-`0xE3`) exist: never sent. Saves write flash: only on an explicit press, at most once per 10 s. Every setting changed can be restored on the keyboard (APC key, Fn+F12, Fn+F11) | toprelinux `protocol.py`, `firmware.py`; Fn sheet | 2026-12-22 |
| App-linked APC | Stream Dock's `ApplicationsToMonitor` is a fixed list in `manifest.json` (read only at Stream Dock's start) and reports only start and quit (`applicationDidLaunch` / `applicationDidTerminate`, upstream-only, not verified on the device). A list the user edits and "the application in front" need the plugin's own watch of the foreground application (a Windows API call about once a second; macOS later) | skill `references/manifest.md`, `references/protocol.md` | 2026-12-22 |
| Rapid trigger, analog depth, Dual-APC | Not on the R2: three fixed points (1.5 / 2.2 / 3.0 mm) for all keys or per key | User's Manual section 3; TopreRT | 2026-12-22 |
| Defaults and colours of the APC levels | Batch (all keys) default 2.2 mm; per-key default 1.5 mm. Topre's software shows 1.5 mm in blue, 2.2 mm in green, 3.0 mm in red (used as a colour idea in `design.md`). The keyboard's own APC indicator colours are not in the manual or the Fn key sheet: not checked | User's Manual section 3 | 2026-12-22 |

### The protocol as far as it is known (for `contracts/` and `docs/protocol.md` later)

Request (hidapi on Windows: 65 bytes with report ID `0x00` first): `AA AA cmd flag len data[len]`, zero padded.
`flag` = `0x00` for a single frame; multi-frame writes use `0x40|seq` (first), `0x80|seq` (middle), `0xC0|seq`
(last), seq from 1; bit `0x20` suppresses the keyboard's LED confirmation (toprelinux only). Answer:
`55 55 cmd status flag len data`; `status` 0 = OK (toprelinux). rf_rgb checks only `55 55 cmd`.

| Cmd | Meaning | Payload | Sources | Tried by others | This plugin |
|---|---|---|---|---|---|
| `0x01` | session start (`00`) / end (`01`) | 1 byte | toprelinux | no | only after the checks, by amendment |
| `0x02` | device info: model code (8 ASCII), firmware (4 bytes) | none -> 12 bytes | toprelinux | no | read |
| `0x04` | save to the keyboard (flash) | none | rf_rgb, toprelinux | rf_rgb on R2 RGB | write (explicit press, 10 s limit) |
| `0x20` / `0x23` | set / get APC for all keys: 0 = 1.5, 1 = 2.2, 2 = 3.0 mm | 1 byte | set: both; get: toprelinux | set: rf_rgb on R2 RGB | write 0-2 / read |
| `0x21` / `0x22` | set / get APC per key, 128 entries | 3 frames 59/59/10 (get 58/58/12) | set: both; get: toprelinux | set: rf_rgb on R2 RGB | not in this feature |
| `0x82` / `0x83` | set / get Key Lock | 1 byte | set: both; get: toprelinux | set: rf_rgb on R2 RGB | write 0/1 / read |
| `0x84` / `0x85` | set / get Caps Lock / left Ctrl swap | 1 byte | set: both; get: toprelinux | set: rf_rgb on R2 RGB | write 0/1 / read |
| `0x80` / `0x81` | set / get the per-key lock map | 3 frames | both | rf_rgb: "doesn't seem to do anything" | **never** |
| `0x42`-`0x45` | indicator brightness and colours | | both / toprelinux | encoding on the non-RGB R2 unknown | not in this feature |
| `0x40`, `0x41`, `0x60`-`0x69` | per-key RGB, lighting effects | | both | RGB models only | **never** |
| `0x03` | factory reset | | toprelinux | | **never** |
| `0xE0`-`0xE3` | bootloader, firmware transfer | | toprelinux | | **never** |

Key numbers for per-key tables (a later feature) follow the IBM key-position numbering (Esc 110, F1 112 in the
installed profile); Topre's profile files are not copied into the repository.

## Probes on the real service or device

| Date | Command or request (read-only) | Device / account | Result |
|---|---|---|---|
| 2026-12-22 | `Get-PnpDevice -PresentOnly` / `Get-PnpDeviceProperty` for `VID_0853` (PowerShell from WSL; the OS's device tree, nothing sent to the keyboard) | REALFORCE 112JP `0853:0140` | 9 present nodes; MI_02 = vendor `FF00:01` |
| 2026-12-22 | Uninstall registry, `Win32_Service`, `Win32_Process`, Run keys, scheduled tasks | REALFORCE CONNECT 4.1.1.0 | installed, nothing resident |
| 2026-12-22 | Read the installed profile files and the vendor app's ini files (settings only, no credentials) | | model table above; firmware files never opened |

No HID report of any kind (output, feature or input) was sent to or read from the keyboard.

## Verified and unverified

- Verified on the user's PC: the model and its interfaces, the installed vendor software and that it is not
  resident, the vendor collection the vendor app uses (MI_02).
- Verified with the simulator and in CI only (2026-12-23): every behaviour of the plugin and the command line, 867
  tests at 99 % branch coverage; the plugin process against a fake Stream Dock (the project's end-to-end test and
  the skill's `fake-streamdock.mjs`); the plugin folder (`check-plugin.mjs`: no errors).
- Verified only by others: the write frames `0x20`, `0x21`, `0x82`, `0x84`, `0x04` on a REALFORCE RGB (`013A`, the
  same R2 generation and the same Windows app), by rf_rgb's author.
- Not verified anywhere: every read and `0x01` (toprelinux, never run on hardware); every command on the R2A
  `0140`; whether an applied change survives closing the device; whether polling flashes the indicators or
  disturbs typing; the value the APC read returns in per-key mode; latency; macOS; `ApplicationsToMonitor` on the
  device.

## Risks and safety rules

The rules are the constitution's Principle I (`.specify/memory/constitution.md`), modelled on the MiraBox Pulsar
Mouse Plugin's write gate; the allow-list will be written out in `contracts/realforce-hid.md` in step 5.

- Device allow-list: `0853:0140`, interface 2, `FF00`/`01` only; a known model code before the first write.
- Frame shape: report ID `0x00` + 64 bytes, `AA AA` prefix, `len` = payload length, zero padding.
- Commands: reads `0x02`, `0x23`, `0x83`, `0x85`; writes `0x20` (0-2), `0x82` (0/1), `0x84` (0/1), `0x04`. Never
  `0x03`, `0xE0`-`0xE3`, `0x40`/`0x41`/`0x60`-`0x69`, `0x80`, or an unknown code.
- One request at a time, `55 55 cmd` with status 0, at most 3 tries, read back after every write.
- Saves only on an explicit press, at most once per 10 s.
- No I/O while the vendor software runs; one process per keyboard.
- Fail soft on unexpected answers; keep the last reading.
- No request to the real keyboard without consent; no write without the user present.
- Provenance: rf_rgb (MIT) may be adapted with a notice; toprelinux (no licence) is information only; the vendor
  software is not decompiled; Topre's files are not published.

## Verify with the user present (the first hardware session, later)

Every step needs the user's consent; writes need the user at the keyboard. Stop at the first surprise.

1. Consent to install hidapi in the Windows Python (or use a uv-managed Python on Windows); then only
   `hid.enumerate(0x0853, 0x0140)` and the report descriptor of interface 2: expect 64-byte input and output
   reports without report IDs.
2. First vendor read: `0x02` device info, then `0x23` APC, both without `0x01`; watch the indicators and keep
   typing in an editor to see that input is unaffected. If refused, try once inside `0x01` start/end and note what
   changes.
3. Press the keyboard's APC key through its four states, reading `0x23` after each: map the values to 1.5 / 2.2 /
   3.0 mm / per key.
4. `0x20` to 2.2 mm: does the indicator change? Read back. Close the handle: does it stay? Unplug without saving:
   does it revert? Then `0x04` and unplug: does it persist?
5. `0x82` on and off: the Key Lock indicator, the Windows key blocked, `0x83` agrees, Fn+F12 still toggles it.
6. `0x84` on and off: `0x85` agrees, Fn+F11 agrees.
7. With REALFORCE R2 Software open: the plugin stands down.
8. Measure each command's latency; poll for a few minutes while typing.
9. Only then, if wanted (later features): indicator colour and brightness, per-key APC.

## Features

Ranked by value and safety ("with limits" = needs the checks above first).

| # | Control | What it does | Requests | Feasibility | Spec |
|---|---|---|---|---|---|
| 1 | Knob: APC | turn 1.5 / 2.2 / 3.0 mm for all keys; press saves; touch re-reads; unsaved marker, vendor-app and disconnected states | `0x23`, `0x20`, `0x04` | with limits | US1 |
| 2 | Key: Key Lock | toggle and show | `0x83`, `0x82` | with limits | US2 |
| 3 | Keys: favourite APC | one key per level or a stepping key | `0x23`, `0x20` | with limits | US3 |
| 4 | Key: Caps/Ctrl swap | toggle and show | `0x85`, `0x84` | with limits | US4 |
| 5 | Key: device info | model, firmware, state; press opens REALFORCE CONNECT | `0x02`; process check | feasible (read unverified) | US5 |
| 6 | Key: save to keyboard | saves the applied settings on an explicit press (10 s limit shared with the knob) | `0x04` | with limits (save tested by rf_rgb on an R2 RGB) | US6 |
| - | App-linked APC | switch the level while chosen applications are in use | `0x20` + foreground watch or `ApplicationsToMonitor` | feasible with limits, **not built** (user, 2026-12-23) | out of scope |
| 7 | Per-key APC presets | for example WASD and arrows 1.5 mm, the rest 2.2 mm | `0x22`, `0x21` | with limits (multi-frame write) | later feature |
| 8 | Indicator colour / brightness | seven colours, three brightness levels | `0x42`-`0x45` | with limits, encoding unknown | later feature |
| 9 | OS lock keys | Caps / Num / Scroll Lock through the OS | none | feasible | out of scope |
| - | Rapid trigger, analog depth, Dual-APC, 0.8 mm; profiles, layers, remapping; RGB; battery | | | not on this keyboard | out of scope |
| - | Firmware update, factory reset | | | excluded by the constitution | never |

## Open questions

- None for the user (U1 to U6 answered on 2026-12-23).
- For the hardware session: whether reads need `0x01`, and whether `0x01` end or closing the handle reverts unsaved changes (hardware
  step 2 and 4).
- The APC value the keyboard reports in per-key mode (hardware step 3).
- Whether a request makes the indicators flash (hardware steps 2 and 8).

## Plan decisions

Added in step 5 (2026-12-23), by following `speckit-plan`.

### Stack

- **Decision**: Python 3.12, hidapi, websocket-client and Pillow, uv with `exclude-newer = "1 day"`, PyInstaller
  per OS in CI; the layout, runtime and test bar of the user's MiraBox Corsair Headset and Pulsar Mouse plugins.
- **Rationale**: the skill's default stack, already running on this Stream Dock; the maintenance and release
  runbooks carry over.
- **Alternatives considered**: Node.js with the MiraboxSpace template (no HID library the user already maintains).

### Versions (checked 2026-12-23)

- **Decision**: the newest release of everything, within uv's one-day `exclude-newer` cooldown: hidapi 0.16.0,
  Pillow 13.0.0, websocket-client 1.9.2, PyInstaller 6.22.3, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.8, websockets
  17.4 (the floors in `pyproject.toml` are these releases); uv 0.14.0; Python 3.12.16, the newest 3.12 patch; GitHub
  Actions pinned to the commit of their latest release (`gh api repos/<owner>/<repo>/releases/latest`):
  actions/checkout v7.0.1, astral-sh/setup-uv v10.4.2, py-cov-action/python-coverage-comment-action v4.7,
  actions/upload-artifact v7.0.2, actions/download-artifact v8.0.2, actions/attest-build-provenance v4.2.2; the dev
  container on `mcr.microsoft.com/devcontainers/base:ubuntu26.04` with every feature at its latest release
  (`devcontainer upgrade --dry-run` changes nothing).
- **Rationale**: the user asked for the latest versions (2026-12-23); the cooldown stays as in the user's other
  repositories.
- **Alternatives considered**: Python 3.13 to 3.15 are out, but the skill's verified stack and the user's other
  plugins are 3.12 (frozen with PyInstaller and run on this Stream Dock); a newer minor is untested in a Stream
  Dock plugin binary, so 3.12 stays and the maintenance runbook revisits it. No native library is bundled that
  needs published sources (no Linux build), so there are no source packages to update.

### The HID handle stays open

- **Decision**: open the vendor collection on the first request and keep it open until the vendor software
  starts, a transfer fails or the plugin stops.
- **Rationale**: whether closing the handle reverts an applied change is unknown (hardware step 4); keeping it
  open matches "applied until unplugged or saved". Windows shares HID handles, and the plugin sends nothing while
  the vendor software runs.
- **Alternatives considered**: open and close per poll as the Corsair plugin does (could revert an applied change
  every 5 s if closing reverts). Revisit after hardware step 4.

### Timing

- **Decision**: state poll every 5 s while a control is visible; vendor watch every 2 s and before every batch of
  requests; knob settle 0.3 s; answer timeouts 0.3 s (1.5 s for device info and save), 3 tries; the save limit
  10 s; "wait" shown 2 s; per-key arming 3 s.
- **Rationale**: FR-010, FR-014, SC-001 to SC-003; toprelinux uses 120 ms and 1200 ms timeouts with 3 tries, so
  the plugin's are longer.
- **Alternatives considered**: a faster poll (more traffic on an undocumented protocol; slower is safer until
  hardware step 8 measures it).

### Per-key mode

- **Decision**: APC code 3 is taken as per-key mode (to be confirmed in hardware step 3); other codes are
  "unknown" and block writes. In per-key mode the first knob detent only arms; a second detent within 3 s sets
  2.2 mm (the default), and further detents step from there.
- **Rationale**: a single detent must not overwrite per-key points (spec scenario 1.8); 2.2 mm is the batch
  default in Topre's manual.
- **Alternatives considered**: refusing turns in per-key mode (the user could not leave it from the knob).

### The vendor watch

- **Decision**: on Windows, look for the processes `REALFORCE CONNECT.exe`, `REALFORCE R2 Software.exe`,
  `REALFORCE Software.exe` (a process snapshot) and the mutexes `RFSW0.Mutex`, `RFSW2.Mutex`, `RFSW3.Mutex`
  (opened for synchronisation only, then closed), through ctypes; on macOS nothing (Topre's software is
  Windows-only).
- **Rationale**: the names found in the installed vendor software (Findings, "Exclusive access").
- **Alternatives considered**: psutil (another dependency for one call).

### Pictures

- **Decision**: draw every picture with Pillow (`adapters/render`): the knob (layout B), the key faces (layout A)
  and the icons from the rounded family's geometry; `scripts/make_images.py` writes the static images.
- **Rationale**: the skill's PNG renderer for `svg-tools.mjs export` is an outside install that needs the user's
  consent; the user's other plugins draw with Pillow; the themes need the icons in several colours at run time.
- **Alternatives considered**: exporting `design/final/` with `svg-tools.mjs export` (after installing
  `@resvg/resvg-js` with consent), or with headless Chrome by hand (not reproducible in CI).

### Command line and builds

- **Decision**: the command line `realforce-keyboard` (`cli.py`) runs from source (for the hardware session and
  developers) and imports neither Pillow nor websocket-client; releases contain only the plugin (Windows exe and
  macOS binary); no Linux build.
- **Rationale**: Stream Dock has no Linux version; without a Linux build no LGPL library (libusb) is bundled, so
  no source packages have to be published (unlike the Corsair plugin's Linux command line).
- **Alternatives considered**: command-line binaries for every OS (more release work for a tool used in one
  session).

### Model codes

- **Decision**: writes need a device-info model code that starts with AGAZ05, AGAZ06, AGAZ07, AGAZ08, AGAK07, AGAZJ5
  or AGAZJ7 (the model table of the installed vendor software for PID `0140`).
- **Rationale**: constitution Principle I; the hardware session confirms the R2SA-JP3-BK's code and its format, and
  the table is corrected then.
- **Alternatives considered**: no model check (a different firmware or model on the same PID could take the same
  frames differently).
