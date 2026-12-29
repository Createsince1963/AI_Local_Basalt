"""Animated waiting view for question generation; it shows the real steps reported by the background job."""
import re
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget

QML_FILE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "Loading.qml"


class LoadingView(QQuickWidget):
    words = None                  # translation of the quiz window; None keeps German

    def __init__(self):
        super().__init__()
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.setClearColor(QColor("#0C1530"))
        self.setSource(QUrl.fromLocalFile(str(QML_FILE)))
        self.setMinimumHeight(470)
        self.hide()

    def _set(self, **values):
        root = self.rootObject()
        if root is not None:
            for name, value in values.items():
                root.setProperty(name, value)

    def start(self, total=0):
        english = bool(self.words) and self.words("Abbrechen") != "Abbrechen"
        self._set(english=english, stage="write", detail="The AI is starting …" if english else "Die KI legt los …", done=0, total=total, active=True)
        self.show()

    def step(self, text):
        """A progress message of the job: picks the step and the number of finished questions."""
        stage = "language" if text.startswith("Prüfe, ob") else "check" if text.startswith("Gegencheck") else "write"
        self._set(stage=stage, detail=self.words(text) if self.words else text)
        count = re.search(r"(\d+) von (\d+)", text)
        if count:
            done = int(count[1])
            if text.startswith("Frage "):        # "Frage 3 von 8 wird erstellt": two are finished
                done -= 1
            self._set(done=done, total=int(count[2]))

    def stop(self):
        self._set(active=False)
        self.hide()
