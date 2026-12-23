# The hardware check (the first session with the real keyboard)

Nothing has been sent to a real REALFORCE yet: every request the plugin uses comes from two open-source projects
([docs/protocol.md](protocol.md)), and only the simulator has answered so far. This session checks them on the
user's keyboard, **in this order, with the user at the keyboard and agreeing to each step**. Stop at the first
surprise (an unexpected answer, an indicator flashing in a way not described here, typing affected) and record it.

Every result goes into `specs/001-realforce-keyboard/research.md` ("Probes", "Verified and unverified") and
`docs/protocol.md` ("Tried on this keyboard").

## 0. Before anything is sent (the user)

1. Read the model on the keyboard's label (the user's: **R2SA-JP3-BK**) and note the current settings: the APC
   indicator's colour, the Key Lock indicator, whether Caps Lock and Ctrl are swapped.
2. Quit REALFORCE CONNECT if it runs (also its "REALFORCE R2 Software" window).
3. Do not install the plugin into Stream Dock yet: only the command line talks to the keyboard in steps 1 to 8.
4. Good to know: every change below is applied but not saved until a `save`; unplugging the keyboard returns it to
   its saved settings. The keyboard's own keys restore everything: the APC key, Fn+F12 (Key Lock), Fn+F11 (swap).

## 1. Install hidapi on the Windows side (needs the user's consent)

WSL cannot see USB devices, so the command line runs with the Windows Python and the Windows `uv.exe`. With the
user's agreement:

```bash
# in WSL: a copy of the repository on the Windows side (no install); <you> is the Windows user name
git clone ~/MiraBox-Realforce-Keyboard-Plugin /mnt/c/Users/<you>/realforce-check
```

```powershell
# in PowerShell: uv downloads hidapi (and Python 3.12 if needed) into its cache - this is the install
cd $env:USERPROFILE\realforce-check
uv run --no-project --python 3.12 --with hidapi==0.16.0 python cli.py list
```

Expected: one line `0140-xxxxxxxx  REALFORCE 112JP`. **Nothing is opened or sent** by `list` (it only enumerates).
Every later command is `uv run --no-project --python 3.12 --with hidapi==0.16.0 python cli.py <command>` (below: `cli.py
<command>`).

## 2. The first read: device info (sends `0x02` only)

The user keeps typing in Notepad and watches the indicators while:

```powershell
cli.py info
```

Expected: `Model code AGAZ.. (in the model table: writes allowed)` and a firmware line. Record the code and the
firmware, whether an indicator flashed, whether typing was affected.

- No answer: the keyboard may need the session command `0x01` first. **Stop**: `0x01` is not allowed by the write
  gate; allowing it is a constitution amendment, decided with the user.
- "not in the model table": **stop writing** (reads may continue); the code is added to `domain/models.py` only by
  an amendment (constitution, Governance).

## 3. The state, and the APC key's four states (sends `0x23`, `0x83`, `0x85`)

```powershell
cli.py status
```

Then press the keyboard's APC key once and run `cli.py status` again; four times in all. Record each indicator
colour with the APC line: expected 1.5 / 2.2 / 3.0 mm and "per key (code 3)" for the fourth state. If the per-key
code is not 3, `PER_KEY_CODE` in `domain/settings.py` is corrected (with a test) before the plugin is used.

## 4. The first write (the user at the keyboard): the actuation point (`0x20`, then `0x23`)

1. `cli.py set apc 2.2` (or `1.5` if it already shows 2.2). Expected: the APC indicator changes; the command prints
   the value read back.
2. `cli.py status` again (a new run opens and closes the keyboard again): **does the change survive closing the
   handle?** This decides whether the plugin may close the keyboard between polls (today it keeps it open).
3. Unplug the keyboard, plug it back in, `cli.py status`: expected back to the saved point.
4. `cli.py set apc <another point>`, `cli.py save` (sends `0x04`), unplug and plug back in, `cli.py status`:
   expected the saved point.
5. Put the original point back: `cli.py set apc <original>`, wait 10 seconds, `cli.py save`.

## 5. Key Lock (`0x82`, then `0x83`)

`cli.py set keylock on`: the Key Lock indicator lights, the Windows key no longer opens Start, `status` agrees.
Fn+F12 on the keyboard switches it off again: `status` agrees. `cli.py set keylock off` if needed.

## 6. Caps Lock / Ctrl swap (`0x84`, then `0x85`)

`cli.py set swap on`: Caps Lock acts as Ctrl (for example Caps+C copies), `status` agrees; Fn+F11 switches it
back: `status` agrees. `cli.py set swap off` if needed.

## 7. The stand-down

Start REALFORCE CONNECT, then `cli.py status`: expected exit code 3, "REALFORCE CONNECT.exe is running" (or a
mutex name), and nothing sent. Quit REALFORCE CONNECT.

## 8. Timing and polling

```powershell
1..5 | % { cli.py --timing status }
cli.py --timing set apc 1.5; cli.py --timing set apc 2.2
1..36 | % { cli.py status; Start-Sleep 5 }    # three minutes while the user types
```

Record the times (the plugin uses 0.3 s per answer and polls every 5 s) and whether the indicators or typing
noticed the polling.

## 9. The plugin on the device (consent: quitting Stream Dock, copying into its plugins folder)

A Windows build of `RealforceKeyboard.exe` is needed: the CI artifact of a pushed branch, or a local build on the
Windows side (`uv.exe sync` and `uv.exe run pyinstaller --noconfirm main.spec` in the copy, another install). Then
`scripts/package.py plugin`, quit Stream Dock completely, unzip into `%APPDATA%\HotSpot\StreamDock\plugins\`, start
Stream Dock and go through the acceptance scenarios of `specs/001-realforce-keyboard/spec.md` and
`specs/001-realforce-keyboard/quickstart.md` ("On the device"). Only after that: indicator colours and per-key
actuation points (later features).

## What gets updated afterwards

- `docs/protocol.md`: "Tried on this keyboard" for each command, with the date, model code and firmware.
- `research.md`: the probes table, "Verified and unverified", the open questions answered.
- `domain/models.py` (model code), `domain/settings.py` (`PER_KEY_CODE`), `adapters/hid/gateway.py` (timing), the
  handle policy in `application/monitor.py`: each with a test, and with a constitution amendment where the gate or
  the model table widens.
