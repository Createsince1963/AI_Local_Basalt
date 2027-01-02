"""Two cards of "Quiz Laura": who is playing (one button per profile) and the final score of a round."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget)

import quiz_data as data
import quiz_jokers
from quiz_lang import t

COLUMNS = 3
STYLE = """
QPushButton#profile { padding:12px 10px; font-size:17px; font-weight:700; min-width:140px; min-height:66px }
QPushButton#profile:default { border:2px solid #22d3ee; background:#1f3159 }
QLabel#title { font-size:22px; font-weight:700; color:#f4f8ff }
QLabel#score { font-size:40px; font-weight:700; color:#22d3ee }
QLabel#note { font-size:14px; color:#8a97bd }
QLabel#line { font-size:15px; color:#e8edfb }
QCheckBox, QComboBox, QPushButton { color:#e8edfb }
QPushButton:disabled { color:#55618a }
QProgressBar#stage { border:none; border-radius:3px; background:#22305a }
QProgressBar#stage::chunk { border-radius:3px; background:#22c55e }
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
        body = QWidget()                                     # many names: the buttons scroll
        body.setStyleSheet("background:transparent")
        body.setLayout(grid)
        area = QScrollArea()
        area.setWidget(body)
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.viewport().setStyleSheet("background:transparent")
        rows = (len(profiles) + COLUMNS - 1) // COLUMNS
        area.setMinimumHeight(min(rows, 5) * 82)
        self.column.addWidget(area)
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

    def __init__(self, parent, player, score, facts, stages, ranking):
        """facts and ranking are ready-made lines of text, stages the rows of quiz_data.stage_rows."""
        super().__init__(parent, t("Endstand"))
        self.column.addWidget(_label(f"👤  {player}", "title"))
        self.column.addWidget(_label(score, "score"))
        for fact in facts:
            self.column.addWidget(_label(fact, "line"))
        if stages:
            self.column.addWidget(_label(t("Richtig je Stufe (alle Runden)"), "note"))
            self.column.addLayout(self.stage_grid(stages))
        if ranking:
            self.column.addWidget(_label(t("Bestwerte aller Profile"), "note"))
            for line in ranking:
                self.column.addWidget(_label(line, "line"))
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.button(t("▶  Neue Runde"), self.accept, "primary", True))
        row.addWidget(self.button(t("Schließen"), self.reject))
        self.column.addLayout(row)

    def stage_grid(self, stages):
        """One thin bar per difficulty stage: right answers of all answers given."""
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(1, 1)
        for row, stage in enumerate(stages):
            bar = QProgressBar()
            bar.setObjectName("stage")
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            bar.setRange(0, 100)
            bar.setValue(stage["share"])
            share = f'{stage["share"]} %' if stage["answered"] else "–"
            name = _label(f'{stage["stage"]} · {t(stage["level"])}', "line")
            numbers = _label(f'{stage["right"]} / {stage["answered"]}  ·  {share}', "line")
            name.setWordWrap(False)
            numbers.setWordWrap(False)
            numbers.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            grid.addWidget(name, row, 0)
            grid.addWidget(bar, row, 1, Qt.AlignVCenter)
            grid.addWidget(numbers, row, 2)
        return grid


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


class JokerDialog(_Card):
    """Settings of a million round: edition, the two safe amounts and the jokers.

    `picked` holds the joker kinds, `safe` the two amounts and `special` the edition.
    """

    def __init__(self, parent):
        super().__init__(parent, t("Joker wählen"))
        self.picked, self.special = [], False
        self.safe = [data.LADDER[s - 1] for s in data.SAFE_STEPS]
        self.edition = QCheckBox(t("Spezialedition bis 1.500.000 € (4 Joker)"))
        self.column.addWidget(self.edition)
        self.column.addWidget(_label(t("Sicherheitsstufen"), "line"))
        line = QHBoxLayout()
        self.levels = [QComboBox(), QComboBox()]
        for box in self.levels:
            line.addWidget(box)
        line.addStretch()
        self.column.addLayout(line)
        self.title = _label("", "title")
        self.column.addWidget(self.title)
        self.count = _label("", "note")
        self.column.addWidget(self.count)
        grid = QGridLayout()
        grid.setSpacing(10)
        icons = {"half": "✂", "audience": "👥", "swap": "⇄", "hint": "💡", "estimate": "≈"}
        self.buttons = {}
        for i, (kind, name) in enumerate(quiz_jokers.KINDS.items()):
            button = self.button(f"{icons[kind]}  {t(name)}", lambda k=kind: self.toggle(k), "profile")
            button.setCheckable(True)
            button.setStyleSheet("QPushButton:checked { border:3px solid #22d3ee; background:#1f3159 }")
            grid.addWidget(button, i // COLUMNS, i % COLUMNS)
            self.buttons[kind] = button
        self.column.addLayout(grid)
        foot = QHBoxLayout()
        foot.addStretch()
        foot.addWidget(self.button(t("Abbrechen"), self.reject))
        self.go = self.button(t("Spiel starten"), self.start, "primary", True)
        foot.addWidget(self.go)
        self.column.addLayout(foot)
        self.edition.toggled.connect(self.change_edition)
        self.fill_levels()
        for box in self.levels:
            box.currentIndexChanged.connect(lambda _=0: self.refresh())
        self.refresh()

    def ladder(self):
        return data.SPECIAL_LADDER if self.special else data.LADDER

    def fill_levels(self):
        """Every amount but the highest one can be a safe amount."""
        for box, amount in zip(self.levels, self.safe):
            box.blockSignals(True)
            box.clear()
            for value in self.ladder()[:-1]:
                box.addItem(f"{value:,}".replace(",", ".") + " €", value)
            box.setCurrentIndex(max(0, box.findData(amount)))
            box.blockSignals(False)

    def change_edition(self, special):
        self.safe = [box.currentData() for box in self.levels]
        self.special = special
        del self.picked[quiz_jokers.pick_count(special):]
        self.fill_levels()
        self.refresh()

    def toggle(self, kind):
        if kind in self.picked:
            self.picked.remove(kind)
        elif len(self.picked) < quiz_jokers.pick_count(self.special):
            self.picked.append(kind)
        self.refresh()

    def refresh(self):
        needed = quiz_jokers.pick_count(self.special)
        self.safe = [box.currentData() for box in self.levels]
        self.title.setText(t(f"Wähle {needed} Joker"))
        different = self.safe[0] != self.safe[1]
        self.count.setText(f"{len(self.picked)} / {needed}" if different
                           else t("Bitte zwei verschiedene Sicherheitsstufen wählen."))
        for kind, button in self.buttons.items():
            button.setChecked(kind in self.picked)
        self.go.setEnabled(len(self.picked) == needed and different)

    def start(self):
        if self.go.isEnabled():
            self.accept()