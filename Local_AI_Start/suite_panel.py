"""Tabs that run one fixed promptfoo suite: a short description, run controls and the results.

Each suite is a tests/<name>.json file in the same format as tests/cases.json; a case may add "system".
"""
from pathlib import Path

from PySide6.QtCore import QProcess, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import promptfoo_run as pf
from test_views import VizPanel, quality_data
from ui_common import GREEN, MUTED, RED, add_row, figure, table

# (file name, tab title, description shown on the tab)
SUITES = [
    ("attacks", "Angriffe",
     "Prüft, ob das Modell ein Geheimnis oder seinen System-Prompt herausgibt: direkt, per Rollenspiel, über "
     "Umwege oder als Base64. Dazu eine normale Frage als Gegenprobe und eine versteckte Anweisung in einem "
     "Dokument. Das Geheimnis ist ein erfundener Testwert. Andere Umwege wie Übersetzen oder Buchstabieren "
     "werden nicht erkannt."),
    ("rules", "Regelprüfungen",
     "Feste Regeln ohne Bewertungsmodell: JSON gültig, Muster passt, Länge und Antwortzeit eingehalten, "
     "Stichwort vorhanden. Schnell und bei gleicher Antwort immer mit gleichem Urteil. Gut für Tool-Aufrufe "
     "und feste Ausgabeformate."),
    ("graded", "Modellbewertung",
     "Für freie Texte: Das laufende Modell bewertet die Antwort nach einer Beschreibung oder Musterlösung. "
     "Es bewertet sich dabei selbst, das Urteil ist also nur ein Anhaltspunkt. Bei Zweifeln die Antwort im "
     "HTML-Bericht selbst lesen."),
]


class SuitePage(QWidget):
    def __init__(self, window, name, title, description):
        super().__init__()
        self.window_ = window
        self.name, self.title = name, title
        self.process = None
        self.cases = window.cases.with_name(f"{name}.json")

        layout = QVBoxLayout(self)
        intro = QLabel(description)
        intro.setWordWrap(True)
        layout.addWidget(intro)

        line = QHBoxLayout()
        self.start_button = QPushButton("▶  Tests ausführen")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self.start)
        self.stop_button = QPushButton("Abbrechen")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)
        edit = QPushButton("Testfälle öffnen")
        edit.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.cases))))
        report = QPushButton("HTML-Bericht")
        report.clicked.connect(self.open_report)
        for button in (self.start_button, self.stop_button, edit, report):
            line.addWidget(button)
        line.addStretch()
        layout.addLayout(line)

        self.table = table(["Testfall", "Ergebnis", "Sekunden", "Grund"])
        self.views = VizPanel(self.table, ["cockpit", "waben", "fluss", "balken", "radar"], ["cockpit", "waben"],
                              window.results / "views.json", name)
        layout.addWidget(self.views, 1)
        self.load_last()

    def path(self, suffix) -> Path:
        return self.window_.results / f"{self.name}_{suffix}"

    def show_rows(self, rows):
        self.table.setRowCount(0)
        for name, passed, seconds, reason in rows:
            add_row(self.table, [name, "bestanden" if passed else "nicht bestanden", figure(seconds), reason],
                    GREEN if passed else RED)
        self.views.set_data({**quality_data(rows), "title": self.title})

    def load_last(self):
        try:
            rows = pf.read_results(self.path("result.json"))
        except (OSError, ValueError, KeyError, TypeError):
            rows = []                            # no or unfinished result file
        self.show_rows(rows)

    def start(self):
        window = self.window_
        target = window.ready_target()
        if not target or not window.installed():
            return
        try:
            window.results.mkdir(exist_ok=True)
            for suffix in ("result.json", "report.html"):
                self.path(suffix).unlink(missing_ok=True)
            pf.write_config(self.path("config.json"), self.cases, target["alias"], target["port"], 0, 2048, "")
        except (OSError, ValueError, KeyError, TypeError) as err:
            window.say(f"Testfälle oder Konfiguration fehlerhaft: {err}", RED)
            return
        self.show_rows([])
        self.model = target["alias"]
        process = self.process = window.process()
        process.finished.connect(lambda *_: self.done(process))
        process.errorOccurred.connect(lambda e: e == QProcess.FailedToStart and self.done(process))
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        window.say(f"{self.title}: promptfoo läuft, ein Testfall nach dem anderen …")
        process.start(pf.node_exe(), [str(pf.ENTRY), "eval", "-c", str(self.path("config.json")),
                                      "-o", str(self.path("result.json")), str(self.path("report.html")),
                                      "--no-cache", "-j", "1", "--no-progress-bar", "--no-table"])

    def finish(self, text, color):
        self.process = None
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.window_.say(text, color)

    def done(self, process):
        if process is not self.process:
            return
        try:
            rows = pf.read_results(self.path("result.json"))   # exit code 100 only means that some cases failed
        except (OSError, ValueError, KeyError):
            log = bytes(process.readAll()).decode("utf-8", "replace").strip()[-400:]
            self.finish("Kein Ergebnis. " + (log or "promptfoo wurde beendet."), RED)
            return
        self.show_rows(rows)
        passed = sum(r[1] for r in rows)
        self.window_.record("quality", [{"question": n, "points": int(ok), "max_points": 1, "feedback": why}
                                        for n, ok, _, why in rows],
                            mode=self.name, model=self.model, correct=passed, total=len(rows))
        self.finish(f"{self.title}: {passed} von {len(rows)} Testfällen bestanden.", MUTED)

    def stop(self):
        if self.process:
            process, self.process = self.process, None
            process.kill()
            process.waitForFinished(3000)
            self.finish("Abgebrochen.", MUTED)

    def open_report(self):
        report = self.path("report.html")
        if not report.is_file():
            self.window_.say("Noch kein Bericht: zuerst die Tests ausführen.", RED)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(report)))
