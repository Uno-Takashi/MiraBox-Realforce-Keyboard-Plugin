# Data model: REALFORCE keyboard controls

Names here are the names in the code (`src/realforce_keyboard/`), the property inspector and the design states
(`design/round-2/states.json`, `design/round-2/key-states.json`).

## Action instance

One placed key or knob, identified by Stream Dock's `context`.

| Field | Type | Source | Notes |
|---|---|---|---|
| context | string | `willAppear` | unique per placed control |
| action | string | `willAppear` | `com.unotakashi.realforcekeyboard.<suffix>`; never renamed after a release |
| controller | `Keypad` / `Knob` | `willAppear` `payload.controller` | the APC knob draws 176x112, every key 144x144 |
| settings | object | `willAppear`, `didReceiveSettings` | see Settings |
| visible | bool | `willAppear` / `willDisappear` | the keyboard is polled only while at least one control is visible |

| Action (suffix) | Controller | Class | Spec |
|---|---|---|---|
| `apc` | Knob | `ApcKnob` | User Story 1 |
| `keylock` | Keypad | `KeyLockKey` | User Story 2 |
| `apckey` | Keypad | `ApcKey` | User Story 3 |
| `swap` | Keypad | `SwapKey` | User Story 4 |
| `info` | Keypad | `InfoKey` | User Story 5 |
| `save` | Keypad | `SaveKey` | User Story 6 |

## Settings (per action)

| Action | Key | Type | Default | Property inspector control | Validation |
|---|---|---|---|---|---|
| all | theme | `mono` / `level` | `mono` | select "Colours" | anything else means `mono` |
| `apckey` | level | `1.5` / `2.2` / `3.0` / `step` | `1.5` | select "Actuation point" | anything else means `1.5`; `step` steps 1.5 -> 2.2 -> 3.0 -> 1.5 |

There are no credentials and no device setting (one keyboard: the first one found).

## Keyboard (domain)

| Entity | Fields | Read by | Notes |
|---|---|---|---|
| `KeyboardInfo` | `id`, `path`, `pid`, `product` | discovery (hidapi `enumerate`, nothing sent) | `id` from the HID path (no USB serial number); only `0853:0140` interface 2, usage page `FF00` usage `01` |
| `DeviceInfo` | `model_code` (8 ASCII, stripped), `firmware` (4 bytes), `known` | `0x02` | `known`: the code starts with one in `domain/models.KNOWN_MODEL_CODES`; writes are refused when not known |
| `Apc` | `code` (0-255) -> `level` (`ApcLevel` or None), `per_key` | `0x23` | codes 0, 1, 2 = 1.5, 2.2, 3.0 mm (rf_rgb, toprelinux); 3 = per-key mode (assumed, checked in hardware step 3); other codes: unknown |
| `ApcLevel` | `MM_1_5` (code 0, "1.5"), `MM_2_2` (1, "2.2"), `MM_3_0` (2, "3.0") | | ordered: right = deeper |
| `KeyboardState` | `apc: Apc`, `key_lock: bool`, `swap: bool` | `0x23`, `0x83`, `0x85` | a 1-byte answer other than 0 or 1 is a bad answer |
| `Write` | `command`, `payload`, `what`, `verify(state) -> bool` | `domain/writes.py` plans | `plan_apc`, `plan_key_lock`, `plan_swap`; None when the keyboard already has the value |

## View (application, `application/monitor.View`)

What every control is drawn from; one view for the whole keyboard, shared by all controls.

| Field | Type | Meaning |
|---|---|---|
| `connection` | `unknown` / `connected` / `not_connected` / `vendor_app` / `unsupported` | `unknown`: nothing read yet; `unsupported`: no R2A / R2SA 112JP, but another Topre device (vendor ID `0853`) is plugged in (listed, never opened) |
| `vendor_app` | str or None | the vendor program found (for the log and the info key) |
| `keyboards` | int | how many were found (more than 1: the info key says so) |
| `info` | `DeviceInfo` or None | |
| `state` | `KeyboardState` or None | the last reading (kept while not connected or stood down) |
| `pending_apc`, `pending_key_lock`, `pending_swap` | value or None | asked for, not yet read back (drawn at once) |
| `unsaved` | bool | the plugin changed something since its last save (cleared by a save, or when the keyboard is found again after an unplug) |
| `saving` | bool | a save is under way |
| `wait` | bool | a save press was refused by the 10 s limit (shown 2 s) |
| `not_applied` | bool | the last change did not stick or was refused; cleared by the next successful change; writes stay blocked until the next successful read |
| `armed` | bool | per-key mode: the knob was turned once; a second detent within 3 s sets all keys |
| `writable` | bool | connected, the model code known, writes not blocked, and the APC code a level or per-key mode |
| `model_known` | bool | the device-info model code is in the table (otherwise reads work, writes are refused and the info key says "unknown model") |

