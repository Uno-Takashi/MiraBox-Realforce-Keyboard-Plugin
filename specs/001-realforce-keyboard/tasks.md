---

description: "Task list for the REALFORCE keyboard controls (001)"
---

# Tasks: REALFORCE keyboard controls for MiraBox Stream Dock

**Input**: `specs/001-realforce-keyboard/` (spec.md, plan.md, research.md, data-model.md, contracts/, design.md)

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/streamdock.md, contracts/realforce-hid.md

**Tests**: required (constitution Principle III, FR-018): every phase lists its tests first; they fail before the
code they cover exists.

**Organization**: by user story (spec priorities P1 to P6) after the shared setup and the foundation. The skill
step to follow is named in brackets (for example [step 8]).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: the user story (US1 to US6)
- Paths are relative to the repository root; the package is `src/realforce_keyboard/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: the repository, the plugin folder and the tool chain [step 6]

- [x] T001 Create `pyproject.toml` (Python 3.12, hidapi, websocket-client, Pillow; dev: pytest, pytest-cov, ruff, websockets, pyinstaller; `exclude-newer = "1 day"`, coverage at least 90 %, ruff line length 120), run `uv lock` and `uv sync`; extend `.gitignore`
- [x] T002 [P] Create the package skeleton `src/realforce_keyboard/{domain,application,adapters}/__init__.py`, `src/realforce_keyboard/_version.py` and the entry points `main.py`, `cli.py`
- [x] T003 [P] Create `com.unotakashi.realforcekeyboard.sdPlugin/manifest.json` (six actions, `RealforceKeyboard.exe` / `RealforceKeyboard`) and `propertyInspector/{knob,key,apckey}.html`, `pi.js`, `pi.css`
- [x] T004 [P] Write `tests/test_versions.py` (pyproject, manifest and `_version.py` agree) and `tests/test_architecture.py` (the dependency rule; domain and application import no hid, PIL, websocket or ctypes; no module imports a network library: FR-017)
- [x] T005 [P] Create `THIRD_PARTY_NOTICES.md` (MiraboxSpace SDK, MIT) and `main.spec` (PyInstaller, hidden imports `hid`, the vendor adapters, `PIL.ImageFont`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: the protocol, the write gate, the simulator, the HID adapter, the vendor watch, the monitor and the
Stream Dock runtime that every user story uses [steps 7, 8, 13]

### Tests for the foundation

- [x] T006 [P] Write `tests/domain/test_protocol.py` (request frames, answer parsing, other prefixes skipped)
- [x] T007 [P] Write `tests/domain/test_gate.py` (open rule; every allowed frame passes; every never-sent command, unknown code, other prefix, flag, length, padding, size and value is refused; writes refused for an unknown model; the save interval)
- [x] T008 [P] Write `tests/domain/test_settings_and_writes.py` (APC codes and levels, per-key and unknown codes, device info decoding, known model codes, step and wrap, write plans and their checks)
- [x] T009 [P] Write `tests/adapters/simulator/test_simulator.py` (the simulated keyboard answers the allowed frames, keeps applied and saved values, reverts on unplug, raises on any refused frame, enumerate opens nothing)
- [x] T010 [P] Write `tests/adapters/hid/test_transport.py` and `tests/adapters/hid/test_gateway.py` (gate on every frame, drain, skip foreign answers, timeouts and retries, refused status, OSError -> not connected, discovery opens nothing, the handle kept open, model check before writes)
- [x] T011 [P] Write `tests/adapters/vendor/test_vendor.py` (Windows watch with a fake API: processes and mutexes found or not; other systems never running; the launcher)
- [x] T012 [P] Write `tests/application/fakes.py`, `tests/application/test_use_cases.py` and `tests/application/test_monitor.py` (read, change with read-back, not applied, save limit, polling only while subscribed, vendor stand-down and resume, unplug and replug, coalesced knob turns with settle, per-key arming, unsaved marker, publishing)
- [x] T013 [P] Write `tests/adapters/streamdock/test_runtime.py` (registration, dispatch, unknown actions, failing handlers)

### Implementation for the foundation

- [x] T014 [P] Implement `src/realforce_keyboard/domain/protocol.py`, `models.py`, `settings.py`, `errors.py`, `devices.py`
- [x] T015 Implement `src/realforce_keyboard/domain/gate.py` and `domain/writes.py` (after T014)
- [x] T016 Implement the simulator `src/realforce_keyboard/adapters/simulator/{keyboard.py,scenarios.py,__init__.py}` (after T015)
- [x] T017 Implement `src/realforce_keyboard/adapters/hid/transport.py` and `gateway.py` [step 8] (after T015)
- [x] T018 [P] Implement `src/realforce_keyboard/adapters/vendor/{__init__.py,windows.py,windows_api.py,launcher.py}`
- [x] T019 Implement `src/realforce_keyboard/application/{ports.py,use_cases.py,monitor.py,keyboard.py}` (after T015)
- [x] T020 [P] Port the Stream Dock runtime `src/realforce_keyboard/adapters/streamdock/runtime/{plugin.py,action.py,logger.py,timer.py}` from the MiraboxSpace SDK as in the user's plugins [step 7]
- [x] T021 Implement the composition roots `src/realforce_keyboard/library.py`, `__init__.py`, `main.py` (simulator choice through `REALFORCE_KEYBOARD_SIMULATOR`, refusing an unknown value) and `tests/test_composition.py`

**Checkpoint**: `uv run pytest` passes for the domain, the simulator, the HID adapter, the vendor watch, the
monitor and the runtime.

---

## Phase 3: User Story 1 - Change the actuation point with the knob (Priority: P1) MVP

**Goal**: the APC knob shows the level in layout B, turns change it, a press saves.

**Independent Test**: the plugin between a fake Stream Dock and the simulator; turn and press the knob.

### Tests for User Story 1

- [x] T022 [P] [US1] Write `tests/adapters/render/test_pictures.py` (knob layout B in every state of `design/round-2/states.json` and both themes; 176x112; deterministic; long values fit)
- [x] T023 [P] [US1] Write `tests/adapters/streamdock/test_presenter.py` (view -> knob picture for every state, including wait and armed)
- [x] T024 [P] [US1] Write the knob cases of `tests/adapters/streamdock/test_actions.py` (turn, clamp, press saves, wait, touch re-reads, not connected alert, identical pictures not resent)

### Implementation for User Story 1

- [x] T025 [US1] Implement `src/realforce_keyboard/adapters/render/{__init__.py,pictures.py,themes.py}` (knob layout B, mono and level) [step 12]
- [x] T026 [US1] Implement `src/realforce_keyboard/adapters/streamdock/presenter.py` and `actions/{__init__.py,base.py,knob.py}` [step 10]
- [x] T027 [US1] Wire the knob into `propertyInspector/knob.html` (theme) [step 11]

**Checkpoint**: the knob works end to end on the simulator.

---

## Phase 4: User Story 2 - Toggle the Key Lock with a key (Priority: P2)

**Goal**: the Key Lock key shows and switches the Key Lock (key layout A).

**Independent Test**: place the key against the simulator; press it twice.

### Tests for User Story 2

- [x] T028 [P] [US2] Write `tests/adapters/render/test_icons.py` (every icon of the rounded family draws at 72 and 144 px in white and in the level colours; deterministic) and the key-face cases of `tests/adapters/render/test_pictures.py`
- [x] T029 [P] [US2] Write the Key Lock cases of `tests/adapters/streamdock/test_actions.py`

### Implementation for User Story 2

- [x] T030 [US2] Implement `src/realforce_keyboard/adapters/render/icons.py` (the rounded icons, same geometry as `design/scripts/gen-icons.mjs`) and the key face (layout A) in `pictures.py` [step 12]
- [x] T031 [US2] Implement `KeyLockKey` in `src/realforce_keyboard/adapters/streamdock/actions/keys.py` and `propertyInspector/key.html` [steps 9, 11]

---

## Phase 5: User Story 3 - Favourite actuation points on keys (Priority: P3)

**Goal**: one key per level (or a stepping key), active when the keyboard uses its level.

**Independent Test**: two keys (1.5, 2.2) against the simulator; press each.

- [x] T032 [P] [US3] Write the favourite-key cases of `tests/adapters/streamdock/test_actions.py` (apply, nothing when already there, step wraps, active look follows the knob)
- [x] T033 [US3] Implement `ApcKey` in `src/realforce_keyboard/adapters/streamdock/actions/keys.py` and `propertyInspector/apckey.html` [steps 9, 11]

---

## Phase 6: User Story 4 - Swap Caps Lock and Ctrl with a key (Priority: P4)

**Goal**: the swap key shows and switches the swap.

**Independent Test**: place the key against the simulator; press it.

- [x] T034 [P] [US4] Write the swap-key cases of `tests/adapters/streamdock/test_actions.py`
- [x] T035 [US4] Implement `SwapKey` in `src/realforce_keyboard/adapters/streamdock/actions/keys.py` [step 9]

---

## Phase 7: User Story 5 - Keyboard status and device info (Priority: P5)

**Goal**: the info key shows the model code and the state; a press starts REALFORCE CONNECT; every control stands
down while it runs.

**Independent Test**: the simulator with the vendor software simulated as running, then not.

- [x] T036 [P] [US5] Write the info-key cases of `tests/adapters/streamdock/test_actions.py` (model, more than one keyboard, unsupported model, vendor app, press starts the launcher)
- [x] T037 [US5] Implement `InfoKey` in `src/realforce_keyboard/adapters/streamdock/actions/keys.py` [step 9]

---

## Phase 8: User Story 6 - Save to keyboard with a key (Priority: P6)

**Goal**: the save key saves the applied settings, with the shared 10-second limit and the unsaved marker.

**Independent Test**: Key Lock key then save key against the simulator; exactly one save.

- [x] T038 [P] [US6] Write the save-key cases of `tests/adapters/streamdock/test_actions.py` (saves once, nothing when nothing is unsaved, wait within 10 s of a knob save)
- [x] T039 [US6] Implement `SaveKey` in `src/realforce_keyboard/adapters/streamdock/actions/keys.py` [step 9]

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: the command line, images, end-to-end test, packaging, CI, documents [steps 12 to 17]

- [x] T040 [P] Write `tests/adapters/cli/test_cli.py`, then implement `src/realforce_keyboard/adapters/cli/app.py` (`list`, `info`, `status`, `set apc|keylock|swap`, `save`; `--simulator`; no Pillow or websocket imports)
- [x] T041 [P] Write `scripts/make_images.py` (static images from `adapters/render`) and `scripts/screenshots.py` (`docs/images/`), generate and commit the images [step 12]
- [x] T042 Write `tests/e2e/test_e2e.py` (the plugin process between a fake Stream Dock and the simulator: every action, turn, press, save, vendor app) [step 13]
- [x] T043 Run `node <skill>/scripts/check-plugin.mjs com.unotakashi.realforcekeyboard.sdPlugin` and fix every error [step 6]
- [x] T044 [P] Packaging and CI as in the user's plugins: `scripts/licenses.py`, `scripts/package.py`, `scripts/exe_smoke.py`, `packaging/licenses/`, `.github/workflows/{ci,test,build,release,coverage}.yml` (actions pinned to commit SHAs, build provenance), `.github/dependabot.yml`, issue and pull request templates, and `tests/test_{workflows,packaging,licenses}.py` [steps 14, 15]
- [x] T045 [P] `.devcontainer/` (simulator only, no USB) and `.claude/skills/{maintenance,release}/SKILL.md`
- [x] T046 [P] Documents: `README.md` (badges, unofficial notice), `AGENTS.md` + `CLAUDE.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `docs/protocol.md` (every command with its source), `docs/development.md`, `docs/hardware-check.md` (the ordered hardware session), `docs/testing-macos.md` [step 17]
- [x] T047 Coverage at least 90 % (branch), ruff clean, all tests pass [step 13]
- [ ] T048 Package and install the plugin on the user's Stream Dock (needs the user's consent) [step 14]
- [ ] T049 Release (only when the user asks) [step 15]
- [ ] T050 The hardware session with the user (`docs/hardware-check.md`), then debug on the device [step 16]
- [x] T051 Bring the Spec Kit documents up to date and run `speckit-converge` (by hand) [step 17]

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) first; Foundational (Phase 2) depends on it and blocks every user story.
- User stories (Phases 3 to 8) follow in priority order; US2 to US6 reuse US1's renderer and action base, so they
  start after T025 and T026.
