"""Local AI Start: pick Strata or Basalt, start its server, then open Claude Code against it.

Style follows the AI Hub (startup screen in splash.py). Claude itself is launched through the existing
.bat files in the parent folder, so environment settings live in one place only.
Requires PySide6 and psutil (shared runtime D:\\@AI Tools\\@Runtime\\python).
"""
import json
import os
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import psutil
import PySide6
from PySide6.QtCore import QSettings, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QMainWindow, QMessageBox, QProgressBar, QPushButton, QVBoxLayout, QWidget)

from cad_panel import CadCard
from preflight import check_before_start
from live_view import LivePoller, LiveView
from splash import HeaderLogo, Splash

BG, CARD, BORDER, TEXT, MUTED = "#0a1024", "#101a38", "#22305a", "#e8edfb", "#8a97bd"
CY, GR, AM, RD = "#35d0ff", "#22c55e", "#f59e0b", "#ef4444"

HERE = Path(__file__).resolve().parent
BASE = HERE.parent                                              # C:\Temp\AI Modell
TOOLS = Path(os.environ.get("LOCALAI_TOOLS", r"D:\@AI Tools"))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)

ENGINES = {
    "strata": {
        "title": "Strata", "info": "AI Hub  ·  Qwen4 35B compact  ·  Port 8080", "port": 8080,
        "need": TOOLS / "Strata" / "start_strata_server.bat", "claude": BASE / "Claude_Local.bat",
    },
    "basalt": {
        "title": "Basalt", "info": "Qwen4 35B NVFP4 Uncensored  ·  Port 8081", "port": 8081,
        "need": BASE / "Basalt" / "bin" / "basalt.exe", "claude": BASE / "Claude_Basalt.bat",
    },
}


def health(key):
    """Return 'ready', 'loading' or 'off' for one engine."""
    port = ENGINES[key]["port"]
    with socket.socket() as s:
        s.settimeout(0.4)
        if s.connect_ex(("127.0.0.1", port)) != 0:
            return "off"
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as r:
            data = json.load(r)
    except Exception:  # port is open but the server does not answer yet
        return "loading"
    if key == "strata" and data.get("service") != "strata":
        return "loading"
    return "ready" if data.get("loaded") else "loading"


