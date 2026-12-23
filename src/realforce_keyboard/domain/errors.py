"""The exceptions of the Realforce keyboard library. Every one is a `KeyboardError`."""

from __future__ import annotations


class KeyboardError(Exception):
    """Base class of every error this library raises."""


class NoKeyboard(KeyboardError):
    """No keyboard: nothing plugged in, it cannot be opened, a transfer failed, or the hid library is missing."""


class KeyboardNotFound(NoKeyboard):
    """The keyboard asked for (by id) is not connected."""


class VendorAppRunning(KeyboardError):
    """REALFORCE CONNECT (or one of its programs) runs: the plugin stands down and sends nothing."""

    def __init__(self, name: str):
        super().__init__(f"{name} is running: nothing is sent to the keyboard while it runs")
        self.name = name


class Refused(KeyboardError):
    """The write gate refused a frame (constitution Principle I); nothing was sent."""


class BadAnswer(KeyboardError):
    """The keyboard refused a request (a status other than OK) or answered with an unexpected value."""


class NoAnswer(KeyboardError):
    """The keyboard did not answer in time."""


class NotApplied(KeyboardError):
    """A change was sent, but the value read back is not the one asked for."""

    def __init__(self, message: str, state=None):
        super().__init__(message)
        self.state = state  # the keyboard's state read back


class TooSoon(KeyboardError):
    """A save asked for within the save interval (flash wear); nothing was sent."""

    def __init__(self, message: str, seconds_left: float):
        super().__init__(message)
        self.seconds_left = seconds_left


class InvalidValue(KeyboardError, ValueError):
    """A value outside what is taken (checked before anything is sent)."""