- Polish (Phase 9) after the user stories; T048 to T050 need the user.

### Within Each Phase

- Tests first (they fail), then the implementation; domain before application before adapters.
- T015 needs T014; T016, T017 and T019 need T015; T021 needs T016 to T020.

### Parallel Opportunities

- T002 to T005; the foundation tests T006 to T013; T014, T018 and T020; T044 to T046 (packaging, CI and
  documents can be written by a separate agent once the names are fixed).

## Implementation Strategy

MVP: Phases 1 to 3 (the APC knob on the simulator). Then US2 to US6, each tested on its own, then Phase 9. Nothing
is sent to the real keyboard in any of these phases; T050 is the first time, with the user present.

---

## Phase 10: Convergence

- [x] T052 CRITICAL: keep the vendor-software watch running while the keyboard handle is open, even when no control is visible, so the plugin closes the keyboard when REALFORCE CONNECT starts; stop the watch once the handle is closed, and never poll without a visible control, in `src/realforce_keyboard/application/monitor.py` with tests in `tests/application/test_monitor.py`, per Constitution I and FR-010, FR-014 (contradicts)

---

## Phase 11: Review fixes (PR #1, independent review)

- [x] T053 Drop a pending save when the write before it fails, refuse a save that is no longer writable, and record the save time when `0x04` is sent, in `src/realforce_keyboard/application/monitor.py` (review 1)
- [x] T054 Check and record every save at the transport choke point, process-wide and shared with the command line through a file, before the frame is sent, in `src/realforce_keyboard/adapters/hid/transport.py` and `adapters/cli/app.py` (review 2)
- [x] T055 Block every write and save while the APC code is neither a level nor per-key mode, in `application/monitor.py` (`View.writable`) and `application/keyboard.py` (review 3)
- [x] T056 Close a keyboard opened while no control is subscribed and never poll without one, in `application/monitor.py` (review 4)
- [x] T057 Require interface 2 (or -1) with the vendor usage, and re-enumerate before opening, in `domain/gate.py` and `adapters/hid/gateway.py` (review 5)
- [x] T058 Accept only scenario names with `--simulator`, in `adapters/cli/app.py` (review 6)
- [x] T059 Stand down at once after the info key starts REALFORCE CONNECT (10 s grace), in `application/monitor.py` and `adapters/streamdock/actions/keys.py` (review 7)
- [x] T060 Treat an unreadable process list as running and an access-denied mutex as existing, in `adapters/vendor/windows.py` and `windows_api.py` (review 8)
- [x] T061 Decode the model code up to the first control byte and treat an undecodable answer as an unknown model, in `domain/settings.py` (review 9)
- [x] T062 Add `--self-test` to the plugin binary (loads hid, Pillow, websocket-client and the Windows watch; touches no device) and run it in `scripts/exe_smoke.py` (review 10)
- [x] T063 Pin `hidapi==0.16.0` in `docs/hardware-check.md` and `docs/development.md` (review 11)
- [x] T064 Correct the padding source in `docs/protocol.md` and the device-info timing in `README.md` (review 12)

