"""Measures the time somebody is actively working in a window.

A second counts while the window is the active one and there was input recently. Watching a progress
animation or leaving the computer does not count.
"""
import time
from datetime import date

from PySide6.QtCore import QEvent, QObject, QTimer

INPUT = {QEvent.MouseButtonPress, QEvent.MouseMove, QEvent.KeyPress, QEvent.Wheel, QEvent.TouchBegin,
         QEvent.InputMethod}
SAVE_EVERY = 30                       # seconds of work that may get lost if the computer is switched off


class WorkTime(QObject):
    def __init__(self, window, context, save):
        """context() -> (profile or None, seconds without input that still count); save(profile, day, seconds)."""
        super().__init__(window)
        self.window, self.context, self.save = window, context, save
        self.pending = {}                                  # (profile, day) -> seconds not yet saved
        self.last_input = self.last_tick = time.monotonic()
        self.handle = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)

    def watch(self):
        """Call when the window is shown: its native window receives the input of all widgets."""
        self.last_input = self.last_tick = time.monotonic()
        if self.window.windowHandle() is not self.handle:
            self.handle = self.window.windowHandle()
            self.handle.installEventFilter(self)

    def eventFilter(self, _watched, event):
        if event.type() in INPUT:
            self.last_input = time.monotonic()
        return False

    def active(self):
        return self.window.isVisible() and not self.window.isMinimized() and self.window.isActiveWindow()

    def tick(self):
        now = time.monotonic()
        step, self.last_tick = min(now - self.last_tick, 2.0), now      # sleep mode is not work
        profile, patience = self.context()
        if not profile or not self.active() or now - self.last_input > patience:
            return
        key = (profile, date.today().isoformat())
        self.pending[key] = self.pending.get(key, 0) + step
        if self.pending[key] >= SAVE_EVERY:
            self.flush()

    def unsaved(self, profile):
        return {day: seconds for (name, day), seconds in self.pending.items() if name == profile}

    def flush(self):
        for (profile, day), seconds in list(self.pending.items()):
            if self.save(profile, day, seconds):
                del self.pending[(profile, day)]

    def forget(self, profile):
        self.pending = {k: v for k, v in self.pending.items() if k[0] != profile}


def duration(seconds):
    minutes = int(seconds // 60)
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"
