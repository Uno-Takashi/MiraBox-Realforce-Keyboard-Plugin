"""The composition root of the MiraBox Stream Dock plugin: wires the concrete adapters into the application.

Stream Dock starts the plugin as:

RealforceKeyboard.exe -port <port> -pluginUUID <uuid> -registerEvent <event> -info <json>

The HID backend is hidapi and the vendor-software watch the system's, or the simulated ones when
REALFORCE_KEYBOARD_SIMULATOR names a scenario (see `library`); with a value that is neither a scenario nor off, the
plugin logs it and does not start rather than touch the real keyboard.
"""

from __future__ import annotations

import argparse
import time
from collections.abc import Sequence
from typing import Any

from .adapters.hid.gateway import HidBackend, HidGateway
from .adapters.streamdock.actions import action_factory
from .adapters.streamdock.runtime.logger import Logger
from .adapters.streamdock.runtime.plugin import Plugin
from .adapters.vendor import system_launcher
from .application.monitor import KeyboardMonitor, start_thread
from .application.ports import VendorWatch
from .library import SimulatorSetting, default_backend, default_watch


def build(
    port: int,
    plugin_uuid: str,
    register_event: str,
    backend: HidBackend | None = None,
    watch: VendorWatch | None = None,
    launcher: Any = None,
    connect: bool = True,
) -> tuple[Plugin, KeyboardMonitor]:
    """The plugin with everything wired: gateway and vendor watch -> keyboard monitor -> controllers -> runtime."""
    gateway = HidGateway(backend or default_backend())
    monitor = KeyboardMonitor(gateway, watch or default_watch(log=Logger), run_in_background=start_thread, log=Logger)
    plugin = Plugin(port, plugin_uuid, register_event, action_factory(monitor, launcher or system_launcher()), connect)
    return plugin, monitor


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Realforce Keyboard Plugin for MiraBox Stream Dock")
    parser.add_argument("-port", type=int, required=True, help="Stream Dock's WebSocket port")
    parser.add_argument("-pluginUUID", required=True, help="the plugin's id for this session")
    parser.add_argument("-registerEvent", required=True, help="the event that registers the plugin")
    parser.add_argument("-info", required=True, help="Stream Dock and device information (JSON)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, startup_delay: float = 1.0) -> None:
    args = parse_args(argv)
    Logger.info("plugin start")
    time.sleep(startup_delay)  # as the SDK does: give Stream Dock a moment before connecting
    try:
        plugin, monitor = build(args.port, args.pluginUUID, args.registerEvent)
    except SimulatorSetting as e:
        Logger.error(f"not starting: {e}")
        raise SystemExit(2) from e
    plugin.stopped.wait()  # set by the runtime however the connection ends, even before this line runs
    monitor.close()
    Logger.info("plugin stopped")
