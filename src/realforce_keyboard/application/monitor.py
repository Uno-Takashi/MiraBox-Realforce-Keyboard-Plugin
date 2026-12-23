"""The shared keyboard monitor: one per plugin process, behind every key and knob.

- It polls the keyboard (APC, Key Lock, swap) every `poll_interval` seconds while at least one control is
  subscribed, and asks the vendor-software watch every `watch_interval` seconds and before every batch of requests:
  while REALFORCE CONNECT runs it closes the keyboard, sends and reads nothing, and the view says so.
- All keyboard I/O happens on one worker at a time (started through the task runner), in this order: pending writes,
  a save, a poll. A knob turn is shown at once and written `settle` seconds after the last detent; only the last
  level is written (a turn during a write is written after it). Every write is read back.
- A save happens only on request (the knob press, the save key), only when something is unsaved and at most once
  per SAVE_INTERVAL; a refused press shows "wait" for `wait_time` seconds.
- In per-key APC mode the first detent only arms the knob for `arm_time` seconds; a second detent sets 2.2 mm.
- The keyboard handle stays open between polls (closing it may revert an applied change: research.md); it is
  closed when the vendor software starts, a transfer fails, or `close()` is called.

Everything goes through the ports: the gateway, the vendor watch, the scheduler, the task runner, the clock, the
sleep function and the log. A subscriber that raises is logged and skipped.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace

from ..domain.devices import Discovery
from ..domain.errors import BadAnswer, KeyboardError, NoAnswer, NoKeyboard, NotApplied, Refused, TooSoon
from ..domain.gate import save_verdict
from ..domain.settings import ApcLevel, DeviceInfo, KeyboardState, next_level, step_level
from ..domain.writes import Write, plan_apc, plan_key_lock, plan_swap
from . import use_cases
from .ports import Clock, KeyboardGateway, KeyboardSession, Log, NullLog, Scheduler, TaskRunner, VendorWatch

UNKNOWN = "unknown"  # nothing read yet
CONNECTED = "connected"
NOT_CONNECTED = "not_connected"
VENDOR_APP = "vendor_app"
UNSUPPORTED = "unsupported"  # only other Topre devices are plugged in

# what `save()` did
SAVING = "saving"
NOTHING = "nothing"  # nothing unsaved
WAIT = "wait"  # within SAVE_INTERVAL of the last save
UNAVAILABLE = "unavailable"  # not connected, vendor software open, model unknown or writes blocked

POLL_KEY = "realforce-keyboard:poll"
WATCH_KEY = "realforce-keyboard:watch"

ResultCallback = Callable[[bool], None]


@dataclass(frozen=True)
class View:
    """What every control is drawn from (data-model.md, "View")."""

    connection: str = UNKNOWN
    vendor_app: str | None = None
    keyboards: int = 0
    others: tuple[str, ...] = ()
    info: DeviceInfo | None = None
    state: KeyboardState | None = None
    pending_apc: ApcLevel | None = None
    pending_key_lock: bool | None = None
    pending_swap: bool | None = None
    unsaved: bool = False
    saving: bool = False
    wait: bool = False
    not_applied: bool = False
    armed: bool = False
    blocked: bool = False

    @property
    def connected(self) -> bool:
        return self.connection == CONNECTED

    @property
    def model_known(self) -> bool:
        return self.info is not None and self.info.known

    @property
    def writable(self) -> bool:
        return (
            self.connected
            and self.model_known
            and not self.blocked
            and self.state is not None
            and self.state.apc.known  # an APC code that is neither a level nor per-key mode: no writes
        )

    @property
    def apc_level(self) -> ApcLevel | None:
        """The level to show: the one asked for, else the keyboard's (None in per-key mode or before a read)."""
        if self.pending_apc is not None:
            return self.pending_apc
        return self.state.apc.level if self.state else None

    @property
    def per_key(self) -> bool:
        return self.pending_apc is None and self.state is not None and self.state.apc.per_key

    @property
    def key_lock(self) -> bool | None:
        if self.pending_key_lock is not None:
            return self.pending_key_lock
        return self.state.key_lock if self.state else None

    @property
    def swap(self) -> bool | None:
        if self.pending_swap is not None:
            return self.pending_swap
        return self.state.swap if self.state else None


