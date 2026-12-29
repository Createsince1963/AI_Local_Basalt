"""One card with a list of collapsible entries. Every entry starts closed."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

BORDER, MUTED = "#22305a", "#8a97bd"


class Section(QWidget):
    def __init__(self, title, body, status=""):
        super().__init__()
        self.title = title
        self.body = body
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.head = QPushButton()
        self.head.setCheckable(True)
        self.head.setCursor(Qt.PointingHandCursor)
        self.head.setStyleSheet("QPushButton { background:transparent; border:1px solid transparent; "
                                "text-align:left; padding:8px 4px; font-weight:600 }"
                                "QPushButton:hover, QPushButton:focus { border-color:#35d0ff }")
        line = QHBoxLayout(self.head)              # status sits right-aligned inside the header button
        line.setContentsMargins(8, 0, 8, 0)
        line.addStretch()
        self.status = QLabel()
        self.status.setAttribute(Qt.WA_TransparentForMouseEvents)
        line.addWidget(self.status)
        layout.addWidget(self.head)
        layout.addWidget(body)
        self.head.toggled.connect(self.set_open)
        self.set_status(status, MUTED)
        self.set_open(False)

    def set_open(self, is_open):
        self.body.setVisible(is_open)
        self.status.setVisible(not is_open)     # the body shows the full status itself
        self.head.setText(("\u25be  " if is_open else "\u25b8  ") + self.title)

    def set_status(self, text, color):
        self.status.setStyleSheet(f"color:{color};font-weight:600")
        self.status.setText(text)


class SectionList(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(8, 4, 8, 4)
        self.layout_.setSpacing(2)

    def add(self, title, body, status=""):
        if self.layout_.count():
            rule = QFrame()
            rule.setFixedHeight(1)
            rule.setStyleSheet(f"background:{BORDER}")
            self.layout_.addWidget(rule)
        section = Section(title, body, status)
        self.layout_.addWidget(section)
        return section
