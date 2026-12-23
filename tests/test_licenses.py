"""The licence generator (scripts/licenses.py): what a build bundles -> name, exact version and full licence text.

The release builds run on Windows and macOS; these tests run anywhere (CI runs them on Linux too) with
PyInstaller-like tables of contents that name files of this environment, or files of Windows and macOS builds laid
onto it."""

from __future__ import annotations

import importlib.metadata as metadata
import importlib.util
import json
import platform
import sys
from pathlib import Path

import hid
import PIL
import pytest
import websocket

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("licenses", ROOT / "scripts" / "licenses.py")
licenses = importlib.util.module_from_spec(spec)
sys.modules["licenses"] = licenses  # dataclasses look their module up
spec.loader.exec_module(licenses)

HIDAPI_LIBS = Path(hid.__file__).parent / "hidapi.libs"


def write_tocs(folder: Path, modules=(), binaries=()) -> Path:
    """PyInstaller-like tables of contents (the same literal format) naming real files of this environment."""
    folder.mkdir(parents=True, exist_ok=True)
    pyz = ("PYZ-00.pyz", [(name, str(path), "PYMODULE") for name, path in modules])
    pkg = (
        "app.pkg",
        {"options": True},
        [("pyi-contents-directory _internal", "", "OPTION")] + [(n, str(p), k) for n, p, k in binaries],
    )
    (folder / "PYZ-00.toc").write_text(repr(pyz), encoding="utf-8")
    (folder / "PKG-00.toc").write_text(repr(pkg), encoding="utf-8")
    return folder


def plugin_like_build(tmp_path: Path) -> Path:
    return write_tocs(
        tmp_path / "build",
        modules=[
            ("PIL.Image", Path(PIL.__file__).parent / "Image.py"),
            ("websocket", Path(websocket.__file__)),
            ("json", Path(json.__file__)),
            ("realforce_keyboard", ROOT / "src" / "realforce_keyboard" / "__init__.py"),
            ("realforce_keyboard._version", ROOT / "src" / "realforce_keyboard" / "_version.py"),
        ],
        binaries=[
            (Path(hid.__file__).name, Path(hid.__file__), "EXTENSION"),
            ("main.py", ROOT / "main.py", "PYSOURCE"),
        ],
    )


def by_name(components):
    return {c.name: c for c in components}


def test_every_bundled_distribution_python_and_the_bootloader_get_their_texts(tmp_path):
    found = by_name(licenses.collect([plugin_like_build(tmp_path)]))
    python = found["Python"]
    assert python.version == platform.python_version()
    assert any("Python Software Foundation" in text for _, text in python.texts)
    assert any("OpenSSL" in text for _, text in python.texts)  # CPython's incorporated software
    pillow, ws, hidapi = found["pillow"], found["websocket-client"], found["hidapi"]
    assert pillow.version == metadata.version("pillow") and "MIT-CMU" in pillow.texts[0][1]
    assert "Apache License" in ws.texts[0][1] and "PIL/Image.py" not in ws.bundled
    assert any("three licenses" in text for _, text in hidapi.texts) and hidapi.version == metadata.version("hidapi")
    assert "wheel" in hidapi.source and "pypi.org/project/hidapi" in hidapi.source
    bootloader = found["PyInstaller bootloader and run-time"]
    assert (
        bootloader.version == metadata.version("pyinstaller") and "GNU GENERAL PUBLIC LICENSE" in bootloader.texts[0][1]
    )
    assert not any("realforce" in c.name.lower() for c in found.values())  # this project: LICENSE


@pytest.mark.skipif(not HIDAPI_LIBS.is_dir(), reason="the hidapi wheel vendors libraries on Linux only")
def test_the_libraries_the_linux_hidapi_wheel_vendors_have_no_place_here(tmp_path):
    """There is no Linux build: libusb and the other LGPL libraries of the Linux wheel must never slip into one."""
    libs = sorted(HIDAPI_LIBS.iterdir())
    binaries = [(f"hidapi.libs/{p.name}", p, "BINARY") for p in libs]
    with pytest.raises(licenses.MissingLicence) as e:
        licenses.collect([write_tocs(tmp_path / "build", binaries=binaries)])
    lines = str(e.value).splitlines()
    assert len(lines) == len(libs) and all("without a licence text" in line for line in lines)
    assert any("libusb" in line for line in lines)


