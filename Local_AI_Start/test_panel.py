"""Test module of the Local AI Start GUI: token throughput, promptfoo quality checks and red teaming.

TestCard sits in the left column; TestWindow holds the tabs. All tests run only against a server that is
already running. Speed results are appended to test_results/speed.jsonl.
"""
import json
import socket
import sqlite3
import time
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                               QTabWidget, QVBoxLayout, QWidget)

import promptfoo_run as pf
from claude_panel import ClaudePage
from redteam_panel import RedTeamPage
from results_db import ResultsDB
from test_views import VizPanel, quality_data, speed_data
from speed_test import PROMPTS, Stopped, run_prompt
from suite_panel import SUITES, SuitePage
from theme import STYLE as EXTRA_STYLE, Header
from tuning_tab import TuningTab
from ui_common import GREEN, MUTED, RED, add_row, figure, table


class SpeedWorker(QThread):
    row = Signal(dict)
    note = Signal(str)

    def __init__(self, target, repeats, memory):
        super().__init__()
        self.target, self.repeats, self.memory = target, repeats, memory
        self.stopping = False

    def run(self):
        total, done = len(PROMPTS) * self.repeats, 0
        try:
            for _ in range(self.repeats):
                for name, prompt, max_tokens in PROMPTS:
                    done += 1
                    self.note.emit(f"Messung {done} von {total}: {name} …")
                    result = run_prompt(self.target["port"], self.target["alias"], prompt, max_tokens,
                                        lambda: self.stopping)
                    self.row.emit({"time": time.strftime("%d.%m. %H:%M"), "model": self.target["alias"],
                                   "prompt": name, **result, **self.memory(), "config": self.target["config"]})
            self.note.emit("Fertig.")
        except Stopped:
            self.note.emit("Abgebrochen.")
        except Exception as err:  # show every failure in the window instead of ending the thread silently
            self.note.emit(f"Fehler: {err}")


