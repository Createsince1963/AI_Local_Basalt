"""Tab "Schätzfragen": type a number, the closer it is, the more points."""

from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import quiz_lang
from quiz_estimate_data import DATA

ROUND = 10
UNITS_EN = {"Tage": "days"}

TEXT = {
    "de": {"start": "▶  Runde starten", "check": "Prüfen", "next": "Weiter  ▶", "idle": "10 Fragen: Zahl schätzen, je näher, desto mehr Punkte (höchstens 100 je Frage).",
           "status": "Frage {0} von {1}   ·   {2} Punkte", "year": "Jahr", "answer": "Deine Schätzung", "bad": "Bitte eine Zahl eingeben.",
           "result": "Richtig: {0}   ·   du: {1}   ·   +{2} Punkte", "end": "Runde beendet: {0} von {1} Punkten."},
    "en": {"start": "▶  Start round", "check": "Check", "next": "Next  ▶", "idle": "10 questions: estimate the number, the closer the more points (up to 100 each).",
           "status": "Question {0} of {1}   ·   {2} points", "year": "year", "answer": "Your estimate", "bad": "Please enter a number.",
           "result": "Correct: {0}   ·   you: {1}   ·   +{2} points", "end": "Round over: {0} of {1} points."},
}


def entries():
    """(question German, question English, value, unit) per question."""
    for line in DATA.strip().splitlines():
        german, english, value, unit = line.split("|")
        yield german, english, float(value), unit


def parse(text, value=0):
    """A typed number in German or English writing; None if it is none."""
    s = text.strip().replace(" ", "").replace("'", "")
    if "," in s and "." in s:                                  # the later sign is the decimal one
        thousands = "." if s.rfind(",") > s.rfind(".") else ","
        s = s.replace(thousands, "")
    elif s.count(".") > 1 or s.count(",") > 1:
        s = s.replace(".", "").replace(",", "")
    else:
        head, sep, tail = s.replace(",", ".").partition(".")
        if sep and len(tail) == 3 and abs(value) >= 1000 and head.lstrip("-") not in ("", "0"):
            s = head + tail                                    # 40.075 and 40,075 are forty thousand
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def points(guess, value, unit):
    """0 to 100. Years: two points less per year. Other numbers: nothing from 50 % off."""
    if unit == "y":
        return max(0, round(100 - 2 * abs(guess - value)))
    if guess == value:
        return 100
    off = abs(guess - value) / (abs(value) or 1)
    return max(0, round(100 * (1 - off / 0.5)))


def shown(number, unit, language):
    if number == int(number):
        text = f"{int(number)}" if unit == "y" or abs(number) < 10000 else f"{int(number):,}"
    else:
        text = f"{number:g}" if abs(number) < 100000 else f"{number:,.2f}"
    if language == "de":
        text = text.translate(str.maketrans(",.", ".,"))
    if unit and unit != "y":
        text += " " + (UNITS_EN.get(unit, unit) if language == "en" else unit)
    return text


class EstimatePage(QWidget):
    def __init__(self):
        super().__init__()
        self.all = list(entries())
        self.open = []                     # not yet asked since the program started
        self.round, self.index, self.score, self.answered = [], 0, 0, False
        layout = QVBoxLayout(self)
        self.status = QLabel()
        self.question = QLabel()
        self.result = QLabel()
        for widget, style in ((self.status, "color:#8a97bd; font-size:16px; font-weight:bold"),
                              (self.question, "color:#e8edfb; font-size:24px; font-weight:bold"),
                              (self.result, "color:#c7d2fe; font-size:18px")):
            widget.setWordWrap(True)
            widget.setTextFormat(Qt.PlainText)
            widget.setStyleSheet(style)
        self.entry = QLineEdit()
        self.entry.setMaximumWidth(260)
        self.button = QPushButton()
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.press)
        self.entry.returnPressed.connect(self.press)
        line = QHBoxLayout()
        line.addWidget(self.entry)
        line.addWidget(self.button)
        line.addStretch()
        layout.addWidget(self.status)
        layout.addWidget(self.question)
        layout.addLayout(line)
        layout.addWidget(self.result)
        layout.addStretch()
        self.refresh()

    def language(self):
        return "en" if quiz_lang.language() == "en" else "de"

    def press(self):
        if not self.round or (self.answered and self.index + 1 >= len(self.round)):
            self.new_round()
        elif self.answered:
            self.index, self.answered = self.index + 1, False
            self.entry.clear()
        else:
            _, _, value, unit = self.round[self.index]
            guess = parse(self.entry.text(), value)
            if guess is None:
                self.result.setText(TEXT[self.language()]["bad"])
                return
            self.guess, self.gain, self.answered = guess, points(guess, value, unit), True
            self.score += self.gain
        self.refresh()

    def new_round(self):
        if len(self.open) < ROUND:
            self.open = random.sample(self.all, len(self.all))
        self.round, self.open = self.open[:ROUND], self.open[ROUND:]
        self.index, self.score, self.answered = 0, 0, False
        self.entry.clear()

    def refresh(self):
        """Also called when the language of the window changes."""
        language = self.language()
        words = TEXT[language]
        self.entry.setVisible(bool(self.round))
        if not self.round:
            self.status.setText("")
            self.question.setText(words["idle"])
            self.result.setText("")
            self.button.setText(words["start"])
            return
        german, english, value, unit = self.round[self.index]
        self.status.setText(words["status"].format(self.index + 1, len(self.round), self.score))
        self.question.setText(english if language == "en" else german)
        hint = words["year"] if unit == "y" else UNITS_EN.get(unit, unit) if language == "en" else unit
        self.entry.setPlaceholderText(words["answer"] + (f" ({hint})" if hint else ""))
        self.entry.setReadOnly(self.answered)
        self.entry.setFocus()
        last = self.index + 1 >= len(self.round)
        self.button.setText(words["start" if last else "next"] if self.answered else words["check"])
        text = ""
        if self.answered:
            text = words["result"].format(shown(value, unit, language), shown(self.guess, unit, language), self.gain)
            if last:
                text += "\n" + words["end"].format(self.score, 100 * len(self.round))
        self.result.setText(text)
