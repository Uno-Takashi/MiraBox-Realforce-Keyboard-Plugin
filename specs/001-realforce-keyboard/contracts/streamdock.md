# Contract: Stream Dock <-> Realforce Keyboard plugin

Plugin id `com.unotakashi.realforcekeyboard`; MiraBox Stream Dock 3.10.206 or later (the user's: 3.10.206.1211,
N4 Pro). The plugin connects to `ws://127.0.0.1:<port>` and registers with `registerEvent` and the plugin UUID it
was started with (`RealforceKeyboard.exe -port <port> -pluginUUID <uuid> -registerEvent <event> -info <json>`).
"Verified" and "upstream" below follow the skill's `references/protocol.md`: verified events were used by the
user's other plugins on the same Stream Dock; this plugin itself has not run on the device yet.

## Events handled

| Event | Actions | Fields used | What the plugin does | Status |
|---|---|---|---|---|
| willAppear | all | context, action, payload.controller, payload.settings | create the controller, subscribe to the keyboard monitor (the first control starts polling), draw | verified |
| willDisappear | all | context | unsubscribe (the last one stops polling); drop the controller | verified |
| deleteAction | all | context | as willDisappear | verified |
| didReceiveSettings | all | payload.settings | apply (theme, level), redraw | verified |
| dialRotate | apc | payload.ticks | step the level by `ticks`, clamped at 1.5 and 3.0 mm; written 0.3 s after the last detent | verified (`ticks`) |
| dialUp | apc | | save to the keyboard when something is unsaved (10 s limit) | verified |
| touchTap | apc | | read the keyboard again | upstream (tap above the knob on the N4 Pro) |
| keyUp | keylock, swap | payload.settings | switch the setting | verified |
| keyUp | apckey | payload.settings | apply the key's level, or the next one (`step`) | verified |
| keyUp | info | | start REALFORCE CONNECT (the plugin stands down while it runs) | verified (event); starting the program is untested |
| keyUp | save | | save to the keyboard when something is unsaved (10 s limit) | verified |
| sendToPlugin | none | | the property inspectors only save settings; no requests | |

`keyDown` and `dialDown` are dispatched by the runtime and ignored (act on release, FR-015).

## Commands sent

| Command | When | Payload |
|---|---|---|
| setImage | after any change of the control's picture, never twice the same | `{"target": 0, "image": "data:image/png;base64,..."}`, 176x112 (knob) or 144x144 (keys) |
| setTitle | once on appear | `{"title": "", "target": 0}` (the picture carries the text) |
| showAlert | a press or turn that cannot be done (not connected, vendor app open, model unknown), a change that did not stick | |

No `setSettings` from the plugin (only the property inspector saves settings), no `openUrl`.

## Property inspector

`propertyInspector/knob.html` (APC knob), `key.html` (Key Lock, swap, info, save), `apckey.html` (favourite APC
key). `pi.js` binds every `<select data-setting="name" data-default="value">` to the action's settings and saves
a change at once (`setSettings` with the whole settings object); Stream Dock then sends `didReceiveSettings`.

| Page | Settings |
|---|---|
| knob.html | `theme`: mono / level |
| key.html | `theme`: mono / level |
| apckey.html | `level`: 1.5 / 2.2 / 3.0 / step; `theme`: mono / level |

## Manifest

`com.unotakashi.realforcekeyboard.sdPlugin/manifest.json`: `CodePathWin` `RealforceKeyboard.exe`, `CodePathMac`
`RealforceKeyboard`, `SDKVersion` 3, Windows 10+ and macOS 11+. Actions and controllers: `apc` [Knob],
`keylock`, `apckey`, `swap`, `info`, `save` [Keypad]. Stream Dock reads the manifest only at start-up.
