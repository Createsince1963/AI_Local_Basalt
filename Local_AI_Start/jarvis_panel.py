"""Card "Jarvis": confirm with PIN, start Jarvis on the selected local model, open and stop it."""
import time

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QVBoxLayout, QWidget)

import jarvis_core
import searxng_core

MAX_TRIES, LOCK_SECONDS = 3, 60


class ConfirmDialog(QDialog):
    """Notice that has to be confirmed with the PIN."""

    def __init__(self, parent, title, uncensored, online, pin_file):
        super().__init__(parent)
        self.pin_file, self.tries = pin_file, 0
        self.setWindowTitle("Jarvis starten – Bestätigung")
        self.setStyleSheet("QDialog { background:#0B1630 }")
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        text = (f"Jarvis läuft mit dem Modell <b>{title}</b>.<br><br>"
                "Jarvis ist fremde Software und kann je nach Einstellung Dateien, Mail und Smart Home erreichen. "
                "KI-Antworten können falsch sein.")
        if uncensored:
            text += ("<br><br><b style='color:#f59e0b'>Uncensored-Modell:</b> Es hat kaum Schutzfilter und befolgt "
                     "auch problematische oder eingeschleuste Anweisungen. Du bist für die Nutzung verantwortlich. "
                     "Die PC-Steuerung wird beim Start ausgeschaltet.")
        if online:
            text += ("<br><br><b style='color:#f59e0b'>Online erlaubt:</b> Inhalte können den PC verlassen "
                     "(z. B. Claude, Websuche).")
        notice = QLabel(text)
        notice.setWordWrap(True)
        layout.addWidget(notice)
        self.pin = QLineEdit()
        self.pin.setEchoMode(QLineEdit.Password)
        self.pin.setPlaceholderText("PIN")
        layout.addWidget(self.pin)
        self.error = QLabel("")
        self.error.setStyleSheet("color:#ef4444")
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Bestätigen")
        buttons.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self.confirm)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def confirm(self):
        if jarvis_core.check_pin(self.pin.text(), self.pin_file):
            self.accept()
            return
        self.tries += 1
        self.pin.clear()
        if self.tries >= MAX_TRIES:
            self.done(2)                      # locked
            return
        self.error.setText(f"PIN falsch. Noch {MAX_TRIES - self.tries} Versuche.")


class JarvisCard(QWidget):
    def __init__(self, target, start_server, here):
        super().__init__()
        self.target, self.start_server, self.here = target, start_server, here
        self.proc, self.port, self.model = None, None, None
        self.waiting, self.locked_until = None, 0.0
        self.search_proc = None
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Persönlicher Assistent mit dem oben gewählten Modell (nur privat nutzen)."))
        self.online = QCheckBox("Online erlauben (Claude, Websuche) – sonst strikt lokal")
        self.online.setChecked(True)
        layout.addWidget(self.online)
        line = QHBoxLayout()
        self.start_btn = QPushButton("▶  Jarvis starten")
        self.open_btn = QPushButton("Jarvis öffnen")
        self.stop_btn = QPushButton("Jarvis stoppen")
        self.start_btn.clicked.connect(self.request_start)
        self.open_btn.clicked.connect(self.open_browser)
        self.stop_btn.clicked.connect(self.stop)
        for button in (self.start_btn, self.open_btn, self.stop_btn):
            line.addWidget(button)
        layout.addLayout(line)
        self.info = QLabel("○ aus")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.tick()

    def request_start(self):
        wait = int(self.locked_until - time.monotonic())
        if wait > 0:
            self.info.setText(f"Gesperrt nach falscher PIN. Noch {wait} s.")
            return
        target = self.target()
        online = self.online.isChecked()
        dialog = ConfirmDialog(self.window(), target["title"], target["uncensored"], online,
                               self.here / "jarvis_pin.json")
        result = dialog.exec()
        if result == 2:
            self.locked_until = time.monotonic() + LOCK_SECONDS
            self.info.setText(f"PIN dreimal falsch: {LOCK_SECONDS} s gesperrt.")
        if result != QDialog.Accepted:
            return
        if not target["ready"] and not self.start_server():
            self.info.setText("Modellserver wurde nicht gestartet (siehe Meldung unten).")
            return
        self.waiting = (target["alias"], target["port"], online)

    def tick(self):
        if self.waiting:
            alias, port, online = self.waiting
            target = self.target()
            if (target["alias"], target["port"]) != (alias, port):
                self.waiting = None
                self.info.setText("Modellauswahl geändert: Start abgebrochen.")
            elif target["ready"]:
                self.waiting = None
                self.launch(target, online)
            else:
                self.info.setText("◌ warte auf das Modell …")
        running = bool(self.proc and self.proc.poll() is None)
        if self.proc and not running:
            self.proc = None
            self.info.setText("✕ Jarvis wurde beendet (siehe logs\\jarvis.log).")
        self.start_btn.setEnabled(not running and not self.waiting)
        self.open_btn.setEnabled(running)
        self.stop_btn.setEnabled(running or bool(self.waiting))

    def launch(self, target, online):
        data = self.here / "jarvis_data"
        try:
            jarvis_core.write_settings(data, target["port"], target["alias"], target["uncensored"], online)
            self.port = jarvis_core.free_port()
            self.proc = jarvis_core.start(data, self.port, self.here / "logs" / "jarvis.log")
        except OSError as err:
            self.info.setText(f"Start fehlgeschlagen: {err}")
            return
        mode = "online erlaubt" if online else "strikt lokal"
        search = self.start_search() if online else ""
        self.info.setText(f"● Jarvis läuft auf Port {self.port}  ·  {target['title']}  ·  {mode}{search}")
        QTimer.singleShot(2500, self.open_browser)

    def start_search(self):
        """Start the local web search with Jarvis; returns a short status for the info line."""
        try:
            proc = searxng_core.start(self.here / "logs" / "searxng.log")
        except OSError as err:
            return f"  ·  Suche fehlt: {err}"
        if proc:
            self.search_proc = proc
        return f"  ·  Suche auf Port {searxng_core.PORT}"

    def stop_search(self):
        """Stop the search only if this card started it."""
        jarvis_core.stop(self.search_proc)
        self.search_proc = None

    def open_browser(self):
        if self.proc and self.proc.poll() is None:
            QDesktopServices.openUrl(QUrl(f"http://localhost:{self.port}/"))

    def stop(self):
        self.waiting = None
        jarvis_core.stop(self.proc)
        self.stop_search()
        self.proc = None
        self.info.setText("○ aus")
        self.tick()

    def shutdown(self):
        self.timer.stop()
        jarvis_core.stop(self.proc)
        self.stop_search()
