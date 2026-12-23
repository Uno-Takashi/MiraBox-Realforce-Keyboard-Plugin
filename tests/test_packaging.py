"""The release packaging script (scripts/package.py): the MiraBox Stream Dock plugin zip, the only release file."""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import stat
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package", ROOT / "scripts" / "package.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)

ACTIONS = {  # UUID -> controller; never change a UUID after a release (Stream Dock would drop the users' keys)
    "com.unotakashi.realforcekeyboard.apc": "Knob",
    "com.unotakashi.realforcekeyboard.keylock": "Keypad",
    "com.unotakashi.realforcekeyboard.apckey": "Keypad",
    "com.unotakashi.realforcekeyboard.swap": "Keypad",
    "com.unotakashi.realforcekeyboard.info": "Keypad",
    "com.unotakashi.realforcekeyboard.save": "Keypad",
}


def licences(tmp_path, *platforms):
    files = []
    for platform in platforms:
        f = tmp_path / f"THIRD_PARTY_LICENSES-{platform}.txt"
        f.write_text(f"Third-party licences of the Realforce Keyboard Plugin 1.2.3 binaries for {platform}\n...\n")
        files.append(f)
    return files


@pytest.fixture
def binaries(tmp_path):
    win, mac = tmp_path / "RealforceKeyboard.exe", tmp_path / "RealforceKeyboard"
    win.write_bytes(b"MZ windows")
    mac.write_bytes(b"\xcf\xfa\xed\xfe macos")
    return win, mac


def test_versions_agree():
    found = package.versions()
    assert set(found) == {"pyproject.toml", "manifest.json", "_version.py"}
    assert package.check_version(None) == package.check_version("v" + found["pyproject.toml"])


def test_wrong_tag_fails():
    with pytest.raises(SystemExit, match="does not match"):
        package.check_version("v9.9.9")


