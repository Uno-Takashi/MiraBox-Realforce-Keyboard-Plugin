"""Starting REALFORCE CONNECT from the info key (Windows only; the plugin then stands down while it runs)."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping

# (environment variable of the folder, the program under it); the default install of REALFORCE CONNECT Software
# 4.1.1.0 is "C:\Program Files (x86)\Topre\REALFORCE CONNECT Software".
CANDIDATES = (
    ("ProgramFiles(x86)", r"Topre\REALFORCE CONNECT Software\REALFORCE CONNECT.exe"),
    ("ProgramFiles", r"Topre\REALFORCE CONNECT Software\REALFORCE CONNECT.exe"),
)
DEFAULT_FOLDERS = {"ProgramFiles(x86)": r"C:\Program Files (x86)", "ProgramFiles": r"C:\Program Files"}


def _start(path: str) -> None:  # pragma: no cover - Windows only
    os.startfile(path)  # type: ignore[attr-defined]


class VendorLauncher:
    def __init__(
        self,
        platform: str | None = None,
        environ: Mapping[str, str] | None = None,
        exists: Callable[[str], bool] = os.path.isfile,
        start: Callable[[str], None] = _start,
    ):
        self.platform = platform or sys.platform
        self.environ = os.environ if environ is None else environ
        self._exists = exists
        self._start = start

    def path(self) -> str | None:
        """The installed REALFORCE CONNECT, or None."""
        for variable, relative in CANDIDATES:
            folder = self.environ.get(variable) or DEFAULT_FOLDERS[variable]
            candidate = folder.rstrip("\\") + "\\" + relative
            if self._exists(candidate):
                return candidate
        return None

    def launch(self) -> bool:
        """Start REALFORCE CONNECT; False when it is not installed, cannot start, or this is not Windows."""
        if self.platform != "win32":
            return False
        path = self.path()
        if path is None:
            return False
        try:
            self._start(path)
        except OSError:
            return False
        return True