def test_a_bundled_distribution_without_a_licence_fails(tmp_path, monkeypatch, capsys):
    build = plugin_like_build(tmp_path)
    original = licenses.licence_texts
    monkeypatch.setattr(licenses, "licence_texts", lambda d: [] if d.metadata["Name"] == "pillow" else original(d))
    with pytest.raises(licenses.MissingLicence, match="pillow .* has no licence file"):
        licenses.collect([build])
    assert licenses.main(["--build", str(build), "--platform", "x", "--out", str(tmp_path / "out.txt")]) == 1
    assert "licences: the bundled distribution pillow" in capsys.readouterr().err
    assert not (tmp_path / "out.txt").exists()


def test_an_unknown_native_library_fails(tmp_path):
    stray = tmp_path / "elsewhere" / "libmystery.1.dylib"
    stray.parent.mkdir()
    stray.write_bytes(b"\xcf\xfa\xed\xfe")
    build = write_tocs(tmp_path / "build", binaries=[("libmystery.1.dylib", stray, "BINARY")])
    with pytest.raises(licenses.MissingLicence, match="without a licence text"):
        licenses.collect([build])


def test_a_build_without_tables_of_contents_fails(tmp_path):
    with pytest.raises(licenses.MissingLicence, match="not found"):
        licenses.collect([tmp_path])
    with pytest.raises(licenses.MissingLicence, match="packaging/licenses/nope.txt"):
        licenses.text_of("nope.txt")


def test_licence_files_without_a_license_file_header():
    class Fake:
        metadata = {"Name": "fake"}
        files = ["fake-1.0.dist-info/METADATA", "fake-1.0.dist-info/COPYING", "fake/__init__.py"]

        def read_text(self, name):
            return {"COPYING": "the text"}.get(name)

    class Meta(dict):
        def get_all(self, key):
            return None

    fake = Fake()
    fake.metadata = Meta(Name="fake")
    assert licenses.licence_texts(fake) == [("COPYING", "the text")]


def test_the_licence_summary():
    class Meta(dict):
        def get_all(self, key):
            return ["License :: OSI Approved :: MIT License"] if key == "Classifier" else None

    class Fake:
        metadata = Meta()

    assert licenses.licence_summary(Fake()) == "MIT License"
    Fake.metadata = Meta(License="x " * 100)
    assert licenses.licence_summary(Fake()).endswith("...") and len(licenses.licence_summary(Fake())) <= 120


def test_python_components_follow_what_was_built_in_or_bundled(monkeypatch):
    found = by_name(licenses.python_components({"_lzma"}, ()))
    assert "XZ Utils (liblzma)" in found and "bzip2" not in found and "HACL*" not in found
    found = by_name(licenses.python_components({"_bz2"}, ("_sha2",)))
    assert {"bzip2", "HACL*"} <= set(found) and found["HACL*"].version.startswith("as built into Python")
    assert found["HACL*"].bundled == {"linked into Python (_sha2)"}

    def broken():
        raise ImportError("no such module")

    item = licenses.Linked("Thing", ("_thing",), "MIT", ("hacl.txt",), "https://example.org", broken)
    monkeypatch.setattr(licenses, "LINKED", (item,))
    assert by_name(licenses.python_components({"_thing"}, ()))["Thing"].version.startswith("as built")
    item = licenses.Linked("Other", ("_other",), "MIT", ("hacl.txt",), "https://example.org", lambda: "1.2.3")
    monkeypatch.setattr(licenses, "LINKED", (item,))
    assert by_name(licenses.python_components(set(), ("_other",)))["Other"].version == "1.2.3"


def test_python_needs_its_licence(monkeypatch, tmp_path):
    monkeypatch.setattr(licenses.sysconfig, "get_paths", lambda: {"stdlib": str(tmp_path)})
    monkeypatch.setattr(licenses.sys, "base_prefix", str(tmp_path))
    with pytest.raises(licenses.MissingLicence, match="LICENSE.txt"):
        licenses.python_licence()


