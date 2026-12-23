# The REALFORCE R2 vendor HID protocol (as used by this plugin)

This is what `src/realforce_keyboard/` speaks (the rules in `domain/`, the wire in `adapters/hid/`): the part of
Topre's undocumented vendor protocol that the plugin needs, as reverse engineered by
[xxx/rf_rgb](https://github.com/xxx/rf_rgb) (MIT; `lib/rf_rgb/protocol.rb`, used by its author on a REALFORCE RGB,
`0853:013A`) and [st0nie/toprelinux](https://github.com/st0nie/toprelinux) (no licence: read as information only;
`r2.py`, `protocol.py`, `hid.py`, `firmware.py`; "not fully tested on real hardware"). **No code was copied from
either.** REALFORCE CONNECT was not decompiled. Checked 2026-12-22 (rf_rgb last push 2022-01-04, toprelinux last
push 2026-09-03).

**Tried on this keyboard: nothing yet.** Every request below is implemented from the sources and the simulator
only. The first session with the user's R2SA-JP3-BK follows [hardware-check.md](hardware-check.md); its results are
recorded here.

## Device and transport

| Item | Value | Source |
|---|---|---|
| USB | `0853:0140`, "REALFORCE 112JP" (R2A / R2SA 112-key JIS with APC), no serial number | the user's PC (`Get-PnpDevice`, 2026-12-22) |
| Interfaces | 0 keyboard (usage page `0x0001` usage `0x06`), 1 multimedia (`0x000C`), **2 vendor (`0xFF00` usage `0x01`)** | the user's PC |
| Opened | only interface 2 with usage page `0xFF00` usage `0x01` (`domain/gate.open_verdict`; interface `-1` when a platform reports none; on Linux, where hidapi reports usage 0, interface 2 decides); `connect` enumerates again and opens only a path that passes | this project |
| Output report | 64 bytes, zero padded, no report ID (hidapi writes 65: `0x00` first) | toprelinux (rf_rgb sends short, unpadded transfers to interface 0 of the R2 RGB `013A`) |
| Input report | 64 bytes, answers start `55 55` | toprelinux |
| Handle | kept open while the plugin runs; closed when REALFORCE CONNECT starts, a transfer fails or the plugin stops | this project (research.md, plan decisions) |
| Requests | one at a time for the whole process; queued input reports drained first; reads tried 3 times, writes once | this project |
| Timeouts | 0.3 s per answer, 1.5 s for device info and save (toprelinux: 120 ms and 1200 ms) | this project |
| Saves | at most one per 10 s for the user: checked in `Transport.send` (the one choke point), recorded before the frame is sent (a lost answer still counts), shared by the user's plugin and command line through `realforce-keyboard-last-save` in a per-user folder (`REALFORCE_KEYBOARD_STATE_DIR`, else `%TEMP%` on Windows, else `$XDG_RUNTIME_DIR/realforce-keyboard` or `~/.cache/realforce-keyboard`). Written atomically (a temporary file and a rename) under a lock file, so two saves at the same instant cannot both pass. Fails closed: a record that cannot be read, or a save time that cannot be written, refuses the save; a damaged record (no time in it, or not UTF-8) counts from its modification time, so it blocks 10 s; a record from the future (the clock went back) restarts the interval from now, so it blocks 10 s once; an odd answer to a save shows "NOT APPLIED" and stops changes until the keyboard is read again | this project |
| Device info | the model code ends at the first byte below `0x20` (toprelinux); an answer that cannot be decoded is an unknown model: reads allowed, writes refused | this project |

### Request frame (after the report ID)

| Byte | Meaning |
|---|---|
| 0..1 | `AA AA` |
| 2 | command |
| 3 | flag: `0x00` single frame (the only one this plugin sends; multi-frame writes use `0x40`/`0x80`/`0xC0` + sequence, bit `0x20` suppresses the LED confirmation: toprelinux) |
| 4 | payload length |
| 5.. | payload, then zeros to 64 bytes |

### Answer

