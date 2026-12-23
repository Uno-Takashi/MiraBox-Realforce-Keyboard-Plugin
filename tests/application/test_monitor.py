"""The shared keyboard monitor: polling, the vendor stand-down, the writer, the save limit and the view."""

import pytest

from realforce_keyboard.application.monitor import (
    CONNECTED,
    NOT_CONNECTED,
    NOTHING,
    SAVING,
    UNAVAILABLE,
    UNKNOWN,
    UNSUPPORTED,
    VENDOR_APP,
    WAIT,
    KeyboardMonitor,
    View,
)
from realforce_keyboard.domain.errors import BadAnswer, NoAnswer, NoKeyboard, Refused
from realforce_keyboard.domain.settings import Apc, ApcLevel, DeviceInfo, KeyboardState

from .fakes import FakeClock, FakeGateway, FakeKeyboard, FakeScheduler, FakeWatch, Log, ManualRunner


class Rig:
    def __init__(self, *keyboards: FakeKeyboard, watch: str | None = None, others: tuple[str, ...] = ()):
        self.kb = keyboards[0] if keyboards else None
        self.gateway = FakeGateway(*keyboards, others=others)
        self.watch = FakeWatch(watch)
        self.runner = ManualRunner()
        self.clock = FakeClock()
        self.log = Log()
        self.monitor = KeyboardMonitor(
            self.gateway,
            self.watch,
            run_in_background=self.runner,
            clock=self.clock,
            sleep=self.clock.sleep,
            log=self.log,
        )
        self.scheduler = FakeScheduler()
        self.views: list[View] = []

    def start(self, key: str = "k") -> "Rig":
        self.monitor.subscribe(key, self.views.append, self.scheduler)
        self.runner.run_all()
        return self

    @property
    def view(self) -> View:
        return self.monitor.view()


def connected(**kwargs) -> Rig:
    return Rig(FakeKeyboard(**kwargs)).start()


def test_the_first_subscriber_starts_polling_and_reads_the_keyboard():
    rig = Rig(FakeKeyboard(apc=2, key_lock=True))
    assert rig.monitor.view().connection == UNKNOWN
    rig.start()
    v = rig.view
    assert v.connection == CONNECTED and v.info.model_code == "AGAZ07" and v.keyboards == 1
    assert v.apc_level is ApcLevel.MM_3_0 and v.key_lock is True and v.swap is False
    assert v.writable and v.model_known
    assert sorted(rig.scheduler.intervals) == ["realforce-keyboard:poll", "realforce-keyboard:watch"]
    assert rig.scheduler.intervals["realforce-keyboard:poll"][0] == 5000
    assert rig.scheduler.intervals["realforce-keyboard:watch"][0] == 2000
    assert rig.views[0].connection == UNKNOWN and rig.views[-1].connection == CONNECTED


def test_the_last_subscriber_stops_polling_but_keeps_the_handle():
    rig = connected()
    rig.monitor.subscribe("k2", lambda v: None, rig.scheduler)
    rig.monitor.unsubscribe("k")
    assert rig.scheduler.intervals
    rig.monitor.unsubscribe("k2")
    rig.monitor.unsubscribe("nobody")
    assert list(rig.scheduler.intervals) == ["realforce-keyboard:watch"]  # the handle is open: keep watching
    assert not rig.gateway.sessions[0].closed
    rig.monitor.close()
    assert rig.gateway.sessions[0].closed


def test_a_poll_picks_up_changes_made_on_the_keyboard():
    rig = connected()
    rig.kb.key_lock = True
    rig.scheduler.fire("poll")
    rig.runner.run_all()
    assert rig.view.key_lock is True
    assert len(rig.gateway.sessions) == 1  # the same handle


def test_a_second_subscriber_gets_the_current_view_at_once():
    rig = connected()
    seen = []
    rig.monitor.subscribe("k2", seen.append, rig.scheduler)
    assert seen[0].connection == CONNECTED


def test_a_failing_subscriber_is_logged_and_skipped():
    rig = Rig(FakeKeyboard())

    def broken(view):
        raise RuntimeError("cannot draw")

    rig.monitor.subscribe("bad", broken, rig.scheduler)
    rig.monitor.subscribe("good", rig.views.append, rig.scheduler)
    rig.runner.run_all()
    assert rig.views[-1].connection == CONNECTED
    assert any("cannot draw" in m for _, m in rig.log.lines)