def test_render_and_main(tmp_path):
    c = licenses.Component(
        "Thing", "1.0", "MIT", "https://example.org", [("LICENSE", "same")], {f"m{i}" for i in range(9)}
    )
    d = licenses.Component("Other", "2.0", "MIT", "https://example.org", [("COPYING", "same")])
    text = licenses.render([c, d], "windows-x86_64", "Realforce Keyboard Plugin", "1.2.3")
    assert text.startswith("Third-party licences of the Realforce Keyboard Plugin 1.2.3 binaries for windows-x86_64")
    assert "and 1 more" in text and "(the same text as given for Thing (LICENSE) above)" in text
    assert licenses.project_info() == ("Realforce Keyboard Plugin for MiraBox Stream Dock", licenses.project_info()[1])
    out = tmp_path / "dist" / "THIRD_PARTY_LICENSES-test.txt"
    build = plugin_like_build(tmp_path)
    assert licenses.main(["--build", str(build), "--platform", sys.platform, "--out", str(out)]) == 0
    written = out.read_text(encoding="utf-8")
    assert f"binaries for {sys.platform}" in written and "pillow" in written


def test_main_prints_every_problem(tmp_path, capsys):
    build = write_tocs(
        tmp_path / "build",
        binaries=[
            ("libone.dylib", tmp_path / "x" / "libone.dylib", "BINARY"),
            ("libtwo.dylib", tmp_path / "x" / "libtwo.dylib", "BINARY"),
        ],
    )
    assert licenses.main(["--build", str(build), "--platform", "x", "--out", str(tmp_path / "out.txt")]) == 1
    err = capsys.readouterr().err.splitlines()
    assert len(err) == 2 and all(line.startswith("licences: ") for line in err)


def test_the_texts_here_are_exactly_the_ones_the_tables_use():
    """packaging/licenses holds only texts the Windows and macOS builds need, and every text a table names exists."""
    used = {"cpython-incorporated.txt"}
    used |= {t for item in licenses.LINKED for t in item.texts}
    used |= {t for lib in licenses.NATIVE for t in lib.texts}
    assert {p.name for p in licenses.TEXTS.iterdir()} == used
    for name in used:
        assert licenses.text_of(name).strip()


# --- builds of the release systems: Windows- and macOS-style tables of contents ------------------------------


def owned(monkeypatch, files: dict[Path, str]) -> None:
    """Let files that do not exist here (Windows / macOS builds of the wheels) belong to installed distributions."""
    real = licenses.owners()
    fake = {**real, **{licenses.norm(path): metadata.distribution(dist) for path, dist in files.items()}}
    monkeypatch.setattr(licenses, "owners", lambda: fake)


BASE = Path(sys.base_prefix)
PIL_DIR = Path(PIL.__file__).parent
DYNLOAD = BASE / "lib" / "python3.12" / "lib-dynload"


def windows_entries():
    pyd = PIL_DIR / "_imaging.cp312-win_amd64.pyd"
    hid_pyd = Path(hid.__file__).parent / "hid.cp312-win_amd64.pyd"
    return (
        {pyd: "pillow", hid_pyd: "hidapi"},
        [
            ("python312.dll", BASE / "python312.dll", "BINARY"),
            ("VCRUNTIME140.dll", BASE / "vcruntime140.dll", "BINARY"),
            ("libcrypto-3-x64.dll", BASE / "DLLs" / "libcrypto-3-x64.dll", "BINARY"),
            ("libffi-8.dll", BASE / "DLLs" / "libffi-8.dll", "BINARY"),
            ("_ssl.pyd", BASE / "DLLs" / "_ssl.pyd", "EXTENSION"),
            ("_ctypes.pyd", BASE / "DLLs" / "_ctypes.pyd", "EXTENSION"),
            ("_lzma.pyd", BASE / "DLLs" / "_lzma.pyd", "EXTENSION"),
            ("_bz2.pyd", BASE / "DLLs" / "_bz2.pyd", "EXTENSION"),
            ("_uuid.pyd", BASE / "DLLs" / "_uuid.pyd", "EXTENSION"),
            ("PIL\\_imaging.cp312-win_amd64.pyd", pyd, "EXTENSION"),
            ("hid.cp312-win_amd64.pyd", hid_pyd, "EXTENSION"),
        ],
    )