| Byte | Meaning |
|---|---|
| 0..1 | `55 55` |
| 2 | the command answered |
| 3 | status: `0x00` OK, anything else a refusal (toprelinux; rf_rgb checks only `55 55 cmd`) |
| 4 | flag |
| 5 | data length |
| 6.. | data |

An input report that does not answer the request's command is skipped until the timeout.

## Requests sent

The write gate (`domain/gate.py`) allows exactly these, each a single frame:

| Command | Name | Payload | Answer data | Used by | Sources | Tried on this keyboard |
|---|---|---|---|---|---|---|
| `0x02` | device info | none | 8 ASCII model code, 4 bytes firmware | connecting (before any write), info key, `cli.py info` | toprelinux | no |
| `0x23` | get APC (all keys) | none | 1 byte: 0 = 1.5 mm, 1 = 2.2 mm, 2 = 3.0 mm; 3 = per-key mode (assumed) | polling, knob, keys | toprelinux | no |
| `0x83` | get Key Lock | none | 1 byte: 0 off, 1 on | polling, Key Lock key | toprelinux | no |
| `0x85` | get Caps Lock / Ctrl swap | none | 1 byte: 0 off, 1 on | polling, swap key | toprelinux | no |
| `0x20` | set APC (all keys) | 1 byte: 0, 1 or 2 | none | knob, actuation point keys, `cli.py set apc` | rf_rgb (tried on an R2 RGB), toprelinux | no |
| `0x82` | set Key Lock | 1 byte: 0 or 1 | none | Key Lock key, `cli.py set keylock` | rf_rgb (R2 RGB), toprelinux | no |
| `0x84` | set Caps Lock / Ctrl swap | 1 byte: 0 or 1 | none | swap key, `cli.py set swap` | rf_rgb (R2 RGB), toprelinux | no |
| `0x04` | save to the keyboard (flash) | none | none | knob press, save key, `cli.py save` (at most once per 10 s) | rf_rgb (R2 RGB), toprelinux | no |

Writes are refused unless the device info read on this connection gave a model code starting with one of
`AGAZ05`, `AGAZ06`, `AGAZ07`, `AGAZ08`, `AGAK07`, `AGAZJ5`, `AGAZJ7` (`domain/models.KNOWN_MODEL_CODES`: the
names of the installed vendor software's model files for PID `0140`; whether the device-info code has this form is
checked in hardware step 2). Every write is read back (`0x23`, `0x83`, `0x85`); a write whose answer was lost is not
sent again before the value has been read.

Topre's manual (REALFORCE Software User's Manual, 2018, section 3): the batch (all-keys) default is 2.2 mm, the
per-key default 1.5 mm; the software shows 1.5 mm in blue, 2.2 mm in green and 3.0 mm in red. The keyboard itself
returns to its saved settings when it is unplugged before a save (sections 6 and 10).

## Never sent

`domain/gate.NEVER_SENT` refuses these by name, before anything reaches the device; any other code is refused as
not on the allow-list:

| Command | Name | Why |
|---|---|---|
| `0x03` | factory reset | destructive |
| `0xE0` | reboot to the bootloader | firmware |
| `0xE1`-`0xE3` | firmware transfer | firmware |
| `0x40`, `0x41`, `0x60`-`0x69` | per-key RGB, lighting effects | RGB models only |
| `0x42`-`0x45` | indicator brightness and colours | encoding on the non-RGB R2 unknown (a later feature) |
| `0x80`, `0x81` | per-key lock map | rf_rgb: "doesn't seem to do anything" |
| `0x21`, `0x22` | set / get APC per key (3 frames) | multi-frame; a later feature |
| `0x01` | session start / end | not needed unless hardware step 2 shows otherwise (an amendment) |

## Untested

Everything on the user's keyboard; whether reads need `0x01`; whether closing the handle reverts an applied change;
the per-key APC code; whether polling flashes the indicators or disturbs typing; latency; the model-code format;
macOS. Reports are welcome (see CONTRIBUTING.md).