def test_no_keyboard():
    rig = Rig().start()
    assert rig.view.connection == NOT_CONNECTED and rig.view.state is None and not rig.view.writable


def test_only_other_topre_devices():
    rig = Rig(others=("REALFORCE 108US",)).start()
    assert rig.view.connection == UNSUPPORTED and rig.view.others == ("REALFORCE 108US",)


def test_more_than_one_keyboard():
    rig = Rig(FakeKeyboard(), FakeKeyboard(apc=0)).start()
    assert rig.view.keyboards == 2 and rig.view.apc_level is ApcLevel.MM_2_2


def test_an_unknown_model_reads_but_does_not_write():
    rig = Rig(FakeKeyboard(info=DeviceInfo("ZZZZ0000", (0, 0, 0, 0)))).start()
    assert rig.view.connected and not rig.view.model_known and not rig.view.writable
    assert not rig.monitor.turn(1)
    assert rig.monitor.save() == UNAVAILABLE


def test_unplug_and_replug():
    rig = connected()
    assert rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    assert rig.view.unsaved
    rig.kb.unplug()
    rig.scheduler.fire("poll")
    rig.runner.run_all()
    assert rig.view.connection == NOT_CONNECTED and rig.view.state is not None  # the last value, shown dimmed
    assert rig.gateway.sessions[0].closed
    assert not rig.monitor.toggle_key_lock()
    rig.kb.plug()
    rig.scheduler.fire("poll")
    rig.runner.run_all()
    assert rig.view.connection == CONNECTED and not rig.view.unsaved  # the keyboard went back to its saved settings
    assert rig.view.key_lock is False


def test_a_discovery_failure_is_not_connected():
    rig = Rig(FakeKeyboard())
    rig.gateway.fail_discover.append(NoKeyboard("usb"))
    rig.start()
    assert rig.view.connection == NOT_CONNECTED


def test_a_connect_failure():
    kb = FakeKeyboard()
    kb.fail_connect += [BadAnswer("odd device info"), NoKeyboard("gone")]
    rig = Rig(kb).start()
    assert rig.view.connection == NOT_CONNECTED
    rig.monitor.refresh()
    rig.runner.run_all()
    assert rig.view.connection == NOT_CONNECTED
    rig.monitor.refresh()
    rig.runner.run_all()
    assert rig.view.connection == CONNECTED


def test_an_odd_answer_blocks_writes_until_a_good_read():
    rig = connected()
    rig.kb.fail_reads.append(BadAnswer("0x07"))
    rig.monitor.refresh()
    rig.runner.run_all()
    assert rig.view.blocked and not rig.view.writable and rig.view.connected
    assert not rig.monitor.toggle_swap()
    rig.monitor.refresh()
    rig.runner.run_all()
    assert not rig.view.blocked and rig.view.writable


def test_the_vendor_software_makes_the_plugin_stand_down():
    rig = connected()
    rig.watch.name = "REALFORCE CONNECT.exe"
    reads = rig.kb.reads
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.view.connection == VENDOR_APP and rig.view.vendor_app == "REALFORCE CONNECT.exe"
    assert rig.gateway.sessions[0].closed
    rig.scheduler.fire("poll")
    rig.runner.run_all()
    assert rig.kb.reads == reads  # nothing read while it runs
    assert not rig.monitor.turn(1) and rig.monitor.save() == UNAVAILABLE
    rig.watch.name = None
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.view.connection == CONNECTED and len(rig.gateway.sessions) == 2


def test_the_vendor_software_running_at_start():
    rig = Rig(FakeKeyboard(), watch="RFSW2.Mutex").start()
    assert rig.view.connection == VENDOR_APP and rig.gateway.discoveries == 0


def test_a_pending_change_is_dropped_when_the_vendor_software_starts():
    rig = connected()
    results = []
    rig.monitor.toggle_key_lock(results.append)
    rig.watch.name = "REALFORCE CONNECT.exe"
    rig.runner.run_all()
    assert results == [False] and not rig.kb.writes and rig.view.pending_key_lock is None


