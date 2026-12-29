"""Loading dialog for a Basalt start, centred in the app window: follows engine.log and shows the real start steps and loaded bytes.

Nothing is estimated: a step is marked when its line appears in the log, the weight bar uses the byte
counters that Basalt writes ("load: weights <done> <total>").
"""
import re
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

LOG_ROOT = Path.home() / ".cache" / "basalt"
MEMORY_STEPS = ("Speicher", "Freimachen")          # done by this app before the server starts
STEPS = ("Planen", "Experten-Cache", "Gewichte", "Warmlaufen", "Bereit")   # reported by Basalt
MUTED, TEXT, GR, AM, RD, CY = "#8a97bd", "#e8edfb", "#22c55e", "#f59e0b", "#ef4444", "#35d0ff"
GIB = 2 ** 30
WIDTH = 860            # dialog width, narrower if the window is
CLOSE_MS = 1200        # how long the finished state stays visible


class LoadState:
    """What the log has told so far."""

    def __init__(self):
        self.step = 0                 # index into STEPS of the running step
        self.done = False
        self.weights = (0, 0)
        self.parts = {}               # "cuda0" / "ram" -> (done, total) bytes
        self.ssd = None               # GiB of experts left on the SSD

    def feed(self, line):
        if "basalt: system:" in line:            # a new server start in the same log
            self.__init__()
        elif m := re.search(r"load: weights (\d+) (\d+)", line):
            self.weights = (int(m[1]), int(m[2]))
            self.step = max(self.step, 2)
        elif m := re.search(r"load: share (cuda\d+|ram) (\d+) (\d+)", line):
            self.parts[m[1]] = (int(m[2]), int(m[3]))
        elif "generate: expert cache" in line:
            self.step = max(self.step, 1)
        elif "prompt path borrows" in line:
            self.step = max(self.step, 3)
        elif m := re.search(r"file \(SSD\) ([\d.]+) GiB", line):
            self.ssd = float(m[1])
        elif "VRAM free with everything loaded" in line:
            self.finish()

    def finish(self):
        self.step, self.done = len(STEPS) - 1, True


class Bar(QWidget):
    """Rounded gradient bar."""

    def __init__(self, height=8):
        super().__init__()
        self.value = 0.0
        self.setFixedHeight(height)

    def set(self, value):
        self.value = min(max(value, 0.0), 1.0)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        r = QRectF(self.rect())
        radius = r.height() / 2
        p.setBrush(QColor("#1a2547"))
        p.drawRoundedRect(r, radius, radius)
        if self.value > 0:
            g = QLinearGradient(0, 0, r.width(), 0)
            for pos, color in ((0, "#22D3EE"), (0.55, "#3B82F6"), (1, "#8B5CF6")):
                g.setColorAt(pos, QColor(color))
            p.setBrush(g)
            p.drawRoundedRect(QRectF(0, 0, max(r.width() * self.value, r.height()), r.height()), radius, radius)


