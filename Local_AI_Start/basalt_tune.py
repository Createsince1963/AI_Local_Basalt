"""Window of the Basalt auto-tune, in the look of the Local AI Start sub windows."""
import sqlite3
import time
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit,
                               QPushButton, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

import tune_report
from load_view import LoadCard
from preflight import check_before_start
from results_db import ResultsDB
from score_panel import AMBER, CYAN, GREEN as OK, VIOLET
from theme import STYLE, Header
from tune_charts import Columns, Curves
from ui_common import GREEN, MUTED, RED, add_row, figure, table

from core import basalt as BS              # tuning_hub is on sys.path (tuning_tab.py)
from core import basalt_tune as BT
from core.tune_store import TuneStore

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "test_results"            # tuning.db, server logs and the report


class Worker(QThread):
    message = Signal(str)
    trial = Signal(dict)
    done = Signal(dict)
    failed = Signal(str)

    def __init__(self, alias, level, temp_limit):
        super().__init__()
        self.alias, self.level, self.temp_limit = alias, level, temp_limit

    def run(self):
        try:
            tuner = BT.Tuner(self.alias, self.level, store=TuneStore(RESULTS), temp_limit=self.temp_limit,
                             log=self.message.emit, on_trial=self.trial.emit, cancelled=self.isInterruptionRequested)
            self.done.emit(tuner.run())
        except BT.Cancelled:
            self.failed.emit("Abgebrochen. Es wurde nichts geändert.")
        except Exception as e:                       # a worker thread must report, never die silently
            self.failed.emit(f"{type(e).__name__}: {e}")