def test_a_windows_build(tmp_path, monkeypatch):
    files, binaries = windows_entries()
    owned(monkeypatch, files)
    build = write_tocs(tmp_path / "build", modules=[("json", Path(json.__file__))], binaries=binaries)
    found = by_name(licenses.collect([build], windows=True, builtins=("_sha2", "zlib")))
    assert {"Python", "XZ Utils (liblzma)", "bzip2", "HACL*", "pillow", "hidapi"} <= set(found)
    assert not any("uuid" in name for name in found)  # Windows' _uuid uses the system's RPC library
    assert "PIL\\_imaging.cp312-win_amd64.pyd" in found["pillow"].bundled


def test_a_windows_build_reports_every_library_without_a_licence(tmp_path, monkeypatch):
    files, binaries = windows_entries()
    owned(monkeypatch, files)
    jdk = tmp_path / "jdk" / "bin"
    binaries += [
        ("api-ms-win-core-console-l1-1-0.dll", jdk / "api-ms-win-core-console-l1-1-0.dll", "BINARY"),
        ("ucrtbase.dll", jdk / "ucrtbase.dll", "BINARY"),
        ("_tkinter.pyd", BASE / "DLLs" / "_tkinter.pyd", "EXTENSION"),
        ("tk86t.dll", BASE / "DLLs" / "tk86t.dll", "BINARY"),
        ("_sqlite3.pyd", BASE / "DLLs" / "_sqlite3.pyd", "EXTENSION"),
        ("sqlite3.dll", BASE / "DLLs" / "sqlite3.dll", "BINARY"),
        ("msvcp140.dll", tmp_path / "System32" / "msvcp140.dll", "BINARY"),
    ]
    build = write_tocs(tmp_path / "build", binaries=binaries)
    with pytest.raises(licenses.MissingLicence) as e:
        licenses.collect([build], windows=True)
    lines = str(e.value).splitlines()
    assert len(lines) == 7
    assert sum("Universal C run-time" in line for line in lines) == 2
    assert any("_tkinter extension" in line for line in lines) and any("tk86t.dll" in line for line in lines)
    assert sum("links SQLite" in line for line in lines) == 2  # the extension and its DLL
    assert any("msvcp140.dll" in line and "without a licence text" in line for line in lines)


def test_a_vc_runtime_from_outside_python_is_the_microsoft_runtime(tmp_path):
    dll = tmp_path / "System32" / "VCRUNTIME140.dll"
    dll.parent.mkdir()
    info = (0xFEEF04BD).to_bytes(4, "little") + (0x10000).to_bytes(4, "little")
    info += ((14 << 16) | 38).to_bytes(4, "little") + ((33135 << 16) | 0).to_bytes(4, "little")
    dll.write_bytes(b"MZ" + b"\0" * 100 + info + b"\0" * 40)
    component = licenses.native_component(dll)
    assert component.name == "Microsoft Visual C++ run-time" and component.version == "14.38.33135.0"
    assert "Microsoft Distributable Code" in component.texts[0][1]
    assert licenses.pe_version(tmp_path / "System32" / "VCRUNTIME140.dll") == "14.38.33135.0"
    (tmp_path / "plain.dll").write_bytes(b"MZ")
    assert licenses.pe_version(tmp_path / "plain.dll") == ""


def test_a_vc_runtime_whose_version_cannot_be_read(tmp_path, monkeypatch):
    dll = tmp_path / "vcruntime140_1.dll"
    dll.write_bytes(b"not a PE file")
    assert licenses.native_component(dll).version == "not recorded in the library"

    def unreadable(path):
        raise OSError("locked")

    runtime = licenses.NATIVE[0]
    monkeypatch.setattr(
        licenses,
        "NATIVE",
        (licenses.Native(runtime.prefix, runtime.name, runtime.licence, runtime.texts, unreadable, runtime.source),),
    )
    assert licenses.native_component(dll).version == "not recorded in the library"