## Picture view models (adapters/render)

| Control | Model | Fields | Text drawn |
|---|---|---|---|
| APC knob (layout B) | `KnobPicture` | `value` ("2.2", "Per key", "--"), `unit` ("mm" or ""), `rung` (0, 1, 2 or None), `locked`, `marker` (unsaved), `caption`, `caption_tone` (`tone` / `mark` / `busy`), `tone` (`l15` / `l22` / `l30` / `perkey` / `offline`), `dimmed`, `theme` | "APC", "2.2 mm", the caption; ASCII only |
| every key (layout A) | `KeyPicture` | `icon` (`keylock-locked`, `keylock-unlocked`, `apc-1-5mm`, `apc-2-2mm`, `apc-3-0mm`, `swap-swapped`, `swap-normal`, `info`, `save`), `caption`, `tone`, `dimmed`, `marker`, `theme` | the caption (15 px) |

Themes (design.md): `mono` (white on black) and `level` (blue #4c8dff 1.5 mm, green #34c759 2.2 mm, red #ff4d4d
3.0 mm, amber #f5a623 for marks and the Key Lock, cyan #22d3ee for the swap, #60a5fa for busy, info and save).

## States and transitions

Control bar (APC knob); names as in `design/round-2/states.json`:

| State | Entered when | Left when | Picture |
|---|---|---|---|
| `unread` | appeared, nothing read yet | the first read | `--`, "READING", dimmed |
| `normal` (`light`, `deep` by level) | a read succeeded | | the level, the lit rung, the Key Lock glyph (`light-locked` when on) |
| `unsaved` | a change was applied and read back | a save succeeds, or the keyboard is found again after an unplug | marker and "UNSAVED" |
| `saving` | knob press or save key with something unsaved | the save answer (or its failure); dropped when the write before it fails | "SAVING..." |
| `wait` | a save press within 10 s of the last save | after 2 s | "WAIT" |
| `armed` | per-key mode and one detent | a second detent within 3 s (sets 2.2 mm, then steps as usual), or 3 s pass | "TURN AGAIN" |
| `perkey` | the APC read says per-key mode | | "Per key", no rung lit |
| `not-applied` | a write's read-back differs, or the keyboard refused it, or a save got a refusal or no answer | the next successful change or save | the real value, "NOT APPLIED", `showAlert` |
| `vendor-app` | REALFORCE CONNECT runs, or the info key just started it (10 s grace before the watch must confirm) | it quits (then a fresh read) | the last value dimmed, "VENDOR APP OPEN" |
| `not-connected` | discovery finds no keyboard, or a transfer fails | the keyboard is found again (then a fresh read) | the last value dimmed, "NOT CONNECTED" |
| `unsupported` | discovery finds only other Topre devices | a supported keyboard is found | dimmed, "UNSUPPORTED" (the info key names the product) |
| read error | a read gave an unexpected answer (writes blocked) | the next good read | the last values, "READ ERROR" |
| unknown model | the device-info model code is not in the table (reads only) | | "UNKNOWN MODEL" (knob and info key) |
| unknown APC | the APC code is neither a level nor per-key mode (every write and save refused) | a known code | `--`, "UNKNOWN APC" |

Keys (layout A), names as in `design/round-2/key-states.json`: `keylock-on` / `keylock-off`, `apc-1-5-active` /
`apc-2-2-active` / `apc-3-0-active` / `apc-inactive` (the key's level is not the keyboard's), `swap-on` /
`swap-off`, `info` (model code; firmware in the caption when there is room), `vendor-app`, `not-connected`; the
save key: `save` ("SAVE"), `save-unsaved` (marker, "UNSAVED"), `saving`, `wait`. Every key also has `unread`
(`--`).

Polling and the watch: the first visible control starts the state poll (5 s) and the vendor watch (2 s); the last
one to leave stops the poll. The watch keeps running while the keyboard handle is open, so the handle is closed when
REALFORCE CONNECT starts even with no control visible; once nothing is open and no control is visible, it stops too.
Without a visible control the keyboard is never read.

Knob turns: one level per detent, clamped at 1.5 and 3.0 mm; the pending level is shown at once; 0.3 s after the
last detent the last level is written once (a turn during a write is kept and written after it). A stepping
favourite key wraps (3.0 -> 1.5).
