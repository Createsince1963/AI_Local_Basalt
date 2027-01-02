"""Local AI Start: pick a model (Basalt or Strata), start its server, then open Claude Code against it.

Style follows the AI Hub (startup screen in splash.py). Claude itself is launched through the existing
.bat files in the parent folder, so environment settings live in one place only.
Requires PySide6 and psutil (shared runtime D:\\@AI Tools\\@Runtime\\python).
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path, PureWindowsPath

import psutil
import PySide6
from PySide6.QtCore import QSettings, Qt, QThread, QTimer, Signal, QSize
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QLayout, QMainWindow, QMessageBox, QProgressBar, QPushButton,
                               QScrollArea,
                               QVBoxLayout, QWidget)

from cad_panel import CadCard
from jarvis_panel import JarvisCard
from model_strengths import strengths_text
from tile_icons import engine_icon, model_pixmap
from preflight import check_before_start
from live_view import LivePoller, LiveView, connect_power
from load_view import LoadCard
from sections import SectionList
from splash import HeaderLogo, Splash
from test_panel import TestCard
from school_panel import SchoolCard
from quiz_panel import QuizCard
from app_card import AppCard

BG, CARD, BORDER, TEXT, MUTED = "#0a1024", "#101a38", "#22305a", "#e8edfb", "#8a97bd"
CY, GR, AM, RD = "#35d0ff", "#22c55e", "#f59e0b", "#ef4444"

if getattr(sys, "frozen", False):                               # onefile exe: it sits next to the .bat files
    BASE = Path(sys.executable).resolve().parent
    HERE = BASE / "Local_AI_Start" if (BASE / "Local_AI_Start").is_dir() else BASE
else:
    HERE = Path(__file__).resolve().parent
    BASE = HERE.parent                                          # C:\Temp\AI Modell
TOOLS = Path(os.environ.get("LOCALAI_TOOLS", r"D:\@AI Tools"))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)

BASALT_CONFIG = BASE / "Basalt" / "basalt_config.json"


STRATA_START = TOOLS / "Strata" / "start_strata_server.bat"
# Run config that start_strata_server.bat passes to the Strata_next server.
STRATA_CONFIG = TOOLS / "Strata_next" / "terminal" / "strata-qwen4-35b-a3b-compact.json"


def strata_config():
    """The Strata run config, or {} if it is missing or unreadable."""
    try:
        return json.loads(STRATA_CONFIG.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def strata_model_files():
    """Model pack and GGUF files named in the run config."""
    args = strata_config().get("args", [])
    found = [value for flag, value in zip(args, args[1:]) if flag in ("--pack", "--native", "--ple-gguf")]
    return [Path(value) for value in dict.fromkeys(found)]


ENGINES = {
    "basalt": {"title": "Basalt", "port": 8081, "claude": BASE / "Claude_Basalt.bat"},
    "strata": {"title": "Strata", "port": 8080, "claude": BASE / "Claude_Local.bat"},
}

# The cards of the window: key -> model. "alias" is the model name the server and Claude Code use.
MODELS = {
    "qwen4": {"engine": "basalt", "title": "Qwen4 35B", "info": "NVFP4 Uncensored  ·  Basalt",
              "alias": "qwen4", "file": "Qwen4-35B-A3B-Uncensored-v6-Repair-NVFP4.basalt"},
    "qwen4std": {"engine": "basalt", "title": "Qwen4 35B Standard", "info": "NVFP4  ·  Basalt",
                 "alias": "qwen4std", "file": "Qwen4-35B-A3B-NVFP4.basalt"},
    "gemma4": {"engine": "basalt", "title": "Gemma 4 26B", "info": "NVFP4-F8  ·  Basalt",
               "alias": "gemma4", "file": "Gemma-4-26B-A4B-it-NVFP4-F8.basalt"},
    "inkling2": {"engine": "basalt", "title": "Inkling 2 Mini", "info": "NVFP4-MX8  ·  Basalt",
                 "alias": "inkling2", "file": "Inkling-2-Mini-NVFP4-MX8.basalt"},
    # "config" holds the Basalt settings of a model; select_first writes them once the file is there.
    "glimmer25": {"engine": "basalt", "title": "Muse Glimmer 2.50", "info": "STQ 2.50 bpw, Text  ·  Basalt",
                  "alias": "glimmer25", "file": "Muse-Glimmer-1.5-30B-STQ-2.50bpw-Attn3.00.basalt",
                  "config": {"kv": "int8", "spec": 0, "max-context": 65536, "vram-reserve-mib": 300}},
    "glimmer20": {"engine": "basalt", "title": "Muse Glimmer 2.00", "info": "STQ 2.00 bpw, Text und Bilder  ·  Basalt",
                  "alias": "glimmer20", "file": "Muse-Glimmer-1.5-30B-STQ-2.00bpw-Attn2.50.basalt",
                  "config": {"kv": "int8", "spec": 0, "max-context": 65536, "vision": "dynamic",
                             "vram-reserve-mib": 300}},
    "strata": {"engine": "strata", "title": "Qwen4 35B compact", "info": "AI Hub",
               "alias": "qwen4-35b-a3b-compact"},
}


def needed_files(model):
    engine = MODELS[model]["engine"]
    if engine == "basalt":
        return [BASE / "Basalt" / "bin" / "basalt.exe", BASE / "Basalt" / "AI" / MODELS[model]["file"]]
    return [STRATA_START, STRATA_CONFIG, *strata_model_files()]


def model_title(model):
    if model == "strata":
        return strata_config().get("model_name") or MODELS[model]["title"]
    return MODELS[model]["title"]


def model_files_text(model):
    """The files behind a model, for the line under its name. Break points let long names wrap."""
    if MODELS[model]["engine"] == "basalt":
        names = [MODELS[model]["file"]]
    else:
        names = [PureWindowsPath(str(p)).name for p in strata_model_files() if p.suffix == ".gguf"]
    text = "  +  ".join(names) or "Konfiguration nicht gefunden"
    return text.replace("-", "-\u200b").replace("_", "_\u200b")


def select_first(model):
    """Basalt loads the first entry at start: move the chosen model there (and add it if it is new).

    Basalt does not start when an entry's file is missing, so a model is only added once its file exists.
    """
    alias = MODELS[model]["alias"]
    config = json.loads(BASALT_CONFIG.read_text(encoding="utf-8"))
    models = config["models"]
    chosen = next((m for m in models if m.get("alias") == alias), None)
    if chosen is None:
        settings = MODELS[model].get("config", {"max-context": 131072, "vision": "dynamic"})
        chosen = {"model": "AI/" + MODELS[model]["file"], "alias": alias, "gpu": 0, **settings,
                  "conversation-cache-mib": 2048}
        models.append(chosen)
    elif models[0] is chosen:
        return
    models.remove(chosen)
    models.insert(0, chosen)
    temp = BASALT_CONFIG.with_suffix(".tmp")
    temp.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    temp.replace(BASALT_CONFIG)


VIOLET = "#a855f7"
# Strata has its own colour (not used by any model state): frame, engine button and tile background
STRATA_ACCENT, STRATA_PANEL, STRATA_TILE, STRATA_CHECKED = "#a78bfa", "#1c1745", "#272160", "#3d3488"
TAB_EXPERTS, TAB_HARDWARE = 1, 3         # tab numbers in dashboard.qml
# state of a model -> (text on its button, colour of border and text)
MODEL_STATES = {
    "missing": ("✕ Datei fehlt", "#a5b4fc"),
    "off": ("○ vorhanden", "#8a97bd"),
    "unloaded": ("◐ lädt beim ersten Aufruf", CY),
    "loading": ("◌ lädt …", AM),
    "ready": ("● bereit, geladen", GR),
    "busy": ("▶ läuft", VIOLET),
    "failed": ("✕ Fehler (siehe Protokoll)", RD),
}


class ModelButton(QPushButton):
    """One model as a button: name, state and files. Border and state text show the state."""

    def __init__(self, title, files, tile=CARD, hover="#17264a", checked="#263d70"):
        super().__init__()
        self.backgrounds = tile, hover, checked
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.state = None
        line = QHBoxLayout(self)
        line.setContentsMargins(10, 7, 12, 7)
        line.setSpacing(10)
        self.icon = QLabel()
        self.icon.setFixedSize(36, 36)
        name = QLabel(title)
        name.setStyleSheet("font-size:15px;font-weight:700;color:#ffffff")
        self.chip = QLabel("…")
        info = QLabel(files)
        info.setStyleSheet("font-size:11px;color:#c7d0ee")
        info.setWordWrap(True)
        self.strengths = QLabel("")           # capabilities and measured scores, see model_strengths.py
        self.strengths.setStyleSheet("font-size:12px;color:#ffffff")
        text = QVBoxLayout()
        text.setSpacing(1)
        for label in (name, self.chip, info):
            text.addWidget(label)
        line.addWidget(self.icon, 0, Qt.AlignVCenter)
        line.addLayout(text, 1)
        line.addWidget(self.strengths, 0, Qt.AlignVCenter)
        for label in (self.icon, name, self.chip, info, self.strengths):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)

    def sizeHint(self):
        return self.layout().sizeHint()

    def minimumSizeHint(self):
        return self.layout().minimumSize()

    def set_state(self, state):
        if state == self.state:
            return
        self.state = state
        text, color = MODEL_STATES[state]
        self.chip.setText(text)
        self.chip.setStyleSheet(f"font-size:13px;font-weight:600;color:{color}")
        line = "dashed" if state == "missing" else "solid"
        tile, hover, checked = self.backgrounds
        self.setStyleSheet(
            f"ModelButton {{ background:{tile}; border:2px {line} {color}; border-radius:10px; padding:0 }}"
            f"ModelButton:hover {{ background:{hover} }}"
            f"ModelButton:checked {{ background:{checked}; border:4px {line} {color} }}")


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


def basalt_models():
    """alias -> status ('loaded', 'loading', 'unloaded', 'failed') as the Basalt router reports it."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{ENGINES['basalt']['port']}/v1/models", timeout=3) as r:
            rows = json.load(r)["data"]
        result = {}
        for row in rows:
            status = row.get("status")
            result[row.get("id")] = status.get("value") if isinstance(status, dict) else status
        return result
    except Exception:
        return {}


