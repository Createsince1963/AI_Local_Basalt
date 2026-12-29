"""Shared look of the sub windows (tests, school, quiz), matching the main window of Local AI Start."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import (QAbstractSpinBox, QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

from splash import MUTED, draw_mark, draw_text

# same values as in local_ai_start.py and dashboard.qml
STYLE = """
QWidget#tests { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #04080F,stop:1 #12214A) }
QTabWidget::pane { background:rgba(14,24,46,200); border:1px solid #22305a; border-radius:12px; top:6px }
QTabBar::tab { background:transparent; border:1px solid #22305a; border-radius:8px; padding:7px 22px; margin-right:8px }
QTabBar::tab:hover { background:#17264a }
QTabBar::tab:selected { background:#1f3159; border-color:#22d3ee; font-weight:700 }
QPushButton { background:#101a38; border:1px solid #22305a; border-radius:8px; padding:10px 18px; font-size:15px }
QPushButton:hover { border-color:#35d0ff }
QPushButton:disabled { color:#55618a; border-color:#1a2547 }
QPushButton#primary { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #123a63,stop:1 #3a2a7a);
                      border-color:#35d0ff; font-weight:700 }
QPushButton#primary:disabled { background:#101a38; border-color:#22305a; color:#8a97bd }
QPushButton#chip { background:#0f1a36; border:1px solid #22305a; border-radius:8px; padding:5px 14px }
QPushButton#chip:checked { background:#1f3159; border-color:#22d3ee }
QTableWidget { background:#111c36; alternate-background-color:#0f1931; gridline-color:#1b2850;
               border:1px solid #22305a; border-radius:12px }
QTableWidget::item:selected { background:#1f3159 }
QHeaderView { background:transparent }
QHeaderView::section { background:#111c36; color:#8a97bd; border:none; border-bottom:1px solid #22305a; padding:7px }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { background:#0d1630; border:1px solid #2c3d6e; border-radius:8px;
                                                  padding:8px 12px; min-height:24px; font-size:16px }
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus { border-color:#22d3ee }
QComboBox QAbstractItemView::item { min-height:30px }
QCheckBox { spacing:8px; font-size:15px; padding:4px 10px 4px 0 }
QLabel#caption { color:#8a97bd; font-size:13px }
QPushButton#step { font-size:20px; font-weight:700; padding:0; min-width:44px; min-height:42px }
QComboBox QAbstractItemView { background:#0d1630 }
QPlainTextEdit, QListWidget { background:#0d1630; border:1px solid #22305a; border-radius:8px; padding:6px; font-size:15px }
QListWidget::item { padding:6px }
QListWidget::item:selected { background:#1f3159; border-radius:6px }
QScrollBar:vertical { background:transparent; width:8px; margin:0 }
QScrollBar::handle:vertical { background:#22305a; border-radius:4px; min-height:30px }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0 }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent }
QSplitter::handle { background:transparent; height:8px }
"""


class Header(QWidget):
    """Logo mark, wordmark of the window and one status line, like the header of the main window."""

    def __init__(self, title):
        super().__init__()
        self.title, self.info, self.color = title, "", MUTED
        self.setFixedHeight(56)

    def set_info(self, text, color=None):
        self.info, self.color = text, QColor(color) if color else MUTED
        self.setToolTip(text)
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        draw_mark(p, 4, 4, 44)
        left = Qt.AlignLeft | Qt.AlignVCenter
        draw_text(p, QRectF(84, 2, self.width() - 84, 30), self.title, 23, QColor("#F4F8FF"), 4, left, light=True)
        room, size = self.width() - 85, 13
        while size > 10 and self._width(size) > room:         # a long status line gets smaller ...
            size -= 1
        info = self.info
        if self._width(size) > room:                          # ... and is shortened visibly, never cut off
            font = QFont(self.font())
            font.setPixelSize(size)
            font.setLetterSpacing(QFont.AbsoluteSpacing, 0.5)
            info = QFontMetrics(font).elidedText(info, Qt.ElideRight, room)
        draw_text(p, QRectF(85, 33, room, 18), info, size, self.color, 0.5, left)

    def _width(self, size):
        font = QFont(self.font())
        font.setPixelSize(size)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 0.5)
        return QFontMetrics(font).horizontalAdvance(self.info) + 4


class Stepper(QWidget):
    """Number input with large minus and plus buttons; the value can also be typed."""

    def __init__(self, low, high, value, suffix="", zero_text="", step=0):
        """A step below 1 makes it a decimal number with two places."""
        super().__init__()
        line = QHBoxLayout(self)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(4)
        if step and step != int(step):
            self.spin = QDoubleSpinBox()
            self.spin.setDecimals(2)
            self.spin.setSingleStep(step)
        else:
            self.spin = QSpinBox()
        self.spin.setRange(low, high)
        self.spin.setValue(value)
        self.spin.setSuffix(suffix)
        self.spin.setSpecialValueText(zero_text)
        self.spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.spin.setAlignment(Qt.AlignCenter)
        self.spin.setMinimumWidth(110)
        for text, step, widget in (("−", -1, None), ("", 0, self.spin), ("+", 1, None)):
            if widget is None:
                widget = QPushButton(text)
                widget.setObjectName("step")
                widget.setAutoRepeat(True)
                widget.clicked.connect(lambda _=False, n=step: self.spin.stepBy(n))
            line.addWidget(widget)

    def value(self):
        return self.spin.value()

    def setValue(self, value):
        self.spin.setValue(value)


def field(caption, widget):
    """A widget with its caption above it."""
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(4)
    label = QLabel(caption)
    label.setObjectName("caption")
    column.addWidget(label)
    column.addWidget(widget)
    return box
