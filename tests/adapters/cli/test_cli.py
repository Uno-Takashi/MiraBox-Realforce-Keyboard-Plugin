"""The command line (adapters/cli/app.py), in-process on the simulator, and once as a subprocess."""

import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from realforce_keyboard.adapters.cli import app
from realforce_keyboard.adapters.simulator import SimulatedBus, SimulatedKeyboard, SimulatedVendorWatch
from realforce_keyboard.domain import protocol as p

ROOT = Path(__file__).resolve().parents[3]
FAST = {"timeout": 0.02, "long_timeout": 0.04, "read_timeout_ms": 1}


def bus(*keyboards) -> SimulatedBus:
    b = SimulatedBus(*keyboards)
    b.timing = FAST
    return b


@pytest.fixture
def kb():
    return SimulatedKeyboard()


def cli(*argv, backend=None, watch=None, kb=None):
    out, err = io.StringIO(), io.StringIO()
    backend = backend if backend is not None else bus(kb or SimulatedKeyboard())
    code = app.main(list(argv), out, err, backend=backend, watch=watch or SimulatedVendorWatch())
    return code, out.getvalue(), err.getvalue()


def test_list(kb, tmp_path):
    code, out, _ = cli("list", kb=kb)
    assert code == 0 and out.endswith("  REALFORCE 112JP\n") and out.startswith("0140-")
    assert kb.opened == 0 and not kb.sent  # listing sends nothing
    code, out, _ = cli("list", "--json", kb=kb)
    assert json.loads(out)[0]["name"] == "REALFORCE 112JP"
    code, out, err = cli("list", backend=bus())
    assert code == 1 and "no REALFORCE" in err


def test_info_and_status(kb):
    code, out, _ = cli("info", kb=kb)
    assert code == 0 and "AGAZ07" in out and "writes allowed" in out and "1.0.0.0" in out
    code, out, _ = cli("status", kb=kb)
    assert code == 0 and "APC" in out and "2.2 mm" in out and "Key Lock   off" in out
    code, out, _ = cli("status", "--json", kb=kb)
    assert json.loads(out) == {"apc": "2.2", "apc_code": 1, "key_lock": False, "swap": False}


def test_status_in_per_key_mode():
    code, out, _ = cli("status", kb=SimulatedKeyboard(apc=3))
    assert "per key (code 3)" in out
    code, out, _ = cli("status", kb=SimulatedKeyboard(apc=7))
    assert "unknown (code 7)" in out


def test_set_and_read_back(kb):
    assert cli("set", "apc", "1.5", kb=kb)[0] == 0 and kb.applied["apc"] == 0
    code, out, _ = cli("set", "keylock", "on", kb=kb)
    assert code == 0 and kb.applied["key_lock"] and "Key Lock   on" in out
    assert cli("set", "swap", "on", kb=kb)[0] == 0 and kb.applied["swap"]
    assert cli("set", "swap", "off", kb=kb)[0] == 0 and not kb.applied["swap"]
    assert kb.saves == 0  # nothing is saved without "save"


def test_bad_values(kb):
    code, _, err = cli("set", "apc", "0.8", kb=kb)
    assert code == 2 and "0.8" in err
    with pytest.raises(SystemExit):
        cli("set", "keylock", "maybe", kb=kb)
    assert not any(f[3] == p.CMD_SET_APC for f in kb.sent)


def test_save_is_limited_across_runs(kb, tmp_path):
    from realforce_keyboard.adapters.hid import transport

    assert cli("save", kb=kb)[0] == 0 and kb.saves == 1
    transport.save_guard.forget()  # as if this were a new run: only the file remembers
    code, _, err = cli("save", kb=kb)
    assert code == 4 and "wait" in err and kb.saves == 1
    (tmp_path / "state" / transport.SAVE_FILE).write_text("0")
    transport.save_guard.forget()
    assert cli("save", kb=kb)[0] == 0 and kb.saves == 2