def test_a_macos_build(tmp_path, monkeypatch):
    jpeg = PIL_DIR / ".dylibs" / "libjpeg.62.4.0.dylib"
    so = Path(hid.__file__).parent / "hid.cpython-312-darwin.so"
    owned(monkeypatch, {jpeg: "pillow", so: "hidapi"})
    binaries = [
        ("libpython3.12.dylib", BASE / "lib" / "libpython3.12.dylib", "BINARY"),
        ("PIL/.dylibs/libjpeg.62.4.0.dylib", jpeg, "BINARY"),  # covered by Pillow's licence file
        ("hid.cpython-312-darwin.so", so, "EXTENSION"),
        ("_ctypes.cpython-312-darwin.so", DYNLOAD / "_ctypes.cpython-312-darwin.so", "EXTENSION"),
    ]
    found = by_name(licenses.collect([write_tocs(tmp_path / "build", binaries=binaries)], windows=False))
    assert "PIL/.dylibs/libjpeg.62.4.0.dylib" in found["pillow"].bundled and "hidapi" in found


def test_a_macos_build_reports_libraries_without_a_licence(tmp_path, monkeypatch):
    vendored = Path(hid.__file__).parent / "hidapi.dylibs" / ".dylibs" / "libfoo.1.dylib"
    owned(monkeypatch, {vendored: "hidapi"})
    binaries = [
        ("hidapi/.dylibs/libfoo.1.dylib", vendored, "BINARY"),  # vendored by a wheel whose licence does not cover it
        ("libssl.3.dylib", tmp_path / "usr" / "local" / "lib" / "libssl.3.dylib", "BINARY"),
        ("_dbm.cpython-312-darwin.so", DYNLOAD / "_dbm.cpython-312-darwin.so", "EXTENSION"),
    ]
    with pytest.raises(licenses.MissingLicence) as e:
        licenses.collect([write_tocs(tmp_path / "build", binaries=binaries)], windows=False)
    text = str(e.value)
    assert "libfoo.1.dylib" in text and "libssl.3.dylib" in text and "_dbm extension" in text


def test_an_unowned_file_in_the_repository_is_not_skipped(tmp_path):
    stray = ROOT / ".venv" / "lib" / "unowned-library.dylib"
    build = write_tocs(tmp_path / "build", binaries=[("unowned-library.dylib", stray, "BINARY")])
    with pytest.raises(licenses.MissingLicence, match="unowned-library.dylib"):
        licenses.collect([build])


def test_files_of_the_python_installation():
    stdlib = licenses.norm(licenses.sysconfig.get_paths()["stdlib"])
    part = licenses.python_part
    assert part("json.py", "PYMODULE", stdlib, stdlib) == (None, None)
    assert part("x.txt", "DATA", licenses.norm(Path(stdlib) / "email" / "x.txt"), stdlib) == (None, None)
    assert part("tk.tcl", "DATA", licenses.norm(Path(stdlib) / "tkinter" / "tk.tcl"), stdlib)[0]
    assert part("x.dat", "DATA", licenses.norm(BASE / "share" / "x.dat"), stdlib)[0]
    assert part("Info.plist", "DATA", licenses.norm(BASE / "Resources" / "Info.plist"), stdlib) == (None, None)
    assert "_crypt extension links code" in part("_crypt.so", "EXTENSION", "", stdlib)[0]
    assert "not a standard extension" in part("mystery.cpython-312-darwin.so", "EXTENSION", "", stdlib)[0]
    assert part("_bisect.cpython-312-darwin.so", "EXTENSION", "", stdlib) == (None, "_bisect")
    assert part("_lzma.pyd", "EXTENSION", "", stdlib, windows=True) == (None, "_lzma")
    assert part("libpython3.12.dylib", "BINARY", "", stdlib) == (None, None)
    assert part("Python", "BINARY", "", stdlib) == (None, None)
    assert part("python312.dll", "BINARY", "", stdlib, windows=True) == (None, None)
    assert part("liblzma.5.dylib", "BINARY", "", stdlib) == (None, "_lzma")
    assert part("libtcl9.0.dylib", "BINARY", "", stdlib)[0]
    assert part("libpython3.12.so.1.0", "BINARY", "", stdlib)[0]  # a Linux library: there is no Linux build


