"""Entry "Handy-App" of the main window: switch the hub on, show address and PIN, manage paired devices."""
import json
import sqlite3

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import app_hub
import quiz_data as data
import quiz_web
from quiz_bank import Bank


class AppCard(QWidget):
    def __init__(self, target, here):
        super().__init__()
        self.target, self.here, self.server = target, here, None
        self.settings = here / "app_data" / "hub.json"
        layout = QVBoxLayout(self)
        intro = QLabel("Android-App und Browser im Heimnetz: Quiz, Duell, Schule, Jarvis. Nur „Private Netzwerke“ "
                       "in der Windows-Firewall erlauben, keine Portfreigabe im Router.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        line = QHBoxLayout()
        self.switch = QPushButton()
        self.switch.clicked.connect(lambda _=False: self.stop(remember=True) if self.server else self.start())
        line.addWidget(self.switch)
        self.auto = QCheckBox("beim Programmstart automatisch einschalten")
        line.addWidget(self.auto)
        line.addStretch()
        layout.addLayout(line)
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.devices = QVBoxLayout()
        layout.addLayout(self.devices)
        self.shown = None
        try:
            self.auto.setChecked(bool(json.loads(self.settings.read_text(encoding="utf-8"))["auto"]))
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.auto.toggled.connect(lambda _: self.remember())
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(2000)
        self.label()
        if self.auto.isChecked():
            QTimer.singleShot(0, self.start)

    def remember(self):
        self.settings.parent.mkdir(exist_ok=True)
        self.settings.write_text(json.dumps({"auto": self.auto.isChecked()}), encoding="utf-8")

    def players(self):
        try:
            own = json.loads((self.here / "quiz_data" / "laura.json").read_text(encoding="utf-8")).get("players", [])
        except (OSError, ValueError, AttributeError):
            own = []
        return [*data.PLAYERS, *own]

    def start(self):
        if self.server:
            return
        try:
            hub = app_hub.Hub(self.here, Bank(self.here), self.players)
            hub.target = dict(self.target())
            self.server = app_hub.Server(hub)
        except sqlite3.Error as err:
            self.info.setText(f"Fragendatenbank beschädigt, Handy-Zugang nicht gestartet: {err}")
            return
        except OSError as err:
            self.info.setText(f"Start fehlgeschlagen (Port {app_hub.PORT} belegt?): {err}")
            return
        links = "  ·  ".join(f"http://{a}:{self.server.port}" for a in quiz_web.addresses()) or "keine Adresse"
        self.info.setText(f"PIN: {hub.access.pin}\nAdresse: {links}")
        self.shown = None
        self.label()
        self.tick()

    def stop(self, remember=False):
        if remember:
            self.auto.setChecked(False)
        if self.server:
            self.server.stop()
            self.server = None
        self.info.clear()
        self.shown = None
        self.show_devices([])
        self.label()

    def label(self):
        self.switch.setText("■  Handy-Zugang beenden" if self.server else "📱  Handy-Zugang starten")

    def tick(self):
        if not self.server:
            return
        self.server.hub.target = dict(self.target())
        found = self.server.hub.devices.listing()
        key = [(ident, d["name"], d["mac"], d["ip"]) for ident, d in found]
        if key != self.shown:
            self.shown = key
            self.show_devices(found)

    def show_devices(self, found):
        while self.devices.count():
            widget = self.devices.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        for ident, device in found:
            row = QWidget()
            line = QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            text = QLabel(f"📱 {device['name']}  ·  MAC {device['mac'] or 'unbekannt'}  ·  {device['ip']}")
            text.setTextFormat(Qt.PlainText)
            text.setWordWrap(True)
            line.addWidget(text, 1)
            button = QPushButton("Entfernen")
            button.clicked.connect(lambda _=False, i=ident: self.forget(i))
            line.addWidget(button)
            self.devices.addWidget(row)

    def forget(self, ident):
        if self.server:
            self.server.hub.remove_device(ident)
            self.shown = None
            self.tick()

    def shutdown(self):
        self.timer.stop()
        if self.server:
            self.server.stop()
            self.server = None