def test_a_failed_save_still_counts_for_the_next_run(tmp_path):
    from realforce_keyboard.adapters.hid import transport

    kb = SimulatedKeyboard()
    kb.silent.add(p.CMD_SAVE)
    assert cli("save", kb=kb)[0] == 1
    transport.save_guard.forget()
    assert cli("save", kb=kb)[0] == 4
    assert len([f for f in kb.sent if f[3] == p.CMD_SAVE]) == 1


def test_the_simulator_takes_only_scenario_names():
    for name in ("0", "off", "no", "false", "", "typo"):
        err = io.StringIO()
        assert app.main(["--simulator", "--scenario", name, "status"], io.StringIO(), err) == 2, name
        assert "scenario" in err.getvalue()


def test_the_vendor_software(kb):
    code, _, err = cli("status", kb=kb, watch=SimulatedVendorWatch("REALFORCE CONNECT.exe"))
    assert code == 3 and "REALFORCE CONNECT" in err and not kb.sent


def test_an_unknown_model_cannot_be_written():
    kb = SimulatedKeyboard(model=b"ZZZZ0000")
    code, out, _ = cli("info", kb=kb)
    assert "not in the model table" in out
    code, _, err = cli("set", "apc", "1.5", kb=kb)
    assert code == 1 and "model" in err


def test_a_change_that_does_not_stick(kb):
    kb.ignore_writes.add(p.CMD_SET_APC)
    code, _, err = cli("set", "apc", "3.0", kb=kb)
    assert code == 1 and "did not stick" in err


def test_a_lost_keyboard(kb):
    kb.silent.add(p.CMD_GET_APC)
    code, _, err = cli("status", kb=kb)
    assert code == 1 and "no answer" in err


def test_timing(kb):
    code, out, _ = cli("--timing", "status", kb=kb)
    assert code == 0 and "took" in out


def test_the_keyboard_option(kb):
    kb2 = SimulatedKeyboard(apc=0)
    b = bus(kb, kb2)
    listed = [line.split()[0] for line in cli("list", backend=b)[1].splitlines()]
    code, out, _ = cli("--keyboard", listed[1], "status", backend=b)
    assert code == 0 and "1.5 mm" in out
    code, _, err = cli("--keyboard", "0140-00000000", "status", backend=b)
    assert code == 1 and "not connected" in err


def test_the_simulator_flag():
    out, err = io.StringIO(), io.StringIO()
    assert app.main(["--simulator", "status"], out, err) == 0 and "2.2 mm" in out.getvalue()
    out = io.StringIO()
    assert app.main(["--simulator", "--scenario", "perkey", "status"], out, err) == 0 and "per key" in out.getvalue()


def test_an_unknown_simulator_value(monkeypatch):
    monkeypatch.setenv("REALFORCE_KEYBOARD_SIMULATOR", "typo")
    err = io.StringIO()
    assert app.main(["status"], io.StringIO(), err) == 2 and "typo" in err.getvalue()


def test_the_command_line_as_a_subprocess_without_pillow_or_websocket(tmp_path):
    env = dict(os.environ)
    env.pop("REALFORCE_KEYBOARD_SIMULATOR", None)
    result = subprocess.run(
        [sys.executable, "cli.py", "--simulator", "status"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "2.2 mm" in result.stdout
    probe = (
        "import sys; sys.path.insert(0, 'src'); from realforce_keyboard.adapters.cli import app; "
        "code = app.main(['--simulator', 'status'], sys.stdout, sys.stderr); "
        "assert 'PIL' not in sys.modules and 'websocket' not in sys.modules, 'imported'; sys.exit(code)"
    )
    result = subprocess.run(
        [sys.executable, "-c", probe], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr


def test_a_scenario_without_the_simulator_flag_is_refused():
    err = io.StringIO()
    code = app.main(["--scenario", "perkey", "status"], io.StringIO(), err, backend=bus(SimulatedKeyboard()))
    assert code == 2 and "--simulator" in err.getvalue()
