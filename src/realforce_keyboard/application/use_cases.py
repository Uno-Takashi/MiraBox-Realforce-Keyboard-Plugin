"""The use cases: finding the keyboard, and a change with its read-back."""

from __future__ import annotations

from ..domain.devices import KeyboardInfo, resolve
from ..domain.errors import NoAnswer, NotApplied
from ..domain.settings import KeyboardState
from ..domain.writes import Write
from .ports import KeyboardGateway, KeyboardSession


def list_keyboards(gateway: KeyboardGateway) -> list[KeyboardInfo]:
    return list(gateway.discover().keyboards)


def find_keyboard(gateway: KeyboardGateway, keyboard_id: str = "") -> KeyboardInfo:
    """The keyboard `keyboard_id` names ("" = the first one found)."""
    return resolve(gateway.discover().keyboards, keyboard_id)


def apply(session: KeyboardSession, plan: Write | None) -> KeyboardState:
    """Write `plan` and read the state back; NotApplied when the value did not stick.

    A write whose answer was lost is not sent again: the state is read first and decides (constitution Principle I).
    With no plan (the keyboard already has the value) only the state is read.
    """
    if plan is None:
        return session.read_state()
    try:
        session.write(plan)
    except NoAnswer:
        state = session.read_state()
        if plan.verify(state):
            return state
        raise NotApplied(f"{plan.what}: no answer, and the keyboard did not change", state) from None
    state = session.read_state()
    if not plan.verify(state):
        raise NotApplied(f"{plan.what} did not stick", state)
    return state
