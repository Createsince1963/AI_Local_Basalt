"""Tuning tab of the test window: the Tuning page of the AI Hub (AI_Launcher), copied to tuning_hub/.

The copy has its own settings (tuning_hub/config.json); the AI_Launcher folder is not touched.
Model, runtime and server paths are still resolved below the AI tools folder (D:\\@AI Tools).
"""
import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

HUB = Path(__file__).resolve().parent / "tuning_hub"
TOOLS = Path(os.environ.get("LOCALAI_TOOLS", r"D:\@AI Tools"))
MIN_WIDTH, MIN_HEIGHT = 1500, 980      # below this size the page scrolls instead of overlapping


class TuningTab(QWidget):
    """The page is built on first display, so opening the test window stays fast."""

    def __init__(self):
        super().__init__()
        self.page = self.monitor = self.procs = None
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(0, 0, 0, 0)

    def showEvent(self, event):
        super().showEvent(event)
        if self.page is None:
            try:
                self.build()
            except Exception as err:   # the other test tabs must keep working
                self.page = QLabel(f"Tuning konnte nicht geladen werden:\n{err}")
                self.page.setWordWrap(True)
                self.page.setAlignment(Qt.AlignCenter)
                self.layout_.addWidget(self.page)

    def build(self):
        if str(HUB) not in sys.path:
            sys.path.append(str(HUB))
        from core.config import Config
        from core.downloads import DownloadManager
        from core.monitor import Monitor
        from core.procs import ProcessManager
        from ui import theme
        from ui.context import Ctx
        from ui.tuning_page import TuningPage

        theme.set_mode("dark")
        cfg = Config.load(TOOLS)
        procs = ProcessManager()
        monitor = Monitor(float(cfg.data.get("monitor_interval", 1.0)), TOOLS)
        ctx = Ctx(cfg=cfg, procs=procs, downloads=DownloadManager(), monitor=monitor,
                  log=print, goto=lambda _key: None, refresh_services=lambda: None)
        page = TuningPage(ctx)
        page.setObjectName("tuningPage")
        page.setAttribute(Qt.WA_StyledBackground)        # own dark background, independent of the host window
        page.setStyleSheet(theme.qss("dark") + "\nQWidget#tuningPage { background:#0a1024 }")
        palette = QPalette(QColor("#101a38"), QColor("#0a1024"))     # button, window: no light gaps between panes
        page.setPalette(palette)
        page.setMinimumSize(MIN_WIDTH, MIN_HEIGHT)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setWidget(page)
        self.layout_.addWidget(area)
        self.page, self.monitor, self.procs = page, monitor, procs
        monitor.start()
        page.on_show()

    def shutdown(self):
        if self.monitor:
            self.page.shutdown()
            self.monitor.stop()
            self.procs.stop_all()          # only what was started from this tab