def gpu_memory():
    """Return (used_gb, total_gb) from nvidia-smi, or None."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW).stdout
        used, total = (float(x) / 1024 for x in out.splitlines()[0].split(","))
        return used, total
    except Exception:
        return None


class Poller(QThread):
    status = Signal(dict)

    def __init__(self):
        super().__init__()
        self.running = True

    def run(self):
        while self.running:
            mem = psutil.virtual_memory()
            self.status.emit({"states": {k: health(k) for k in ENGINES}, "gpu": gpu_memory(),
                              "ram": (mem.available / 2**30, mem.total / 2**30)})
            for _ in range(20):
                if not self.running:
                    return
                self.msleep(100)


def startup_checks():
    """Rows of the splash screen: (icon, name, function returning (state, detail))."""

    def files(*paths):
        missing = [p.name for p in paths if not p.exists()]
        if missing:
            return "warn", "Nicht gefunden: " + ", ".join(missing)
        return "ok", ", ".join(p.name for p in paths)

    def runtime():
        return "ok", f"Python {sys.version.split()[0]}  ·  PySide6 {PySide6.__version__}"

    def gpu():
        memory = gpu_memory()
        return ("ok", f"{memory[0]:.1f} / {memory[1]:.0f} GB VRAM belegt") if memory else ("warn", "nvidia-smi fehlt")

    def ram():
        mem = psutil.virtual_memory()
        return "ok", f"{mem.available / 2**30:.1f} GB frei von {mem.total / 2**30:.0f} GB"

    def servers():
        text = {"ready": "bereit", "loading": "lädt", "off": "aus"}
        return "ok", "  ·  ".join(f"{e['title']}: {text[health(k)]}" for k, e in ENGINES.items())

    return [
        ("terminal", "Laufzeit", runtime),
        ("sliders", "Claude-Startdateien",
         lambda: files(BASE / "Claude_Local.bat", BASE / "Claude_Basalt.bat", BASE / "Claude_Online.bat")),
        ("chip", "Basalt-Engine", lambda: files(ENGINES["basalt"]["need"], BASE / "Basalt" / "basalt_config.json")),
        ("box", "Strata-Engine", lambda: files(ENGINES["strata"]["need"])),
        ("gauge", "Grafikkarte", gpu),
        ("memory", "Arbeitsspeicher", ram),
        ("server", "Server", servers),
    ]


def card():
    frame = QFrame()
    frame.setObjectName("card")
    return frame, QVBoxLayout(frame)


def server_processes(key, port):
    """The process listening on the port, if it belongs to the engine `key` (name, path or command line)."""
    found = {}
    for c in psutil.net_connections(kind="tcp"):
        if c.status != psutil.CONN_LISTEN or not c.laddr or c.laddr.port != port or not c.pid:
            continue
        proc = psutil.Process(c.pid)
        with proc.oneshot():
            identity = " ".join([proc.name(), proc.exe(), *proc.cmdline()]).lower()
        if key not in identity:                    # some other program uses the port: leave it alone
            continue
        parent = proc.parent()
        while parent and parent.name().lower().startswith(key):     # e.g. basalt.exe above its server process
            proc, parent = parent, parent.parent()
        found[proc.pid] = proc
    return list(found.values())


def stop_trees(roots):
    """Terminates the processes and their children; returns those that are still alive."""
    procs = []
    for root in roots:
        procs += [*root.children(recursive=True), root]
    for proc in procs:
        try:
            proc.kill()
        except psutil.NoSuchProcess:
            pass
    return psutil.wait_procs(procs, timeout=5)[1]


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Local AI Start")
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1400, screen.width()), min(800, screen.height() - 40))
        self.settings = QSettings(str(HERE / "settings.ini"), QSettings.IniFormat)
        self.states = {k: "off" for k in ENGINES}
        self.procs = {}              # key -> Popen of a server started by this window
        self.checking = False
        self.pending = None          # engine whose Claude starts as soon as it is ready
        self.free_ram = None

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)               # controls on the left, live dashboard on the right
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(14)
        left = QWidget()
        left.setMinimumWidth(660)
        outer.addWidget(left)
        v = QVBoxLayout(left)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(12)
        v.addWidget(HeaderLogo())

        row = QHBoxLayout()
        self.group = QButtonGroup(self)
        self.buttons, self.chips = {}, {}
        for key, e in ENGINES.items():
            f, lay = card()
            b = QPushButton(e["title"])
            b.setObjectName("engine")
            b.setCheckable(True)
            b.clicked.connect(self.refresh)
            self.group.addButton(b)
            info = QLabel(e["info"])
            info.setStyleSheet(f"color:{MUTED};font-size:12px")
            info.setWordWrap(True)
            chip = QLabel("…")
            chip.setObjectName("chip")
            chip.setAlignment(Qt.AlignCenter)
            for w in (b, info, chip):
                lay.addWidget(w)
            self.buttons[key], self.chips[key] = b, chip
            row.addWidget(f)
        v.addLayout(row)
        self.buttons.get(self.settings.value("engine", "strata"), self.buttons["strata"]).setChecked(True)

        f, lay = card()
        self.bars = {}
        for key, name in (("ram", "RAM"), ("gpu", "VRAM")):
            line = QHBoxLayout()
            lab = QLabel(name)
            lab.setFixedWidth(52)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setTextVisible(False)
            bar.setFixedHeight(8)
            val = QLabel("–")
            val.setFixedWidth(170)
            val.setAlignment(Qt.AlignRight)
            val.setStyleSheet(f"color:{MUTED}")
            for w in (lab, bar, val):
                line.addWidget(w)
            lay.addLayout(line)
            self.bars[key] = (bar, val)
        v.addWidget(f)

        self.live = LiveView(ENGINES["basalt"]["port"])
        outer.addWidget(self.live, 1)
        self.live_poller = LivePoller({e["title"]: e["port"] for e in ENGINES.values()},
                                      {k: (e["title"], e["port"]) for k, e in ENGINES.items()}, BASE.anchor or "/")
        self.live_poller.data.connect(self.live.update_data)

        f, lay = card()
        lay.addWidget(QLabel("Projektordner für Claude"))
        line = QHBoxLayout()
        self.folder = QLineEdit(self.settings.value("folder", str(BASE / "Workspace")))
        pick = QPushButton("Wählen …")
        pick.clicked.connect(self.pick_folder)
        line.addWidget(self.folder)
        line.addWidget(pick)
        lay.addLayout(line)
        v.addWidget(f)

        self.both = QPushButton("▶  Server starten, dann Claude lokal")
        self.both.setObjectName("primary")
        self.both.clicked.connect(self.start_both)
        v.addWidget(self.both)
        line = QHBoxLayout()
        self.start_btn = QPushButton("Nur Server starten")
        self.claude_btn = QPushButton("Claude lokal")
        self.stop_btn = QPushButton("Server stoppen")
        online = QPushButton("Claude online")
        self.start_btn.clicked.connect(lambda: self.start_server(self.current()))
        self.claude_btn.clicked.connect(lambda: self.start_claude(ENGINES[self.current()]["claude"]))
        self.stop_btn.clicked.connect(self.stop_server)
        online.clicked.connect(lambda: self.start_claude(BASE / "Claude_Online.bat"))
        for b in (self.start_btn, self.claude_btn, self.stop_btn, online):
            line.addWidget(b)
        v.addLayout(line)

        self.cad = CadCard(self.settings)
        v.addWidget(self.cad)

        self.message = QLabel("")
        self.message.setWordWrap(True)
        v.addWidget(self.message)
        v.addStretch()

        self.refresh()
        self.poller = Poller()
        self.poller.status.connect(self.on_status)
        self.poller.start()
        self.live_poller.start()

    def current(self):
        return next(k for k, b in self.buttons.items() if b.isChecked())

    def say(self, text, color=MUTED):
        self.message.setStyleSheet(f"color:{color}")
        self.message.setText(text)

    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Projektordner", self.folder.text())
        if path:
            self.folder.setText(os.path.normpath(path))

    def busy_engine(self, key):
        """Another engine that is running or was started here and is still alive."""
        for other in ENGINES:
            if other == key:
                continue
            proc = self.procs.get(other)
            if self.states[other] != "off" or (proc and proc.poll() is None):
                return other
        return None

    def start_server(self, key):
        e = ENGINES[key]
        other = self.busy_engine(key)
        if other:
            self.say(f"{ENGINES[other]['title']} läuft noch. Beide Modelle passen nicht gleichzeitig auf die GPU: "
                     "zuerst stoppen oder dessen Serverfenster schließen.", RD)
            return False
        proc = self.procs.get(key)
        if self.states[key] != "off" or (proc and proc.poll() is None):
            return True
        if not e["need"].exists():
            self.say(f"Nicht gefunden: {e['need']}", RD)
            return False
        if self.checking:                   # the dialog of an earlier click is still open
            return False
        self.checking = True
        try:
            allowed = check_before_start(self, key, e["title"])
        finally:
            self.checking = False
        if not allowed:
            self.say("Start abgebrochen.", AM)
            return False
        if key == "strata":
            command, cwd = f'cmd /s /k ""{e["need"]}""', str(e["need"].parent)
        else:
            command, cwd = r'cmd /s /k "bin\basalt.exe serve --config basalt_config.json"', str(BASE / "Basalt")
        try:
            self.procs[key] = subprocess.Popen(command, cwd=cwd, creationflags=NEW_CONSOLE)
        except OSError as err:
            self.say(f"Start fehlgeschlagen: {err}", RD)
            return False
        self.say(f"{e['title']} startet in einem eigenen Fenster. Das Laden kann einige Minuten dauern.", CY)
        self.refresh()
        return True

    def start_both(self):
        key = self.current()
        if not self.start_server(key):
            return
        if self.states[key] == "ready":
            self.start_claude(ENGINES[key]["claude"])
        else:
            self.pending = key
            self.refresh()

    def start_claude(self, bat):
        folder = self.folder.text().strip().strip('"').rstrip("\\") or str(BASE / "Workspace")
        if len(folder) == 2 and folder.endswith(":"):
            folder += "\\"
        try:
            if Path(folder) == BASE / "Workspace":
                Path(folder).mkdir(exist_ok=True)
            if not Path(folder).is_dir():
                self.say(f"Ordner nicht gefunden: {folder}", RD)
                return
            if not bat.exists():
                self.say(f"Nicht gefunden: {bat}", RD)
                return
            warning = self.cad.register(folder)
            subprocess.Popen(f'cmd /s /c ""{bat}" "{folder}""', cwd=str(BASE), creationflags=NEW_CONSOLE)
        except OSError as err:
            self.say(f"Claude konnte nicht gestartet werden: {err}", RD)
            return
        self.say(f"Claude gestartet in {folder}" + (f"  ·  {warning}" if warning else ""), AM if warning else GR)

    def stop_server(self):
        key = self.current()
        title = ENGINES[key]["title"]
        proc = self.procs.get(key)
        try:
            if proc and proc.poll() is None:        # started here: end the console window with everything in it
                targets = [psutil.Process(proc.pid)]
            else:                                   # started elsewhere: whatever serves the engine's port
                targets = server_processes(key, ENGINES[key]["port"])
                if not targets:
                    self.say(f"Kein {title}-Prozess an Port {ENGINES[key]['port']} gefunden. "
                             "Bitte das Serverfenster schließen.", AM)
                    return
                names = ", ".join(f"{p.name()} (PID {p.pid})" for p in targets)
                answer = QMessageBox.question(
                    self, f"{title} stoppen",
                    f"{title} wurde nicht von diesem Fenster gestartet.\n\nBeenden: {names}\n\n"
                    "Laufende Claude-Sitzungen auf diesem Server verlieren die Verbindung. Jetzt stoppen?")
                if answer != QMessageBox.Yes:
                    return
            alive = stop_trees(targets)
        except psutil.Error as err:
            self.say(f"Stoppen fehlgeschlagen: {err}", RD)
            return
        if alive:
            self.say(f"{title} läuft noch (fehlende Rechte?). Bitte sein Fenster schließen.", RD)
            return
        self.procs.pop(key, None)
        self.pending = None
        self.say(f"{title} gestoppt.")
        self.refresh()

    def on_status(self, data):
        self.states = data["states"]
        free, total = data["ram"]
        self.free_ram = free
        bar, val = self.bars["ram"]
        bar.setValue(int(100 * (total - free) / total))
        val.setText(f"{free:.1f} GB frei von {total:.0f}")
        bar, val = self.bars["gpu"]
        if data["gpu"]:
            used, size = data["gpu"]
            bar.setValue(int(100 * used / size))
            val.setText(f"{used:.1f} / {size:.0f} GB belegt")
        else:
            val.setText("nvidia-smi fehlt")
        if self.pending:
            proc = self.procs.get(self.pending)
            if self.states[self.pending] == "ready":
                key, self.pending = self.pending, None
                self.start_claude(ENGINES[key]["claude"])
            elif proc and proc.poll() is not None and self.states[self.pending] == "off":
                self.pending = None
                self.say("Das Serverfenster wurde geschlossen, Claude wird nicht gestartet.", RD)
        self.refresh()

    def refresh(self, *_):
        key = self.current()
        for k, chip in self.chips.items():
            state = self.states[k]
            proc = self.procs.get(k)
            if state == "off" and proc and proc.poll() is None:
                state = "loading"      # started here, port not open yet (or the server ended with an error)
            text = {"ready": "● bereit", "loading": "◌ lädt … (Serverfenster prüfen)", "off": "○ aus"}[state]
            color = {"ready": GR, "loading": AM, "off": MUTED}[state]
            chip.setText(text)
            chip.setStyleSheet(f"color:{color}")
        proc = self.procs.get(key)
        ours = bool(proc and proc.poll() is None)
        other = self.busy_engine(key)
        self.stop_btn.setEnabled(ours or self.states[key] != "off")
        self.start_btn.setEnabled(not other and not ours and self.states[key] == "off")
        self.claude_btn.setEnabled(self.states[key] == "ready")
        self.both.setEnabled(not other and self.pending is None)
        self.both.setText("⏳  Warte auf das Modell, Claude startet automatisch …" if self.pending
                          else "▶  Server starten, dann Claude lokal")
        # the dashboard shows the running server; with none running, the selected one
        shown = key if self.states[key] != "off" else next((k for k in ENGINES if self.states[k] != "off"), key)
        self.live_poller.engine = shown
        self.live_poller.server_up = self.states[shown] == "ready" or (shown == "strata" and self.states[shown] != "off")
        self.live.set_port(ENGINES[shown]["port"])

    def closeEvent(self, event):
        # Server windows keep running on purpose; only the GUI closes.
        self.settings.setValue("engine", self.current())
        self.settings.setValue("folder", self.folder.text())
        self.poller.running = False
        self.poller.wait(6000)
        self.live_poller.stop()
        self.cad.wait()
        super().closeEvent(event)


STYLE = f"""
* {{ color:{TEXT}; font-family:'Segoe UI'; font-size:14px }}
QMainWindow {{ background:#04080F }}
QMessageBox {{ background:#0B1630 }}
QMessageBox QLabel {{ background:transparent }}
QWidget#root {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #04080F,stop:1 #12214A) }}
QFrame#card {{ background:rgba(14,24,46,200); border:1px solid {BORDER}; border-radius:12px }}
QFrame#card QLabel {{ background:transparent }}
QLabel#chip {{ padding:7px; border-radius:8px; border:1px solid {BORDER}; font-weight:600 }}
QPushButton {{ background:{CARD}; border:1px solid {BORDER}; border-radius:8px; padding:9px 14px }}
QPushButton:hover {{ border-color:{CY} }}
QPushButton:disabled {{ color:#55618a; border-color:#1a2547 }}
QPushButton#engine {{ font-size:18px; font-weight:700; padding:14px }}
QPushButton#engine:checked, QPushButton#primary {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #123a63,stop:1 #3a2a7a); border-color:{CY} }}
QPushButton#primary {{ font-size:16px; font-weight:700; padding:14px }}
QPushButton#primary:disabled {{ background:{CARD}; border-color:{BORDER}; color:{MUTED} }}
QLineEdit {{ background:#0d1630; border:1px solid {BORDER}; border-radius:6px; padding:6px 8px }}
QProgressBar {{ background:#1a2547; border:none; border-radius:4px }}
QProgressBar::chunk {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #22D3EE,stop:0.55 #3B82F6,stop:1 #8B5CF6); border-radius:4px }}
"""


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    pal = QPalette()
    for role, color in (("Window", BG), ("Base", "#0d1630"), ("Button", CARD), ("WindowText", TEXT),
                        ("Text", TEXT), ("ButtonText", TEXT)):
        pal.setColor(getattr(QPalette, role), QColor(color))
    app.setPalette(pal)
    app.setStyleSheet(STYLE)
    windows = []  # keeps the main window alive after the splash has closed

    def open_main():
        windows.append(Window())
        windows[0].show()

    splash = Splash(startup_checks())
    splash.done.connect(open_main)
    splash.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
