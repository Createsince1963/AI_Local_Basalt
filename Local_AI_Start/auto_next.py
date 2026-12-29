"""A "next" button that presses itself after a short countdown, so nobody has to click for the next question."""
from PySide6.QtCore import QObject, QTimer

RIGHT, WRONG = 2.5, 8          # seconds: a right answer moves on quickly, a mistake leaves time to read why


class AutoNext(QObject):
    def __init__(self, button, action, words=lambda text: text, hold=None):
        """The countdown stands still while the mouse rests on `hold` (the explanation being read)."""
        super().__init__(button)
        self.button, self.words, self.hold = button, words, hold
        self.left, self.text = 0.0, ""
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.tick)
        button.clicked.connect(lambda _=False: action())

    def start(self, seconds, text="Weiter  ▶"):
        self.left, self.text = float(seconds), text
        self.button.setEnabled(True)
        self.button.show()
        self.label()
        self.timer.start()

    def cancel(self):
        if self.timer.isActive():
            self.timer.stop()
            self.button.setText(self.words(self.text))

    def active(self):
        return self.timer.isActive()

    def label(self):
        self.button.setText(f"{self.words(self.text)}   {max(1, round(self.left + 0.4))}")

    def tick(self):
        if not self.button.isVisible() or (self.hold is not None and self.hold.underMouse()):
            return                             # another page is open, or the explanation is being read
        self.left -= 0.25
        if self.left > 0:
            self.label()
        elif self.button.isEnabled():
            self.button.click()                # stays active if the action has to wait; it cancels on success