# --- the knob ---


def test_a_turn_shows_at_once_and_writes_once_after_the_knob_stops():
    rig = connected(apc=0)
    results = []
    assert rig.monitor.turn(1, results.append)
    assert rig.view.apc_level is ApcLevel.MM_2_2 and rig.view.pending_apc is ApcLevel.MM_2_2
    assert rig.monitor.turn(1, results.append)
    assert rig.monitor.turn(1, results.append)  # clamped at 3.0
    assert rig.view.apc_level is ApcLevel.MM_3_0
    rig.runner.run_all()
    assert rig.kb.writes == [(0x20, (2,))]
    assert rig.clock.slept and sum(rig.clock.slept) == pytest.approx(0.3)
    assert results == [True, True]
    v = rig.view
    assert v.pending_apc is None and v.state.apc.level is ApcLevel.MM_3_0 and v.unsaved and not v.not_applied


def test_turning_at_the_end_sends_nothing():
    rig = connected(apc=2)
    assert rig.monitor.turn(3)
    rig.runner.run_all()
    assert not rig.kb.writes and not rig.view.unsaved


def test_turning_back_before_the_knob_stops_sends_nothing():
    rig = connected(apc=1)
    rig.monitor.turn(1)
    rig.monitor.turn(-1)
    rig.runner.run_all()
    assert not rig.kb.writes and rig.view.pending_apc is None


def test_a_turn_during_a_write_is_written_after_it():
    rig = connected(apc=0)
    rig.monitor.turn(1)

    original = rig.kb.state

    def state_with_a_turn():
        rig.kb.state = original
        rig.monitor.turn(1)  # the knob moves again while the first write is read back
        return original()

    rig.kb.state = state_with_a_turn
    rig.runner.run_all()
    assert rig.kb.writes == [(0x20, (1,)), (0x20, (2,))]
    assert rig.view.state.apc.level is ApcLevel.MM_3_0


def test_zero_ticks_and_a_knob_without_a_reading():
    rig = Rig(FakeKeyboard())
    assert rig.monitor.turn(0)
    assert not rig.monitor.turn(1)


def test_a_change_that_does_not_stick():
    rig = connected(apc=1)
    rig.kb.ignore_writes = True
    results = []
    rig.monitor.turn(-1, results.append)
    rig.runner.run_all()
    assert results == [False] and rig.view.not_applied and rig.view.apc_level is ApcLevel.MM_2_2
    assert not rig.view.unsaved and rig.view.writable
    rig.kb.ignore_writes = False
    rig.monitor.turn(-1)
    rig.runner.run_all()
    assert not rig.view.not_applied


def test_a_refused_write_blocks_until_a_good_read():
    rig = connected()
    rig.kb.fail_writes.append(BadAnswer("status 0x01"))
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    assert rig.view.not_applied and rig.view.blocked
    rig.monitor.refresh()
    rig.runner.run_all()
    assert not rig.view.blocked


def test_a_gate_refusal_and_a_lost_keyboard_while_writing():
    rig = connected()
    rig.kb.fail_writes.append(Refused("gate"))
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    assert rig.view.not_applied
    rig.kb.fail_writes.append(NoKeyboard("unplugged"))
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    assert rig.view.connection == NOT_CONNECTED


def test_per_key_mode_needs_a_second_detent():
    rig = connected(apc=3)
    assert rig.view.per_key and rig.view.apc_level is None
    assert rig.monitor.turn(1)
    assert rig.view.armed
    rig.runner.run_all()
    assert not rig.kb.writes
    rig.clock.advance(1)
    assert rig.monitor.turn(1)
    assert not rig.view.armed and rig.view.pending_apc is ApcLevel.MM_2_2
    rig.runner.run_all()
    assert rig.kb.writes == [(0x20, (1,))]


def test_the_arming_expires():
    rig = connected(apc=3)
    rig.monitor.turn(-1)
    rig.clock.advance(3.5)
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert not rig.view.armed
    rig.monitor.turn(-1)
    assert rig.view.armed and rig.view.pending_apc is None


def test_an_unknown_apc_code_takes_no_turns():
    rig = connected(apc=9)
    assert not rig.monitor.turn(1)


# --- the keys ---


