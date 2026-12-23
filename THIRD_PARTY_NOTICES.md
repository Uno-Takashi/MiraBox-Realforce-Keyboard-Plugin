# Third-party notices

The Realforce Keyboard Plugin for MiraBox Stream Dock includes or is derived from the following work.

## MiraboxSpace StreamDock-Plugin-SDK (MIT)

The plugin runtime in `src/realforce_keyboard/adapters/streamdock/runtime/` (WebSocket connection, event dispatch,
action base class, timer, logger) is derived from the Python SDK (`SDPythonSDK`) of
<https://github.com/MiraboxSpace/StreamDock-Plugin-SDK>, commit
`f4195b985c72211476f0268f48db5f2f2a16185b`, by way of the author's MiraBox Corsair Headset Plugin. It was rewritten
and trimmed (see the docstring of `runtime/plugin.py` for the changes).

```text
MIT License

Copyright (c) 2024 MiraboxSpace

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Protocol references (consulted only)

The facts about Topre's vendor HID protocol that `src/realforce_keyboard/` uses (the interface, the frame and answer
layout, the command codes of the four reads and four writes, and the codes that are never sent) were learned from
the following projects. **No code was copied from them**; this project's implementation is its own, and the facts
are documented, with their sources, in [docs/protocol.md](docs/protocol.md).

- [xxx/rf_rgb](https://github.com/xxx/rf_rgb) (MIT): `lib/rf_rgb/protocol.rb`.
- [st0nie/toprelinux](https://github.com/st0nie/toprelinux) (no licence: read as information only).

REALFORCE CONNECT and its libraries were not decompiled, and no Topre file (profiles, firmware, images) is part of
this repository.

## Bundled in the release binaries

The release binaries (`RealforceKeyboard.exe` on Windows, `RealforceKeyboard` on macOS; the plugin is the only
release file, there is no command-line binary and no Linux build) are built with PyInstaller and contain,
unmodified, the following software under its own licence. The plugin zip carries this file, [LICENSE](LICENSE) and
**THIRD_PARTY_LICENSES.txt**: the full licence and copyright texts of everything the binaries bundle, with the exact
versions, written at build time by `scripts/licenses.py` from the build environment (the licence files of the
installed distributions, Python's LICENSE.txt, PyInstaller's COPYING.txt) and, for what that environment does not
carry (the libraries linked into Python, the Visual C++ run-time when it does not come from Python), from the
upstream texts in `packaging/licenses/`. Each entry says where its sources are. To use other versions of these
components, build the binaries yourself from this repository (see docs/development.md). On Windows the binary leaves
out the Universal C run-time, which ships with Windows 10 and later.

| Software | Licence | In | Source |
|---|---|---|---|
| Python 3.12 (interpreter and standard library, and the software CPython incorporates: expat, zlib, libmpdec and others) | Python Software Foundation License 2.0 (and the licences of the incorporated software) | both | <https://www.python.org/> |
| Libraries linked into Python: bzip2, XZ Utils (liblzma), HACL* | bzip2-1.0.6, 0BSD, MIT | both | <https://sourceware.org/bzip2/>, <https://tukaani.org/xz/>, <https://github.com/hacl-star/hacl-star> |
| PyInstaller bootloader | GPL-2.0 with the bootloader exception (the built programs may use any licence) | both | <https://github.com/pyinstaller/pyinstaller> |
| hidapi (cython-hidapi, with libhidapi) | BSD-3-Clause, GPL-3.0 or the original HIDAPI licence, at the user's choice | both | <https://github.com/trezor/cython-hidapi> |
| OpenSSL 3 (Windows: `libssl`, `libcrypto`; macOS: inside Python's `ssl` / `hashlib` modules) | Apache-2.0 | both | <https://www.openssl.org/> |
| libffi (for `ctypes`) | MIT | both | <https://github.com/libffi/libffi> |
| Microsoft Visual C++ runtime (`VCRUNTIME140.dll`) | Microsoft Visual C++ Redistributable licence | Windows | <https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist> |
| Pillow | MIT-CMU (HPND) | both | <https://github.com/python-pillow/Pillow> |
| Pillow's bundled libraries: FreeType, libjpeg-turbo, libpng, zlib, libwebp, libtiff, Little CMS, OpenJPEG, HarfBuzz, libavif, Brotli, Zstandard, XZ Utils | FreeType Project License (or GPL-2.0), IJG / BSD-3-Clause / zlib, libpng, zlib, BSD-3-Clause, libtiff, MIT, BSD-2-Clause, MIT, BSD-2-Clause, MIT, BSD-3-Clause, 0BSD | both | listed in Pillow's wheel licence file |
| websocket-client | Apache-2.0 | both | <https://github.com/websocket-client/websocket-client> |

No LGPL library is bundled: the hidapi wheels for Windows and macOS link the system's HID API (Windows HID, macOS
IOKit) and vendor no other library.
