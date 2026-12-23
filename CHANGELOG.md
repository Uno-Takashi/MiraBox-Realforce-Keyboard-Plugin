# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- APC knob: the keyboard's actuation point (1.5 / 2.2 / 3.0 mm for all keys) in the N4 Pro control bar with a depth
  ladder, the Key Lock state and the status. Turn to change it (applied when the knob stops; it stops at the ends),
  press to save to the keyboard. Per-key mode needs a second detent. A tap above the knob reads it again.
- Keys: Key Lock, actuation point (one point, or stepping), Caps Lock / Ctrl swap, keyboard info (model code,
  firmware; press to open REALFORCE CONNECT) and Save to Keyboard.
- Changes are applied until the keyboard is unplugged; saves happen only on a press, at most once every 10 seconds
  (shared by the knob and the save key), with an unsaved marker.
- The plugin stands down (sends and reads nothing) while REALFORCE CONNECT runs.
- Themes: white on black (default) and level colours (blue 1.5 mm, green 2.2 mm, red 3.0 mm), per control.
- A write gate that allows only four reads and four writes on the vendor interface of `0853:0140` and refuses
  everything else, including factory reset, firmware and lighting requests.
- `cli.py`: `list`, `info`, `status`, `set apc|keylock|swap`, `save`, with `--simulator`, for the hardware check.
- Not yet tried on a real keyboard: see docs/hardware-check.md.
