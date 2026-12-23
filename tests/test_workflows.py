"""The GitHub workflows: a release runs the same checks as CI (lint, tests, images) before it publishes, the build
makes the plugin for Windows and macOS only, and every action is pinned to a commit."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
FILES = ("ci.yml", "test.yml", "build.yml", "release.yml", "coverage.yml")


def text(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def job(workflow: str, name: str) -> str:
    """The lines of one job (from `  name:` to the next job)."""
    m = re.search(rf"^  {name}:\n(.*?)(?=^  \S|\Z)", text(workflow), re.M | re.S)
    assert m, f"no job {name} in {workflow}"
    return m.group(1)


def test_the_workflows_are_these():
    assert {p.name for p in WORKFLOWS.iterdir()} == set(FILES)


def test_the_checks_are_one_reusable_workflow():
    t = text("test.yml")
    assert "workflow_call:" in t
    for check in ("uv run ruff check .", "uv run ruff format --check .", "uv run pytest", "scripts/make_images.py"):
        assert check in t, check
    assert "scripts/screenshots.py" in t
    assert "git diff --exit-code -- com.unotakashi.realforcekeyboard.sdPlugin/static/img docs/images" in t


def test_ci_runs_the_checks_and_the_build():
    assert "uses: ./.github/workflows/test.yml" in job("ci.yml", "test")
    assert "coverage-comment: true" in job("ci.yml", "test")
    assert "uses: ./.github/workflows/build.yml" in job("ci.yml", "build")


def test_a_release_publishes_only_after_the_checks_and_the_build():
    assert "uses: ./.github/workflows/test.yml" in job("release.yml", "test")
    assert "tag: ${{ github.ref_name }}" in job("release.yml", "build")
    needs = re.search(r"needs:\s*\[([^\]]*)\]", job("release.yml", "publish"))
    assert needs and {n.strip() for n in needs.group(1).split(",")} == {"test", "build"}


def test_the_build_is_the_plugin_for_windows_and_macos_only():
    """No Linux leg and no command line: nothing under the LGPL (libusb) is ever bundled, no source packages."""
    binaries = job("build.yml", "binaries")
    assert set(re.findall(r"- os: (\S+)", binaries)) == {"windows-latest", "macos-latest"}
    assert set(re.findall(r"platform: (\S+)", binaries)) == {"windows-x86_64", "macos-arm64"}
    for name in FILES:
        for absent in ("cli.spec", "cli_smoke", "sources.py", "src.rpm", "linux-x86_64"):
            assert absent not in text(name), (name, absent)


def test_each_binary_is_tested_built_smoke_tested_and_licensed_in_that_order():
    steps = job("build.yml", "binaries")
    order = [
        steps.index("uv sync --frozen"),
        steps.index("uv run pytest -q -p no:cacheprovider"),
        steps.index("uv run pyinstaller --noconfirm main.spec"),
        steps.index("uv run python scripts/exe_smoke.py"),
        steps.index("scripts/licenses.py"),
        steps.index("actions/upload-artifact@"),
    ]
    assert order == sorted(order)
    assert "if: runner.os" not in steps  # the tests run on both systems before PyInstaller


def test_the_build_writes_and_ships_the_full_licence_texts():
    binaries, package = job("build.yml", "binaries"), job("build.yml", "package")
    assert '--build build/main --out "dist/THIRD_PARTY_LICENSES-$PLATFORM.txt"' in binaries
    assert "dist/THIRD_PARTY_LICENSES-*.txt" in binaries
    assert package.count("--licenses") == 2
    assert "THIRD_PARTY_LICENSES-windows-x86_64.txt" in package and "THIRD_PARTY_LICENSES-macos-arm64.txt" in package


def test_the_plugin_zip_needs_both_binaries_and_the_tag_to_match():
    package = job("build.yml", "package")
    assert "scripts/package.py plugin --win dist/RealforceKeyboard.exe --mac dist/RealforceKeyboard" in package
    assert "--require-all $TAG_ARG" in package
    assert "format('--check-tag {0}', inputs.tag)" in package


def test_the_release_has_checksums_provenance_and_a_file_table():
    package, publish = job("build.yml", "package"), job("release.yml", "publish")
    assert "sha256sum com.unotakashi.realforcekeyboard.sdPlugin.zip > SHA256SUMS.txt" in package
    for path in ("dist/com.unotakashi.realforcekeyboard.sdPlugin.zip", "dist/SHA256SUMS.txt"):
        assert path in package, path
    assert publish.index("actions/attest-build-provenance@") < publish.index("gh release create")
    assert "subject-path: dist/com.unotakashi.realforcekeyboard.sdPlugin.zip" in publish
    assert publish.index("sha256sum -c SHA256SUMS.txt") < publish.index("gh release create")
    assert "`com.unotakashi.realforcekeyboard.sdPlugin.zip`" in publish and "`SHA256SUMS.txt`" in publish
    assert "Unofficial" in publish and "--verify-tag" in publish


def test_every_action_is_pinned_to_a_commit_with_its_version():
    for name in FILES:
        for line in text(name).splitlines():
            m = re.search(r"uses:\s*(\S+)(.*)$", line)
            if not m or m.group(1).startswith("./"):
                continue
            assert re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", m.group(1)), (name, line)
            assert re.fullmatch(r"\s+# v\d+(\.\d+)*", m.group(2)), (name, line)


def test_least_privilege():
    """No workflow grants anything by default; each job asks for what it needs. test.yml is only called, and gets
    the permissions of the calling job (ci.yml's coverage comment, release.yml's read access)."""
    for name in FILES:
        t = text(name)
        if name == "test.yml":
            assert "workflow_call:" in t and "\non:\n  push" not in t and "permissions:" not in t
        else:
            assert re.search(r"^permissions: \{\}$", t, re.M), name
        assert "persist-credentials: false" in t or "actions/checkout@" not in t, name
        assert t.count("actions/checkout@") == t.count("persist-credentials: false"), name
    assert "contents: write" in job("release.yml", "publish") and "id-token: write" in job("release.yml", "publish")
    for workflow, name in (("build.yml", "binaries"), ("build.yml", "package"), ("release.yml", "build")):
        assert "contents: read" in job(workflow, name) and "write" not in job(workflow, name), (workflow, name)


def test_the_coverage_comment_for_forks_never_runs_their_code():
    t = text("coverage.yml")
    assert "workflow_run:" in t and "actions/checkout" not in t and "uv run" not in t
    assert "GITHUB_PR_RUN_ID: ${{ github.event.workflow_run.id }}" in t
