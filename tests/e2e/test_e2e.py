"""End to end: the real plugin process (main.py) against a fake MiraBox Stream Dock and the simulated keyboard.

`scenario` runs on the simulated keyboard (REALFORCE_KEYBOARD_SIMULATOR=1): it places the knob and every key, turns
and presses the knob, presses the keys, saves, and checks that every picture is a PNG of the right size.
`vendor_scenario` runs with REALFORCE CONNECT simulated as running (=vendor-app): every control draws, and presses
are refused (showAlert). `vendor_watch_check` runs with the system's real vendor-software watch (=hid-only) and only
reads: it shows that the watch loads (on Windows: the process list and the mutexes, via ctypes).
scripts/exe_smoke.py runs `scenario` and `vendor_watch_check` against the packaged RealforceKeyboard(.exe).
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import websockets
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "com.unotakashi.realforcekeyboard."
KEYS = ("keylock", "apckey", "swap", "info", "save")


def plugin_command(port: int) -> list[str]:
    """How to start the plugin; exe_smoke.py replaces the first two items to start the exe instead."""
    return [
        sys.executable,
        "main.py",
        "-port",
        str(port),
        "-pluginUUID",
        "plugin-uuid",
        "-registerEvent",
        "registerPlugin",
        "-info",
        "{}",
    ]


class FakeStreamDock:
    """The WebSocket server side of Stream Dock, for one plugin process."""

    def __init__(self):
        self.received: asyncio.Queue = asyncio.Queue()
        self.connected = asyncio.Event()
        self.ws = None
        self.register = None

    async def handler(self, ws):
        self.ws = ws
        self.register = json.loads(await ws.recv())
        self.connected.set()
        async for message in ws:
            await self.received.put(json.loads(message))

    async def send(self, event, action, context, payload):
        message = {"event": event, "action": PREFIX + action, "context": context, "payload": payload}
        await self.ws.send(json.dumps(message))

    async def expect(self, predicate, timeout=15):
        async with asyncio.timeout(timeout):
            while True:
                message = await self.received.get()
                if predicate(message):
                    return message

    async def image(self, context, size):
        message = await self.expect(lambda m: m["event"] == "setImage" and m.get("context") == context)
        url = message["payload"]["image"]
        assert url.startswith("data:image/png;base64,")
        assert Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).size == size
        return url

    async def alert(self, context):
        return await self.expect(lambda m: m["event"] == "showAlert" and m.get("context") == context)


async def run_plugin(command, cwd: Path, simulator: str, steps) -> None:
    dock = FakeStreamDock()
    async with websockets.serve(dock.handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        env = {**os.environ, "REALFORCE_KEYBOARD_SIMULATOR": simulator}
        proc = subprocess.Popen(command(port), cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            async with asyncio.timeout(30):
                await dock.connected.wait()
            assert dock.register == {"event": "registerPlugin", "uuid": "plugin-uuid"}
            await steps(dock)
        finally:
            if dock.ws is not None:
                await dock.ws.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


KNOB, KEY = (176, 112), (144, 144)


async def simulated_steps(dock: FakeStreamDock) -> None:
    await dock.send("willAppear", "apc", "k", {"settings": {"theme": "level"}, "controller": "Knob"})
    await dock.image("k", KNOB)
    for key in KEYS:
        settings = {"level": "1.5"} if key == "apckey" else {}
        await dock.send("willAppear", key, key, {"settings": settings, "controller": "Keypad"})
        await dock.image(key, KEY)
    await asyncio.sleep(0.5)

    # turn the knob deeper: the pending level at once, then the keyboard's; press it: saved
    await dock.send("dialRotate", "apc", "k", {"ticks": 1})
    await dock.image("k", KNOB)
    await asyncio.sleep(1.0)
    await dock.send("dialUp", "apc", "k", {})
    await dock.image("k", KNOB)

    # the keys: the Key Lock, the favourite level, the swap
    await dock.send("keyUp", "keylock", "keylock", {"settings": {}})
    await dock.image("keylock", KEY)
    await dock.send("keyUp", "apckey", "apckey", {"settings": {"level": "1.5"}})
    await dock.image("apckey", KEY)
    await dock.send("keyUp", "swap", "swap", {"settings": {}})
    await dock.image("swap", KEY)
    await dock.send("didReceiveSettings", "save", "save", {"settings": {"theme": "level"}})
    await dock.image("save", KEY)


async def vendor_steps(dock: FakeStreamDock) -> None:
    await dock.send("willAppear", "apc", "k", {"settings": {}, "controller": "Knob"})
    await dock.image("k", KNOB)
    await dock.send("willAppear", "keylock", "y", {"settings": {}, "controller": "Keypad"})
    await dock.image("y", KEY)
    await asyncio.sleep(0.5)
    await dock.send("keyUp", "keylock", "y", {"settings": {}})
    await dock.alert("y")
    await dock.send("dialRotate", "apc", "k", {"ticks": 1})
    await dock.alert("k")


async def watch_steps(dock: FakeStreamDock) -> None:
    """Read only: a knob appears and is drawn after the first reading (the real watch was asked first)."""
    await dock.send("willAppear", "apc", "k", {"settings": {}, "controller": "Knob"})
    await dock.image("k", KNOB)


def scenario(command=plugin_command, cwd: Path = ROOT) -> None:
    asyncio.run(run_plugin(command, cwd, "1", simulated_steps))


def vendor_scenario(command=plugin_command, cwd: Path = ROOT) -> None:
    asyncio.run(run_plugin(command, cwd, "vendor-app", vendor_steps))


def vendor_watch_check(command=plugin_command, cwd: Path = ROOT) -> None:
    asyncio.run(run_plugin(command, cwd, "hid-only", watch_steps))


def test_plugin_end_to_end():
    scenario()


def test_plugin_stands_down_for_the_vendor_software():
    vendor_scenario()


def test_plugin_with_the_real_vendor_watch_reads_only():
    vendor_watch_check()
