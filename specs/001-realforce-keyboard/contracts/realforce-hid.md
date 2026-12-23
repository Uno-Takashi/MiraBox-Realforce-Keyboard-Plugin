# Contract: Realforce Keyboard plugin -> REALFORCE keyboard (vendor HID)

Everything the plugin and its command line send to the keyboard, how it is encoded, where it comes from and what
was verified. Every frame in the code is listed here and allowed by `src/realforce_keyboard/domain/gate.py`; add
nothing without a constitution amendment (Principle I, Governance). Sources and reasoning: `../research.md`;
the user-facing protocol document: `docs/protocol.md`.

## Sources

| Source | What it covers | License / terms | Checked |
|---|---|---|---|
| [xxx/rf_rgb](https://github.com/xxx/rf_rgb) `lib/rf_rgb/protocol.rb` | frame layout; writes `0x20`, `0x82`, `0x84`, `0x04` used on a REALFORCE RGB (`013A`) | MIT; read only, no code copied | 2026-12-22 (last push 2022-01-04) |
| [st0nie/toprelinux](https://github.com/st0nie/toprelinux) | answer layout and status, reads `0x02`, `0x23`, `0x83`, `0x85`, timeouts; the commands never sent | no licence: information only, no code copied | 2026-12-22 (last push 2026-09-03; "not fully tested on real hardware") |
| REALFORCE Software User's Manual (Topre, 2018), R2 Fn key sheet | APC levels and defaults, Key Lock, swap, "Save to keyboard" | official documents | 2026-12-22 |

## Connection

- USB `0853:0140` (REALFORCE 112JP; the user's R2SA-JP3-BK), interface 2, usage page `0xFF00`, usage `0x01`
  (`open_verdict`; on Linux, where hidapi reports usage 0, interface 2 decides). Interfaces 0 and 1 (typing,
  multimedia) are never opened. Discovery lists devices and opens nothing.
- hidapi output reports: 65 bytes, the report ID `0x00` first, then 64 bytes. Input reports: 64 bytes.
- The handle is opened on the first request, kept open while the plugin runs, and closed when the vendor software
  starts, a transfer fails, or the plugin stops. One request at a time for the whole process (a lock); queued
  input reports are drained before each request.
- Timeouts: 0.3 s per answer (reads, writes), 1.5 s (device info, save); 3 tries; after a write whose answer was
  lost, the value is read before anything is written again.
- `connect` enumerates again and opens only a path that passes `open_verdict` (interface 2 with the vendor usage,
  or interface `-1` when the platform reports none).
- Saves pass a guard in `Transport.send` (one per 10 s, recorded before sending, shared with the user's command
  line and plugin through a file in a per-user folder). It fails closed: a record that cannot be read, or a save
  time that cannot be written, refuses the save; a damaged record (no time in it, or not UTF-8) counts from its modification time
  (10 s); a record from the future restarts the interval from now (10 s, once). The record is written atomically
  under a lock file.

## Frames

Request (bytes after the report ID): `AA AA <command> <flag> <length> <payload...>`, zero padding to 64 bytes.
`flag` is always `0x00` (single frame; no multi-frame command is allowed). `length` is the payload length.

Answer: `55 55 <command> <status> <flag> <length> <data...>`; status `0x00` = OK; any other status is a refusal.
An input report that does not start `55 55 <command>` is not this request's answer and is skipped (up to the
timeout).

## Requests used

| Name | Direction | Request | Answer data | Used by | Verified |
|---|---|---|---|---|---|
| device info | read | `AA AA 02 00 00` | 8 ASCII (model code), 4 bytes (firmware) | connect (before any write), info key, CLI `info` | upstream (toprelinux), simulator only |
| APC, all keys | read | `AA AA 23 00 00` | 1 byte: 0 = 1.5 mm, 1 = 2.2 mm, 2 = 3.0 mm, 3 = per-key (assumed) | knob, favourite keys, polling | upstream (toprelinux), simulator only |
| Key Lock | read | `AA AA 83 00 00` | 1 byte: 0 off, 1 on | Key Lock key, polling | upstream (toprelinux), simulator only |
| Caps / Ctrl swap | read | `AA AA 85 00 00` | 1 byte: 0 off, 1 on | swap key, polling | upstream (toprelinux), simulator only |
| set APC, all keys | write | `AA AA 20 00 01 <0-2>` | none | knob, favourite keys, CLI `set apc` | upstream (rf_rgb on an R2 RGB), simulator only |
| set Key Lock | write | `AA AA 82 00 01 <0/1>` | none | Key Lock key, CLI `set keylock` | upstream (rf_rgb), simulator only |
| set swap | write | `AA AA 84 00 01 <0/1>` | none | swap key, CLI `set swap` | upstream (rf_rgb), simulator only |
| save to the keyboard | write (flash) | `AA AA 04 00 00` | none | knob press, save key, CLI `save` | upstream (rf_rgb), simulator only |

Writes are refused unless the device info read on this connection gave a model code in
`domain/models.KNOWN_MODEL_CODES` (from the model table of the installed vendor software; whether the R2SA-JP3-BK's
code is among them is not confirmed yet: hardware step 2). The model code ends at the first byte below `0x20`; an
undecodable answer is an unknown model. Writes and saves are also refused while the APC read gives a code that is
neither a level nor per-key mode.

## Errors and limits

| Condition | Meaning | What the plugin does |
|---|---|---|
| no keyboard in discovery | unplugged | "not connected", last value dimmed; discovery on each poll |
| OSError on open, write or read | unplugged or refused | close the handle, "not connected" |
| no answer within the timeout (3 tries) | lost answer | the request fails; after a write, read before writing again |
| status other than `0x00` | the keyboard refused | "not applied"; writes blocked until the next successful read |
| a refused or unanswered save (`0x04`) | the save may not have happened | "not applied", still unsaved; writes blocked until the next successful read |
| read-back differs from the value written | the change did not stick | "not applied", `showAlert`, the real value shown |
| an answer value outside its range | unexpected answer | writes blocked until the next successful read |
| the vendor software runs | it owns the keyboard | close the handle, no I/O, "vendor app open" |
| save within 10 s of the last one | flash wear limit | nothing sent, "wait" |

Polling: `0x23`, `0x83`, `0x85` every 5 s while at least one control is visible; the vendor watch every 2 s.
Latency: not measured yet (hardware step 8).

## Safety rules

- Only the eight requests above are sent, enforced by `domain/gate.py` (`frame_verdict`) in
  `adapters/hid/transport.py`; the simulator raises on any frame the gate refuses.
- Never sent: `0x03` factory reset; `0xE0`-`0xE3` bootloader and firmware; `0x40`, `0x41`, `0x60`-`0x69` RGB and
  lighting; `0x80` per-key lock map; `0x01` session (until an amendment); `0x21` / `0x22` per-key APC; `0x42`-`0x45`
  indicator LEDs; any unknown code; any frame with another prefix, flag, length or size.
- Saves only on an explicit press, at most once per 10 s; knob turns, keys and polling never save.
- Requests to the real keyboard only with the user's consent; writes only with the user present (the order of
  `docs/hardware-check.md`).

## Untested

Every request on the user's keyboard (nothing has been sent to it); whether reads need `0x01`; whether closing the
handle reverts an applied change; the per-key APC code; whether polling flashes the indicators; latency; macOS.
