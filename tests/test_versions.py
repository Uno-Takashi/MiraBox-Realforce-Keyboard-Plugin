"""One version everywhere: pyproject.toml, the plugin's manifest.json and realforce_keyboard._version."""

import json
import tomllib
from pathlib import Path

from realforce_keyboard import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_versions_agree():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    manifest = json.loads((ROOT / "com.unotakashi.realforcekeyboard.sdPlugin" / "manifest.json").read_text("utf-8"))
    assert __version__ == project == manifest["Version"]
