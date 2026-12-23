"""What every controller shares: following the keyboard monitor, drawing the picture, alerting on a refusal."""

from __future__ import annotations

import threading
from typing import Any

from ....application.monitor import KeyboardMonitor
from ...render import data_url, draw_key
from .. import presenter
from ..runtime.action import Action


class KeyboardAction(Action):
    """A controller for one placed action: Stream Dock events in, monitor calls out, pictures back.

    settings: {"theme": "mono" | "level", ...}; subclasses add their own and choose the picture.
    """

    kind = ""

    def __init__(self, action: str, context: str, settings: dict, plugin, monitor: KeyboardMonitor, launcher: Any):
        super().__init__(action, context, settings, plugin)
        self.monitor = monitor
        self.launcher = launcher
        self._image: str | None = None
        self._active = False
        self._show_lock = threading.Lock()  # views arrive on the worker's and the timer's threads

    def picture(self):
        return presenter.key_picture(self.kind, self.monitor.view(), self.settings)

    def render(self, picture):
        return draw_key(picture)

    def on_appeared(self) -> None:
        self.set_title("")  # the picture carries everything
        self._active = True
        self.monitor.subscribe(self.context, self.show, self.plugin.timer)

    def _leave(self) -> None:
        self._active = False
        self.monitor.unsubscribe(self.context)

    def on_will_disappear(self) -> None:
        self._leave()

    def on_delete_action(self, data: dict) -> None:
        self._leave()

    def on_did_receive_settings(self, settings: dict) -> None:
        super().on_did_receive_settings(settings)
        self.show(self.monitor.view())

    def show(self, view) -> None:
        """Draw and send the picture from the latest view; nothing when it did not change or the control left."""
        with self._show_lock:
            if not self._active:
                return
            url = data_url(self.render(self.picture()))
            if url != self._image:
                self.set_image(url)
                self._image = url

    def result(self, ok: bool) -> None:
        if not ok:
            self.show_alert()

    def require(self, ok: bool) -> None:
        """Alert when a press or turn could not be taken (not connected, vendor software open, unknown model)."""
        if not ok:
            self.show_alert()
