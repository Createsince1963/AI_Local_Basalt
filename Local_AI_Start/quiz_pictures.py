"""Pictures of the quiz window: the picture above a question, the number input and the flag overview."""
import base64
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListView,
                               QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget)

import quiz_content
from quiz_board import CYAN

FRAME = 8


def data_of(uri):
    """(media type, bytes) of a base64 data URI; ("", b"") when it is none."""
    head, _, body = str(uri or "").partition(",")
    if not head.startswith("data:") or not head.endswith(";base64"):
        return "", b""
    try:
        return head[5:-7], base64.b64decode(body)
    except ValueError:
        return "", b""


def pixmap(uri, box, ratio=1.0):
    """The picture scaled into `box`, keeping its shape; an empty pixmap when unreadable."""
    kind, raw = data_of(uri)
    target = QSize(round(box.width() * ratio), round(box.height() * ratio))
    if kind == "image/svg+xml":
        renderer = QSvgRenderer(QByteArray(raw))
        if not renderer.isValid():
            return QPixmap()
        size = renderer.defaultSize().scaled(target, Qt.KeepAspectRatio)
        image = QImage(size, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        renderer.render(painter, QRectF(0, 0, size.width(), size.height()))
        painter.end()
        result = QPixmap.fromImage(image)
    else:
        result = QPixmap()
        if not result.loadFromData(raw):
            return QPixmap()
        result = result.scaled(target, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    result.setDevicePixelRatio(ratio)
    return result


class PictureBox(QWidget):
    """The picture of a question in a framed card in the colours of the answer bars."""

    def __init__(self, height=120):
        super().__init__()
        self.uri, self.shown = "", QPixmap()
        self.setFixedHeight(height)
        self.hide()

    def set_picture(self, uri):
        self.uri = uri or ""
        self.render_picture()
        self.setVisible(not self.shown.isNull())
        self.update()

    def render_picture(self):
        box = QSize(min(420, max(1, self.width() - 40)), self.height() - 2 * FRAME - 4)
        self.shown = pixmap(self.uri, box, self.devicePixelRatioF()) if self.uri else QPixmap()

    def resizeEvent(self, _event):
        if self.uri:
            self.render_picture()

    def paintEvent(self, _event):
        if self.shown.isNull():
            return
        size = self.shown.deviceIndependentSize()
        picture = QRectF((self.width() - size.width()) / 2, (self.height() - size.height()) / 2,
                         size.width(), size.height())
        card = picture.adjusted(-FRAME, -FRAME, FRAME, FRAME)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(card, 12, 12)
        p.fillPath(path, QColor("#0F1A3A"))
        p.setPen(QPen(QColor(CYAN), 2))
        p.drawPath(path)
        p.drawPixmap(picture.topLeft(), self.shown)


class EstimateRow(QWidget):
    """Free number input for estimate questions."""

    guessed = Signal(str, bool)            # typed text, before Christ

    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 6, 0, 6)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Deine Schätzung als Zahl")
        self.input.setMaxLength(30)
        self.input.setMinimumWidth(220)
        self.unit = QLabel()
        self.unit.setStyleSheet("color:#c7d2fe")
        self.before = QCheckBox("v. Chr.")
        self.button = QPushButton("Schätzen  ✔")
        self.button.setObjectName("primary")
        row.addStretch()
        for widget in (self.input, self.unit, self.before, self.button):
            row.addWidget(widget)
        row.addStretch()
        self.button.clicked.connect(lambda _=False: self.send())
        self.input.returnPressed.connect(self.send)
        self.hide()

    def send(self):
        if self.isVisible() and self.input.isEnabled():
            self.guessed.emit(self.input.text(), self.before.isVisible() and self.before.isChecked())

    def ask(self, extra):
        self.input.clear()
        self.before.setChecked(False)
        self.unit.setText(extra.get("unit", ""))
        self.before.setVisible(bool(extra.get("year")))
        self.lock(False)
        self.show()
        self.input.setFocus()

    def lock(self, locked):
        for widget in (self.input, self.before, self.button):
            widget.setEnabled(not locked)


class FlagOverview(QDialog):
    """All flags with their names; search and save as SVG files."""

    def __init__(self, parent, words=lambda text: text):
        super().__init__(parent)
        self.words = words
        images, rows = quiz_content.load()
        self.flags = sorted(((r["answer"], r["explanation"], images.get(r["image"], ""))
                             for r in rows if r["area"] == "Flaggen"), key=lambda f: f[0].casefold())
        self.setWindowTitle(words("Flaggenübersicht"))
        self.setStyleSheet("QDialog { background:#0B1330 } QLabel { color:#8A97BD }"
                           " QLineEdit { background:#0D1630; color:#E8EFFB; border:1px solid #2C3D6E;"
                           " border-radius:8px; padding:6px 10px }"
                           " QPushButton { color:#E8EFFB; border:1px solid #35D0FF; border-radius:8px; padding:7px 14px;"
                           " background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #123A63,stop:1 #3A2A7A) }")
        self.resize(900, 700)
        column = QVBoxLayout(self)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(words("Land oder Erdteil suchen …"))
        self.save = QPushButton(words("⬇  Alle Flaggen speichern …"))
        self.save.setObjectName("primary")
        top.addWidget(self.search, 1)
        top.addWidget(self.save)
        column.addLayout(top)
        self.view = QListWidget()
        self.view.setViewMode(QListView.IconMode)
        self.view.setResizeMode(QListView.Adjust)
        self.view.setMovement(QListView.Static)
        self.view.setWordWrap(True)
        self.view.setIconSize(QSize(120, 80))
        self.view.setGridSize(QSize(160, 140))
        self.view.setStyleSheet("QListWidget { background:#0D1630; border:1px solid #2C3D6E; border-radius:12px;"
                                " color:#E8EFFB }")
        for name, region, uri in self.flags:
            item = QListWidgetItem(pixmap(uri, QSize(120, 80)), name)
            item.setData(Qt.UserRole, f"{name} {region}".casefold())
            item.setTextAlignment(Qt.AlignHCenter)
            self.view.addItem(item)
        column.addWidget(self.view)
        self.note = QLabel(words("Flaggenbilder: flag-icons (MIT-Lizenz)"))
        column.addWidget(self.note)
        self.search.textChanged.connect(self.filter)
        self.save.clicked.connect(lambda _=False: self.choose_folder())

    def filter(self, text):
        for i in range(self.view.count()):
            item = self.view.item(i)
            item.setHidden(text.strip().casefold() not in item.data(Qt.UserRole))

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.words("Ordner für die Flaggen wählen"))
        if folder:
            self.export(folder)

    def export(self, folder):
        """One SVG file per country in <folder>/Flaggen. Returns how many were written."""
        target = Path(folder) / "Flaggen"
        written = 0
        try:
            target.mkdir(parents=True, exist_ok=True)
            for name, _region, uri in self.flags:
                safe = "".join(c if c.isalnum() or c in " -.()" else "_" for c in name)
                (target / f"{safe}.svg").write_bytes(data_of(uri)[1])
                written += 1
        except OSError as err:
            self.note.setText(f"{self.words('Speichern nicht möglich')}: {err}")
            return written
        self.note.setText(f"{written} {self.words('Flaggen gespeichert in')} {target}")
        return written