def test_disagreeing_files_fail(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(ROOT / package.PLUGIN, root / package.PLUGIN)
    shutil.copy(ROOT / "pyproject.toml", root / "pyproject.toml")
    manifest = root / package.PLUGIN / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["Version"] = "0.0.0-other"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit, match="mismatch"):
        package.check_version(None, root)
    data["Version"] = package.versions()["pyproject.toml"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    version_file = root / "src" / "realforce_keyboard" / "_version.py"
    version_file.parent.mkdir(parents=True)
    version_file.write_text('VERSION = "0.0.0-other"\n', encoding="utf-8")
    with pytest.raises(SystemExit, match="mismatch"):
        package.check_version(None, root)


def test_plugin_zip_has_the_folder_and_both_binaries(tmp_path, binaries):
    win, mac = binaries
    out = package.package_plugin(
        win, mac, tmp_path / "out.zip", require_all=True, licenses=licences(tmp_path, "windows-x86_64", "macos-arm64")
    )
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        assert f"{package.PLUGIN}/manifest.json" in names
        assert z.read(f"{package.PLUGIN}/RealforceKeyboard.exe") == b"MZ windows"
        mac_info = z.getinfo(f"{package.PLUGIN}/RealforceKeyboard")
        assert stat.S_IMODE(mac_info.external_attr >> 16) == 0o755
        licences_info = z.getinfo(f"{package.PLUGIN}/{package.LICENSES_NAME}")
        assert stat.S_IMODE(licences_info.external_attr >> 16) == 0o644  # readable by everyone after unzipping
        assert not any("/logs/" in n for n in names)
        assert all(n.startswith(package.PLUGIN + "/") for n in names)


def test_the_logs_of_a_local_run_stay_out_of_the_zip(tmp_path, binaries):
    root = tmp_path / "repo"
    shutil.copytree(ROOT / package.PLUGIN, root / package.PLUGIN)
    for name in package.LICENSE_FILES:
        shutil.copy(ROOT / name, root / name)
    (root / package.PLUGIN / "logs").mkdir()
    (root / package.PLUGIN / "logs" / "plugin.log").write_text("a local run\n", encoding="utf-8")
    out = package.package_plugin(
        binaries[0],
        None,
        tmp_path / "out.zip",
        require_all=False,
        licenses=licences(tmp_path, "windows-x86_64"),
        root=root,
    )
    with zipfile.ZipFile(out) as z:
        assert not any("/logs/" in n for n in z.namelist())


def test_manifest_names_the_packaged_binaries():
    manifest = json.loads((ROOT / package.PLUGIN / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["CodePathWin"] == package.WIN_EXE
    assert manifest["CodePathMac"] == package.MAC_BIN
    assert {o["Platform"] for o in manifest["OS"]} == {"windows", "mac"}
    assert "name='RealforceKeyboard'" in (ROOT / "main.spec").read_text(encoding="utf-8")


def test_release_needs_both_binaries(tmp_path, binaries):
    win, _ = binaries
    with pytest.raises(SystemExit, match="both"):
        package.package_plugin(
            win,
            None,
            tmp_path / "out.zip",
            require_all=True,
            licenses=licences(tmp_path, "windows-x86_64", "macos-arm64"),
        )
    assert package.package_plugin(
        win,
        None,
        tmp_path / "win-only.zip",
        require_all=False,
        licenses=licences(tmp_path, "windows-x86_64", "macos-arm64"),
    ).exists()


def test_missing_binary_fails(tmp_path):
    with pytest.raises(SystemExit, match="not found"):
        package.package_plugin(
            tmp_path / "nope.exe",
            None,
            tmp_path / "out.zip",
            require_all=False,
            licenses=licences(tmp_path, "windows-x86_64", "macos-arm64"),
        )
    with pytest.raises(SystemExit, match="give"):
        package.package_plugin(
            None,
            None,
            tmp_path / "out.zip",
            require_all=False,
            licenses=licences(tmp_path, "windows-x86_64", "macos-arm64"),
        )


def test_main_entry(tmp_path, binaries, capsys):
    win, mac = binaries
    out = tmp_path / "plugin.zip"
    files = [str(f) for f in licences(tmp_path, "windows-x86_64", "macos-arm64")]
    args = ["plugin", "--win", str(win), "--mac", str(mac), "--require-all", "--out", str(out)]
    version = package.versions()["pyproject.toml"]
    assert package.main([*args, "--licenses", files[0], "--licenses", files[1], "--check-tag", f"v{version}"]) == 0
    assert out.exists() and "wrote" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="does not match"):
        package.main([*args, "--licenses", files[0], "--licenses", files[1], "--check-tag", "v9.9.9"])


def test_the_release_is_the_plugin_only():
    """No command-line archive: the only subcommand is `plugin`."""
    with pytest.raises(SystemExit):
        package.main(["cli", "--binary", "realforce-keyboard", "--platform", "linux-x86_64"])
    assert not (ROOT / "cli.spec").exists()


def test_manifest_actions_and_property_inspectors():
    folder = ROOT / package.PLUGIN
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["Name"] == "Realforce Keyboard Plugin" and manifest["Category"] == "REALFORCE Keyboard"
    actions = {a["UUID"]: a for a in manifest["Actions"]}
    assert {uuid: a["Controllers"] for uuid, a in actions.items()} == {u: [c] for u, c in ACTIONS.items()}
    for path in [manifest["Icon"], manifest["CategoryIcon"]] + [
        p for a in actions.values() for p in (a["Icon"], a["States"][0]["Image"], a["PropertyInspectorPath"])
    ]:
        assert (folder / path).is_file(), path
    for a in actions.values():
        html = (folder / a["PropertyInspectorPath"]).read_text(encoding="utf-8")
        assert 'data-setting="theme"' in html, a["UUID"]
    apckey = actions["com.unotakashi.realforcekeyboard.apckey"]["PropertyInspectorPath"]
    assert 'data-setting="level"' in (folder / apckey).read_text(encoding="utf-8")


def test_every_zip_carries_the_license_and_the_notices(tmp_path, binaries):
    win, mac = binaries
    with zipfile.ZipFile(
        package.package_plugin(
            win, mac, tmp_path / "p.zip", require_all=True, licenses=licences(tmp_path, "windows-x86_64", "macos-arm64")
        )
    ) as z:
        names = set(z.namelist())
        assert {f"{package.PLUGIN}/LICENSE", f"{package.PLUGIN}/THIRD_PARTY_NOTICES.md"} <= names
        text = z.read(f"{package.PLUGIN}/THIRD_PARTY_LICENSES.txt").decode()
        assert "binaries for windows-x86_64" in text and "binaries for macos-arm64" in text
        assert z.read(f"{package.PLUGIN}/LICENSE") == (ROOT / "LICENSE").read_bytes()
        assert z.read(f"{package.PLUGIN}/THIRD_PARTY_NOTICES.md") == (ROOT / "THIRD_PARTY_NOTICES.md").read_bytes()


def test_the_notices_name_what_the_binaries_bundle():
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for bundled in (
        "MiraboxSpace",
        "rf_rgb",
        "toprelinux",
        "Pillow",
        "websocket-client",
        "Apache-2.0",
        "hidapi",
        "OpenSSL",
        "libffi",
        "bzip2",
        "XZ Utils",
        "HACL*",
        "Visual C++",
        "PyInstaller",
        "Python Software Foundation",
        "THIRD_PARTY_LICENSES.txt",
    ):
        assert bundled in notices, bundled
    bundled_section = notices[notices.index("## Bundled in the release binaries") :]
    rows = [line for line in bundled_section.splitlines() if line.startswith("| ") and "---" not in line]
    assert not any(re.search(r"LGPL|libusb|libudev|Linux", row) for row in rows)  # no Linux build ships
    assert "comtypes" not in notices


def test_the_full_licence_texts_are_required(tmp_path, binaries):
    win, mac = binaries
    with pytest.raises(SystemExit, match="licence texts"):
        package.package_plugin(win, mac, tmp_path / "p.zip", require_all=False, licenses=[])
    with pytest.raises(SystemExit, match="not found"):
        package.package_plugin(win, mac, tmp_path / "p.zip", require_all=False, licenses=[tmp_path / "nope.txt"])
    with pytest.raises(SystemExit, match="macos"):  # a release zip carries both binaries: the texts of both
        package.package_plugin(
            win, mac, tmp_path / "p.zip", require_all=True, licenses=licences(tmp_path, "windows-x86_64")
        )
    with pytest.raises(SystemExit, match="windows"):
        package.package_plugin(
            win, mac, tmp_path / "p.zip", require_all=True, licenses=licences(tmp_path, "macos-arm64")
        )


def test_the_spec_leaves_the_universal_c_runtime_out_on_windows():
    """The Universal C run-time ships with Windows 10 and later; a PATH folder (a JDK) must not add it."""
    source = (ROOT / "main.spec").read_text(encoding="utf-8")
    namespace = {"re": re}
    exec(source[source.index("def is_ucrt") : source.rindex("if sys.platform == 'win32':")], namespace)
    is_ucrt = namespace["is_ucrt"]
    for name in (
        "api-ms-win-core-console-l1-1-0.dll",
        "API-MS-Win-CRT-Runtime-l1-1-0.dll",
        "ucrtbase.dll",
        "x\\ucrtbase.dll",
    ):
        assert is_ucrt(name), name
    for name in ("VCRUNTIME140.dll", "python312.dll", "libcrypto-3-x64.dll", "hid.cp312-win_amd64.pyd"):
        assert not is_ucrt(name), name
    assert "a.binaries = [b for b in a.binaries if not is_ucrt(b[0])]" in source
