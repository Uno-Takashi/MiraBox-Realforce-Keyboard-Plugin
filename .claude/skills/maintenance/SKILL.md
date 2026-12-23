---
name: maintenance
description: Periodic maintenance of this repository. Fixes known vulnerabilities first, then updates the Dev Container, the GitHub Actions (pinned to commit SHAs), Python and the uv dependencies, fixes the code when an update breaks it, checks the upstream protocol and SDK sources and REALFORCE CONNECT's release notes for changes, and merges small pull requests once CI is green. Never sends anything to the real keyboard. Asks whether to publish a patch release afterwards. Use when asked for "maintenance", "update the dependencies", "security patches", "upgrade", or when called by bulk-maintenance.
---

# maintenance — security fixes, dependency and toolchain updates

Read [AGENTS.md](../../../AGENTS.md) and the constitution
([.specify/memory/constitution.md](../../../.specify/memory/constitution.md)) first; their rules (the write gate and
the real keyboard, English, tests, images, versions) apply here.

- Working directory `<W>` is `.maintenance/` at the repository root (git-ignored): notes, logs, worktrees.
- `<D>` is today's date (`date +%F`), used in branch names.
- **Ask** only where this file says **ask** (`AskUserQuestion`; when running as a bulk-maintenance subagent,
  stop there and return the question as "waiting for the user"). Decide everything else yourself and explain
  the decision in the pull request.
- Small pull requests, one per section below (§2–§5), Conventional Commits, never push to `main` directly.
  Always branch from a fresh `origin/main` (`git fetch origin` first).
- **Merging**: once every CI check is green, merge with `gh pr merge --merge`. Never merge red or undecided PRs.
- Only use versions published at least a day ago (`exclude-newer = "1 day"` in `pyproject.toml`, Dependabot
  `cooldown`).
- **The real keyboard: never.** Maintenance sends nothing to a real REALFORCE keyboard, not even a read: do not run
  `cli.py` without `--simulator`, do not run the plugin without `REALFORCE_KEYBOARD_SIMULATOR`, do not open a HID
  device from a script, and do not start, stop or reconfigure REALFORCE CONNECT. A container or CI has no keyboard
  anyway; the simulator (`REALFORCE_KEYBOARD_SIMULATOR=1`, `cli.py --simulator`) covers everything maintenance
  needs. A check on the real keyboard is a separate session with the user (`docs/hardware-check.md`), never part
  of maintenance.
- **MiraBox Stream Dock**: do not copy into its plugins folder, quit it or restart it.

## 1. Prepare

1. `git status` must be clean on `main`; `git pull --ff-only`. If not clean, **ask** (do not touch it).
2. `mkdir -p .maintenance`.
3. Record the current state in `<W>/before.md`: `uv --version`, `uv run python --version`, `.python-version`,
   `uv tree --outdated --depth 1`, the feature versions in `.devcontainer/devcontainer-lock.json`, every `uses:`
   line in `.github/workflows/*.yml`, the SDK commit and the protocol references named in
   `THIRD_PARTY_NOTICES.md`, and the REALFORCE CONNECT version `docs/protocol.md` was last checked against.
4. Open pull requests: `gh pr list --state open`. Dependabot PRs are handled in the matching section (merge as
   is when CI is green; if your PR supersedes one, comment "included in #<yours>" and close it). Do not touch PRs
   opened by people.

## 2. Security first (`fix/security-<D>`)

