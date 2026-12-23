"""Package the release file into dist/: the MiraBox Stream Dock plugin zip.

    uv run python scripts/package.py plugin [--win dist/RealforceKeyboard.exe] [--mac dist/RealforceKeyboard] \
        [--require-all] --licenses dist/THIRD_PARTY_LICENSES-windows-x86_64.txt [--licenses ...-macos-arm64.txt]
    add --check-tag vX.Y.Z to fail unless the tag matches the project version

plugin -> com.unotakashi.realforcekeyboard.sdPlugin.zip: the plugin folder (manifest, property inspector, images) with
          the Windows exe (CodePathWin) and/or the macOS binary (CodePathMac), ready to unpack into MiraBox Stream
          Dock's plugins folder. It carries LICENSE, THIRD_PARTY_NOTICES.md and THIRD_PARTY_LICENSES.txt: the full
          licence texts of what the binaries bundle, written by scripts/licenses.py after each build (one file per
          system, joined here). --require-all (releases) fails unless both binaries and the licence texts of both
          systems are given.

The release is the plugin only: there is no command-line archive and no Linux build. The project version must
agree in pyproject.toml, the manifest and src/realforce_keyboard/_version.py.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "com.unotakashi.realforcekeyboard.sdPlugin"
WIN_EXE = "RealforceKeyboard.exe"
MAC_BIN = "RealforceKeyboard"
LICENSE_FILES = ("LICENSE", "THIRD_PARTY_NOTICES.md")
LICENSES_NAME = "THIRD_PARTY_LICENSES.txt"


def versions(root: Path = ROOT) -> dict[str, str]:
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    manifest = json.loads((root / PLUGIN / "manifest.json").read_text(encoding="utf-8"))["Version"]
    found = {"pyproject.toml": project, "manifest.json": manifest}
    version_file = root / "src" / "realforce_keyboard" / "_version.py"
    if version_file.exists():
        match = re.search(r'^(?:__version__|VERSION)\s*=\s*"([^"]+)"', version_file.read_text(encoding="utf-8"), re.M)
        found["_version.py"] = match.group(1) if match else "?"
    return found


def check_version(tag: str | None, root: Path = ROOT) -> str:
    """The project version; raises SystemExit when the files disagree or the tag does not match."""
    found = versions(root)
    if len(set(found.values())) != 1:
        raise SystemExit(f"version mismatch: {found}")
    version = found["pyproject.toml"]
    if tag and tag.removeprefix("v") != version:
        raise SystemExit(f"tag {tag} does not match version {version}")
    return version


def joined_licenses(files: list[Path]) -> bytes:
    """The zip's THIRD_PARTY_LICENSES.txt: the files scripts/licenses.py wrote for its binaries, joined."""
    if not files:
        raise SystemExit("give --licenses: the full licence texts of the bundled software (scripts/licenses.py)")
    for f in files:
        if not f.is_file():
            raise SystemExit(f"{f} not found: run scripts/licenses.py after the build")
    return b"\n\n".join(f.read_bytes().rstrip() for f in files) + b"\n"


def package_plugin(
    win: Path | None, mac: Path | None, out: Path, require_all: bool, licenses: list[Path], root: Path = ROOT
) -> Path:
    binaries = {WIN_EXE: win, MAC_BIN: mac}
    for path in binaries.values():
        if path is not None and not path.exists():
            raise SystemExit(f"{path} not found: build it first (uv run pyinstaller --noconfirm main.spec)")
    if require_all and not all(binaries.values()):
        raise SystemExit("a release needs both the Windows exe (--win) and the macOS binary (--mac)")
    if not any(binaries.values()):
        raise SystemExit("give --win and/or --mac")
    texts = joined_licenses(licenses)
    if require_all:
        for system in ("windows", "macos"):
            if f"binaries for {system}".encode() not in texts:
                raise SystemExit(f"a release zip needs the licence texts of the {system} build too (--licenses)")
    out.parent.mkdir(parents=True, exist_ok=True)
    folder = root / PLUGIN
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and "logs" not in path.relative_to(folder).parts:
                z.write(path, f"{PLUGIN}/{path.relative_to(folder).as_posix()}")
        for name in LICENSE_FILES:  # the binaries bundle third-party code: its licences travel with them
            z.write(root / name, f"{PLUGIN}/{name}")
        info = zipfile.ZipInfo(f"{PLUGIN}/{LICENSES_NAME}")
        info.external_attr = 0o644 << 16  # writestr with a bare name would make it 0600: unreadable for others
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, texts)
        for name, path in binaries.items():
            if path is not None:
                info = zipfile.ZipInfo(f"{PLUGIN}/{name}")
                info.external_attr = 0o755 << 16  # keep the macOS binary executable after unzipping
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, path.read_bytes())
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="what", required=True)
    plugin = sub.add_parser("plugin", help="the MiraBox Stream Dock plugin zip")
    plugin.add_argument("--win", type=Path, help=f"the Windows {WIN_EXE}")
    plugin.add_argument("--mac", type=Path, help=f"the macOS {MAC_BIN}")
    plugin.add_argument("--require-all", action="store_true", help="fail unless both binaries are given")
    plugin.add_argument("--out", type=Path, default=ROOT / "dist" / f"{PLUGIN}.zip")
    plugin.add_argument("--check-tag", help="a release tag such as v0.1.0")
    plugin.add_argument(
        "--licenses", type=Path, action="append", default=[], help="a file scripts/licenses.py wrote (repeatable)"
    )
    args = ap.parse_args(argv)

    version = check_version(args.check_tag)
    out = package_plugin(args.win, args.mac, args.out, args.require_all, args.licenses)
    print(f"wrote {out} ({out.stat().st_size // 1024} KiB), version {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
