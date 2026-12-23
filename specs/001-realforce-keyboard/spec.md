# Feature Specification: REALFORCE keyboard controls for MiraBox Stream Dock

**Feature Branch**: `001-realforce-keyboard` (work happens on the git branch `feat/initial`)

**Created**: 2026-12-22

**Status**: Clarified (all questions answered on 2026-12-23; feasibility approved as go with limits)

**Input**: User description: "MiraBox Realforce Keyboard Plugin: an unofficial, open-source MiraBox Stream Dock
plugin that shows and changes the settings of a Topre REALFORCE R2A / R2SA 112-key JIS keyboard with APC
(USB 0853:0140) without opening REALFORCE CONNECT. Device: N4 Pro (keys and knobs with a control bar), Stream
Dock 3.10.206.1211, Windows 11. Actions: APC knob (shows the actuation point of all keys, 1.5 / 2.2 / 3.0 mm,
in the control bar; turn changes it and stops at the ends; press saves to the keyboard); Key Lock key (shows
locked / unlocked, press toggles); favourite APC keys (one key per level, press applies it); app-linked APC
(switch the level while chosen games run); Caps Lock / Ctrl swap key (shows and toggles); device info key
(model, firmware, connection). Never: factory reset, firmware or bootloader, lighting, the per-key lock map,
anything not on the allow-list. Tests must never touch the real keyboard."

## Clarifications

### Session 2026-12-23

- Q: Feasibility verdict: go, go with limits, or stop? → A: Go with limits: build it with the limits in
  `research.md` (reads, the session command and whether an applied change survives closing the device are
  checked with the user present before any write is relied on; macOS is built by CI only; the plugin polls).
- Q: Are changes temporary (lost when the keyboard is unplugged, saved only by a knob press) or saved
  automatically after each change? → A: Temporary: turns and key presses only apply a change; the keyboard keeps
  it only after an explicit knob press, at most once every 10 seconds.
- Q: Which keyboard model is on the label? → A: R2SA-JP3-BK (REALFORCE R2SA, 112-key JIS, APC); the keyboard's own
  device-info answer confirms it in the first hardware session.
- Q: Is app-linked APC (switching the level by application) in this feature? → A: No: it is not built, and the
  plugin does not watch applications.
- Q: Which controls does the first version have, and how are changes saved without a knob? → A: All of the APC
  knob, the Key Lock key, the favourite APC keys, the Caps Lock / Ctrl swap key, the info key and a separate
  "Save to keyboard" key (explicit press only, at most once every 10 seconds, shows the unsaved marker). Colours:
  white on black by default, with a "level" theme (blue 1.5 mm, green 2.2 mm, red 3.0 mm) to choose.

## User Scenarios & Testing *(mandatory)*

Words used below: the **actuation point** (APC) is how far a key travels before it registers: 1.5 mm
(light, fast), 2.2 mm (the default) or 3.0 mm (deep). The keyboard can also be in **per-key** mode, where keys
have their own points (set in REALFORCE CONNECT). A change is **applied** when the keyboard uses it now, and
**saved** when the keyboard keeps it after being unplugged. **The vendor software** is REALFORCE CONNECT and the
R2 / R3 apps it starts.

### User Story 1 - Change the actuation point with the knob (Priority: P1)

The user glances at the N4 Pro's control bar to see the actuation point the keyboard uses now, turns the knob to
make keys lighter or deeper, and presses the knob to keep the setting on the keyboard.

- **Shows** (control bar, 176x112): the level in large type ("1.5 mm", "2.2 mm", "3.0 mm" or "Per key"), a
  three-step gauge with the current step marked, a marker while the applied level is not saved, and the
  keyboard's state (connected, not connected, vendor software open, saving).
- **Turn**: right makes the actuation point deeper (1.5 -> 2.2 -> 3.0), left lighter; one step per detent; it
  stops at 1.5 and 3.0. The new level shows at once and is applied when the knob stops turning.
- **Press** (on release): saves the applied settings to the keyboard.
- **Touch** above the knob: reads the keyboard again.

**Why this priority**: the actuation point is the setting worth changing during a day (games versus typing),
and today it needs the vendor software or the keyboard's APC key cycling through four states.

**Independent Test**: start the plugin between a fake Stream Dock and the keyboard simulator; place the knob;
turn and press it; check the control-bar pictures and the requests the simulator received.

**Acceptance Scenarios**:

1. **Given** the keyboard uses 2.2 mm, **When** the knob appears, **Then** the control bar shows "2.2 mm" with
   the middle step of the gauge marked and no unsaved marker.
2. **Given** the keyboard uses 2.2 mm, **When** the knob turns one detent left and stops, **Then** "1.5 mm"
   shows at once, the keyboard receives one change to 1.5 mm, the plugin reads it back, and the unsaved marker
   shows.