def test_a_favourite_level_is_written_at_once():
    rig = connected(apc=1)
    assert rig.monitor.set_level(ApcLevel.MM_1_5)
    rig.runner.run_all()
    assert rig.kb.writes == [(0x20, (0,))] and not rig.clock.slept


def test_the_level_the_keyboard_already_has_sends_nothing():
    rig = connected(apc=1)
    assert rig.monitor.set_level(ApcLevel.MM_2_2)
    rig.runner.run_all()
    assert not rig.kb.writes


def test_a_stepping_key():
    rig = connected(apc=2)
    rig.monitor.step_level()
    rig.runner.run_all()
    assert rig.kb.writes == [(0x20, (0,))]
    per_key = connected(apc=3)
    per_key.monitor.step_level()
    per_key.runner.run_all()
    assert per_key.kb.writes == [(0x20, (0,))]


def test_key_lock_and_swap():
    rig = connected()
    assert rig.monitor.toggle_key_lock() and rig.view.key_lock is True
    assert rig.monitor.toggle_swap() and rig.view.swap is True
    rig.runner.run_all()
    assert rig.kb.writes == [(0x82, (1,)), (0x84, (1,))]
    assert rig.view.state.key_lock and rig.view.state.swap and rig.view.unsaved


def test_a_double_press_before_the_write_sends_nothing():
    rig = connected()
    rig.monitor.toggle_key_lock()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    assert not rig.kb.writes


def test_keys_without_a_reading():
    rig = Rig(FakeKeyboard())
    assert not rig.monitor.toggle_key_lock() and not rig.monitor.toggle_swap()
    assert not rig.monitor.set_level(ApcLevel.MM_1_5) and not rig.monitor.step_level()


# --- saving ---


def test_saving():
    rig = connected()
    assert rig.monitor.save() == NOTHING
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    results = []
    assert rig.monitor.save(results.append) == SAVING
    assert rig.view.saving
    assert rig.monitor.save() == SAVING  # already under way
    rig.runner.run_all()
    assert rig.kb.saves == 1 and results == [True]
    assert not rig.view.saving and not rig.view.unsaved


def test_a_save_waits_ten_seconds_and_shows_wait_for_two():
    rig = connected()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.monitor.save()
    rig.runner.run_all()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.clock.advance(5)
    assert rig.monitor.save() == WAIT and rig.view.wait
    rig.runner.run_all()
    assert rig.kb.saves == 1
    rig.clock.advance(2)
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert not rig.view.wait
    rig.clock.advance(3)
    assert rig.monitor.save() == SAVING
    rig.runner.run_all()
    assert rig.kb.saves == 2


def test_a_save_writes_a_settling_turn_first():
    rig = connected(apc=1)
    rig.monitor.turn(1)
    assert rig.monitor.save() == SAVING
    rig.runner.run_all()
    assert rig.kb.writes == [(0x20, (2,))] and rig.kb.saves == 1 and not rig.view.unsaved
    assert not rig.clock.slept  # the save does not wait for the knob to settle


def test_a_failed_save():
    rig = connected()
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    rig.kb.fail_save.append(NoAnswer("lost"))
    results = []
    rig.monitor.save(results.append)
    rig.runner.run_all()
    assert results == [False] and rig.view.unsaved and not rig.view.saving
    assert rig.view.blocked and not rig.view.writable  # an unexpected answer: no changes until a good read
    rig.monitor.refresh()
    rig.runner.run_all()
    assert rig.view.writable
    rig.clock.advance(10)
    rig.kb.fail_save.append(NoKeyboard("gone"))
    rig.monitor.save(results.append)
    rig.runner.run_all()
    assert results == [False, False] and rig.view.connection == NOT_CONNECTED


def test_save_without_a_keyboard():
    assert Rig().start().monitor.save() == UNAVAILABLE


# --- the view and robustness ---


def test_view_properties():
    v = View()
    assert v.apc_level is None and v.key_lock is None and v.swap is None and not v.per_key and not v.writable
    state = KeyboardState(Apc(0), True, False)
    v = View(connection=CONNECTED, info=DeviceInfo("AGAZ05", (0, 0, 0, 0)), state=state, pending_swap=True)
    assert v.writable and v.swap is True and v.key_lock is True and v.apc_level is ApcLevel.MM_1_5