class Poller(QThread):
    status = Signal(dict)

    def __init__(self):
        super().__init__()
        self.running = True

    def run(self):
        while self.running:
            mem = psutil.virtual_memory()
            states = {k: health(k) for k in ENGINES}
            self.status.emit({"states": states, "gpu": gpu_memory(),
                              "models": basalt_models() if states["basalt"] != "off" else {},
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
         lambda: files(*(e["claude"] for e in ENGINES.values()), BASE / "Claude_Online.bat")),
        ("chip", "Basalt-Modelle",
         lambda: files(BASALT_CONFIG, *{p for k, m in MODELS.items() if m["engine"] == "basalt" for p in needed_files(k)})),
        ("box", "Strata + Modell", lambda: files(*needed_files("strata"))),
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
        self.settings = QSettings(str(HERE / "settings.ini"), QSettings.IniFormat)
        width, height = screen.width() - 16, min(1040, screen.height() - 40)     # first start: full width
        self.resize(width, height)
        self.move(screen.x(), screen.y())
        self.states = {k: "off" for k in ENGINES}
        self.procs = {}              # key -> Popen of a server started by this window
        self.checking = False
        self.pending = None          # engine whose Claude starts as soon as it is ready
        self.free_ram = None
        self.busy = {}               # engine -> a request is being processed right now
        self.closing = False

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        page = QVBoxLayout(root)                # header across the whole window, both columns below it
        page.setContentsMargins(14, 12, 14, 12)
        page.setSpacing(10)
        page.addWidget(HeaderLogo())            # centred in the window
        outer = QHBoxLayout()                   # controls left, live dashboard right: same top edge
        outer.setSpacing(14)
        page.addLayout(outer, 1)
        left = QWidget()
        scroll = QScrollArea()                  # model cards: scroll on small screens
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background:transparent }")
        scroll.setMinimumWidth(676)
        scroll.setWidget(left)
        outer.addWidget(scroll)
        v = QVBoxLayout(left)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.setSizeConstraint(QLayout.SetMinimumSize)   # never squash cards: the area scrolls instead

        row = QVBoxLayout()                     # one column: one card per engine, its models listed below the button
        row.setSpacing(10)
        self.group = QButtonGroup(self)
        self.buttons, self.engine_buttons = {}, {}
        self.model_lists = {}
        for engine in ("basalt", "strata"):
            f, lay = card()
            strata = engine == "strata"
            if strata:
                f.setObjectName("strata")
            head = QPushButton(ENGINES[engine]["title"])
            head.setObjectName("strataEngine" if strata else "engine")
            head.setCheckable(True)
            head.setIcon(engine_icon(engine, HERE, BASE, TOOLS))
            head.setIconSize(QSize(28, 28))
            head.clicked.connect(lambda _=False, e=engine: self.select_engine(e))
            self.engine_buttons[engine] = head
            lay.addWidget(head)
            port = QLabel(f"Port {ENGINES[engine]['port']}")
            port.setStyleSheet("color:#ffffff;font-size:12px")
            lay.addWidget(port)
            for key, m in MODELS.items():
                if m["engine"] != engine:
                    continue
                colors = (STRATA_TILE, "#322b74", STRATA_CHECKED) if strata else ()
                b = ModelButton(model_title(key), model_files_text(key), *colors)
                b.icon.setPixmap(model_pixmap(m["alias"], HERE))
                b.setToolTip(m["info"] + "\nPunkte: 5 = alle Fälle im Basistest bestanden (10 einfache Fälle), – = nicht getestet.\nTempo: 1 Punkt unter 30, dann je ein Punkt ab 30, 60, 90, 120 Token/s.")
                b.toggled.connect(self.refresh_selection)
                self.group.addButton(b)
                lay.addWidget(b)
                self.buttons[key] = b
            self.model_lists[engine] = lay
            if not strata:                      # only the most used Basalt models stay visible
                self.more_btn = QPushButton()
                self.more_btn.setCheckable(True)
                self.more_btn.setCursor(Qt.PointingHandCursor)
                self.more_btn.toggled.connect(lambda _=False: self.sort_models())
                lay.addWidget(self.more_btn)
            row.addWidget(f)
        v.addLayout(row)
        saved = self.settings.value("model", "qwen4")
        self.buttons.get(saved, self.buttons["qwen4"]).setChecked(True)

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
        self.live.use_settings(self.settings)
        self.desk_wait = 0.0                # until then a freshly started desktop window counts as open
        if self.live.rootObject() is not None:
            self.live.rootObject().toggleDesk.connect(self.toggle_widget)
        self.desk_timer = QTimer(self)
        self.desk_timer.timeout.connect(self.sync_widget)
        self.desk_timer.start(1000)
        self.loaded = {}              # Basalt: alias -> status from /v1/models
        self.seen_loaded = set()      # loaded models of the last status, to count each load once
        self.seen_loading = None      # model whose load the dialog has already been opened for
        outer.addWidget(self.live, 1)
        self.show_tab(TAB_HARDWARE)
        self.ready_model = None       # (engine, model) that was ready at the last status
        self.live_poller = LivePoller({e["title"]: e["port"] for e in ENGINES.values()},
                                      {k: (e["title"], e["port"]) for k, e in ENGINES.items()}, BASE.anchor or "/")
        self.live_poller.data.connect(self.live.update_data)
        self.live_poller.data.connect(self.on_live)
        connect_power(self.live.rootObject(), self.live_poller.meter)

        start, start_lay = card()               # folder and all start/stop buttons in one block
        start_lay.setSpacing(6)
        line = QHBoxLayout()
        line.addWidget(QLabel("Projektordner"))
        self.folder = QLineEdit(self.settings.value("folder", str(BASE / "Workspace")))
        pick = QPushButton("Wählen …")
        pick.clicked.connect(self.pick_folder)
        line.addWidget(self.folder)
        line.addWidget(pick)
        start_lay.addLayout(line)

        self.both = QPushButton("▶  Server starten, dann Claude lokal")
        self.both.setObjectName("primary")
        self.both.clicked.connect(self.start_both)
        start_lay.addWidget(self.both)
        line = QHBoxLayout()
        line.setSpacing(6)
        self.start_btn = QPushButton("Nur Server starten")
        self.claude_btn = QPushButton("Claude lokal")
        self.stop_btn = QPushButton("Server stoppen")
        online = QPushButton("Claude online")
        self.start_btn.clicked.connect(lambda: self.start_server(self.current()))
        self.claude_btn.clicked.connect(lambda: self.start_claude_for(self.current()))
        self.stop_btn.clicked.connect(self.stop_server)
        online.clicked.connect(lambda: self.start_claude(BASE / "Claude_Online.bat"))
        for b in (self.start_btn, self.claude_btn, self.stop_btn, online):
            line.addWidget(b)
        start_lay.addLayout(line)
        v.addWidget(start)

        self.load = LoadCard(root)             # dialog in the window centre while a Basalt server starts
        self.load.warning.connect(lambda text: self.say(text, AM))

        self.cad = CadCard(self.settings)
        self.tests = TestCard(self.test_target, self.test_memory, HERE, self.test_assistant)
        tools = SectionList()                   # one list, every entry closed at start
        cad_section = tools.add("CAD-Zeichnung mit lokaler KI (MCP)", self.cad, "○ nicht geprüft")
        self.cad.summary.connect(cad_section.set_status)
        tools.add("Tests: Tempo, Qualität, Red Teaming", self.tests)
        self.school = SchoolCard(self.test_target, HERE)
        tools.add("Schule: lernen, prüfen, Test schreiben", self.school)
        self.quiz = QuizCard(self.test_target, HERE)
        tools.add("Quiz Laura: Wissen, Wer wird Millionär, Sprachen", self.quiz)
        self.app_hub = AppCard(self.test_target, HERE)
        tools.add("Handy-App: Quiz, Duell, Schule, Jarvis im WLAN", self.app_hub)
        self.jarvis = JarvisCard(self.test_target, lambda: self.start_server(self.current()), HERE)
        tools.add("Jarvis: persönlicher Assistent", self.jarvis)
        v.addWidget(tools)

        self.message = QLabel("")
        self.message.setWordWrap(True)
        v.addWidget(self.message)
        v.addStretch()

        self.refresh()
        geometry = self.settings.value("geometry")      # size, position and maximised state of the last run
        if geometry:
            self.restoreGeometry(geometry)
        self.poller = Poller()
        self.poller.status.connect(self.on_status)
        self.poller.start()
        self.live_poller.start()

    def uses(self, alias):
        return int(self.settings.value(f"usage/{alias}", 0))

    def count_use(self, alias):
        self.settings.setValue(f"usage/{alias}", self.uses(alias) + 1)

    def sort_models(self):
        """Basalt tiles: most used on top, missing files at the bottom, otherwise the order of MODELS."""
        keys = [k for k, m in MODELS.items() if m["engine"] == "basalt"]
        order = sorted(keys, key=lambda k: (self.buttons[k].state == "missing", -self.uses(MODELS[k]["alias"])))
        lay = self.model_lists["basalt"]
        current = [lay.indexOf(self.buttons[k]) for k in order]
        if current != sorted(current):
            first = min(current)
            for offset, key in enumerate(order):
                lay.removeWidget(self.buttons[key])
                lay.insertWidget(first + offset, self.buttons[key])
        self.collapse_models(order)

    def collapse_models(self, order):
        """Show the two most used models (and the selected one); the rest only when expanded."""
        expanded = self.more_btn.isChecked()
        keep = set(order[:2]) | {k for k in order if self.buttons[k].isChecked()}
        for key in order:
            self.buttons[key].setVisible(expanded or key in keep)
        hidden = len(order) - len(keep)
        self.more_btn.setVisible(hidden > 0)
        self.more_btn.setText("\u25be  Weniger Modelle" if expanded else f"\u25b8  Weitere Modelle ({hidden})")

    def test_target(self):
        """The selected model as the test module needs it."""
        model = self.current()
        key = self.engine()
        alias, config = MODELS[model]["alias"], ""
        if key == "strata":
            alias = strata_config().get("model_name") or alias
        else:
            try:
                entries = json.loads(BASALT_CONFIG.read_text(encoding="utf-8-sig"))["models"]
                entry = next(m for m in entries if m.get("alias") == alias)
                names = (("kv", "kv"), ("ctx", "max-context"), ("cache", "conversation-cache-mib"),
                         ("parallel", "max-running"))
                config = "  ·  ".join(f"{short} {entry[long]}" for short, long in names if long in entry)
            except (OSError, ValueError, KeyError, StopIteration):
                config = ""
        return {"title": model_title(model), "alias": alias, "port": ENGINES[key]["port"],
                "ready": self.states[key] == "ready", "config": config,
                "uncensored": "uncensored" in MODELS[model].get("file", "").lower()}

    def test_memory(self):
        gpu = gpu_memory()
        return {"vram_gb": gpu[0] if gpu else None, "ram_free_gb": psutil.virtual_memory().available / 2**30}

    def current(self):
        return next(k for k, b in self.buttons.items() if b.isChecked())

    def select_engine(self, engine):
        """Engine button: pick the first model of that engine, unless one of them is selected already."""
        if self.engine() != engine:
            next(self.buttons[k] for k, m in MODELS.items() if m["engine"] == engine).setChecked(True)
        self.refresh()

    def refresh_selection(self, checked):
        if checked and hasattr(self, "both"):      # not while the window is still being built
            self.refresh()

    def engine(self):
        return MODELS[self.current()]["engine"]

    def test_assistant(self):
        """Claude lokal in the workspace with the promptfoo skills; returns (message, colour) for the test window."""
        self.start_claude_for(self.current(), str(BASE / "Workspace"))
        return self.message.text(), MUTED

    def start_claude_for(self, model, folder=None):
        e = ENGINES[MODELS[model]["engine"]]
        alias = strata_config().get("model_name") if model == "strata" else None
        self.start_claude(e["claude"], alias or MODELS[model]["alias"], folder)
        if model != "strata":
            self.count_use(MODELS[model]["alias"])
            self.sort_models()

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

    def start_server(self, model, card=None):
        """`card`: loading dialog of a sub window; default is the one of the main window."""
        card = card or self.load
        key = MODELS[model]["engine"]
        e = ENGINES[key]
        other = self.busy_engine(key)
        if other:
            self.say(f"{ENGINES[other]['title']} läuft noch. Zwei Modelle passen nicht gleichzeitig auf die GPU: "
                     "zuerst stoppen.", RD)
            return False
        proc = self.procs.get(key)
        if self.states[key] != "off" or (proc and proc.poll() is None):
            if key == "basalt" and self.loaded and MODELS[model]["alias"] not in self.loaded:
                self.say(f"Der laufende Server kennt {MODELS[model]['title']} noch nicht: erst stoppen, dann neu starten.", AM)
                return False
            return True              # Basalt swaps to the requested model with the first request
        missing = [p for p in needed_files(model) if not p.exists()]
        if missing:
            self.say("Nicht gefunden: " + ", ".join(str(p) for p in missing), RD)
            return False
        if self.checking:                   # an earlier click is still waiting or asking
            return False
        self.checking = True
        try:
            allowed = check_before_start(card, key, MODELS[model]["title"]) and not self.closing
        finally:
            self.checking = False
        if not allowed:
            card.hide()
            self.say("Start abgebrochen.", AM)
            return False
        try:
            if key == "strata":
                card.close_soon()
                bat = STRATA_START
                command, cwd = f'cmd /s /c ""{bat}""', str(bat.parent)
            else:
                select_first(model)
                card.begin(MODELS[model]["title"])
                command, cwd = r'cmd /s /c "bin\basalt.exe serve --config basalt_config.json"', str(BASE / "Basalt")
            # no console window: the server's output goes to a log file, a new start overwrites it
            log = HERE / "logs" / f"{key}_server.log"
            log.parent.mkdir(exist_ok=True)
            with open(log, "wb") as out:
                self.procs[key] = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out,
                                                   stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        except (OSError, ValueError, KeyError) as err:
            card.fail(str(err))
            self.say(f"Start fehlgeschlagen: {err}", RD)
            return False
        self.say(f"{MODELS[model]['title']} startet im Hintergrund. Das Laden kann einige Minuten dauern.", CY)
        self.refresh()
        return True

    def sync_widget(self):
        """Show on the switch whether the desktop window is open (it can be closed on its own)."""
        import desktop_widget
        is_open = desktop_widget.is_running(HERE)
        if is_open:
            self.desk_wait = 0.0
        if self.live.rootObject() is not None:
            self.live.rootObject().setProperty("deskOpen", is_open or time.monotonic() < self.desk_wait)

    def toggle_widget(self):
        import desktop_widget
        if desktop_widget.is_running(HERE):
            desktop_widget.request_stop(HERE)
        elif time.monotonic() >= self.desk_wait:        # ignore double clicks while it starts
            self.open_widget()

    def open_widget(self):
        """Desktop window with the visualisations: an own process, so it can use another graphics adapter."""
        script = [] if getattr(sys, "frozen", False) else [str(Path(__file__).resolve())]
        try:
            subprocess.Popen([sys.executable, *script, "--widget"],
                             env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
            self.desk_wait = time.monotonic() + 8
            self.sync_widget()
        except OSError as err:
            self.say(f"Desktop-Fenster konnte nicht gestartet werden: {err}", RD)

    def start_both(self):
        model = self.current()
        if not self.start_server(model):
            return
        if self.states[MODELS[model]["engine"]] == "ready":
            self.start_claude_for(model)
        else:
            self.pending = model
            self.refresh()

    def start_claude(self, bat, alias=None, folder=None):
        folder = folder or self.folder.text().strip().strip('"').rstrip("\\") or str(BASE / "Workspace")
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
            env = dict(os.environ, LOCALAI_MODEL=alias) if alias else None
            subprocess.Popen(f'cmd /s /c ""{bat}" "{folder}""', cwd=str(BASE), env=env, creationflags=NEW_CONSOLE)
        except OSError as err:
            self.say(f"Claude konnte nicht gestartet werden: {err}", RD)
            return
        self.say(f"Claude gestartet in {folder}" + (f"  ·  {warning}" if warning else ""), AM if warning else GR)

    def stop_server(self, key=None, parent=None):
        """Stop `key` (default: the selected engine). `parent` owns the confirmation of sub windows."""
        key = key or self.engine()          # the clicked signal passes False
        title = ENGINES[key]["title"]
        proc = self.procs.get(key)
        try:
            if proc and proc.poll() is None:        # started here: end the console window with everything in it
                targets = [psutil.Process(proc.pid)]
            else:                                   # started elsewhere: whatever serves the engine's port
                targets = server_processes(key, ENGINES[key]["port"])
                if not targets:
                    self.say(f"Kein {title}-Prozess an Port {ENGINES[key]['port']} gefunden. "
                             "Läuft er noch, bitte im Task-Manager beenden.", AM)
                    return
                names = ", ".join(f"{p.name()} (PID {p.pid})" for p in targets)
                answer = QMessageBox.question(
                    parent or self, f"{title} stoppen",
                    f"{title} wurde nicht von diesem Fenster gestartet.\n\nBeenden: {names}\n\n"
                    "Laufende Claude-Sitzungen auf diesem Server verlieren die Verbindung. Jetzt stoppen?")
                if answer != QMessageBox.Yes:
                    return
            alive = stop_trees(targets)
        except psutil.Error as err:
            self.say(f"Stoppen fehlgeschlagen: {err}", RD)
            return
        if alive:
            self.say(f"{title} läuft noch (fehlende Rechte?). Bitte im Task-Manager beenden.", RD)
            return
        self.procs.pop(key, None)
        self.pending = None
        if key == "basalt":
            self.load.timer.stop()
            self.load.hide()
        self.say(f"{title} gestoppt.")
        self.refresh()

    def show_tab(self, tab):
        if self.live.rootObject() is not None:
            self.live.rootObject().setProperty("tab", tab)

    def follow_model(self):
        """Switch the dashboard to the experts once a model has finished loading."""
        ready = None
        for engine, state in self.states.items():
            if state != "ready":
                continue
            if engine == "basalt":
                alias = next((a for a, status in self.loaded.items() if status == "loaded"), None)
                ready = (engine, alias) if alias else None
            else:
                ready = (engine, engine)
        if ready and ready != self.ready_model:
            self.show_tab(TAB_EXPERTS)
        self.ready_model = ready

    def on_live(self, sample):
        """Live data of the shown server: is a request being processed?"""
        busy = any(slot.get("is_processing") for slot in sample.get("slots") or [])
        if self.busy.get(sample["engine"], False) != busy:
            self.busy = {sample["engine"]: busy}
            self.refresh()

    def on_status(self, data):
        self.states = data["states"]
        self.loaded = data["models"]
        loaded_now = {a for a, status in self.loaded.items() if status == "loaded"}
        for alias in loaded_now - self.seen_loaded:
            self.count_use(alias)
        self.seen_loaded = loaded_now
        self.follow_model()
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
        proc = self.procs.get("basalt")
        # a running server swaps models on its own (first request, Claude): show the dialog for that load too
        loading = next((a for a, status in self.loaded.items() if status == "loading"), None)
        if loading and loading != self.seen_loading and not self.load.timer.isActive():
            self.load.begin(next((m["title"] for m in MODELS.values() if m.get("alias") == loading), loading))
        self.seen_loading = loading
        if self.states["basalt"] == "ready" and not loading:
            self.load.ready()
        elif "failed" in self.loaded.values() and not loading:
            self.load.fail("Modell konnte nicht geladen werden (siehe logs\\basalt_server.log).")
        elif proc and proc.poll() is not None and self.states["basalt"] == "off":
            self.load.fail("Der Server wurde beendet (siehe logs\\basalt_server.log).")
        if self.pending:
            key = MODELS[self.pending]["engine"]
            proc = self.procs.get(key)
            if key == "basalt" and self.loaded.get(MODELS[self.pending]["alias"]) == "failed":
                title, self.pending = MODELS[self.pending]["title"], None
                self.say(f"{title} konnte nicht geladen werden (siehe logs\\basalt_server.log). Server stoppen und ein anderes "
                         "Modell wählen.", RD)
            elif self.states[key] == "ready":
                model, self.pending = self.pending, None
                self.start_claude_for(model)
            elif proc and proc.poll() is not None and self.states[key] == "off":
                self.pending = None
                self.say(f"Der Server wurde beendet (siehe logs\\{key}_server.log), Claude wird nicht gestartet.", RD)
        self.refresh()

    def refresh(self, *_):
        key = self.engine()
        for name, head in self.engine_buttons.items():
            head.setChecked(name == key)
        for model, button in self.buttons.items():
            engine = MODELS[model]["engine"]
            state = self.states[engine]
            proc = self.procs.get(engine)
            if state == "off" and proc and proc.poll() is None:
                state = "loading"      # started here, port not open yet (or the server ended with an error)
            shown_state = state
            status = self.loaded.get(MODELS[model]["alias"]) if engine == "basalt" and state != "off" else None
            if status == "loaded":
                shown_state = "ready"
            elif status in ("loading", "failed", "unloaded"):
                shown_state = status
            elif not all(p.exists() for p in needed_files(model)) and (state == "off" or engine == "basalt"):
                shown_state = "missing"
            elif engine == "basalt" and state == "ready" and self.loaded:
                shown_state = "unloaded"       # the running server has another model loaded
            if shown_state == "ready" and self.busy.get(engine):
                shown_state = "busy"
            button.set_state(shown_state)
            text = strengths_text(MODELS[model]["alias"], engine)
            if button.strengths.text() != text:
                button.strengths.setText(text)
                button.updateGeometry()
        self.sort_models()
        proc = self.procs.get(key)
        ours = bool(proc and proc.poll() is None)
        other = self.busy_engine(key)
        self.stop_btn.setEnabled(ours or self.states[key] != "off")
        self.start_btn.setEnabled(not other and not ours and self.states[key] == "off")
        self.claude_btn.setEnabled(self.states[key] == "ready")
        self.both.setEnabled(not other and self.pending is None)
        self.both.setText("⏳  Warte auf das Modell, Claude startet automatisch …" if self.pending
                          else f"▶  {MODELS[self.current()]['title']} starten, dann Claude lokal")
        # the dashboard shows the running server; with none running, the selected one
        shown = key if self.states[key] != "off" else next((k for k in ENGINES if self.states[k] != "off"), key)
        self.live_poller.engine = shown
        self.live_poller.server_up = self.states[shown] == "ready" or (shown == "strata" and self.states[shown] != "off")
        self.live.set_port(ENGINES[shown]["port"])

    def closeEvent(self, event):
        self.closing = True
        self.load.cancelled = True          # a memory check that is still running ends early
        # Server windows keep running on purpose; only the GUI closes.
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("model", self.current())
        self.settings.setValue("folder", self.folder.text())
        self.poller.running = False
        self.poller.wait(6000)
        self.live_poller.stop()
        self.cad.wait()
        self.tests.shutdown()
        self.school.shutdown()
        self.quiz.shutdown()
        self.app_hub.shutdown()
        self.jarvis.shutdown()
        super().closeEvent(event)


STYLE = f"""
* {{ color:{TEXT}; font-family:'Segoe UI'; font-size:14px }}
QMainWindow {{ background:#04080F }}
QMessageBox {{ background:#0B1630 }}
QMessageBox QLabel {{ background:transparent }}
QWidget#root {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #04080F,stop:1 #12214A) }}
QFrame#card {{ background:rgba(14,24,46,200); border:1px solid {BORDER}; border-radius:12px }}
QFrame#card QLabel {{ background:transparent }}
QFrame#strata {{ background:{STRATA_PANEL}; border:2px solid {STRATA_ACCENT}; border-radius:12px }}
QFrame#strata QLabel {{ background:transparent }}
QPushButton#strataEngine {{ background:{STRATA_TILE}; border:1px solid {STRATA_ACCENT}; color:{STRATA_ACCENT}; font-size:18px; font-weight:700; padding:14px }}
QPushButton#strataEngine:checked {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #5b3fb8,stop:1 #2f4fa8); color:#ffffff }}
QLabel#chip {{ padding:7px; border-radius:8px; border:1px solid {BORDER}; font-weight:600 }}
QPushButton {{ background:{CARD}; border:1px solid {BORDER}; border-radius:8px; padding:9px 14px }}
QPushButton:hover {{ border-color:{CY} }}
QPushButton:disabled {{ color:#55618a; border-color:#1a2547 }}
QPushButton#engine {{ font-size:18px; font-weight:700; padding:14px }}
QPushButton#engine:checked, QPushButton#primary {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #123a63,stop:1 #3a2a7a); border-color:{CY} }}
QPushButton#primary {{ font-size:16px; font-weight:700; padding:14px }}
QPushButton#primary:disabled {{ background:{CARD}; border-color:{BORDER}; color:{MUTED} }}
QRadioButton {{ color:#ffffff; background:transparent; font-size:15px; font-weight:600; padding:6px 0 }}
QRadioButton::indicator {{ width:12px; height:12px; border-radius:8px; border:2px solid #ffffff; background:transparent }}
QRadioButton::indicator:checked {{ background:{CY} }}
QLineEdit {{ background:#0d1630; border:1px solid {BORDER}; border-radius:6px; padding:6px 8px }}
QScrollBar:vertical {{ background:transparent; width:8px; margin:0 }}
QScrollBar::handle:vertical {{ background:{BORDER}; border-radius:4px; min-height:30px }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0 }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background:transparent }}
QProgressBar {{ background:#1a2547; border:none; border-radius:4px }}
QProgressBar::chunk {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #22D3EE,stop:0.55 #3B82F6,stop:1 #8B5CF6); border-radius:4px }}
"""


def main():
    if getattr(sys, "frozen", False) and os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)   # child processes must not load DLLs from the unpack folder
    if "--widget" in sys.argv:
        import desktop_widget
        sys.exit(desktop_widget.main(HERE))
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