3. **Given** the keyboard uses 1.5 mm, **When** the knob turns three detents right within half a second,
   **Then** the control bar steps to 2.2 and 3.0 mm and stops there, and the keyboard receives exactly one change,
   to 3.0 mm.
4. **Given** the keyboard uses 3.0 mm, **When** the knob turns right, **Then** nothing is sent and the picture
   stays.
5. **Given** an unsaved change, **When** the knob is pressed and released, **Then** the control bar shows
   "saving", the keyboard receives one save, and the unsaved marker goes away.
6. **Given** a save happened less than 10 seconds ago, **When** the knob is pressed again, **Then** nothing is
   sent and the control bar says to wait.
7. **Given** nothing is unsaved, **When** the knob is pressed, **Then** nothing is sent.
8. **Given** the keyboard is in per-key mode, **When** the knob turns one detent, **Then** nothing is sent and the
   control bar asks to turn again to set all keys; **When** it turns again within 3 seconds, **Then** all keys
   get 2.2 mm (the default), and further detents step from there.

---

### User Story 2 - Toggle the Key Lock with a key (Priority: P2)

The Key Lock (Topre's gaming lock) disables keys that are easy to hit by mistake, by default the Windows key and
the Hankaku/Zenkaku key. The user sees whether it is on and switches it with one press, without the keyboard's
Fn combination.

- **Shows** (key, 144x144): locked or unlocked, like the keyboard's own Key Lock indicator.
- **Press** (on release): switches it.

**Why this priority**: a one-press, visible switch before and after a game; simple and low risk.

**Independent Test**: place the key against the simulator; press it twice; check the pictures and the two
requests.

**Acceptance Scenarios**:

1. **Given** the Key Lock is off, **When** the key is released, **Then** the key shows "locked" at once, the
   keyboard receives one change to on, and the plugin reads it back.
2. **Given** the Key Lock is on, **When** the key is released, **Then** it shows "unlocked" and the keyboard
   receives one change to off.
3. **Given** the user switched the Key Lock on the keyboard itself, **When** the next refresh comes, **Then** the
   key shows the new state.

---

### User Story 3 - Favourite actuation points on keys (Priority: P3)

The user puts one key per favourite level, for example "Game 1.5 mm" and "Type 2.2 mm", and presses the one
needed. Optionally a single key steps through the levels.

- **Shows**: the key's level; the key that matches the keyboard's current level looks active, the others
  inactive.
- **Press** (on release): applies the key's level (stepping mode: the next level, wrapping from 3.0 to 1.5).
- **Settings**: the level (1.5, 2.2, 3.0 mm) or stepping mode; a title.

**Why this priority**: keys are easier than a knob for a fixed routine, and work on Stream Dock models without
knobs.

**Independent Test**: place two keys (1.5 and 2.2 mm) against the simulator; press each; check that the active
look follows the keyboard's level.

**Acceptance Scenarios**:

1. **Given** the keyboard uses 2.2 mm, **When** the "1.5 mm" key is released, **Then** the keyboard receives one
   change to 1.5 mm, the "1.5 mm" key looks active and the "2.2 mm" key inactive.
2. **Given** the keyboard already uses 1.5 mm, **When** the "1.5 mm" key is released, **Then** nothing is sent.
3. **Given** a stepping key and the keyboard at 3.0 mm, **When** the key is released, **Then** the keyboard
   receives one change to 1.5 mm.
4. **Given** a knob and a key are both visible, **When** either changes the level, **Then** both show the new
   level.

---

### User Story 4 - Swap Caps Lock and Ctrl with a key (Priority: P4)

- **Shows**: whether Caps Lock and the left Ctrl are swapped.
- **Press** (on release): switches the swap.

**Why this priority**: a setting some users change for certain apps or games; same simple pattern as the Key
Lock.

**Independent Test**: place the key against the simulator; press it; check the picture and the request.

**Acceptance Scenarios**:

1. **Given** no swap, **When** the key is released, **Then** the key shows "swapped" at once, the keyboard
   receives one change, and the plugin reads it back.
2. **Given** the user switched the swap on the keyboard itself, **When** the next refresh comes, **Then** the key
   shows the new state.

---

### User Story 5 - Keyboard status and device info (Priority: P5)

- **Shows**: the model code and firmware version, and the state: connected, not connected, or the vendor
  software open (the plugin has stepped aside).
- **Press** (on release): opens REALFORCE CONNECT; the plugin stops talking to the keyboard while it runs and
  comes back when it quits.

**Why this priority**: tells the user which keyboard the plugin sees and why the other controls are idle; the
model check also guards every change.

**Independent Test**: start the plugin with the simulator, then simulate the vendor software starting and
quitting; check the pictures and that no request is sent while it runs.

**Acceptance Scenarios**:

1. **Given** the keyboard is connected, **When** the key appears, **Then** it shows the model code and firmware.
2. **Given** the vendor software starts, **When** the plugin notices it, **Then** every control shows "vendor
   software open" and no request is sent until it quits.
3. **Given** the vendor software quits, **When** the plugin notices it, **Then** it reads the keyboard again and
   every control shows the current settings.

---

### User Story 6 - Save to keyboard with a key (Priority: P6)

Changes are applied but not saved. The user keeps them on the keyboard with one key, for example on a Stream Dock
without knobs.

- **Shows**: a save symbol; the unsaved marker while the plugin's last change is unsaved; "saving", then done;
  "wait" when pressed again too soon.
- **Press** (on release): saves the applied settings to the keyboard.

**Why this priority**: without a knob there is no other way to save from the plugin (the keyboard's own Fn+F9
still works).

**Independent Test**: place the save key and a Key Lock key against the simulator; press the Key Lock key, then
the save key; check that the simulator received exactly one save and that the marker went away.

**Acceptance Scenarios**:

1. **Given** an unsaved change, **When** the save key is released, **Then** it shows "saving", the keyboard
   receives one save, and the unsaved marker goes away on every control.
2. **Given** nothing is unsaved, **When** the save key is released, **Then** nothing is sent.
3. **Given** a save (from the key or the knob) less than 10 seconds ago, **When** the save key is released,
   **Then** nothing is sent and the key says to wait.

### Edge Cases

- Nothing read yet: values show `--`, and no change is sent until the keyboard has been read.
- Keyboard unplugged or not found: every control shows "not connected" with the last value dimmed; presses and
  turns send nothing; the plugin finds the keyboard again when it is plugged back in and reads it.
- Vendor software running: no request at all (reads included) while it runs; the controls say so.
- A change did not stick or was refused: the control shows an alert and the keyboard's real value; after an
  unexpected answer the plugin stops changing that keyboard until it is read again successfully.
- Fast knob turns: only the last level is sent, once the knob stops.
- Several controls showing the same keyboard: one shared reading, one request at a time.
- Settings changed on the keyboard itself (its APC key, Fn combinations): picked up at the next refresh.
- The keyboard's own save (Fn+F9) or an unplug: the plugin cannot see them; the unsaved marker means "changed by
  this plugin since its last save", cleared when the keyboard is found again after an unplug.
- Save pressed again within 10 seconds: refused with a visible "wait".
- No APC knob placed (keys only): the save key saves; without one, changes stay applied but unsaved (the
  keyboard's own Fn+F9 still saves them).
- Per-key mode: the knob shows "Per key"; a single detent does not overwrite the per-key points (scenario 1.8).
- Stream Dock restarted or the control moved: the plugin reads the keyboard again and redraws.
- A second keyboard of the same model plugged in: the plugin uses the first one found and the info key says that
  more than one was found (several keyboards are out of scope).
- A REALFORCE model other than the R2A / R2SA 112JP: not opened; the info key shows "unsupported model".

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The plugin MUST show the actuation point the keyboard uses for all keys (1.5, 2.2 or 3.0 mm) or
  "Per key", read from the keyboard.
- **FR-002**: A knob turn MUST step one level per detent, stop at 1.5 and 3.0 mm, show the new level at once,
  and apply only the last level once turning stops.
- **FR-003**: Every change MUST be read back; when the keyboard's value differs, the control MUST show an alert
  and the real value.
- **FR-004**: A knob press or a press of the save key MUST save the applied settings to the keyboard only when
  something is unsaved, only on that explicit press, and at most once every 10 seconds for the keyboard (the knob
  and the save key share the limit).
- **FR-005**: Changes MUST be applied without saving (they last until the keyboard is unplugged or saved). Knob
  turns, the Key Lock, swap and favourite APC keys and refreshes MUST never save; only the presses of FR-004
  save.
- **FR-006**: The control bar and the save key MUST show a marker while the plugin's last change is unsaved.
- **FR-007**: The Key Lock key MUST show and switch the Key Lock; the swap key MUST show and switch the Caps Lock
  / left Ctrl swap.
- **FR-008**: A favourite APC key MUST apply its level (or the next level, wrapping, in stepping mode), send
  nothing when the keyboard already has that level, and look active while the keyboard uses its level.
- **FR-009**: The info key MUST show the model code, firmware version and state, and open REALFORCE CONNECT when
  pressed.
- **FR-010**: While the vendor software runs, the plugin MUST send and read nothing, release the keyboard, and
  show it on every control; it MUST resume and read the keyboard within 5 seconds after the vendor software
  quits.
- **FR-011**: The save key MUST show the unsaved marker, "saving" while it saves, and "wait" when the shared
  10-second limit refuses a press.
- **FR-012**: The plugin MUST talk only to the REALFORCE R2A / R2SA 112JP and only through the requests on the
  constitution's allow-list; it MUST never send a factory reset, a firmware or bootloader request, lighting or
  per-key colour requests, the per-key lock map, or any request not on the allow-list.
- **FR-013**: Requests from all controls MUST go one at a time, and all controls showing the same keyboard MUST
  share one reading.
- **FR-014**: Settings changed on the keyboard itself MUST appear on the controls within 10 seconds while any
  control is visible; the plugin MUST not query the keyboard while none of its controls is visible.
- **FR-015**: Key presses MUST act on release and knob presses on release.
- **FR-016**: Every state of every control (normal, unsaved, saving, wait, per key, not connected, vendor
  software open, error, nothing read yet) MUST have a picture; every control MUST default to white on black,
  with a "level" colour theme (blue 1.5 mm, green 2.2 mm, red 3.0 mm) to choose per control.
- **FR-017**: The plugin MUST need no account or credential and MUST make no network requests.
- **FR-018**: Tests MUST run without the real keyboard, the network or the vendor software, and MUST be written
  before the code they cover.
- **FR-019**: The plugin, its README and its listing MUST say it is unofficial and not affiliated with MiraBox or
  Topre, and MUST use no Topre or REALFORCE logos.

### Key Entities

- **Keyboard**: the connected REALFORCE; model code, firmware version, connection state (connected, not
  connected, vendor software open, unsupported), and its settings.
- **Keyboard settings**: the all-key actuation point (1.5, 2.2, 3.0 mm or per key), Key Lock (on, off),
  Caps Lock / Ctrl swap (on, off), and whether the plugin's last change is saved.
- **Action instance**: one placed key or knob, its kind (APC knob, Key Lock, favourite APC, swap, info, save), its
  settings (level or stepping mode, theme) and the picture it shows.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a knob turn or key press, the control shows the new value within 0.2 seconds, and the
  keyboard's confirmed value within 1 second after the knob stops or the key is released.
- **SC-002**: A setting changed on the keyboard itself shows on the controls within 10 seconds.
- **SC-003**: Across the whole test suite and the hardware sessions, zero requests outside the allow-list and
  zero requests while the vendor software runs (counted from 2 seconds after it starts).
- **SC-004**: At most one save per 10 seconds, and zero saves that the user did not ask for.
- **SC-005**: During a 30-minute typing session with the plugin refreshing, the user notices no missed keys,
  lag or indicator flicker.
- **SC-006**: The plugin runs a full working day (8 hours) with no errors in its log.
- **SC-007**: Every state of every control has a picture the user approved.

## Assumptions

- Hardware: the user's REALFORCE R2SA-JP3-BK (112-key JIS with APC, USB `0853:0140`, product string "REALFORCE
  112JP"), wired USB; the label read by the user on 2026-12-23, the firmware still to be read. A MiraBox Stream Dock N4 Pro with Stream Dock 3.10.206.1211 on Windows 11.
- Operating systems: Windows 11 is the target and is tried on hardware; macOS builds are made by CI and not
  tried; Stream Dock has no Linux version.
- Behaviour defaults the user can change: act on key release and knob release; the knob stops at its ends; the
  stepping key wraps; show a change at once, then confirm it with the keyboard; turning right means deeper.
- Changes are applied without saving and saved only by a knob press or the save key (FR-004, FR-005; clarified
  2026-12-23).
- Go with limits (clarified 2026-12-23): until the first hardware session with the user confirms the reads and
  what happens to an applied change when the plugin closes the keyboard, the behaviour that depends on them
  (refreshing, read-back, the unsaved marker) is built and tested against the simulator only.
- The plugin refreshes slowly (every 5 to 10 seconds) and only while one of its controls is visible.
- One keyboard at a time; the first one found is used.
- Every setting the plugin changes can also be restored on the keyboard itself (its APC key, Fn+F12 for the Key
  Lock, Fn+F11 for the swap) or by unplugging it before a save.
- **Out of scope**: rapid trigger, analog key depth, Dual-APC and the 0.8 mm point (the R2 does not have them);
  per-key actuation presets (a later feature, after the per-key requests are checked); on-board profiles,
  keymap layers and full key remapping; per-key RGB, lighting effects and the indicator LED colour and
  brightness; battery (wired keyboard); firmware updates and factory reset; driving the vendor software's
  window; other REALFORCE models (R3, R3S, GX1, R2 RGB, other layouts); the OS Caps / Num / Scroll Lock states;
  switching the actuation point by application (app-linked APC, decided 2026-12-23: not built).