def test_an_unexpected_error_in_the_worker_is_logged_and_the_worker_ends():
    rig = connected()
    rig.kb.fail_reads.append(RuntimeError("bug"))
    rig.monitor.refresh()
    rig.runner.run_all()
    assert any("bug" in m for _, m in rig.log.lines)
    rig.monitor.refresh()
    rig.runner.run_all()
    assert rig.view.connected


def test_a_lost_answer_on_a_poll_is_logged_once():
    rig = connected()
    rig.kb.fail_reads += [NoAnswer("lost"), NoAnswer("lost")]
    for _ in range(2):
        rig.monitor.refresh()
        rig.runner.run_all()
    assert sum("lost" in m for _, m in rig.log.lines) == 1


# --- no control visible (T052: Constitution I, FR-010, FR-014) ---


def test_the_watch_keeps_running_while_the_handle_is_open():
    rig = connected()
    rig.monitor.unsubscribe("k")
    assert list(rig.scheduler.intervals) == ["realforce-keyboard:watch"]  # polling stopped, the watch did not
    reads = rig.kb.reads
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.kb.reads == reads  # no control visible: nothing is read
    rig.watch.name = "REALFORCE CONNECT.exe"
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.gateway.sessions[0].closed and rig.view.connection == VENDOR_APP
    assert rig.scheduler.intervals == {}  # nothing open any more: the watch stops too


def test_no_poll_without_a_visible_control_when_the_vendor_software_quits():
    rig = connected()
    rig.watch.name = "REALFORCE CONNECT.exe"
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    rig.monitor.unsubscribe("k")
    assert rig.scheduler.intervals == {}
    rig.watch.name = None
    rig.monitor.check()
    rig.runner.run_all()
    assert len(rig.gateway.sessions) == 1 and rig.view.connection == VENDOR_APP
    rig.monitor.subscribe("k", rig.views.append, rig.scheduler)
    rig.runner.run_all()
    assert rig.view.connection == CONNECTED and len(rig.scheduler.intervals) == 2


def test_unplugged_with_no_control_visible_stops_the_watch():
    rig = connected()
    rig.monitor.unsubscribe("k")
    rig.kb.unplug()
    rig.monitor.toggle_swap()  # refused anyway: no keyboard I/O happens without a control
    rig.monitor.close()
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.scheduler.intervals == {}


# --- review fixes (PR #1) ---


def test_a_save_is_dropped_when_the_write_before_it_fails():
    rig = connected(apc=1)
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.kb.fail_writes.append(BadAnswer("status 0x01"))
    rig.monitor.toggle_swap()
    results = []
    assert rig.monitor.save(results.append) == SAVING
    rig.runner.run_all()
    assert rig.view.blocked and not rig.view.writable
    assert rig.kb.saves == 0 and results == [False] and not rig.view.saving


def test_the_save_time_is_the_time_it_was_sent():
    rig = connected()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.monitor.save()
    rig.clock.advance(4)  # the worker runs 4 s after the press
    rig.runner.run_all()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.clock.advance(7)  # 11 s after the press, 7 s after the save was sent
    assert rig.monitor.save() == WAIT
    rig.clock.advance(3)
    assert rig.monitor.save() == SAVING


def test_a_save_refused_at_the_choke_point_shows_wait():
    from realforce_keyboard.domain.errors import TooSoon

    rig = connected()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.kb.fail_save.append(TooSoon("the last save was less than 10 s ago", 4))
    results = []
    rig.monitor.save(results.append)
    rig.runner.run_all()
    assert results == [False] and rig.view.wait and rig.view.unsaved


def test_an_unknown_apc_code_blocks_every_write():
    rig = connected(apc=9)
    v = rig.view
    assert not v.writable
    assert not rig.monitor.set_level(ApcLevel.MM_1_5)
    assert not rig.monitor.toggle_key_lock() and not rig.monitor.toggle_swap()
    assert rig.monitor.save() == UNAVAILABLE
    rig.runner.run_all()
    assert not rig.kb.writes and rig.kb.saves == 0