# --- the real file lists of CI's interpreters ------------------------------------------------------------------

DATA = Path(__file__).parent / "data"
CPYTHON_3_12_16_WINDOWS_BUILTINS = (  # sys.builtin_module_names of uv's CPython 3.12.16 (Windows)
    "_abc _ast _bisect _blake2 _codecs _codecs_cn _codecs_hk _codecs_iso2022 _codecs_jp _codecs_kr _codecs_tw "
    "_collections _contextvars _csv _datetime _functools _heapq _imp _io _json _locale _lsprof _md5 _multibytecodec "
    "_opcode _operator _pickle _random _sha1 _sha2 _sha3 _signal _sre _stat _statistics _string _struct _symtable "
    "_thread _tokenize _tracemalloc _typing _warnings _weakref _winapi _xxinterpchannels _xxsubinterpreters array "
    "atexit audioop binascii builtins cmath errno faulthandler gc itertools marshal math mmap msvcrt nt sys time "
    "winreg xxsubtype zlib"
).split()
# what the licence files of the Windows and macOS builds list for Python (and the bootloader every build has)
PYTHON_PARTS = {"Python", "HACL*", "XZ Utils (liblzma)", "bzip2", "PyInstaller bootloader and run-time"}


def real_build(tmp_path: Path, listing: str) -> Path:
    """A build whose Python files are the real list of an interpreter, laid onto this interpreter's installation."""
    binaries = []
    for line in (DATA / listing).read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            kind, relative = line.split("\t")
            binaries.append((relative.rsplit("/", 1)[-1], BASE / relative, kind))
    return write_tocs(tmp_path / "build", modules=[("json", Path(json.__file__))], binaries=binaries)


def test_the_real_windows_build_with_uvs_cpython_3_12_16(tmp_path):
    """The Windows leg: the files of Python's installation in a Windows build (tests/data says where from)."""
    build = real_build(tmp_path, "python-files-windows-cpython-3.12.16.txt")
    found = by_name(licenses.collect([build], windows=True, builtins=CPYTHON_3_12_16_WINDOWS_BUILTINS))
    assert set(found) == PYTHON_PARTS
    assert "_md5" in next(iter(found["HACL*"].bundled))  # built in on Windows


def test_the_real_macos_build_with_uvs_cpython_3_12_16(tmp_path):
    """The macOS leg: the files of Python's installation in a macOS build (tests/data says where from)."""
    build = real_build(tmp_path, "python-files-macos-cpython-3.12.16.txt")
    found = by_name(licenses.collect([build], windows=False, builtins=("_abc", "posix", "sys")))
    assert set(found) == PYTHON_PARTS


def test_a_mac_build_with_the_python_org_framework_3_12_10(tmp_path):
    """Not a CI case: building on a Mac with python.org's installer. The framework library, its Info.plist and
    OpenSSL libraries, and lib-dynload extensions."""
    build = real_build(tmp_path, "python-files-macos-python.org-3.12.10.txt")
    found = by_name(licenses.collect([build], windows=False, builtins=("_abc", "posix", "sys")))
    assert set(found) == PYTHON_PARTS


def test_standard_modules_that_link_code_without_a_text_here_are_refused(tmp_path):
    names = (
        "_tkinter",
        "_dbm",
        "_gdbm",
        "_crypt",
        "nis",
        "_testcapi",
        "_ctypes_test",
        "xxlimited_35",
        "_xxsubinterpreters",
        "_sqlite3",
        "_curses",
        "_curses_panel",
        "readline",
        "_uuid",
    )
    binaries = [(f"{m}.so", DYNLOAD / f"{m}.cpython-312-darwin.so", "EXTENSION") for m in names]
    with pytest.raises(licenses.MissingLicence) as e:
        licenses.collect([write_tocs(tmp_path / "build", binaries=binaries)], windows=False)
    assert len(str(e.value).splitlines()) == len(names)


