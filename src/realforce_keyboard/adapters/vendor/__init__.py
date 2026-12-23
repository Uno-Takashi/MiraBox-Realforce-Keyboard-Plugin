"""The vendor-software adapter: whether REALFORCE CONNECT (or a program it starts) runs, and starting it.

On Windows the watch looks for the vendor software's processes and named mutexes (ctypes, read only); Topre's
software is Windows-only, so elsewhere nothing is ever running.
"""

from __future__ import annotations

import sys

from .launcher import VendorLauncher


class NoVendorWatch:
    """Systems without Topre's software (macOS, Linux): never running."""

    def running(self) -> str | None:
        return None


def system_watch(platform: str | None = None, log=None):
    """The vendor-software watch of this system."""
    if (platform or sys.platform) == "win32":
        from .windows import WindowsVendorWatch

        return WindowsVendorWatch(log=log)
    return NoVendorWatch()


def system_launcher() -> VendorLauncher:
    return VendorLauncher()


__all__ = ["NoVendorWatch", "VendorLauncher", "system_launcher", "system_watch"]
