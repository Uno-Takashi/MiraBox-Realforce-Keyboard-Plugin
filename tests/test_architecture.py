"""The dependency rule of the layers, checked on the source: inner layers never import outer ones.

domain  <-  application  <-  adapters  <-  composition roots (realforce_keyboard/__init__, library, main, adapters/cli)

- domain imports only the standard library (pure: no I/O, threads, clocks, devices, pictures or sockets)
- application imports the domain and the standard library (threading, time), never an adapter, hid, ctypes, PIL or
  websocket
- render takes plain view models: it imports neither the domain nor the application
- hid, vendor and simulator do not import the Stream Dock or render adapters
- the command line imports neither Pillow nor websocket-client (it runs on the Windows side with hidapi only)
- no module imports a network library (FR-017); only the runtime (and main's --self-test) imports websocket
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "realforce_keyboard"
DOMAIN_STDLIB = {"__future__", "collections", "dataclasses", "enum", "hashlib", "re", "typing"}
APPLICATION_STDLIB = DOMAIN_STDLIB | {"contextlib", "threading", "time"}
THIRD_PARTY = {"hid", "PIL", "websocket", "websockets", "ctypes"}
NETWORK = {"socket", "urllib", "http", "requests", "httpx", "ssl", "ftplib", "smtplib"}


def module_name(path: Path) -> str:
    parts = path.relative_to(PACKAGE.parent).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def imports(path: Path) -> set[str]:
    """Absolute names of everything a module imports (relative imports resolved)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    package = module_name(path) if path.name == "__init__.py" else module_name(path).rpartition(".")[0]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[: len(base) - node.level + 1]
                name = ".".join(base + ([node.module] if node.module else []))
            else:
                name = node.module or ""
            found.add(name)
            found |= {f"{name}.{a.name}" for a in node.names}  # `from . import x` imports the module x
    return found


MODULES = sorted(PACKAGE.rglob("*.py"))


def layer(name: str) -> str:
    parts = name.split(".")
    return parts[1] if len(parts) > 1 else "root"


def top(name: str) -> str:
    return name.split(".")[0]


def test_every_module_is_seen():
    names = {module_name(p) for p in MODULES}
    assert {
        "realforce_keyboard.domain.gate",
        "realforce_keyboard.application.monitor",
        "realforce_keyboard.main",
    } <= names


@pytest.mark.parametrize("path", MODULES, ids=lambda p: module_name(p))
def test_dependency_rule(path):
    name = module_name(path)
    used = imports(path)
    ours = {u for u in used if top(u) == "realforce_keyboard"}
    others = {top(u) for u in used if top(u) != "realforce_keyboard"}
    if layer(name) == "domain":
        assert all(layer(u) == "domain" for u in ours), ours
        assert others <= DOMAIN_STDLIB, others - DOMAIN_STDLIB
    elif layer(name) == "application":
        assert all(layer(u) in ("domain", "application") for u in ours), ours
        assert others <= APPLICATION_STDLIB, others - APPLICATION_STDLIB
    elif name.startswith("realforce_keyboard.adapters.render"):
        assert not {u for u in ours if layer(u) in ("domain", "application")}, ours
    elif name.startswith(
        (
            "realforce_keyboard.adapters.hid",
            "realforce_keyboard.adapters.vendor",
            "realforce_keyboard.adapters.simulator",
        )
    ):
        assert not {
            u
            for u in ours
            if u.startswith(("realforce_keyboard.adapters.streamdock", "realforce_keyboard.adapters.render"))
        }
        assert not others & {"PIL", "websocket", "websockets"}


@pytest.mark.parametrize("path", MODULES, ids=lambda p: module_name(p))
def test_inner_layers_use_no_device_picture_or_socket_library(path):
    if layer(module_name(path)) in ("domain", "application"):
        assert not {top(u) for u in imports(path)} & THIRD_PARTY


def test_only_the_windows_watch_imports_ctypes():
    users = {module_name(p) for p in MODULES if "ctypes" in {top(u) for u in imports(p)}}
    assert users == {"realforce_keyboard.adapters.vendor.windows_api"}


@pytest.mark.parametrize("path", MODULES, ids=lambda p: module_name(p))
def test_no_network_library_and_only_the_runtime_uses_websocket(path):
    name = module_name(path)
    used = {top(u) for u in imports(path)}
    assert not used & NETWORK, used & NETWORK
    if "websocket" in used:  # the runtime, and the plugin's composition root for its --self-test
        assert name.startswith("realforce_keyboard.adapters.streamdock.runtime") or name == "realforce_keyboard.main"


def test_the_command_line_needs_neither_pillow_nor_websocket():
    seen: set[str] = set()
    todo = ["realforce_keyboard.adapters.cli.app"]
    by_name = {module_name(p): p for p in MODULES}
    while todo:
        name = todo.pop()
        if name in seen or name not in by_name:
            continue
        seen.add(name)
        used = imports(by_name[name])
        assert not {top(u) for u in used} & {"PIL", "websocket"}, name
        todo += [u for u in used if top(u) == "realforce_keyboard"] + [
            u.rpartition(".")[0] for u in used if top(u) == "realforce_keyboard"
        ]
    assert "realforce_keyboard.library" in seen


def test_the_checker_resolves_relative_imports():
    used = imports(PACKAGE / "application" / "monitor.py")
    assert "realforce_keyboard.domain.settings" in used and "realforce_keyboard.application.use_cases" in used
    assert "realforce_keyboard.adapters.render" in imports(PACKAGE / "adapters" / "streamdock" / "presenter.py")