@pytest.mark.parametrize(
    ("module", "library"),
    [("_sqlite3", "SQLite"), ("_curses", "ncurses"), ("readline", "libedit or GNU readline"), ("_uuid", "libuuid")],
)
def test_a_module_linking_a_library_without_a_text_here_is_refused(tmp_path, module, library):
    """Bundled as an extension, as the library file next to it, or built into the build interpreter: all fail."""
    stdlib = licenses.norm(licenses.sysconfig.get_paths()["stdlib"])
    why = licenses.python_part(f"{module}.cpython-312-darwin.so", "EXTENSION", "", stdlib)[0]
    assert why and f"links {library}" in why and "packaging/licenses" in why
    build = write_tocs(tmp_path / "build", modules=[("json", Path(json.__file__))])
    with pytest.raises(licenses.MissingLicence, match=f"{module} module built in, which links {library}"):
        licenses.collect([build], windows=False, builtins=("_abc", module))
    assert licenses.uncovered(module, windows=False) == library


def test_the_libraries_of_those_modules_are_refused_too():
    stdlib = licenses.norm(licenses.sysconfig.get_paths()["stdlib"])
    for file, library in (
        ("libsqlite3.0.dylib", "SQLite"),
        ("libncursesw.6.dylib", "ncurses"),
        ("libedit.3.dylib", "libedit"),
        ("libuuid.1.dylib", "libuuid"),
    ):
        why = licenses.python_part(file, "BINARY", "", stdlib)[0]
        assert why and library in why, file
    assert "links SQLite" in licenses.python_part("sqlite3.dll", "BINARY", "", stdlib, windows=True)[0]


def test_uuid_on_windows_uses_the_system_library():
    stdlib = licenses.norm(licenses.sysconfig.get_paths()["stdlib"])
    assert licenses.python_part("_uuid.pyd", "EXTENSION", "", stdlib, windows=True) == (None, "_uuid")
    assert licenses.uncovered("_uuid", windows=True) is None and licenses.uncovered("_uuid", windows=False)
    assert licenses.uncovered("_bz2", windows=False) is None


def test_the_package_folder_rule_is_only_for_python_modules_of_one_distribution(tmp_path, monkeypatch):
    """A native library a package folder holds outside its RECORD is nobody's; so is a module in a shared folder."""
    copy = Path(websocket.__file__).parent / "libopenssl-copy.3.dylib"
    build = write_tocs(tmp_path / "build", binaries=[("websocket/libopenssl-copy.3.dylib", copy, "BINARY")])
    with pytest.raises(licenses.MissingLicence, match="libopenssl-copy.3.dylib"):
        licenses.collect([build])
    shared = licenses.norm(PIL_DIR)
    real = licenses.package_dirs()
    monkeypatch.setattr(
        licenses, "package_dirs", lambda: {**real, shared: real[shared] + [metadata.distribution("hidapi")]}
    )
    build = write_tocs(tmp_path / "build2", modules=[("PIL.generated", PIL_DIR / "generated.py")])
    with pytest.raises(licenses.MissingLicence, match="no installed distribution owns"):
        licenses.collect([build])


def test_a_file_a_package_wrote_into_its_own_folder_belongs_to_it(tmp_path):
    """A module a package writes into its own folder at run time is not in its RECORD but it is the package's."""
    generated = PIL_DIR / "gen" / "__init__.py"
    stray = Path(PIL.__file__).parents[1] / "stray_module.py"  # site-packages itself: nobody's
    build = write_tocs(tmp_path / "build", modules=[("PIL.gen", generated)])
    assert "PIL.gen" in by_name(licenses.collect([build]))["pillow"].bundled
    build = write_tocs(tmp_path / "build2", modules=[("stray_module", stray)])
    with pytest.raises(licenses.MissingLicence, match="no installed distribution owns"):
        licenses.collect([build])


def test_the_framework_info_plist_on_a_case_folded_path():
    """Windows folds the case of paths (os.path.normcase): the framework's Info.plist is still known."""
    stdlib = licenses.norm(licenses.sysconfig.get_paths()["stdlib"])
    folded = str(BASE / "Resources" / "Info.plist").lower()
    assert licenses.python_part("info.plist", "DATA", folded, stdlib) == (None, None)