def start_thread(job: Callable[[], None]) -> None:
    """The default task runner: a daemon thread per job."""
    threading.Thread(target=job, daemon=True).start()


class KeyboardMonitor:
    poll_interval = 5.0
    watch_interval = 2.0
    settle = 0.3
    wait_time = 2.0
    arm_time = 3.0
    vendor_grace = 10.0  # after the info key starts REALFORCE CONNECT: stand down before the watch sees it

    def __init__(
        self,
        gateway: KeyboardGateway,
        watch: VendorWatch,
        run_in_background: TaskRunner = start_thread,
        clock: Clock = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        log: Log | None = None,
    ):
        self.gateway = gateway
        self.watch = watch
        self._run = run_in_background
        self._clock = clock
        self._sleep = sleep
        self._log = log or NullLog()
        self._lock = threading.Lock()
        self._view = View()
        self._subscribers: dict[str, Callable[[View], None]] = {}
        self._scheduler: Scheduler | None = None
        self._session: KeyboardSession | None = None
        self._lost = False  # the keyboard was lost (unplugged, vendor software): its applied settings may be gone
        self._want_apc: ApcLevel | None = None
        self._apc_due = 0.0
        self._want_key_lock: bool | None = None
        self._want_swap: bool | None = None
        self._write_callbacks: list[ResultCallback] = []
        self._write_ok = True
        self._save_wanted = False
        self._save_callbacks: list[ResultCallback] = []
        self._last_save: float | None = None
        self._poll_wanted = False
        self._running = False
        self._wait_until = 0.0
        self._arm_until = 0.0
        self._last_logged: str | None = None
        self._hint: str | None = None
        self._hint_until = 0.0

    # --- the view and its subscribers ---
    def view(self) -> View:
        with self._lock:
            return self._view

    def subscribe(self, key: str, callback: Callable[[View], None], scheduler: Scheduler) -> None:
        """Get every new view; the first subscriber starts the polling and the watch on `scheduler`."""
        with self._lock:
            first = not self._subscribers
            self._subscribers[key] = callback
            view = self._view
            if first:
                self._scheduler = scheduler
        if first:
            scheduler.set_interval(POLL_KEY, self.poll_interval * 1000, self.refresh)
            scheduler.set_interval(WATCH_KEY, self.watch_interval * 1000, self.check)
        self._show(key, callback, view)
        if first or view.connection == UNKNOWN:
            self.refresh()

    def unsubscribe(self, key: str) -> None:
        """The last subscriber stops the polling. The keyboard handle stays open, so the vendor-software watch keeps
        running until it is closed (the plugin must close it when REALFORCE CONNECT starts)."""
        with self._lock:
            had = self._subscribers.pop(key, None) is not None
            scheduler = self._scheduler if had and not self._subscribers else None
        if scheduler is not None:
            scheduler.clear_interval(POLL_KEY)
            self._stop_watch_if_idle()

    def _stop_watch_if_idle(self) -> None:
        """No control visible and nothing open: the watch has nothing left to protect."""
        with self._lock:
            idle = not self._subscribers and self._session is None
            scheduler = self._scheduler if idle else None
            if scheduler is not None:
                self._scheduler = None
        if scheduler is not None:
            scheduler.clear_interval(WATCH_KEY)

    def _show(self, key: str, callback: Callable[[View], None], view: View) -> None:
        try:
            callback(view)
        except Exception as e:  # one control that cannot be drawn must not stop the others or the worker
            try:
                self._log.error(f"showing {key}: {e!r}")
            except Exception:
                pass

    def _publish(self) -> None:
        with self._lock:
            view, callbacks = self._view, list(self._subscribers.items())
        for key, callback in callbacks:
            self._show(key, callback, view)

    def _update(self, **changes) -> None:
        """Change the view and publish it if it changed."""
        with self._lock:
            new = replace(self._view, **changes)
            changed = new != self._view
            self._view = new
        if changed:
            self._publish()

    def _log_once(self, message: str) -> None:
        if message != self._last_logged:  # the keyboard is unplugged for hours: do not log every poll
            self._log.warning(message)
            self._last_logged = message

    # --- requests from the controls ---
    def refresh(self) -> None:
        """Read the keyboard now (the poll timer, a touch above the knob)."""
        with self._lock:
            self._poll_wanted = True
        self._kick()

    def check(self) -> None:
        """The watch timer: expire "wait" and the per-key arming, then let the worker ask the vendor watch."""
        now = self._clock()
        with self._lock:
            v = self._view
            changes = {}
            if v.wait and now >= self._wait_until:
                changes["wait"] = False
            if v.armed and now >= self._arm_until:
                changes["armed"] = False
            if v.connection == VENDOR_APP and self._subscribers:
                self._poll_wanted = True  # read again as soon as it is gone (only for a visible control)
        if changes:
            self._update(**changes)
        self._stop_watch_if_idle()
        self._kick()

    def turn(self, ticks: int, on_result: ResultCallback | None = None) -> bool:
        """Step the APC `ticks` levels (positive: deeper), written `settle` s after the last detent. False when
        nothing can be changed now (no reading, not connected, vendor software, unknown model or APC code)."""
        if ticks == 0:
            return True
        now = self._clock()
        with self._lock:
            v = self._view
            if not v.writable or v.state is None:
                return False
            if self._want_apc is None and v.state.apc.level is None:
                if not v.state.apc.per_key:
                    return False
                if not (v.armed and now < self._arm_until):
                    self._arm_until = now + self.arm_time
                    self._view = replace(v, armed=True)
                    arming = True
                else:
                    arming = False
                target = ApcLevel.MM_2_2
            else:
                arming = False
                base = self._want_apc or v.state.apc.level
                assert base is not None
                target = step_level(base, ticks)
                if target is base:
                    return True  # at an end: nothing to send
            if not arming:
                self._want_apc = target
                self._apc_due = now + self.settle
                if on_result is not None:
                    self._write_callbacks.append(on_result)
                self._view = replace(self._view, pending_apc=target, armed=False, not_applied=False)
        self._publish()
        if not arming:
            self._kick()
        return True

    def set_level(self, level: ApcLevel, on_result: ResultCallback | None = None) -> bool:
        """All keys to `level` at once (a favourite key); nothing is sent when the keyboard already uses it."""
        with self._lock:
            v = self._view
            if not v.writable or v.state is None:
                return False
            if self._want_apc is None and v.state.apc.level is level:
                return True
            self._want_apc = level
            self._apc_due = self._clock()
            if on_result is not None:
                self._write_callbacks.append(on_result)
            self._view = replace(v, pending_apc=level, armed=False, not_applied=False)
        self._publish()
        self._kick()
        return True

    def step_level(self, on_result: ResultCallback | None = None) -> bool:
        """The next level, wrapping from 3.0 to 1.5 mm (a stepping favourite key)."""
        with self._lock:
            level = next_level(self._view.apc_level)
        return self.set_level(level, on_result)

    def _toggle(self, which: str, on_result: ResultCallback | None) -> bool:
        with self._lock:
            v = self._view
            current = v.key_lock if which == "key_lock" else v.swap
            if not v.writable or current is None:
                return False
            value = not current
            if which == "key_lock":
                self._want_key_lock = value
                self._view = replace(v, pending_key_lock=value, not_applied=False)
            else:
                self._want_swap = value
                self._view = replace(v, pending_swap=value, not_applied=False)
            if on_result is not None:
                self._write_callbacks.append(on_result)
        self._publish()
        self._kick()
        return True

    def toggle_key_lock(self, on_result: ResultCallback | None = None) -> bool:
        return self._toggle("key_lock", on_result)

    def toggle_swap(self, on_result: ResultCallback | None = None) -> bool:
        return self._toggle("swap", on_result)

    def save(self, on_result: ResultCallback | None = None) -> str:
        """Save the applied settings to the keyboard: SAVING, NOTHING, WAIT or UNAVAILABLE."""
        now = self._clock()
        with self._lock:
            v = self._view
            if not v.writable or self._session is None:
                return UNAVAILABLE
            if self._save_wanted or v.saving:
                return SAVING
            if not v.unsaved and not self._has_wants():
                return NOTHING
            if save_verdict(now, self._last_save):
                self._wait_until = now + self.wait_time
                self._view = replace(v, wait=True)
                result = WAIT
            else:
                self._save_wanted = True
                if on_result is not None:
                    self._save_callbacks.append(on_result)
                self._view = replace(v, saving=True, wait=False)
                result = SAVING
        self._publish()
        if result == SAVING:
            self._kick()
        return result

    def vendor_launched(self, name: str) -> None:
        """The info key started the vendor software: stand down at once, and for `vendor_grace` seconds even if the
        watch does not see it yet (after that the watch decides)."""
        with self._lock:
            self._hint = name
            self._hint_until = self._clock() + self.vendor_grace
        self._kick()

    def _vendor_running(self) -> str | None:
        found = self.watch.running()
        if found:
            return found
        with self._lock:
            return self._hint if self._clock() < self._hint_until else None

    def close(self) -> None:
        """Close the keyboard (the plugin stops)."""
        with self._lock:
            session, self._session = self._session, None
        if session is not None:
            session.close()

    # --- the worker ---
    def _has_wants(self) -> bool:
        return self._want_apc is not None or self._want_key_lock is not None or self._want_swap is not None

    def _kick(self) -> None:
        with self._lock:
            if self._running:
                return
            self._running = True
        self._run(self._work)

    def _next(self) -> tuple[str, float]:
        """The worker's next step (under the lock): ("write" | "save" | "poll" | "sleep" | "", seconds)."""
        now = self._clock()
        if self._want_key_lock is not None or self._want_swap is not None:
            return "write", 0.0
        if self._want_apc is not None:
            if now >= self._apc_due or self._save_wanted:
                return "write", 0.0
            if not self._poll_wanted:
                return "sleep", self._apc_due - now
        if self._save_wanted:
            return "save", 0.0
        if self._poll_wanted:
            return "poll", 0.0
        return "", 0.0

    def _work(self) -> None:
        try:
            while True:
                vendor = self._vendor_running()
                if vendor:
                    self._stand_down(vendor)
                    with self._lock:
                        self._running = False
                    return
                with self._lock:
                    if self._view.connection == VENDOR_APP and self._subscribers:
                        self._poll_wanted = True
                    step, seconds = self._next()
                    if not step:
                        self._running = False
                        return
                if step == "sleep":
                    self._sleep(seconds)
                elif step == "write":
                    self._do_write()
                elif step == "save":
                    self._do_save()
                else:
                    self._do_poll()
        except Exception as e:  # a bug must not leave the worker marked as running
            with self._lock:
                self._running = False
            self._log.error(f"keyboard worker: {e!r}")

    def _drop_requests(self) -> tuple[list[ResultCallback], list[ResultCallback]]:
        """Forget every pending change and save (under the lock); returns their callbacks."""
        self._want_apc = self._want_key_lock = self._want_swap = None
        self._save_wanted = False
        writes, self._write_callbacks = self._write_callbacks, []
        saves, self._save_callbacks = self._save_callbacks, []
        self._write_ok = True
        return writes, saves

    def _finish(self, callbacks: list[ResultCallback], ok: bool) -> None:
        for callback in callbacks:
            try:
                callback(ok)
            except Exception as e:
                self._log.error(f"after a change: {e!r}")

    def _close_session(self) -> None:
        with self._lock:
            session, self._session = self._session, None
        if session is not None:
            try:
                session.close()
            except Exception:
                pass

    def _stand_down(self, vendor: str) -> None:
        """The vendor software runs: close the keyboard and send nothing until it quits."""
        if self._view.connection != VENDOR_APP:
            self._log.info(f"{vendor} is running: the plugin stands down")
        self._close_session()
        with self._lock:
            self._lost = True
            self._poll_wanted = False
            writes, saves = self._drop_requests()
            self._view = replace(
                self._view,
                connection=VENDOR_APP,
                vendor_app=vendor,
                pending_apc=None,
                pending_key_lock=None,
                pending_swap=None,
                saving=False,
                armed=False,
            )
        self._publish()
        self._finish(writes + saves, False)
        self._stop_watch_if_idle()

    def _lose(self, error: Exception) -> None:
        """The keyboard is gone (unplugged, refused): close it and show the last values dimmed."""
        self._log_once(f"keyboard not connected: {error}")
        self._close_session()
        with self._lock:
            self._lost = True
            writes, saves = self._drop_requests()
            self._view = replace(
                self._view,
                connection=NOT_CONNECTED,
                pending_apc=None,
                pending_key_lock=None,
                pending_swap=None,
                saving=False,
                armed=False,
            )
        self._publish()
        self._finish(writes + saves, False)
        self._stop_watch_if_idle()

    def _connect(self) -> KeyboardSession | None:
        with self._lock:
            if self._session is not None:
                return self._session
        try:
            found: Discovery = self.gateway.discover()
        except NoKeyboard as e:
            self._lose(e)
            return None
        if not found.keyboards:
            self._log_once("no REALFORCE R2A / R2SA 112JP found")
            with self._lock:
                self._lost = True
            self._update(connection=UNSUPPORTED if found.others else NOT_CONNECTED, keyboards=0, others=found.others)
            return None
        try:
            session = self.gateway.connect(found.keyboards[0])
        except NoKeyboard as e:
            self._lose(e)
            return None
        except KeyboardError as e:  # the device info could not be read
            self._log_once(f"cannot read the keyboard's device info: {e}")
            self._update(connection=NOT_CONNECTED, keyboards=len(found.keyboards), others=found.others)
            return None
        with self._lock:  # the check and the assignment together: a control leaving in between would leave the
            orphan = not self._subscribers  # handle open with no watch (constitution Principle I)
            if not orphan:
                self._session = session
                unsaved = self._view.unsaved and not self._lost
                self._lost = False
                self._view = replace(
                    self._view,
                    info=session.info,
                    keyboards=len(found.keyboards),
                    others=found.others,
                    vendor_app=None,
                    unsaved=unsaved,
                )
        if orphan:  # the last control left while the keyboard was being opened: keep nothing open unwatched
            session.close()
            self._stop_watch_if_idle()
            return None
        self._log.info(f"connected: {found.keyboards[0].name}, model {session.info.model_code}")
        self._last_logged = None
        return session

    def _do_poll(self) -> None:
        with self._lock:
            self._poll_wanted = False
            visible = bool(self._subscribers)
        if not visible:  # FR-014: the keyboard is not read while no control is visible
            return
        session = self._connect()
        if session is None:
            return
        try:
            state = session.read_state()
        except NoKeyboard as e:
            self._lose(e)
            return
        except (BadAnswer, NoAnswer) as e:  # unexpected: keep the last values, stop writing until a good read
            self._log_once(f"keyboard read: {e}")
            self._update(connection=CONNECTED, blocked=True)
            return
        self._update(connection=CONNECTED, state=state, blocked=False)

    def _do_write(self) -> None:
        with self._lock:
            v = self._view
            session = self._session
            if not v.writable or session is None or v.state is None:
                writes, saves = self._drop_requests()
                self._view = replace(v, pending_apc=None, pending_key_lock=None, pending_swap=None, saving=False)
                dropped = True
            else:
                dropped = False
                plan: Write | None
                if self._want_key_lock is not None:
                    which, value = "key_lock", self._want_key_lock
                    plan = plan_key_lock(v.state, value)
                elif self._want_swap is not None:
                    which, value = "swap", self._want_swap
                    plan = plan_swap(v.state, value)
                else:
                    which, value = "apc", self._want_apc
                    plan = plan_apc(v.state, value)
        if dropped:
            self._publish()
            self._finish(writes + saves, False)
            return
        state: KeyboardState | None = None
        ok, blocked = True, False
        try:
            state = use_cases.apply(session, plan)
        except NotApplied as e:
            self._log.warning(str(e))
            state, ok = e.state, False
        except NoKeyboard as e:
            self._lose(e)
            return
        except (BadAnswer, NoAnswer) as e:
            self._log.warning(f"{plan.what if plan else which}: {e}")
            ok, blocked = False, True
        except Refused as e:
            self._log.warning(f"{plan.what if plan else which}: refused by the write gate: {e}")
            ok = False
        dropped_saves: list[ResultCallback] = []
        save_dropped = False
        with self._lock:
            if not ok and self._save_wanted:  # do not save next to a change that failed
                self._save_wanted = False
                save_dropped = True
                dropped_saves, self._save_callbacks = self._save_callbacks, []
            if which == "key_lock" and self._want_key_lock == value:
                self._want_key_lock = None
            elif which == "swap" and self._want_swap == value:
                self._want_swap = None
            elif which == "apc" and self._want_apc is value:
                self._want_apc = None
            self._write_ok = self._write_ok and ok
            callbacks: list[ResultCallback] = []
            result = self._write_ok
            if not self._has_wants():
                callbacks, self._write_callbacks = self._write_callbacks, []
                self._write_ok = True
            v = self._view
            self._view = replace(
                v,
                state=state or v.state,
                pending_apc=self._want_apc,
                pending_key_lock=self._want_key_lock,
                pending_swap=self._want_swap,
                unsaved=v.unsaved or (ok and plan is not None),
                not_applied=not ok,
                blocked=v.blocked or blocked,
                saving=v.saving and not save_dropped,
            )
        self._publish()
        self._finish(callbacks, result)
        self._finish(dropped_saves, False)

    def _do_save(self) -> None:
        now = self._clock()
        with self._lock:
            self._save_wanted = False
            session = self._session
            callbacks, self._save_callbacks = self._save_callbacks, []
            v = self._view
            refused = session is None or not v.writable  # a write failed, or the keyboard went, since the press
            wait = not refused and save_verdict(now, self._last_save) is not None
            if refused or wait:
                if wait:
                    self._wait_until = now + self.wait_time
                self._view = replace(v, saving=False, wait=v.wait or wait)
            else:
                self._last_save = now  # the time 0x04 is sent, not the time it was asked for
        if refused or wait or session is None:
            self._publish()
            self._finish(callbacks, False)
            return
        ok = False
        too_soon = False
        blocked = False
        try:
            session.save()
            ok = True
        except NoKeyboard as e:
            self._lose(e)
            self._finish(callbacks, False)
            return
        except TooSoon as e:  # the process-wide limit (another save from this machine)
            self._log.warning(f"save: {e}")
            too_soon = True
        except (BadAnswer, NoAnswer) as e:  # unexpected: stop changing the keyboard until it is read again
            self._log.warning(f"save: {e}")
            blocked = True
        except KeyboardError as e:
            self._log.warning(f"save: {e}")
        except Exception as e:  # a bug must not leave "SAVING..." on the controls or the callbacks waiting
            self._log.error(f"save: {e!r}")
        with self._lock:
            v = self._view
            if too_soon:
                self._wait_until = self._clock() + self.wait_time
            self._view = replace(
                v,
                saving=False,
                unsaved=v.unsaved and not ok,
                wait=v.wait or too_soon,
                blocked=v.blocked or blocked,
                not_applied=blocked or (v.not_applied and not ok),  # "NOT APPLIED" until a save succeeds
            )
        if ok:
            self._log.info("saved to the keyboard")
        self._publish()
        self._finish(callbacks, ok)
