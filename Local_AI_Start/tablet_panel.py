"""Tab "Tablet" of the quiz window: switch the web server on and show address and PIN."""
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from quiz_game import TabletGame
from quiz_web import Server, addresses
from theme import Stepper, field

PORT = 8090


class Bridge(QObject):
    """Results arrive in server threads; signals bring them into the window thread before saving."""

    result = Signal(dict)
    missed = Signal(dict, bool)


class TabletPanel(QWidget):
    def __init__(self, target, saves, save_result, say, bank=None):
        super().__init__()
        self.target, self.say = target, say
        self.server = None
        self.bridge = Bridge(self)
        self.bridge.result.connect(lambda r: save_result(r.pop("mode"), r.pop("area"), r.pop("right"),
                                                          r.pop("total"), r.pop("points"), **r),
                                   Qt.QueuedConnection)
        self.bridge.missed.connect(saves.missed, Qt.QueuedConnection)
        self.game = TabletGame(lambda result: self.bridge.result.emit(dict(result)), self.bridge.missed.emit,
                               lambda: list(saves.own("areas")), lambda: list(saves.own("languages")), saves.players)
        self.game.bank = bank
        self.refresh = QTimer(self)                          # the server threads must not read the window
        self.refresh.timeout.connect(self.update_target)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        intro = QLabel("Wissensquiz und Wer wird Millionär auf dem Tablet spielen. PC und Tablet müssen im selben "
                       "Heimnetz sein. Fragt Windows beim ersten Start nach der Firewall, nur „Private Netzwerke“ "
                       "erlauben.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.port = Stepper(1024, 65535, PORT)
        layout.addWidget(field("Port", self.port), 0, Qt.AlignLeft)
        self.switch = QPushButton("📱  Tablet-Zugang starten")
        self.switch.setObjectName("primary")
        self.switch.clicked.connect(lambda _=False: self.stop() if self.server else self.start())
        layout.addWidget(self.switch, 0, Qt.AlignLeft)
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.info.setWordWrap(True)
        self.info.setStyleSheet("font-size:24px;font-weight:700")
        layout.addWidget(self.info)
        layout.addStretch()

    def update_target(self):
        self.game.target = dict(self.target())

    def start(self):
        self.update_target()
        try:
            self.server = Server(self.game, self.port.value())
        except OSError as err:
            self.say(f"Port {self.port.value()} ist nicht frei: {err}", "#ef4444")
            return
        self.refresh.start(2000)
        found = addresses()
        links = "\n".join(f"http://{a}:{self.server.port}" for a in found) or "Keine Netzwerkadresse gefunden."
        self.info.setText(f"Am Tablet im Browser öffnen:\n{links}\n\nPIN: {self.server.pin}")
        self.switch.setText("■  Tablet-Zugang beenden")
        self.port.setEnabled(False)
        self.say("Tablet-Zugang läuft, bis du ihn beendest oder das Programm schließt.", "#22c55e")

    def stop(self):
        if not self.server:
            return
        self.refresh.stop()
        self.server.stop()
        self.server = None
        self.info.clear()
        self.switch.setText("📱  Tablet-Zugang starten")
        self.port.setEnabled(True)
        self.say("Tablet-Zugang beendet.", "#8a97bd")
