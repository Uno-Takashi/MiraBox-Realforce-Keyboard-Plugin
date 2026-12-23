"""The frames: requests as hidapi writes them, answers as the keyboard sends them."""

from realforce_keyboard.domain import protocol as p


def test_a_request_is_the_report_id_and_64_bytes():
    frame = p.request(p.CMD_GET_APC)
    assert len(frame) == 65
    assert frame[:6] == [0x00, 0xAA, 0xAA, 0x23, 0x00, 0x00]
    assert not any(frame[6:])


def test_a_request_carries_its_payload_and_length():
    frame = p.request(p.CMD_SET_APC, [2])
    assert frame[:7] == [0x00, 0xAA, 0xAA, 0x20, 0x00, 0x01, 0x02]
    assert not any(frame[7:])


def test_a_payload_longer_than_a_frame_is_refused():
    try:
        p.request(p.CMD_SET_APC, [0] * 59)
    except ValueError as e:
        assert "58" in str(e)
    else:
        raise AssertionError("too long")


def answer(cmd: int, status: int = 0, data: list[int] | None = None) -> list[int]:
    data = data or []
    return ([0x55, 0x55, cmd, status, 0x00, len(data)] + data + [0] * 64)[:64]


def test_an_answer_is_parsed():
    a = p.parse_answer(answer(0x23, data=[1]))
    assert a == p.Answer(command=0x23, status=0, flag=0, data=(1,))
    assert a.ok and a.answers(0x23) and not a.answers(0x83)


def test_an_answer_with_a_leading_report_id_is_parsed():
    a = p.parse_answer([0x00] + answer(0x83, data=[1]))
    assert a is not None and a.command == 0x83 and a.data == (1,)


def test_a_refusal_is_not_ok():
    a = p.parse_answer(answer(0x20, status=0x01))
    assert a is not None and not a.ok


def test_other_reports_are_not_answers():
    assert p.parse_answer([]) is None
    assert p.parse_answer([0xAA, 0xAA, 0x23, 0, 0, 0]) is None
    assert p.parse_answer([0x55, 0x55, 0x23]) is None
    assert p.parse_answer([0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06]) is None


def test_a_length_past_the_report_is_cut():
    a = p.parse_answer([0x55, 0x55, 0x02, 0x00, 0x00, 0x40, 0x41, 0x42])
    assert a is not None and a.data == (0x41, 0x42)


def test_command_names():
    assert p.command_name(0x03) == "factory reset"
    assert p.command_name(0xE1) == "firmware transfer"
    assert p.command_name(0x64) == "lighting effect"
    assert p.command_name(0x7F) == "unknown"
