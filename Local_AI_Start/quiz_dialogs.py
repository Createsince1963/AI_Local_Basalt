"""Two cards of "Quiz Laura": who is playing (one button per profile) and the final score of a round."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from quiz_lang import t

COLUMNS = 3
STYLE = """
QPushButton#profile { padding:12px 10px; font-size:17px; font-weight:700; min-width:140px; min-height:66px }
QPushButton#profile:default { border:2px solid #22d3ee; background:#1f3159 }
QLabel#title { font-size:22px; font-weight:700; color:#f4f8ff }
QLabel#score { font-size:40px; font-weight:700; color:#22d3ee }
QLabel#note { font-size:14px; color:#8a97bd }
QLabel#line { font-size:15px; color:#e8edfb }
"""


def _label(text, name):
    label = QLabel(text)
    label.setObjectName(name)
    label.setTextFormat(Qt.PlainText)
    label.setWordWrap(True)
    return label


class _Card(QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setObjectName("tests")                          # same background as the quiz window
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet((parent.styleSheet() if parent else "") + STYLE)
        self.setWindowTitle(title)
        self.setMinimumWidth(600)
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(20, 18, 20, 18)
        self.column.setSpacing(12)

    def button(self, text, action, name="", default=False):
        button = QPushButton(text)
        button.setObjectName(name)
        button.setAutoDefault(default)
        button.setDefault(default)
        button.clicked.connect(lambda _=False: action())
        return button


class ProfileDialog(_Card):
    """One large button per profile; new names are typed below. `name` holds the choice."""

    def __init__(self, parent, question, profiles, selected):
        """profiles: (name, short note) pairs."""
        super().__init__(parent, t("Wer spielt?"))
        self.name = None
        self.column.addWidget(_label(t(question), "title"))
        grid = QGridLayout()
        grid.setSpacing(10)
        for i, (name, note) in enumerate(profiles):
            text = f"👤  {name}".replace("&", "&&") + (f"\n{note}" if note else "")
            chosen = name == selected
            button = self.button(text, lambda n=name: self.choose(n), "profile", chosen)
            grid.addWidget(button, i // COLUMNS, i % COLUMNS)
            if chosen:
                button.setFocus()
        self.column.addLayout(grid)
        self.entry = QLineEdit()
        self.entry.setPlaceholderText(t("Name eintippen, dann Enter"))
        self.entry.setMaxLength(40)
        self.entry.returnPressed.connect(self.add)
        self.entry.hide()
        self.column.addWidget(self.entry)
        row = QHBoxLayout()
        row.addWidget(self.button(t("➕  Neuer Name"), self.new_name))
        row.addStretch()
        row.addWidget(self.button(t("Abbrechen"), self.reject))
        self.column.addLayout(row)

    def new_name(self):
        for button in self.findChildren(QPushButton):
            button.setDefault(False)                         # Enter belongs to the text field now
        self.entry.show()
        self.entry.setFocus()

    def add(self):
        if self.entry.text().strip():
            self.choose(self.entry.text())

    def choose(self, name):
        self.name = name
        self.accept()


class ScoreDialog(_Card):
    """Final score of a profile. Accepted means: play another round."""

    def __init__(self, parent, player, score, facts, questions, ranking):
        """facts, questions and ranking are ready-made lines of text."""
        super().__init__(parent, t("Endstand"))
        self.column.addWidget(_label(f"👤  {player}", "title"))
        self.column.addWidget(_label(score, "score"))
        for fact in facts:
            self.column.addWidget(_label(fact, "line"))
        if questions:
            self.column.addWidget(_label(t("Fragen dieser Runde"), "note"))
            self.column.addWidget(self.scrolling(questions))
        if ranking:
            self.column.addWidget(_label(t("Bestwerte aller Profile"), "note"))
            for line in ranking:
                self.column.addWidget(_label(line, "line"))
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.button(t("▶  Neue Runde"), self.accept, "primary", True))
        row.addWidget(self.button(t("Schließen"), self.reject))
        self.column.addLayout(row)

    def scrolling(self, lines):
        """Long rounds stay on small screens."""
        body = QWidget()
        body.setStyleSheet("background:transparent")
        column = QVBoxLayout(body)
        column.setContentsMargins(0, 0, 0, 0)
        for line in lines:
            column.addWidget(_label(line, "line"))
        column.addStretch()
        area = QScrollArea()
        area.setWidget(body)
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.viewport().setStyleSheet("background:transparent")
        area.setStyleSheet("background:transparent")
        area.setFixedHeight(min(220, 46 * len(lines)))
        return area


class ScreenDialog(_Card):
    """Which monitor shows the quiz; the second one is preselected. `screen` holds the choice."""

    def __init__(self, style, screens, primary):
        super().__init__(None, t("Monitor wählen"))
        self.setStyleSheet(style + STYLE)
        self.screen = None
        self.column.addWidget(_label(t("Auf welchem Monitor soll das Quiz laufen?"), "title"))
        others = [s for s in screens if s != primary]
        preferred = others[0] if others else primary
        row = QHBoxLayout()
        for number, screen in enumerate(screens, 1):
            size = screen.geometry()
            main = f"\n{t('Hauptbildschirm')}" if screen == primary else ""
            text = f"🖥  Monitor {number}\n{size.width()} × {size.height()}{main}"
            button = self.button(text, lambda s=screen: self.choose(s), "profile", screen == preferred)
            row.addWidget(button)
            if screen == preferred:
                button.setFocus()
        self.column.addLayout(row)

    def choose(self, screen):
        self.screen = screen
        self.accept()