class LoadCard(QFrame):
    """Dialog box floating in the middle of its parent, hidden until begin() is called.

    It closes itself once the model is loaded; after a failure it stays until the user closes it.
    """

    warning = Signal(str)          # experts left on the SSD, still to be shown after the dialog is gone

    def __init__(self, host, log_root=LOG_ROOT):
        super().__init__(host)
        self.setObjectName("loadDialog")
        self.setStyleSheet("#loadDialog{background:#101a38;border:1px solid #35d0ff;border-radius:14px}")
        host.installEventFilter(self)          # stay centred when the window is resized
        self.log_root = Path(log_root)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        head = QHBoxLayout()
        self.title, self.clock = QLabel(), QLabel()
        self.title.setStyleSheet("font-weight:700;font-size:15px")
        self.clock.setStyleSheet(f"color:{MUTED}")
        head.addWidget(self.title, 1)
        head.addWidget(self.clock)
        lay.addLayout(head)

        row = QHBoxLayout()
        self.chips = []
        for name in MEMORY_STEPS + STEPS:
            chip = QLabel(name)
            chip.setAlignment(Qt.AlignCenter)
            self.chips.append(chip)
            row.addWidget(chip)
        lay.addLayout(row)

        self.bars, self.rows = {}, {}
        for key, name in (("free_ram", "RAM frei"), ("free_vram", "VRAM frei"),
                          ("all", "Gewichte"), ("cuda0", "→ VRAM"), ("ram", "→ RAM")):
            holder = QWidget()
            holder.setStyleSheet("background:transparent")
            self.rows[key] = holder
            line = QHBoxLayout(holder)
            line.setContentsMargins(0, 0, 0, 0)
            label, value, bar = QLabel(name), QLabel("–"), Bar(14 if key == "all" else 8)
            label.setFixedWidth(72)
            value.setFixedWidth(230)
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            value.setStyleSheet(f"color:{MUTED}")
            line.addWidget(label)
            line.addWidget(bar, 1)
            line.addWidget(value)
            lay.addWidget(holder)
            self.bars[key] = (bar, value)

        self.note = QLabel()
        self.note.setWordWrap(True)
        lay.addWidget(self.note)

        foot = QHBoxLayout()
        foot.addStretch(1)
        self.button = QPushButton()
        self.button.clicked.connect(self.on_button)
        foot.addWidget(self.button)
        lay.addLayout(foot)

        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.poll)
        self.phase = "load"            # "memory" while steps 1 and 2 run
        self.prepared = False          # steps 1 and 2 ran for the start that is shown
        self.memory_only = False       # engine without load log: only steps 1 and 2 are shown
        self.cancelled = False
        self.hide()

    def on_button(self):
        if self.phase == "memory":
            self.cancelled = True
        self.hide()                    # while loading it goes on, only the dialog is closed

    def begin_memory(self, title):
        """Step 1: show the dialog before anything is started."""
        self.timer.stop()
        self.name, self.started, self.state = title, time.monotonic(), LoadState()
        self.phase, self.prepared, self.cancelled, self.failed = "memory", True, False, None
        self.memory_only = False
        self.memory_step, self.memory_note, self.memory_ok = 0, "Warte, bis RAM und VRAM frei sind …", True
        for key in ("free_ram", "free_vram"):
            bar, value = self.bars[key]
            bar.set(0)
            value.setText("–")
        self.render()
        self.show()
        self.raise_()
        self.place()

    def show_memory(self, step, note, ok, values):
        """values: {"free_ram" / "free_vram": (free, total, needed)} in GB."""
        self.memory_step, self.memory_note, self.memory_ok = step, note, ok
        for key, (free, total, need) in values.items():
            bar, value = self.bars[key]
            bar.set(free / total if total else 0)
            value.setText(f"{free:.1f} von {total:.1f} GB  ·  nötig {need}")
            value.setStyleSheet(f"color:{GR if free >= need else AM}")
        self.render()

    def close_soon(self):
        """Engines without a load log (Strata): close shortly after steps 1 and 2."""
        self.memory_step, self.memory_only = len(MEMORY_STEPS), True
        self.render()
        started = self.started
        QTimer.singleShot(CLOSE_MS, self, lambda: self.started == started and self.hide())

    def begin(self, title):
        """Call right before the server process is started: only lines written from now on count."""
        continued = self.phase == "memory" and self.isVisible()
        self.prepared = continued
        self.phase, self.memory_only = "load", False
        self.name, self.state = title, LoadState()
        self.started = self.started if continued else time.monotonic()
        self.offsets = {p: p.stat().st_size for p in self.log_root.glob("*/engine.log")}
        self.log, self.rest, self.failed = None, b"", None
        self.render()
        self.show()
        self.raise_()
        self.place()
        self.timer.start()

    def place(self):
        host = self.parentWidget()
        width = min(WIDTH, host.width() - 32)
        self.setFixedWidth(width)
        self.layout().activate()
        self.resize(width, self.sizeHint().height())
        self.move((host.width() - width) // 2, max(0, (host.height() - self.height()) // 2))

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Resize and self.isVisible():
            self.place()
        return False

    def complete(self):
        """Loading is over: show the finished state briefly, then close."""
        self.timer.stop()
        self.render()
        if self.state.ssd:
            self.warning.emit(f"{self.state.ssd:.1f} GiB Experten liegen auf der SSD: langsam. "
                              "Vor dem nächsten Start RAM freimachen.")
        started = self.started
        QTimer.singleShot(CLOSE_MS, self, lambda: self.started == started and self.state.done and self.hide())

    def ready(self):
        """The server reports the model as loaded."""
        if self.timer.isActive():
            self.read()
            self.state.finish()
            self.complete()

    def fail(self, reason):
        if self.timer.isActive():
            self.timer.stop()
            self.failed = reason
            self.render()

    def read(self):
        try:
            if self.log is None:                      # the first log that grows belongs to this start
                for path in self.log_root.glob("*/engine.log"):
                    if path.stat().st_size != self.offsets.get(path, 0):
                        self.log = path
                        break
                else:
                    return
            offset = self.offsets.get(self.log, 0)
            if self.log.stat().st_size < offset:      # log was rotated
                offset = 0
            with self.log.open("rb") as f:
                f.seek(offset)
                data = f.read()
        except OSError:
            return                                    # try again with the next tick
        self.offsets[self.log] = offset + len(data)
        *lines, self.rest = (self.rest + data).split(b"\n")
        for line in lines:
            self.state.feed(line.decode("utf-8", "replace"))

    def poll(self):
        self.read()
        if self.state.done:
            self.complete()
        else:
            self.render()

    def render(self):
        s, memory = self.state, self.phase == "memory"
        word = "Fehler beim Laden" if self.failed else "bereit" if s.done else "wird geladen"
        self.title.setText(f"{self.name}: Start wird vorbereitet" if memory else f"{self.name} {word}")
        self.clock.setText(f"{time.monotonic() - self.started:.0f} s")
        first = len(MEMORY_STEPS)
        current = self.memory_step if memory else first + s.step
        for i, chip in enumerate(self.chips):
            if (s.done and not memory) or i < current:
                mark, color = "✓ ", GR
            elif i == current:
                mark, color = "● ", RD if self.failed else CY
            else:
                mark, color = "", MUTED
            chip.setText(mark + (MEMORY_STEPS + STEPS)[i])
            chip.setStyleSheet(f"color:{color};border:1px solid {color if mark else '#22305a'};"
                               "border-radius:8px;padding:5px;font-size:12px;font-weight:600")
            chip.setVisible((i >= first or self.prepared) and not (i >= first and self.memory_only))
        for key, holder in self.rows.items():
            holder.setVisible(key.startswith("free_") == memory)
        for key in ("all", "cuda0", "ram"):
            bar, value = self.bars[key]
            done, total = s.weights if key == "all" else s.parts.get(key, (0, 0))
            if s.done and total:
                done = total
            bar.set(done / total if total else 0)
            value.setText(f"{done / GIB:.1f} / {total / GIB:.1f} GiB" if total else "–")
        if memory:
            text, color = self.memory_note, MUTED if self.memory_ok else AM
        elif self.failed:
            text, color = self.failed, RD
        elif s.ssd is None:
            text, color = "", MUTED
        elif s.ssd > 0:
            text, color = f"⚠ {s.ssd:.1f} GiB Experten liegen auf der SSD: langsam. Vor dem Start RAM freimachen.", AM
        else:
            text, color = "✓ Nichts auf der SSD: volles Tempo möglich.", GR
        self.note.setText(text)
        self.note.setStyleSheet(f"color:{color}")
        self.note.setVisible(bool(text))
        self.button.setText("Schließen" if self.memory_only else "Abbrechen" if memory else "Schließen" if self.failed or s.done else "Ausblenden")
        if self.isVisible():
            self.place()
