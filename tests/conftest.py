"""Every test gets its own last-save state: the process-wide save limit (adapters/hid/transport.save_guard) and the
file that shares it between the plugin and the command line."""

import pytest

from realforce_keyboard.adapters.hid import transport


@pytest.fixture(autouse=True)
def save_state(tmp_path, monkeypatch):
    monkeypatch.setenv(transport.STATE_DIR_ENV, str(tmp_path / "state"))
    transport.save_guard.forget()
    yield
    transport.save_guard.forget()
