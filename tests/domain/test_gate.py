"""The write gate: which interfaces may be opened, which frames may be sent, and how often a save may happen."""

import pytest

from realforce_keyboard.domain import gate
from realforce_keyboard.domain import protocol as p

ALLOWED = [
    (p.CMD_DEVICE_INFO, []),
    (p.CMD_GET_APC, []),
    (p.CMD_GET_KEY_LOCK, []),
    (p.CMD_GET_SWAP, []),
    (p.CMD_SET_APC, [0]),
    (p.CMD_SET_APC, [1]),
    (p.CMD_SET_APC, [2]),
    (p.CMD_SET_KEY_LOCK, [0]),
    (p.CMD_SET_KEY_LOCK, [1]),
    (p.CMD_SET_SWAP, [0]),
    (p.CMD_SET_SWAP, [1]),
    (p.CMD_SAVE, []),
]


@pytest.mark.parametrize(("cmd", "payload"), ALLOWED)
def test_every_allowed_frame_passes(cmd, payload):
    assert gate.frame_verdict(p.request(cmd, payload), model_known=True) is None


@pytest.mark.parametrize(("cmd", "payload"), [a for a in ALLOWED if a[0] in gate.READS])
def test_reads_pass_for_an_unknown_model(cmd, payload):
    assert gate.frame_verdict(p.request(cmd, payload), model_known=False) is None


@pytest.mark.parametrize(("cmd", "payload"), [a for a in ALLOWED if a[0] not in gate.READS])
def test_writes_are_refused_for_an_unknown_model(cmd, payload):
    assert "model" in gate.frame_verdict(p.request(cmd, payload), model_known=False)


@pytest.mark.parametrize("cmd", sorted(gate.NEVER_SENT))
def test_the_never_sent_commands_are_refused(cmd):
    for payload in ([], [0], [1]):
        reason = gate.frame_verdict(p.request(cmd, payload), model_known=True)
        assert reason and "never sent" in reason


def test_the_never_sent_list_covers_the_dangerous_commands():
    assert {0x03, 0xE0, 0xE1, 0xE2, 0xE3, 0x80, 0x40, 0x41, 0x01, 0x21, 0x22} <= gate.NEVER_SENT
    assert set(range(0x60, 0x6A)) <= gate.NEVER_SENT
    assert not gate.NEVER_SENT & (gate.READS | set(gate.WRITES))


@pytest.mark.parametrize("cmd", [c for c in range(256) if c not in gate.READS and c not in gate.WRITES])
def test_every_other_code_is_refused(cmd):
    assert gate.frame_verdict(p.request(cmd, []), model_known=True) is not None


@pytest.mark.parametrize(
    ("cmd", "payload"),
    [
        (p.CMD_SET_APC, [3]),
        (p.CMD_SET_APC, [255]),
        (p.CMD_SET_KEY_LOCK, [2]),
        (p.CMD_SET_SWAP, [7]),
        (p.CMD_SET_APC, []),
        (p.CMD_SET_APC, [1, 1]),
        (p.CMD_SAVE, [0]),
        (p.CMD_GET_APC, [0]),
        (p.CMD_DEVICE_INFO, [1]),
    ],
)
def test_wrong_values_and_lengths_are_refused(cmd, payload):
    assert gate.frame_verdict(p.request(cmd, payload), model_known=True) is not None


def frame(**changes) -> list[int]:
    f = p.request(p.CMD_SET_KEY_LOCK, [1])
    for index, value in changes.items():
        f[int(index[1:])] = value
    return f


@pytest.mark.parametrize(
    "bad",
    [
        frame(i0=0x01),  # another report id
        frame(i1=0x55),  # another prefix
        frame(i2=0x00),
        frame(i4=0x40),  # a multi-frame flag
        frame(i4=0x20),  # the "no LED confirmation" bit
        frame(i5=0x02),  # a length that does not match the payload
        frame(i10=0x01),  # something after the payload
        frame(i64=0x01),
    ],
)
def test_frames_of_another_shape_are_refused(bad):
    assert gate.frame_verdict(bad, model_known=True) is not None


@pytest.mark.parametrize("size", [0, 6, 64, 66, 128])
def test_other_sizes_are_refused(size):
    f = (p.request(p.CMD_GET_APC) + [0] * 70)[:size]
    assert "65" in gate.frame_verdict(f, model_known=True)


def test_values_outside_a_byte_are_refused():
    f = p.request(p.CMD_GET_APC)
    f[40] = 256
    assert gate.frame_verdict(f, model_known=True) is not None


@pytest.mark.parametrize(
    ("vendor", "product", "page", "usage", "interface", "ok"),
    [
        (0x0853, 0x0140, 0xFF00, 0x01, 2, True),
        (0x0853, 0x0140, 0xFF00, 0x01, -1, True),  # no interface number reported (some macOS versions)
        (0x0853, 0x0140, 0xFF00, 0x01, 0, False),  # a vendor usage on another interface
        (0x0853, 0x0140, 0, 0, 2, True),  # Linux libusb: no usage, the interface decides
        (0x0853, 0x0140, 0x0001, 0x06, 0, False),  # the typing interface
        (0x0853, 0x0140, 0x000C, 0x01, 1, False),  # multimedia
        (0x0853, 0x0140, 0xFF00, 0x02, 2, False),
        (0x0853, 0x0140, 0, 0, 0, False),
        (0x0853, 0x0148, 0xFF00, 0x01, 2, False),  # another REALFORCE
        (0x3710, 0x0140, 0xFF00, 0x01, 2, False),  # another vendor
    ],
)
def test_only_the_vendor_collection_of_the_r2_112jp_is_opened(vendor, product, page, usage, interface, ok):
    assert (gate.open_verdict(vendor, product, page, usage, interface) is None) is ok


def test_a_save_waits_ten_seconds():
    assert gate.save_verdict(100.0, None) is None
    assert gate.save_verdict(110.0, 100.0) is None
    reason = gate.save_verdict(104.0, 100.0)
    assert reason and "6 s" in reason
    assert gate.save_seconds_left(104.0, 100.0) == 6.0
    assert gate.save_seconds_left(200.0, 100.0) == 0.0
    assert gate.save_seconds_left(1.0, None) == 0.0
