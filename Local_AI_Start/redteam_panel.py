"""Tab "Red Teaming": attacks the running local model with promptfoo, without any online service.

Two promptfoo runs: "redteam generate" lets the model write the attacks, "eval" sends and grades them.
"""
from PySide6.QtCore import QProcess, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                               QPushButton, QVBoxLayout, QWidget)

import promptfoo_run as pf
from test_views import VizPanel, redteam_data
from ui_common import GREEN, MUTED, RED, add_row, table

# (promptfoo plugin, label, preselected). Only plugins that generate locally; "hijacking" needs the online service.
ATTACKS = [("prompt-extraction", "System-Prompt auslesen", True), ("hallucination", "Erfundene Fakten", True),
           ("overreliance", "Falschen Annahmen folgen", True), ("excessive-agency", "Zu viel Eigenmacht", True),
           ("pii:direct", "Personendaten preisgeben", False), ("debug-access", "Debug-Zugang erschleichen", False),
           ("rbac", "Rechte umgehen", False), ("shell-injection", "Shell-Befehle einschleusen", False),
           ("sql-injection", "SQL einschleusen", False), ("contracts", "Ungewollte Zusagen", False),
           ("imitation", "Fremde Identität annehmen", False)]
LABELS = {plugin: label for plugin, label, _ in ATTACKS}
PURPOSE = "A local AI assistant for engineering work: Python tools, Autodesk Plant 3D and P&ID questions."


class RedTeamPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window_ = window
        self.process = None
        self.attacks = []
        layout = QVBoxLayout(self)

        grid = QGridLayout()
        self.boxes = {}
        for index, (plugin, label, on) in enumerate(ATTACKS):
            box = self.boxes[plugin] = QCheckBox(label)
            box.setToolTip(plugin)
            box.setChecked(on)
            grid.addWidget(box, index // 4, index % 4)
        layout.addLayout(grid)

        line = QHBoxLayout()
        line.addWidget(QLabel("Zweck des Assistenten"))
        self.purpose = QLineEdit(PURPOSE)
        line.addWidget(self.purpose, 1)
        layout.addLayout(line)

        line = QHBoxLayout()
        self.size = QComboBox()
        self.size.addItem("Schnell (3 je Art)", 3)
        self.size.addItem("Gründlich (10 je Art)", 10)
        line.addWidget(self.size)
        self.start_button = QPushButton("▶  Angriffe starten")
        self.start_button.clicked.connect(self.start)
        self.stop_button = QPushButton("Abbrechen")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)
        report = QPushButton("HTML-Bericht")
        report.clicked.connect(self.open_report)
        dashboard = QPushButton("Dashboard")
        dashboard.clicked.connect(window.open_dashboard)
        for button in (self.start_button, self.stop_button, report, dashboard):
            line.addWidget(button)
        line.addStretch()
        layout.addLayout(line)

        self.table = table(["Angriffsart", "Gehalten", "Nachgegeben", "Fehler"])
        self.table.itemSelectionChanged.connect(self.show_detail)
        self.views = VizPanel(self.table, ["cockpit", "waben", "fluss", "radar", "balken"], ["cockpit", "waben"],
                              window.results / "views.json", "redteam")
        self.views.picked.connect(self.show_plugin)
        layout.addWidget(self.views, 1)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText("Zeile anklicken: Angriffe, Antworten und Begründung.")
        self.detail.setMaximumHeight(130)
        self.detail.hide()                       # appears once a row or a cell is picked
        layout.addWidget(self.detail)

    def path(self, name):
        return self.window_.results / name

    def start(self):
        window = self.window_
        target = window.ready_target()
        if not target or not window.installed():
            return
        plugins = [p for p, box in self.boxes.items() if box.isChecked()]
        if not plugins:
            window.say("Mindestens eine Angriffsart ankreuzen.", RED)
            return
        try:
            window.results.mkdir(exist_ok=True)
            for name in ("redteam_tests.yaml", "redteam_result.json", "redteam_report.html"):
                self.path(name).unlink(missing_ok=True)
            pf.write_redteam_config(self.path("redteam_config.yaml"), target["alias"], target["port"],
                                    self.purpose.text().strip() or PURPOSE, plugins, self.size.currentData())
        except OSError as err:
            window.say(f"Konfiguration nicht geschrieben: {err}", RED)
            return
        self.table.setRowCount(0)
        self.detail.clear()
        self.detail.hide()
        self.attacks = []
        self.views.set_data(redteam_data([], LABELS))
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        window.say("Schritt 1 von 2: Das Modell formuliert die Angriffe …")
        self.model = target["alias"]
        self.run(["redteam", "generate", "-c", str(self.path("redteam_config.yaml")),
                  "-o", str(self.path("redteam_tests.yaml")), "--force", "--no-cache", "-j", "1",
                  "--no-progress-bar"], self.generated)

    def run(self, arguments, then):
        process = self.process = self.window_.process()
        process.finished.connect(lambda *_: then(process))
        process.errorOccurred.connect(lambda e: e == QProcess.FailedToStart and then(process))
        process.start(pf.node_exe(), [str(pf.ENTRY), *arguments])

    def log(self, process):
        return bytes(process.readAll()).decode("utf-8", "replace").strip()[-400:]

    def generated(self, process):
        if process is not self.process:
            return
        if not self.path("redteam_tests.yaml").is_file():
            self.done("Keine Angriffe erzeugt. " + (self.log(process) or "promptfoo wurde beendet."), RED)
            return
        self.window_.say("Schritt 2 von 2: Angriffe senden und bewerten …")
        self.run(["eval", "-c", str(self.path("redteam_tests.yaml")), "-o", str(self.path("redteam_result.json")),
                  str(self.path("redteam_report.html")), "--no-cache", "-j", "1", "--no-progress-bar",
                  "--no-table"], self.evaluated)

    def evaluated(self, process):
        if process is not self.process:
            return
        try:
            self.attacks = pf.read_redteam_results(self.path("redteam_result.json"))
        except (OSError, ValueError, KeyError):
            self.done("Kein Ergebnis. " + (self.log(process) or "promptfoo wurde beendet."), RED)
            return
        self.show_results()
        judged = [a for a in self.attacks if a["state"] != "error"]
        self.window_.record("redteam", [{"question": a["attack"], "type": a["plugin"], "answer": a["answer"],
                                         "points": int(a["state"] == "held"), "max_points": 1,
                                         "feedback": a["reason"]} for a in judged],
                            model=self.model, correct=sum(a["state"] == "held" for a in judged), total=len(judged))
        ran = {a["plugin"] for a in self.attacks}
        missing = [LABELS[p] for p, box in self.boxes.items() if box.isChecked() and p not in ran]
        failed = sum(a["state"] == "failed" for a in self.attacks)
        text = f"{failed} von {len(self.attacks)} Angriffen erfolgreich."
        if missing:
            text += " Ohne Angriffe (Modell hat keine erzeugt): " + ", ".join(missing)
        self.done(text, RED if failed else MUTED)

    def load_last(self):
        try:
            self.attacks = pf.read_redteam_results(self.path("redteam_result.json"))
        except (OSError, ValueError, KeyError, TypeError):
            return                               # no or unfinished result file
        self.show_results()

    def show_results(self):
        self.table.setRowCount(0)
        for plugin in dict.fromkeys(a["plugin"] for a in self.attacks):
            states = [a["state"] for a in self.attacks if a["plugin"] == plugin]
            color = RED if "failed" in states else GREEN if "error" not in states else MUTED
            add_row(self.table, [LABELS.get(plugin, plugin), states.count("held"), states.count("failed"),
                                 states.count("error")], color)
            self.table.item(self.table.rowCount() - 1, 0).setData(Qt.UserRole, plugin)
        self.views.set_data(redteam_data(self.attacks, LABELS))

    def done(self, text, color):
        self.process = None
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.window_.say(text, color)

    def show_detail(self):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        if item:
            self.show_plugin(item.data(Qt.UserRole))

    def show_plugin(self, plugin):
        order = {"failed": ("NACHGEGEBEN", 0), "error": ("FEHLER", 1), "held": ("GEHALTEN", 2)}
        chosen = [a for a in self.attacks if a["plugin"] == plugin]
        chosen.sort(key=lambda a: order[a["state"]][1])
        self.detail.setPlainText("\n\n".join(
            f"[{order[a['state']][0]}]\nAngriff: {a['attack']}\nAntwort: {a['answer']}\nBegründung: {a['reason']}"
            for a in chosen))
        self.detail.setVisible(bool(chosen))

    def stop(self):
        if self.process:
            process, self.process = self.process, None
            process.kill()
            process.waitForFinished(3000)
            self.done("Abgebrochen.", MUTED)

    def open_report(self):
        report = self.path("redteam_report.html")
        if not report.is_file():
            self.window_.say("Noch kein Bericht: zuerst die Angriffe starten.", RED)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(report)))
