"""The vendor-software watch on Windows: REALFORCE CONNECT and the R2 / R3 programs it starts.

The names are those of REALFORCE CONNECT Software 4.1.1.0 as installed on the author's PC (research.md, "Exclusive
access"): the launcher creates the mutex RFSW0.Mutex, the R2 program RFSW2.Mutex and the R3 program RFSW3.Mutex.
A mutex is opened for synchronisation only and closed at once; the process list is a snapshot. Nothing is sent to
the keyboard or to the programs.
"""

from __future__ import annotations

from typing import Any

PROCESSES = ("REALFORCE CONNECT.exe", "REALFORCE R2 Software.exe", "REALFORCE Software.exe")
MUTEXES = ("RFSW0.Mutex", "RFSW2.Mutex", "RFSW3.Mutex")
UNREADABLE = "process list unreadable"


class WindowsVendorWatch:
    def __init__(self, api: Any = None, log: Any = None):
        if api is None:
            from . import windows_api as api
        self._api = api
        self._log = log
        self._logged: set[str] = set()

    def _warn_once(self, what: str, error: Exception) -> None:
        if what not in self._logged and self._log is not None:
            self._log.warning(f"vendor-software watch: cannot read the {what}: {error}")
        self._logged.add(what)

    def running(self) -> str | None:
        """The vendor program found (a mutex or a process name), or None."""
        try:
            for name in MUTEXES:
                if self._api.mutex_exists(name):
                    return name
        except OSError as e:
            self._warn_once("mutexes", e)
        try:
            names = self._api.process_names()
        except OSError as e:  # unknown: stand down rather than talk to the keyboard next to the vendor software
            self._warn_once("process list", e)
            return UNREADABLE
        for name in PROCESSES:
            if name.lower() in names:
                return name
        return None