class BasaltTuneDialog(QDialog):
    def __init__(self, parent=None, alias=""):
        super().__init__(parent)
        self.setObjectName("tests")
        self.setStyleSheet("QWidget { color:#e6ecff }" + STYLE)
        self.setWindowTitle("Basalt Auto-Tune")
        self.resize(1200, 920)
        self.worker, self.result, self.alias = None, None, ""
        self.preparing = False       # memory steps before a test or server start are running
        self.blocked = False         # the status line says "server still running"
        layout = QVBoxLayout(self)
        self.header = Header("BASALT AUTO-TUNE")
        layout.addWidget(self.header)
        bar = QHBoxLayout()
        self.model = QComboBox()
        for entry in BS.entries():
            self.model.addItem(entry["alias"], entry["alias"])
        self.model.setCurrentIndex(max(0, self.model.findData(alias)))
        self.level = QComboBox()
        for label, key in (("Schnell: KV, Spec", "quick"), ("Mittel: + Kontext, Temperature", "medium"),
                           ("Gründlich: Temperature 3-fach", "thorough")):
            self.level.addItem(label, key)
        self.level.setCurrentIndex(1)
        self.btn_start = QPushButton("Test starten")
        self.btn_start.setObjectName("primary")
        self.btn_cancel = QPushButton("Abbrechen")
        self.btn_apply = QPushButton("Übernehmen")
        self.btn_start.clicked.connect(self.start)
        self.btn_cancel.clicked.connect(self.cancel)
        self.btn_apply.clicked.connect(self.apply)
        self.btn_report = QPushButton("Bericht")
        self.btn_report.clicked.connect(self.report)
        for w in (QLabel("Modell"), self.model, QLabel("Gründlichkeit"), self.level):
            bar.addWidget(w)
        bar.addStretch()
        for w in (self.btn_start, self.btn_cancel, self.btn_apply, self.btn_report):
            bar.addWidget(w)
        self.limit = QSpinBox()
        self.limit.setRange(60, 95)
        self.limit.setValue(int(BT.TEMP_LIMIT))
        self.limit.setSuffix(" °C")
        bar.insertWidget(4, QLabel("GPU-Grenze"))
        bar.insertWidget(5, self.limit)
        layout.addLayout(bar)
        server = QHBoxLayout()                  # own row, so nothing gets crowded in the bar above
        self.server_state = QLabel()
        self.btn_server_start = QPushButton("▶  Server starten")
        self.btn_server_stop = QPushButton("■  Server stoppen")
        self.btn_server_start.clicked.connect(self.start_server)
        self.btn_server_stop.clicked.connect(self.stop_server)
        server.addWidget(self.server_state)
        server.addStretch()
        server.addWidget(self.btn_server_start)
        server.addWidget(self.btn_server_stop)
        layout.addLayout(server)
        self.status = QLabel("Vor dem Test den Basalt-Server stoppen. Ein Lauf lädt das Modell "
                             "mehrfach und kann lange dauern.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.table = table(["Variante", "Status", "Ausgabe tok/s", "Prompt tok/s", "Qualität", "Laden s", "VRAM GB",
                            "GPU °C", "Grund / nicht bestanden"])
        self.bars = Columns("Varianten dieses Laufs", [("Ausgabe tok/s", CYAN), ("Qualität %", OK)])
        self.curves = Curves()
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMaximumHeight(90)
        self.table.setMinimumHeight(210)
        self.bars.setMinimumHeight(170)
        self.curves.setMinimumHeight(140)
        self._page("Lauf", (self.table, 3), (self.bars, 2), (self.curves, 1), (self.console, 0))
        self.speed_history = Columns("Tuning-Entwicklung: Tempo je Lauf", [("Start", VIOLET), ("Beste", CYAN)])
        self.quality_history = Columns("Tuning-Entwicklung: Qualität je Lauf", [("Start %", VIOLET), ("Beste %", OK)])
        self.runs = table(["Lauf", "Start", "Stufe", "Status", "Start tok/s", "Beste tok/s", "Qualität", "Variante"])
        self._page("Verlauf", (self.speed_history, 2), (self.quality_history, 2), (self.runs, 2))
        self.other_speed = Columns("Tempo-Tests je Tag (Mittel)", [("tok/s", CYAN)])
        self.other_quality = Columns("Qualitäts- und Angriffstests je Tag", [("Qualität %", OK), ("Angriffe %", AMBER)])
        hint = QLabel("Zusatzinfo aus den Tests im Hauptprogramm. Sie fließt nicht in die Auswahl des Auto-Tune ein, "
                      "weil Aufgaben und Einstellungen andere sind.")
        hint.setWordWrap(True)
        self._page("Andere Tests", (hint, 0), (self.other_speed, 1), (self.other_quality, 1))
        self.store = TuneStore(RESULTS)
        self.store.close_stale_runs()
        self.trial_ids = []
        self.table.itemSelectionChanged.connect(self.show_samples)
        self.model.currentIndexChanged.connect(self.load_model)
        self.card = LoadCard(self)   # same memory and loading dialog as a start from the main window
        self.load_model()
        self._buttons()
        self.server_timer = QTimer(self)        # follows the server state of the main window
        self.server_timer.timeout.connect(self.update_server)
        self.server_timer.start(1000)

    # ---------------------------------------------------------------- Basalt server (run by the main window)
    @staticmethod
    def main_window():
        return next((w for w in QApplication.topLevelWidgets()
                     if hasattr(w, "procs") and hasattr(w, "start_server")), None)     # not this dialog itself

    def server_running(self, main):
        proc = main.procs.get("basalt")
        return main.states["basalt"] != "off" or bool(proc and proc.poll() is None)

    def update_server(self):
        main, busy = self.main_window(), self.worker is not None or self.preparing
        if main is None:
            self.server_state.setText("Server-Steuerung nur aus Local AI Start heraus möglich")
            self.btn_server_start.setEnabled(False)
            self.btn_server_stop.setEnabled(False)
            return
        running = self.server_running(main)
        if main.states["basalt"] == "ready":
            self.card.ready()
        elif not running and not self.preparing:
            self.card.fail("Der Server wurde beendet. Details in logs/basalt_server.log.")
        if self.blocked and not running and not BS.health(BS.base_url()):
            self.say("Basalt-Server gestoppt. Der Test kann gestartet werden.", GREEN)
        if not running:
            text, color = "○  Basalt-Server gestoppt", MUTED
        elif main.states["basalt"] == "ready":
            text, color = "●  Basalt-Server läuft", GREEN
        else:
            text, color = "◌  Basalt-Server startet …", CYAN
        self.server_state.setText(text)
        self.server_state.setStyleSheet(f"color:{color}")
        self.btn_server_start.setEnabled(not busy and not running and self.model.currentData() is not None)
        self.btn_server_stop.setEnabled(not busy and running)

    def start_server(self):
        main = self.main_window()
        if main is None:
            return
        alias = self.model.currentData()
        self.preparing = True                            # the memory check keeps the event loop running
        self._buttons()
        try:
            main.start_server(alias, self.card)
        except KeyError:
            self.say(f"'{alias}' ist im Hauptfenster nicht als Modell angelegt.", RED)
        else:
            self.say(main.message.text())
        finally:
            self.preparing = False
            self._buttons()

    def stop_server(self):
        main = self.main_window()
        if main is None:
            return
        main.stop_server("basalt", self)
        if BS.health(BS.base_url()):
            self.say(main.message.text(), RED)
        else:
            main.states["basalt"] = "off"                # do not wait for the next poll
            main.refresh()
            self.say("Basalt-Server gestoppt. Der Test kann gestartet werden.", GREEN)
        self.update_server()

    def _page(self, title, *widgets):
        page = QWidget()
        box = QVBoxLayout(page)
        for widget, stretch in widgets:
            box.addWidget(widget, stretch)
        self.tabs.addTab(page, title)

    # ---------------------------------------------------------------- stored data
    def load_model(self):
        """Show what is stored for the chosen model: last run, history and the other tests."""
        if self.worker is not None or self.preparing:
            return
        self.alias = self.model.currentData()
        self.result = self.store.last_result(self.alias)
        runs = self.store.runs(self.alias)
        self.clear_run()
        if runs:
            for trial in self.store.trials(runs[-1]["id"]):
                self.add_trial_row(trial)
        self.show_history(runs)
        self.show_other_tests()
        if self.result:
            self.say(f"Letzter fertiger Lauf vom {self.result['when']}: {self.result['best']['label']} kann übernommen werden.")
        self._buttons()

    def clear_run(self):
        self.table.setRowCount(0)
        self.trial_ids, self.chart = [], []
        self.bars.set_data([])
        self.curves.set_data([])

    def add_trial_row(self, t):
        note = t.get("reason") or ", ".join(sorted({c["name"] for c in self.store.cases(t["id"]) if not c["passed"]}))
        quality = "–" if t.get("passed") is None else f"{t['passed']}/{t['total']}"
        add_row(self.table, [t["label"], tune_report.STATUS.get(t["status"], t["status"]), figure(t.get("gen_tps")),
                             figure(t.get("prompt_tps")), quality, figure(t.get("load_s")),
                             figure(t.get("vram_max_gb")), figure(t.get("gpu_temp_max"), 0), note],
                None if t["status"] == "ok" else RED)
        self.trial_ids.append(t["id"])
        if t["status"] == "ok":
            share = 100 * t["passed"] / t["total"] if t.get("total") else None
            self.chart.append((t["label"], [t.get("gen_tps"), share], ""))
            self.bars.set_data(self.chart)

    def show_samples(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.trial_ids):
            self.curves.set_data(self.store.samples(self.trial_ids[row]))

    def show_history(self, runs):
        def share(passed, total):
            return 100 * passed / total if total else None
        def day(stamp):
            return f"{stamp[8:10]}.{stamp[5:7]}. {stamp[11:16]}"
        done = [r for r in runs if r["status"] == "done"]
        self.speed_history.set_data([(day(r["started"]), [r["base_tps"], r["best_tps"]], "") for r in done])
        self.quality_history.set_data([(day(r["started"]), [share(r["base_passed"], r["total"]),
                                                             share(r["best_passed"], r["total"])], "") for r in done])
        self.runs.setRowCount(0)
        for r in runs:
            add_row(self.runs, [r["id"], r["started"], r["level"], tune_report.STATUS.get(r["status"], r["status"]),
                                figure(r["base_tps"]), figure(r["best_tps"]),
                                "–" if r["best_passed"] is None else f"{r['best_passed']}/{r['total']}",
                                r["best_label"] or r["reason"]], None if r["status"] == "done" else MUTED)

    def show_other_tests(self):
        try:
            rows = [r for r in ResultsDB(HERE).rows("speed", "quality", "redteam") if r["model"] == self.alias]
        except (sqlite3.Error, OSError) as e:
            self.say(f"Andere Tests nicht lesbar: {e}", RED)
            return
        days = {}
        for r in rows:
            values = days.setdefault(r["time"][:10], {"speed": [], "quality": [], "redteam": []})
            if r["kind"] == "speed" and r["points"]:
                values["speed"].append(r["points"])
            elif r["total"]:
                values[r["kind"]].append(100 * (r["correct"] or 0) / r["total"])

        def mean(values):
            return sum(values) / len(values) if values else None
        order = sorted(days.items())
        self.other_speed.set_data([(f"{d[8:]}.{d[5:7]}.", [mean(v["speed"])], "") for d, v in order if v["speed"]])
        self.other_quality.set_data([(f"{d[8:]}.{d[5:7]}.", [mean(v["quality"]), mean(v["redteam"])], "")
                                     for d, v in order if v["quality"] or v["redteam"]])

    def report(self):
        try:
            path = tune_report.write(self.store, RESULTS / "tuning_report.html")
        except (OSError, sqlite3.Error) as e:
            self.say(f"Bericht nicht erstellt: {e}", RED)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _buttons(self):
        busy = self.worker is not None or self.preparing
        self.btn_start.setEnabled(not busy and self.model.count() > 0)
        self.btn_cancel.setEnabled(busy)
        self.btn_apply.setEnabled(not busy and self.result is not None)
        self.model.setEnabled(not busy)
        self.level.setEnabled(not busy)
        self.update_server()

    def say(self, text, color=None):
        self.blocked = False
        self.status.setText(text)
        self.status.setStyleSheet(f"color:{color}" if color else "")
        self.console.appendPlainText(f"{time.strftime('%H:%M:%S')}  {text}")

    def start(self):
        if BS.health(BS.base_url()):
            self.say("Der Basalt-Server läuft noch. Bitte mit „Server stoppen“ beenden, der Test braucht den ganzen VRAM.", RED)
            self.blocked = True
            return
        if not self.prepare_memory():
            return
        self.alias, self.result = self.model.currentData(), None
        self.clear_run()
        self.tabs.setCurrentIndex(0)
        self.worker = Worker(self.alias, self.level.currentData(), float(self.limit.value()))
        self.worker.message.connect(self.say)
        self.worker.trial.connect(self.show_trial)
        self.worker.done.connect(self.done_)
        self.worker.failed.connect(lambda text: self.say(text, RED))
        self.worker.finished.connect(self.finished_)
        self.worker.start()
        self._buttons()

    def prepare_memory(self):
        """Steps 1 and 2 of a model start (measure and free RAM/VRAM) before the test server loads."""
        main = self.main_window()
        if main is not None and main.checking:
            self.say("Ein Serverstart wird gerade vorbereitet, bitte kurz warten.", RED)
            return False
        self.preparing = True
        if main is not None:
            main.checking = True             # no server start from the main window in the meantime
        self._buttons()
        try:
            allowed = check_before_start(self.card, "basalt", self.model.currentData())
        finally:
            self.preparing = False
            if main is not None:
                main.checking = False
            self._buttons()
        if not allowed or (main is not None and main.closing):
            self.card.hide()
            self.say("Test abgebrochen.", RED)
            return False
        self.card.close_soon()
        return True

    def show_trial(self, t):
        runs = self.store.runs(self.alias)
        stored = self.store.trials(runs[-1]["id"])
        self.add_trial_row(stored[-1])
        self.curves.set_data(self.store.samples(stored[-1]["id"]))

    def done_(self, result):
        self.result = result
        base, best = result["baseline"], result["best"]
        values = {k: "Standard" if best["settings"].get(k) is None else best["settings"][k]
                  for k in ("kv", "spec", "max-context")}
        text = (f"Fertig. Beste Variante: {best['label']} ({base['gen_tps']} → {best['gen_tps']} tok/s, Qualität "
                f"{base['passed']} → {best['passed']}/{best['total']}). KV {values['kv']}, Spec {values['spec']}, "
                f"Kontext {values['max-context']}")
        if result["temperature"] is not None:
            text += f", Temperature {result['temperature']}"
        self.say(text + ".", GREEN)

    def finished_(self):
        self.worker = None
        if self.result is None:                 # cancelled or failed: the last finished run stays applicable
            self.result = self.store.last_result(self.alias)
        self.show_history(self.store.runs(self.alias))
        self._buttons()

    def cancel(self):
        if self.worker:
            self.worker.requestInterruption()
            self.say("Wird abgebrochen, der Testserver wird beendet ...")

    def apply(self):
        settings, temperature = self.result["best"]["settings"], self.result["temperature"]
        question = f"Werte für '{self.alias}' in basalt_config.json schreiben? Die alte Datei wird gesichert."
        if QMessageBox.question(self, "Übernehmen", question) != QMessageBox.Yes:
            return
        try:
            backup = BT.apply(self.alias, settings, temperature)
        except (OSError, ValueError, KeyError, StopIteration) as e:
            self.say(f"Nicht gespeichert: {e}", RED)
            return
        self.say(f"Gespeichert. Sicherung: {backup.name}. Gilt beim nächsten Serverstart.", GREEN)

    def shutdown(self):
        """Stop a running test, so that no test server stays behind."""
        if self.worker:
            self.worker.requestInterruption()
            self.worker.wait(120000)

    def reject(self):
        if self.preparing:                     # Esc or close during the memory steps only cancels them
            self.card.cancelled = True
            return
        if self.worker:
            self.cancel()
            return
        super().reject()