1. Known vulnerabilities in the locked dependencies:
   ```bash
   uv export --frozen --no-hashes --no-emit-project --all-groups --format requirements-txt > .maintenance/req.txt
   uvx pip-audit -r .maintenance/req.txt
   ```
   If pip-audit stops with `PermissionError: <home>, writable by another user`, give it a private cache:
   `mkdir -p -m 700 .maintenance/xdg && XDG_CACHE_HOME=.maintenance/xdg XDG_DATA_HOME=.maintenance/xdg XDG_CONFIG_HOME=.maintenance/xdg uvx pip-audit -r .maintenance/req.txt`
   (and mention the home directory's permissions in the report).
2. GitHub's view: `gh api repos/{owner}/{repo}/dependabot/alerts --jq '.[] | select(.state=="open") | [.security_advisory.severity, .dependency.package.name, .security_advisory.summary] | @tsv'`
   (if the API refuses, note it in the report).
3. Upgrade every package with a fix (`uv lock --upgrade-package <name>`), raise the lower bound in
   `pyproject.toml` when the fixed version needs it, run §4's checks, and merge this PR before anything else.
   A vulnerability without a fix: write it down for the report with what it affects (runtime code shipped in the
   plugin binaries, or only development tools).

## 3. Dev Container and CI (`ci/maintenance-<D>`)

1. **Dev Container features**: update `.devcontainer/devcontainer-lock.json` (use the Dependabot devcontainers PR
   if there is one, else `devcontainer upgrade --workspace-folder .`). A new feature major: read its release
   notes and update `devcontainer.json`. A newer Ubuntu LTS tag of `mcr.microsoft.com/devcontainers/base` is a
   candidate too. The container keeps `REALFORCE_KEYBOARD_SIMULATOR=1` and gets no USB devices.
2. **GitHub Actions** are pinned to commit SHAs with the version in a comment (`tests/test_workflows.py` checks the
   form). For each `uses:`, find the latest release (`gh api repos/<owner>/<action>/releases/latest --jq .tag_name`),
   resolve its commit (follow an annotated tag: `gh api repos/<o>/<a>/git/refs/tags/<tag>`, then `git/tags/<sha>` if
   the object is a tag), and update the SHA and the comment. Read the release notes for renamed inputs. Run
   `uvx --from actionlint-py actionlint .github/workflows/*.yml` and `uvx zizmor --offline .github/workflows`.
3. **Merging**: no CI builds the Dev Container, and a container cannot rebuild itself.
   - Lockfile-only changes, feature minor/patch updates and Actions updates: merge when CI is green (CI runs the
     whole build matrix, so the Actions themselves are exercised).
   - A base image or feature major goes in its own PR, merged only when `devcontainer build --workspace-folder
     <that branch's checkout>` passes on the host. If this session is inside the container, leave the PR open
     and list "rebuild the container to check, then merge" under follow-ups.

## 4. Python dependencies (`chore/deps-python-<D>`)

1. `uv lock --upgrade`, then `uv sync --frozen`. Raise the lower bounds in `pyproject.toml` to the versions you
   tested when a feature of the new version is used.
2. Majors deserve care:
   - **hidapi**: the native backend changes (Windows HID, macOS IOKit). Check that `usage_page`, `usage` and
     `interface_number` are still reported as `domain/gate.py` expects (the simulator mirrors hidapi's
     `enumerate()` / `open()` shape: `tests/adapters/hid`, `tests/adapters/simulator`), that the Windows and macOS
     wheels still vendor no library (CI's `scripts/licenses.py` fails if one appears), and that `main.spec` still
     bundles it (CI's exe smoke test on Windows and macOS).
   - **Pillow**: drawing or the built-in font may change. Run `scripts/make_images.py` and
     `scripts/screenshots.py`; if PNGs change, look at them (before/after) and commit the new ones in this PR.
   - **PyInstaller**: read the changelog for macOS (onefile, console) and hidden-import changes; the Windows
     vendor-software watch (`adapters/vendor/windows_api.py`, ctypes) is loaded only in the frozen binary by
     `scripts/exe_smoke.py`, so wait for CI's Windows leg.
   - **websocket-client**: the MiraBox Stream Dock runtime (`adapters/streamdock/runtime`) and the e2e test.
3. **Python patch version**: `.python-version` pins it (3.12.16), so local builds and every CI leg use the same
   uv-managed interpreter. Move it to the newest 3.12.x uv offers (`uv python list 3.12`) and watch CI's
   `scripts/licenses.py` step on Windows and macOS (a new layout of the interpreter's files shows there); update the
   listings in `tests/data/` from that run if they changed.
4. **Python itself**: when a newer stable Python has been out for three months and hidapi, Pillow and PyInstaller
   support it, update `.python-version`, `requires-python`, ruff's `target-version`, the AGENTS.md/README mentions
   and the CI badge text in one PR.
5. Checks (fix until they all pass; fixing broken code belongs in this PR):
   ```bash
   uv run ruff check . && uv run ruff format --check .
   uv run pytest --cov                       # fails under the threshold in pyproject.toml
   uv run python scripts/make_images.py && uv run python scripts/screenshots.py && git status --short
   uv run python cli.py --simulator status   # the simulator only: never without --simulator
   ```
   The Windows and macOS builds are checked by CI (`build.yml`); wait for both to be green.

## 5. Upstream sources (report, do not adopt blindly)

1. **Protocol references** (read them for facts; `docs/protocol.md` names each command's source):
   - [xxx/rf_rgb](https://github.com/xxx/rf_rgb) (MIT; `lib/rf_rgb/protocol.rb`): list the commits since the last
     review (`gh api "repos/xxx/rf_rgb/commits?since=<date>"`).
   - [st0nie/toprelinux](https://github.com/st0nie/toprelinux) (**no licence**: information only, never copy
     code): the same for its commits.
   New commands, corrected codes or other REALFORCE models: describe them in the report and open an issue. Nothing
   joins the write gate in a maintenance PR: widening the allow-list of devices, commands or values needs a
   constitution amendment, a source in `docs/protocol.md`, simulator support, tests and a check on the real
   keyboard with the user present. Anything that touches factory reset, firmware, the bootloader, lighting or the
   per-key lock map is out of scope.
2. **REALFORCE CONNECT release notes** (Topre's download page for REALFORCE CONNECT): a new version may rename its
   processes or mutexes (the vendor-software watch in `adapters/vendor/` and the constitution list them), change
   the firmware it installs, or change how it talks to the keyboard. Report what changed and open an issue for
   anything that affects the watch or the protocol; do not install REALFORCE CONNECT or update the keyboard's
   firmware.
3. **MiraboxSpace/StreamDock-Plugin-SDK**: commits to `SDPythonSDK/` since the commit named in
   `THIRD_PARTY_NOTICES.md`. Fixes relevant to `adapters/streamdock/runtime` may be ported in a PR (update the
   commit in THIRD_PARTY_NOTICES.md); manifest format changes (new keys, `Software.MinimumVersion`) are noted.

## 6. Final checks

1. On `main` with everything merged: `git pull --ff-only && uv sync --frozen`, then §4's checks.
2. Independent review: give the merged diffs to a `general-purpose` subagent without your conclusions and fix
   what it finds that is real (in a new PR).
3. Run §2's `pip-audit` again; anything high/critical left goes in the report.

## 7. Release (ask)

If the merged changes reach users (a security fix or an update of a dependency shipped in the binaries: hidapi,
Pillow, websocket-client, PyInstaller), **ask** "Publish v<next patch> with these updates?". If yes, follow
[the release skill](../release/SKILL.md) (`/release`) with the patch version already chosen: the version bump PR,
the tag, the release workflow, and the checks of the published files. Put its report line in §8.

## 8. Report

End with this (when called by bulk-maintenance, put its summary first):

```markdown
## maintenance <D>
- Security: fixed <packages / none>; left <package, severity, why / none>
- Merged PRs: #<n> <title> …
- Left open: #<n> <title> — <reason>
- Versions: Python <a> → <b> · uv · hidapi · Pillow · PyInstaller · websocket-client (majors only) · Actions
- Upstream: rf_rgb <new commits / none> · toprelinux <new commits / none> · REALFORCE CONNECT <new version / none> · StreamDock SDK <new commits / none>
- Behaviour changes: <pictures, build output / none>
- Release: <v<x.y.z> published / not released (why)>
- Gates:
  | Check | Result |
  | --- | --- |
  | ruff · pytest --cov | PASS / FAIL |
  | images unchanged (or reviewed) | … |
  | CI build matrix (Windows, macOS) | … |
  | devcontainer build (base image / feature major only) | … / SKIP |
- Real keyboard: nothing sent (maintenance never talks to it)
- Follow-ups for the user: <rebuild the container · hardware session for a new upstream finding · …>
```

## 9. Clean up

- Remove worktrees under `.maintenance/wt/` (`git worktree remove`), and delete merged local branches
  (`git branch -d`).
- Keep `.maintenance/` (the next run compares against `before.md` and the logs). It is git-ignored.
