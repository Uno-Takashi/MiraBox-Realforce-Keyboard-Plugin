"""The vendor-software watch (REALFORCE CONNECT and the programs it starts) and the launcher."""

import pytest

from realforce_keyboard.adapters.vendor import NoVendorWatch, system_launcher, system_watch
from realforce_keyboard.adapters.vendor.launcher import CANDIDATES, VendorLauncher
from realforce_keyboard.adapters.vendor.windows import MUTEXES, PROCESSES, WindowsVendorWatch


class FakeApi:
    def __init__(self, processes=(), mutexes=(), fail_processes=False, fail_mutexes=False):
        self.processes = {p.lower() for p in processes}
        self.mutexes = set(mutexes)
        self.fail_processes = fail_processes
        self.fail_mutexes = fail_mutexes
        self.asked: list[str] = []

    def process_names(self) -> set[str]:
        if self.fail_processes:
            raise OSError("snapshot failed")
        return self.processes

    def mutex_exists(self, name: str) -> bool:
        self.asked.append(name)
        if self.fail_mutexes:
            raise OSError("access denied")
        return name in self.mutexes


class Log:
    def __init__(self):
        self.lines = []

    def info(self, m):
        self.lines.append(m)

    warning = error = info


def test_the_names_from_the_installed_vendor_software():
    assert PROCESSES == ("REALFORCE CONNECT.exe", "REALFORCE R2 Software.exe", "REALFORCE Software.exe")
    assert MUTEXES == ("RFSW0.Mutex", "RFSW2.Mutex", "RFSW3.Mutex")


def test_nothing_runs():
    api = FakeApi(processes=["explorer.exe", "StreamDock.exe"])
    assert WindowsVendorWatch(api).running() is None
    assert api.asked == list(MUTEXES)


@pytest.mark.parametrize("name", MUTEXES)
def test_a_mutex_means_running(name):
    assert WindowsVendorWatch(FakeApi(mutexes=[name])).running() == name


@pytest.mark.parametrize("name", PROCESSES)
def test_a_process_means_running(name):
    assert WindowsVendorWatch(FakeApi(processes=[name.upper()])).running() == name


def test_failures_are_logged_once_and_the_other_check_still_counts():
    log = Log()
    w = WindowsVendorWatch(FakeApi(processes=["REALFORCE CONNECT.exe"], fail_mutexes=True), log)
    assert w.running() == "REALFORCE CONNECT.exe"
    assert w.running() == "REALFORCE CONNECT.exe"
    assert len(log.lines) == 1
    w = WindowsVendorWatch(FakeApi(fail_processes=True, fail_mutexes=True), log)
    assert w.running() == "process list unreadable"  # unknown: stand down


def test_an_unreadable_process_list_means_stand_down():
    assert WindowsVendorWatch(FakeApi(fail_processes=True)).running() == "process list unreadable"


def test_other_systems_never_see_it_running():
    assert NoVendorWatch().running() is None
    assert isinstance(system_watch("darwin"), NoVendorWatch)
    assert isinstance(system_watch("linux"), NoVendorWatch)
    assert isinstance(system_watch("win32"), WindowsVendorWatch)


def test_the_launcher_starts_the_first_installed_copy():
    started = []
    env = {"ProgramFiles(x86)": r"C:\PF86", "ProgramFiles": r"C:\PF"}
    launcher = VendorLauncher(
        "win32", env, exists=lambda p: p.startswith(r"C:\PF\\") or p.startswith("C:\\PF\\"), start=started.append
    )
    assert launcher.launch()
    assert started == [r"C:\PF\Topre\REALFORCE CONNECT Software\REALFORCE CONNECT.exe"]
    assert launcher.path() == started[0]


def test_the_launcher_without_the_vendor_software():
    launcher = VendorLauncher("win32", {}, exists=lambda p: False, start=lambda p: None)
    assert launcher.path() is None and not launcher.launch()
    assert not VendorLauncher("darwin", {}, exists=lambda p: True, start=lambda p: None).launch()


def test_a_start_error_is_false():
    def fail(path):
        raise OSError("denied")

    assert not VendorLauncher("win32", {}, exists=lambda p: True, start=fail).launch()


def test_the_candidates_and_the_system_launcher():
    assert all(c[1].endswith("REALFORCE CONNECT.exe") for c in CANDIDATES)
    assert isinstance(system_launcher(), VendorLauncher)