## Phase 12: Re-review fixes (PR #1)

- [x] T065 Check for a remaining control and store the session in one locked step, logging afterwards, in `src/realforce_keyboard/application/monitor.py` (re-review 1)
- [x] T066 Make the save guard fail closed (unreadable record, no time in it, write failure), clamp a future record to now, and keep the record in a per-user folder, in `adapters/hid/transport.py` (re-review 2)
- [x] T067 Clear "saving" with a boolean when a save is dropped after a failed write, in `application/monitor.py` (re-review 3)
- [x] T068 Block writes after a refused or unanswered save, in `application/monitor.py` (re-review 4)
- [x] T069 Refuse `--scenario` without `--simulator`, in `adapters/cli/app.py` (re-review 5)
- [x] T070 Correct `application/keyboard.py`, `contracts/realforce-hid.md` and `docs/protocol.md` on the save guard and the model codes (re-review 6)

## Phase 13: Third-review fixes (PR #1)

- [x] T071 Patch `Path.home` instead of HOME in the per-user folder test, so it passes on Windows (USERPROFILE), in `tests/adapters/hid/test_transport.py` (third review 1)
- [x] T072 Restart the save interval from now once when the record is from the future (write now, then TooSoon), in `src/realforce_keyboard/adapters/hid/transport.py` (third review 2)
- [x] T073 Write the save record atomically under a lock file, and count a damaged record from its modification time, in `adapters/hid/transport.py` (third review 3)
- [x] T074 Show "NOT APPLIED" after a refused or unanswered save, in `application/monitor.py`, with the state in `data-model.md` and the HID contract (third review 4)

## Phase 14: Fourth-review fixes (PR #1)

- [x] T075 Treat a save record that is not UTF-8 as damaged, and clear "saving" (callbacks False) on any unexpected error while saving, in `adapters/hid/transport.py` and `application/monitor.py` (fourth review 1)
- [x] T076 Clear "NOT APPLIED" with a successful save, in `application/monitor.py` and `data-model.md` (fourth review 2)
- [x] T077 Drop "or holds no time" from the HID contract's refusal rule (fourth review 3)
- [x] T078 Test a record that cannot be replaced (Refused, old record kept, no temporary file, nothing sent) instead of the always-passing atomic-write test (fourth review 4)
- [x] T079 Take the POSIX lock without blocking, retrying for 10 s, then refuse, in `adapters/hid/transport.py` (fourth review 5)