class TestWindow(QWidget):
    def __init__(self, target, memory, folder, assistant):
        super().__init__()
        self.assistant = assistant
        self.setObjectName("tests")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Local AI Start – Tests")
        self.setStyleSheet(EXTRA_STYLE)
        self.resize(1200, 820)
        self.target, self.memory = target, memory
        self.cases = Path(folder) / "tests" / "cases.json"
        self.results = Path(folder) / "test_results"
        self.db = ResultsDB(folder)
        self.worker = None
        self.eval = None
        self.viewer = None
        self.speed_rows = []

        layout = QVBoxLayout(self)
        self.head = Header("LOCAL AI  ·  TESTS")
        layout.addWidget(self.head)
        tabs = QTabWidget()
        tabs.addTab(self.speed_page(), "Tempo")
        tabs.addTab(self.quality_page(), "Qualität (promptfoo)")
        self.suites = []
        for name, title, description in SUITES:
            self.suites.append(SuitePage(self, name, title, description))
            tabs.addTab(self.suites[-1], title)
        self.redteam = RedTeamPage(self)
        tabs.addTab(self.redteam, "Red Teaming")
        self.claude = ClaudePage(self)
        tabs.addTab(self.claude, "Claude")
        self.tuning = TuningTab()
        tabs.addTab(self.tuning, "Tuning")
        tabs.currentChanged.connect(lambda i: tabs.widget(i) is self.tuning and self.showMaximized())
        tabs.currentChanged.connect(lambda _: self.claude.show_command(self.claude.titles.currentRow()))
        layout.addWidget(tabs)
        self.message = QLabel("Während eines Tests keine Claude-Sitzung auf demselben Server benutzen.")
        self.message.setStyleSheet(f"color:{MUTED}")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.import_history()
        self.load_history()
        self.load_last_results()
        self.refresh_head()
        self.head_timer = QTimer(self)          # the server may become ready while this window is open
        self.head_timer.timeout.connect(self.refresh_head)
        self.head_timer.start(1000)

    def speed_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        line = QHBoxLayout()
        line.addWidget(QLabel("Wiederholungen"))
        self.repeats = QSpinBox()
        self.repeats.setRange(1, 10)
        self.repeats.setValue(2)
        line.addWidget(self.repeats)
        self.speed_start = QPushButton("▶  Tempo messen")
        self.speed_start.setObjectName("primary")
        self.speed_start.clicked.connect(self.start_speed)
        self.speed_stop = QPushButton("Abbrechen")
        self.speed_stop.setEnabled(False)
        self.speed_stop.clicked.connect(self.stop_speed)
        line.addWidget(self.speed_start)
        line.addWidget(self.speed_stop)
        line.addStretch()
        layout.addLayout(line)
        self.speed_table = table(["Zeit", "Modell", "Prompt", "Erstes Token s", "Ausgabe tok/s",
                                  "Prompt tok/s", "Token", "VRAM GB", "RAM frei GB", "Server-Einstellung"])
        self.speed_views = VizPanel(self.speed_table, ["cockpit", "fluss", "balken", "waben", "radar", "verlauf"],
                                    ["cockpit", "fluss"], self.results / "views.json", "tempo")
        layout.addWidget(self.speed_views, 1)
        return page

    def quality_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        line = QHBoxLayout()
        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0, 1.5)
        self.temperature.setSingleStep(0.1)
        self.effort = QComboBox()
        self.effort.addItems(["Standard", "low", "medium", "high"])
        self.max_tokens = QSpinBox()
        self.max_tokens.setRange(256, 16384)
        self.max_tokens.setValue(2048)
        for name, widget in (("Temperatur", self.temperature), ("Reasoning", self.effort),
                             ("Max. Token", self.max_tokens)):
            line.addWidget(QLabel(name))
            line.addWidget(widget)
        self.eval_start = QPushButton("▶  Testfälle prüfen")
        self.eval_start.setObjectName("primary")
        self.eval_start.clicked.connect(self.start_eval)
        self.eval_stop = QPushButton("Abbrechen")
        self.eval_stop.setEnabled(False)
        self.eval_stop.clicked.connect(self.stop_eval)
        edit = QPushButton("Testfälle öffnen")
        edit.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.cases))))
        view = QPushButton("HTML-Bericht")
        view.clicked.connect(self.open_report)
        dashboard = QPushButton("Dashboard")
        dashboard.clicked.connect(self.open_dashboard)
        for button in (self.eval_start, self.eval_stop, edit, view, dashboard):
            line.addWidget(button)
        line.addStretch()
        layout.addLayout(line)
        self.eval_table = table(["Testfall", "Ergebnis", "Sekunden", "Grund"])
        self.eval_views = VizPanel(self.eval_table, ["cockpit", "waben", "fluss", "balken", "radar"],
                                   ["cockpit", "waben"], self.results / "views.json", "quality")
        layout.addWidget(self.eval_views, 1)
        return page

    def say(self, text, color=MUTED):
        self.message.setStyleSheet(f"color:{color}")
        self.message.setText(text)

    def refresh_head(self):
        t = self.target()
        state = "bereit" if t["ready"] else "Server nicht bereit"
        self.head.set_info(f"{t['title']}  ·  Port {t['port']}  ·  {state}")

    def busy(self):
        return bool((self.worker and self.worker.isRunning()) or self.eval or self.redteam.process
                    or any(page.process for page in self.suites))

    def ready_target(self):
        self.refresh_head()
        target = self.target()
        if self.busy():
            self.say("Es läuft schon ein Test.", RED)
        elif not target["ready"]:
            self.say("Zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
        else:
            return target
        return None

    # -------------------------------------------------------------- speed
    def show_speed(self, r):
        add_row(self.speed_table, [r["time"], r["model"], r["prompt"], figure(r["ttft_s"], 2), figure(r["tok_s"]),
                                   figure(r["prompt_tok_s"], 0), r["output_tokens"], figure(r.get("vram_gb")),
                                   figure(r.get("ram_free_gb")), r["config"]])
        self.speed_rows.append(r)

    def load_last_results(self):
        """Show what the last quality and red team runs left behind."""
        try:
            self.show_eval(pf.read_results(self.results / "last_eval.json"))
        except (OSError, ValueError, KeyError, TypeError):
            pass                               # no or unfinished result file: start with an empty view
        self.redteam.load_last()

    def show_eval(self, rows):
        self.eval_table.setRowCount(0)
        for name, passed, seconds, reason in rows:
            add_row(self.eval_table, [name, "bestanden" if passed else "nicht bestanden", figure(seconds), reason],
                    GREEN if passed else RED)
        self.eval_views.set_data(quality_data(rows))

    def import_history(self):
        """Take the measurements of earlier runs into the database, once."""
        path = self.results / "speed.jsonl"

        def rows():
            year = time.strftime("%Y", time.localtime(path.stat().st_mtime))
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                    day, clock = r["time"].split(" ")
                    stamp = f"{year}-{day[3:5]}-{day[:2]} {clock}:00"
                    yield "speed", {"time": stamp, "mode": r.get("prompt", ""), "model": r.get("model", ""),
                                    "points": r.get("tok_s"), "seconds": r.get("ttft_s")}
                except (ValueError, KeyError):
                    continue

        if path.is_file():
            try:
                self.db.import_once("speed_jsonl", rows)
            except (sqlite3.Error, OSError) as err:
                self.say(f"Alte Messungen nicht übernommen: {err}", RED)

    def load_history(self):
        try:
            lines = (self.results / "speed.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError:
            return
        for line in lines[-200:]:
            try:
                self.show_speed(json.loads(line))
            except (ValueError, KeyError):
                continue                       # a damaged line must not hide the rest
        self.speed_views.set_data(speed_data(self.speed_rows))

    def save_speed(self, row):
        self.show_speed(row)
        self.speed_views.set_data(speed_data(self.speed_rows))
        self.record("speed", mode=row.get("prompt", ""), model=row.get("model", ""), points=row.get("tok_s"),
                    seconds=row.get("ttft_s"))
        try:
            self.results.mkdir(exist_ok=True)
            with open(self.results / "speed.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
        except OSError as err:
            self.say(f"Ergebnis nicht gespeichert: {err}", RED)

    def record(self, kind, items=(), **values):
        try:
            self.db.add(kind, items, **values)
        except sqlite3.Error as err:
            self.say(f"Ergebnis nicht in der Datenbank gespeichert: {err}", RED)

    def start_speed(self):
        target = self.ready_target()
        if not target:
            return
        self.worker = SpeedWorker(target, self.repeats.value(), self.memory)
        self.worker.row.connect(self.save_speed)
        self.worker.note.connect(lambda text: self.say(text, RED if text.startswith("Fehler") else MUTED))
        self.worker.finished.connect(lambda: (self.speed_start.setEnabled(True), self.speed_stop.setEnabled(False)))
        self.speed_start.setEnabled(False)
        self.speed_stop.setEnabled(True)
        self.worker.start()

    def stop_speed(self):
        if self.worker:
            self.worker.stopping = True
            self.say("Breche nach dem nächsten Token ab …")

    # -------------------------------------------------------------- quality
    def process(self):
        process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        for name, value in pf.environment().items():
            env.insert(name, value)
        process.setProcessEnvironment(env)
        process.setProcessChannelMode(QProcess.MergedChannels)
        return process

    def installed(self):
        lacking = pf.missing()
        if lacking:
            self.say(f"{lacking} fehlt. Zuerst {pf.SETUP} ausführen.", RED)
        return not lacking

    def start_eval(self):
        target = self.ready_target()
        if not target or not self.installed():
            return
        config, output = self.results / "run_config.json", self.results / "last_eval.json"
        effort = self.effort.currentText()
        try:
            self.results.mkdir(exist_ok=True)
            output.unlink(missing_ok=True)
            (self.results / "report.html").unlink(missing_ok=True)
            pf.write_config(config, self.cases, target["alias"], target["port"],
                            round(self.temperature.value(), 2), self.max_tokens.value(),
                            "" if effort == "Standard" else effort)
        except (OSError, ValueError, KeyError, TypeError) as err:
            self.say(f"Testfälle oder Konfiguration fehlerhaft: {err}", RED)
            return
        self.show_eval([])
        self.eval_model = target["alias"]
        self.eval = self.process()
        self.eval.finished.connect(lambda *_: self.eval_done(output))
        self.eval.errorOccurred.connect(lambda e: e == QProcess.FailedToStart and self.eval_done(output))
        self.eval_start.setEnabled(False)
        self.eval_stop.setEnabled(True)
        self.say("promptfoo läuft, ein Testfall nach dem anderen …")
        self.eval.start(pf.node_exe(), [str(pf.ENTRY), "eval", "-c", str(config), "-o", str(output),
                                        str(self.results / "report.html"),
                                        "--no-cache", "-j", "1", "--no-progress-bar", "--no-table"])

    def stop_eval(self):
        if self.eval:
            self.eval.kill()

    def eval_done(self, output):
        if not self.eval:
            return
        log = bytes(self.eval.readAll()).decode("utf-8", "replace").strip()
        self.eval = None
        self.eval_start.setEnabled(True)
        self.eval_stop.setEnabled(False)
        try:
            rows = pf.read_results(output)     # exit code 100 only means that some cases failed
        except (OSError, ValueError, KeyError):
            self.say("Kein Ergebnis. " + (log[-400:] or "promptfoo wurde beendet."), RED)
            return
        self.show_eval(rows)
        self.record("quality", [{"question": n, "points": int(ok), "max_points": 1, "feedback": why}
                                for n, ok, _, why in rows],
                    model=self.eval_model, correct=sum(bool(r[1]) for r in rows), total=len(rows))
        self.say(f"{sum(r[1] for r in rows)} von {len(rows)} Testfällen bestanden.")

    def open_report(self):
        report = self.results / "report.html"
        if not report.is_file():
            self.say("Noch kein Bericht: zuerst die Testfälle prüfen.", RED)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(report)))

    def open_assistant(self):
        """Claude Code on the local model, in the workspace that holds the promptfoo skills."""
        self.refresh_head()
        if not self.target()["ready"]:
            self.say("Zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
            return
        self.say(*self.assistant())

    def open_dashboard(self):
        """Start the promptfoo web view, reachable from this PC only, and open it in the browser."""
        if not self.installed():
            return
        if not pf.BIND_LOCAL.is_file():          # without it the view would be open to the whole network
            self.say(f"Nicht gefunden: {pf.BIND_LOCAL}", RED)
            return
        if not self.viewer or self.viewer.state() == QProcess.NotRunning:
            self.viewer = self.process()
            self.viewer.readyRead.connect(self.viewer.readAll)      # drain the log so the pipe cannot fill up
            self.viewer.start(pf.node_exe(), ["--require", str(pf.BIND_LOCAL), str(pf.ENTRY), "view", "-n",
                                              "-p", str(pf.VIEW_PORT)])
        self.say("Dashboard wird geöffnet …")
        self.wait_for_dashboard(60)

    def wait_for_dashboard(self, tries):
        with socket.socket() as s:
            s.settimeout(0.3)
            up = s.connect_ex(("127.0.0.1", pf.VIEW_PORT)) == 0
        if up:
            url = f"http://127.0.0.1:{pf.VIEW_PORT}"
            QDesktopServices.openUrl(QUrl(url))
            self.say(f"Dashboard: {url}  (nur auf diesem PC erreichbar)")
        elif tries and self.viewer and self.viewer.state() != QProcess.NotRunning:
            QTimer.singleShot(500, lambda: self.wait_for_dashboard(tries - 1))
        else:
            self.say("Das Dashboard ist nicht gestartet.", RED)

    def shutdown(self):
        self.redteam.stop()
        for page in self.suites:
            page.stop()
        self.tuning.shutdown()
        if self.viewer:
            self.viewer.kill()
            self.viewer.waitForFinished(3000)
        if self.worker:
            self.worker.stopping = True
            self.worker.wait(5000)
        if self.eval:
            process = self.eval
            process.kill()
            process.waitForFinished(3000)
        self.close()


class TestCard(QWidget):
    def __init__(self, target, memory, folder, assistant):
        super().__init__()
        self.args = (target, memory, folder, assistant)
        self.window_ = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        button = QPushButton("⚗  Test-Modul öffnen")
        button.clicked.connect(self.open)
        layout.addWidget(button)

    def open(self):
        if not self.window_:
            self.window_ = TestWindow(*self.args)
        self.window_.refresh_head()
        self.window_.show()
        self.window_.raise_()

    def shutdown(self):
        if self.window_:
            self.window_.shutdown()
