"""Tab "Urlaubssätze": 100 travel phrases in 23 languages, four answers each.

The phrases are plain text files in travel_phrases/, one phrase per line. Line n is the same
phrase in every file; Basis.txt holds "German|English". Written by Claude, not checked by
native speakers, so a wrong line can simply be corrected in its file.
"""

from __future__ import annotations

import random
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                               QWidget)

import quiz_lang

ROUND = 10
FOLDER = Path(__file__).resolve().parent / "travel_phrases"
ENGLISH_NAMES = {
    "Arabisch": "Arabic", "Dänisch": "Danish", "Englisch": "English", "Französisch": "French",
    "Griechisch": "Greek", "Hindi": "Hindi", "Indonesisch": "Indonesian", "Italienisch": "Italian",
    "Japanisch": "Japanese", "Koreanisch": "Korean", "Kroatisch": "Croatian", "Mandarin": "Mandarin",
    "Niederländisch": "Dutch", "Norwegisch": "Norwegian", "Polnisch": "Polish", "Portugiesisch": "Portuguese",
    "Russisch": "Russian", "Schwedisch": "Swedish", "Spanisch": "Spanish", "Thai": "Thai",
    "Tschechisch": "Czech", "Türkisch": "Turkish", "Ungarisch": "Hungarian",
}
TEXT = {
    "de": {"language": "Sprache", "reverse": "Umgekehrt (Satz verstehen)", "start": "▶  Runde starten",
           "next": "Weiter  ▶", "idle": "10 Sätze für den Urlaub, je vier Antworten zur Auswahl.",
           "say": "Wie sagt man auf {0}: „{1}“", "mean": "Was bedeutet ({0}): „{1}“",
           "status": "Frage {0} von {1}   ·   {2} richtig", "right": "Richtig!", "wrong": "Richtig ist: {0}",
           "end": "Runde beendet: {0} von {1} richtig."},
    "en": {"language": "Language", "reverse": "Reverse (understand the phrase)", "start": "▶  Start round",
           "next": "Next  ▶", "idle": "10 phrases for your holiday, four answers each.",
           "say": "How do you say in {0}: “{1}”", "mean": "What does this mean ({0}): “{1}”",
           "status": "Question {0} of {1}   ·   {2} right", "right": "Correct!", "wrong": "Correct is: {0}",
           "end": "Round over: {0} of {1} right."},
}


def lines(name):
    return [line.strip() for line in (FOLDER / f"{name}.txt").read_text(encoding="utf-8").splitlines() if line.strip()]


def languages():
    return sorted(f.stem for f in FOLDER.glob("*.txt") if f.stem != "Basis")


def make_round(name, ui, reverse, count=ROUND):
    """[(shown phrase, four options, index of the right one)] for one round."""
    base = [line.split("|")[0 if ui == "de" else 1] for line in lines("Basis")]
    foreign = lines(name)
    shown, answers = (foreign, base) if reverse else (base, foreign)
    questions = []
    for i in random.sample(range(len(base)), count):
        others = list({answers[j] for j in range(len(answers)) if answers[j] != answers[i]})
        options = [*random.sample(others, 3), answers[i]]
        random.shuffle(options)
        questions.append((shown[i], options, options.index(answers[i])))
    return questions


class TravelPage(QWidget):
    def __init__(self):
        super().__init__()
        self.round, self.index, self.score, self.chosen = [], 0, 0, None
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.label = QLabel()
        self.language = QComboBox()
        self.language.setMinimumWidth(220)
        for name in languages():
            self.language.addItem(name, name)
        self.language.setCurrentIndex(max(0, self.language.findData("Spanisch")))
        self.reverse = QCheckBox()
        self.button = QPushButton()
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.press)
        for widget in (self.label, self.language, self.reverse, self.button):
            top.addWidget(widget)
        top.addStretch()
        layout.addLayout(top)
        self.status, self.question, self.result = QLabel(), QLabel(), QLabel()
        for widget, style in ((self.status, "color:#8a97bd; font-size:16px; font-weight:bold"),
                              (self.question, "color:#e8edfb; font-size:24px; font-weight:bold"),
                              (self.result, "color:#c7d2fe; font-size:20px")):
            widget.setWordWrap(True)
            widget.setTextFormat(Qt.PlainText)
            widget.setStyleSheet(style)
        layout.addWidget(self.status)
        layout.addWidget(self.question)
        grid = QGridLayout()
        self.answers = []
        for i in range(4):
            button = QPushButton()
            button.setMinimumHeight(56)
            button.clicked.connect(lambda _=False, n=i: self.answer(n))
            grid.addWidget(button, i // 2, i % 2)
            self.answers.append(button)
        layout.addLayout(grid)
        layout.addWidget(self.result)
        layout.addStretch()
        self.language.currentIndexChanged.connect(lambda _: self.cancel())
        self.reverse.toggled.connect(lambda _: self.cancel())
        self.refresh()

    def ui(self):
        return "en" if quiz_lang.language() == "en" else "de"

    def cancel(self):
        """Another language or direction: the running round no longer fits."""
        self.round = []
        self.refresh()

    def press(self):
        if self.round and self.chosen is not None and self.index + 1 < len(self.round):
            self.index, self.chosen = self.index + 1, None
        else:
            self.round = make_round(self.language.currentData(), self.ui(), self.reverse.isChecked())
            self.index, self.score, self.chosen = 0, 0, None
        self.refresh()

    def answer(self, choice):
        if not self.round or self.chosen is not None:
            return
        self.chosen = choice
        self.score += choice == self.round[self.index][2]
        self.refresh()

    def refresh(self):
        """Also called when the language of the window changes."""
        ui = self.ui()
        words = TEXT[ui]
        self.label.setText(words["language"])
        self.reverse.setText(words["reverse"])
        for i in range(self.language.count()):
            name = self.language.itemData(i)
            self.language.setItemText(i, ENGLISH_NAMES.get(name, name) if ui == "en" else name)
        running = bool(self.round)
        for button in self.answers:
            button.setVisible(running)
        if not running:
            self.status.setText("")
            self.question.setText(words["idle"])
            self.result.setText("")
            self.button.setText(words["start"])
            self.button.setEnabled(True)
            return
        shown, options, right = self.round[self.index]
        name = self.language.currentText()
        self.status.setText(words["status"].format(self.index + 1, len(self.round), self.score))
        self.question.setText(words["mean" if self.reverse.isChecked() else "say"].format(name, shown))
        for i, button in enumerate(self.answers):
            button.setText(options[i].replace("&", "&&"))
            color = ""
            if self.chosen is not None and i == right:
                color = "background:#166534; color:white"
            elif self.chosen == i:
                color = "background:#991b1b; color:white"
            button.setStyleSheet(f"font-size:18px; padding:8px; {color}")
        last = self.index + 1 >= len(self.round)
        self.button.setText(words["start" if last else "next"])
        self.button.setEnabled(self.chosen is not None)
        text = ""
        if self.chosen is not None:
            text = words["right"] if self.chosen == right else words["wrong"].format(options[right])
            if last:
                text += "\n" + words["end"].format(self.score, len(self.round))
        self.result.setText(text)
