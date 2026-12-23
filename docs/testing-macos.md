# Testing on macOS

The Realforce Keyboard Plugin has not been tried on macOS: the macOS binary (arm64) is built and smoke-tested by CI
only (against a simulated keyboard). Topre's own software is Windows-only, so on a Mac the plugin is the only
program talking to the keyboard. This procedure takes about 15 minutes and changes nothing outside Stream Dock's
plugins folder and the keyboard's applied settings (which an unplug undoes, unless you press save).

Do it only after the Windows hardware check ([hardware-check.md](hardware-check.md)) has passed.

## What you need

- A Mac with Apple silicon (the build is arm64 only), macOS 11 or later
- MiraBox Stream Dock 3.10.206 or later and a Stream Dock (an N4 Pro for the knob)
- A REALFORCE R2A / R2SA 112-key JIS with APC (`0853:0140`)

## Install

1. Download `com.unotakashi.realforcekeyboard.sdPlugin.zip` from the latest release (or the CI run's
   `release-files` artifact).
2. Quit Stream Dock completely (menu bar icon, Quit).
3. Unzip into `~/Library/Application Support/HotSpot/StreamDock/plugins/`.
4. Clear the download's quarantine flag, or macOS will refuse to start the unsigned binary:
   `xattr -dr com.apple.quarantine ~/Library/Application\ Support/HotSpot/StreamDock/plugins/com.unotakashi.realforcekeyboard.sdPlugin`
5. Start Stream Dock. If macOS asks whether the plugin may use input devices (Input Monitoring), note it and allow
   it.

## Steps and expected results

| # | Do | Expected |
|---|---|---|
| 1 | Open Stream Dock's action list | the "REALFORCE Keyboard" group with six actions |
| 2 | Drag "Keyboard Info" onto a key | within 5 seconds the key shows the model code and firmware |
| 3 | Drag "Actuation Point (knob)" onto a knob | the control bar shows the keyboard's point (for example "2.2 mm") |
| 4 | Turn the knob one detent left | "1.5 mm" at once; the keyboard's APC indicator changes |
| 5 | Drag "Key Lock" onto a key and press it | the key shows LOCKED; the keyboard's Key Lock indicator lights |
| 6 | Press the knob | "SAVING...", then the marker goes away; pressing again within 10 s shows WAIT |
| 7 | Unplug the keyboard | every control shows NOT CONNECTED; plugging it back in shows the saved settings |
| 8 | Change the colours to "Level colours" in the knob's settings | the value and the rung turn blue / green / red |

## If something goes wrong

- The plugin's log: `~/Library/Application Support/HotSpot/StreamDock/plugins/com.unotakashi.realforcekeyboard.sdPlugin/logs/plugin.log`
- "The binary cannot be opened": repeat install step 4.
- The keyboard is not found: check that the Mac sees it (System Information, USB) and whether macOS asked for
  Input Monitoring.

## What to send back

- macOS version, Mac model, Stream Dock version and device, the keyboard's model code and firmware (step 2)
- For each step: OK or not OK, and what you saw (a screenshot or photo helps)
- `logs/plugin.log`

## Uninstall

Quit Stream Dock, delete the `com.unotakashi.realforcekeyboard.sdPlugin` folder, start Stream Dock.