def test_an_unknown_apc_code_read_back_blocks_writes():
    rig = connected(apc=1)
    original = rig.kb.state

    def odd():
        return KeyboardState(Apc(9), False, False)

    rig.kb.state = odd
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    assert not rig.view.writable
    rig.kb.state = original
    rig.monitor.refresh()
    rig.runner.run_all()
    assert rig.view.writable


def test_unsubscribing_during_a_connect_closes_the_new_handle():
    rig = Rig(FakeKeyboard())
    connect = rig.gateway.connect

    def slow_connect(keyboard):
        rig.monitor.unsubscribe("k")  # the control goes while the keyboard is being opened
        return connect(keyboard)

    rig.gateway.connect = slow_connect
    rig.start()
    assert rig.gateway.sessions[0].closed  # no handle left open without a watch
    assert rig.scheduler.intervals == {}


def test_launching_the_vendor_software_stands_down_at_once():
    rig = connected()
    results = []
    rig.monitor.toggle_key_lock(results.append)
    rig.monitor.vendor_launched("REALFORCE CONNECT.exe")
    rig.runner.run_all()
    assert rig.view.connection == VENDOR_APP and rig.gateway.sessions[0].closed
    assert results == [False] and not rig.kb.writes
    rig.clock.advance(5)  # the watch does not see it yet: still standing down
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.view.connection == VENDOR_APP and len(rig.gateway.sessions) == 1
    rig.clock.advance(6)  # the grace period is over and the watch never saw it: back
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert rig.view.connection == CONNECTED


# --- re-review fixes (PR #1) ---


def test_the_last_control_leaving_right_after_the_connect_keeps_the_watch():
    rig = Rig(FakeKeyboard())

    class LeavingLog(Log):
        def info(self, m):
            super().info(m)
            if m.startswith("connected"):
                rig.monitor.unsubscribe("k")  # willDisappear arrives just as the keyboard is opened

    rig.monitor._log = LeavingLog()
    rig.start()
    session = rig.gateway.sessions[0]
    assert not session.closed and "realforce-keyboard:watch" in rig.scheduler.intervals  # never open and unwatched
    rig.watch.name = "REALFORCE CONNECT.exe"
    rig.scheduler.fire("watch")
    rig.runner.run_all()
    assert session.closed and rig.scheduler.intervals == {}


def test_a_dropped_save_without_a_callback_is_not_left_saving():
    rig = connected()
    rig.monitor.toggle_key_lock()
    rig.runner.run_all()
    rig.kb.fail_writes.append(BadAnswer("status 0x01"))
    rig.monitor.toggle_swap()
    assert rig.monitor.save() == SAVING  # no callback
    rig.runner.run_all()
    assert not rig.view.saving and rig.kb.saves == 0


@pytest.mark.parametrize("error", [BadAnswer("status 0x01"), NoAnswer("lost")])
def test_an_odd_answer_to_a_save_blocks_writes(error):
    rig = connected()
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    rig.kb.fail_save.append(error)
    rig.monitor.save()
    rig.runner.run_all()
    assert rig.view.blocked and not rig.monitor.toggle_key_lock()
    assert rig.view.not_applied  # shown as "NOT APPLIED", not as a read error


# --- fourth-review fixes (PR #1) ---


def test_an_unexpected_error_while_saving_clears_saving():
    rig = connected()
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    rig.kb.fail_save.append(ValueError("cannot decode the record"))
    results = []
    rig.monitor.save(results.append)
    rig.runner.run_all()
    assert results == [False] and not rig.view.saving and rig.view.unsaved
    rig.clock.advance(10)
    assert rig.monitor.save() == SAVING  # later saves still work
    rig.runner.run_all()
    assert rig.kb.saves == 1


def test_a_successful_save_clears_not_applied():
    rig = connected()
    rig.monitor.toggle_swap()
    rig.runner.run_all()
    rig.kb.fail_save.append(NoAnswer("lost"))
    rig.monitor.save()
    rig.runner.run_all()
    assert rig.view.not_applied and rig.view.blocked
    rig.monitor.refresh()
    rig.runner.run_all()
    rig.clock.advance(10)
    assert rig.monitor.save() == SAVING
    rig.runner.run_all()
    assert not rig.view.not_applied and not rig.view.unsaved and rig.kb.saves == 1
    assert rig.monitor.save() == NOTHING
