"""Tab "Wortschatz": vocabulary of many languages and basic grammar questions, four answers each.

Data in word_quiz/:
  words.json.gz  up to 100 words per language with German meanings, taken from the open
                 wordlists NorthEuraLex, WOLD and IDS (all CC BY 4.0), meanings via Concepticon
  grammar.json   8 basic grammar questions per language, written by Claude, not checked by
                 native speakers
Which items a player has had is kept in quiz_data/words_seen.json.
"""

from __future__ import annotations

import gzip
import json
import random
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QCompleter, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

ROUND = 10
FOLDER = Path(__file__).resolve().parent / "word_quiz"
MODES = (("read", "Wortschatz: Fremdwort → Deutsch"), ("write", "Wortschatz: Deutsch → Fremdwort"),
         ("grammar", "Grammatik"))


def load():
    """(vocabulary by language, grammar by language); a missing file gives an empty part."""
    words, grammar = {}, {}
    try:
        with gzip.open(FOLDER / "words.json.gz", "rt", encoding="utf-8") as file:
            words = json.load(file)
    except (OSError, ValueError):
        pass
    try:
        grammar = json.loads((FOLDER / "grammar.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return words, grammar


def make_round(words, grammar, mode, language, seen, count=ROUND):
    """[(key, question, four options, index of the right one)]; items not seen yet come first."""
    if mode == "grammar":
        items = [(row[0], row[0], row[1], row[2:]) for row in grammar[language]]
    else:
        pairs = words[language]["words"]
        shown, wanted = (0, 1) if mode == "read" else (1, 0)
        items = []
        for pair in pairs:
            wrong = list({p[wanted] for p in pairs if p[wanted] != pair[wanted]})
            question = (f"Was bedeutet „{pair[0]}“ ({language})?" if mode == "read"
                        else f"Wie heißt „{pair[1]}“ auf {language}?")
            items.append((pair[shown], question, pair[wanted], random.sample(wrong, 3)))
    random.shuffle(items)
    items.sort(key=lambda item: seen.get(item[0], 0))
    questions = []
    for key, question, right, wrong in items[:count]:
        options = [right, *wrong]
        random.shuffle(options)
        questions.append((key, question, options, options.index(right)))
    return questions


class WordsPage(QWidget):
    def __init__(self, player, data_folder):
        """`player` returns the current player name."""
        super().__init__()
        self.player = player
        self.seen_file = Path(data_folder) / "words_seen.json"
        self.words, self.grammar = load()
        self.round, self.index, self.score, self.chosen = [], 0, 0, None
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.mode = QComboBox()
        for code, name in MODES:
            self.mode.addItem(name, code)
        self.language = QComboBox()
        self.language.setMinimumWidth(240)
        self.language.setMaxVisibleItems(20)
        self.language.setEditable(True)                      # type to find one of the many languages
        self.language.setInsertPolicy(QComboBox.NoInsert)
        self.language.completer().setCompletionMode(QCompleter.PopupCompletion)
        self.language.completer().setFilterMode(Qt.MatchContains)
        self.button = QPushButton()
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.press)
        for widget in (self.mode, self.language, self.button):
            top.addWidget(widget)
        top.addStretch()
        layout.addLayout(top)
        self.status, self.question, self.result, self.note = QLabel(), QLabel(), QLabel(), QLabel()
        for widget, style in ((self.status, "color:#8a97bd; font-size:16px; font-weight:bold"),
                              (self.question, "color:#e8edfb; font-size:24px; font-weight:bold"),
                              (self.result, "color:#c7d2fe; font-size:20px"),
                              (self.note, "color:#8a97bd; font-size:12px")):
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
        layout.addWidget(self.note)
        self.mode.currentIndexChanged.connect(lambda _: self.fill())
        self.language.currentIndexChanged.connect(lambda _: self.cancel())
        self.fill()

    def fill(self):
        """The languages that exist for the chosen mode."""
        current = self.language.currentText() or "Spanisch"
        source = self.grammar if self.mode.currentData() == "grammar" else self.words
        self.language.blockSignals(True)
        self.language.clear()
        self.language.addItems(sorted(source, key=str.casefold))
        self.language.setCurrentIndex(max(0, self.language.findText(current if current in source else "Spanisch")))
        self.language.blockSignals(False)
        self.cancel()

    def cancel(self):
        self.round = []
        self.refresh()

    def seen_all(self):
        try:
            return json.loads(self.seen_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def group(self):
        return f"{self.player()}|{self.mode.currentData()}|{self.language.currentText()}"

    def mark(self, key):
        data = self.seen_all()
        group = data.setdefault(self.group(), {})
        group[key] = group.get(key, 0) + 1
        try:
            self.seen_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass                                             # the quiz goes on without the history

    def press(self):
        if self.round and self.chosen is not None and self.index + 1 < len(self.round):
            self.index, self.chosen = self.index + 1, None
        else:
            name, mode = self.language.currentText(), self.mode.currentData()
            if name not in (self.grammar if mode == "grammar" else self.words):
                return
            self.round = make_round(self.words, self.grammar, mode, name, self.seen_all().get(self.group(), {}))
            self.index, self.score, self.chosen = 0, 0, None
        self.refresh()

    def answer(self, choice):
        if not self.round or self.chosen is not None:
            return
        self.chosen = choice
        self.score += choice == self.round[self.index][3]
        self.mark(self.round[self.index][0])
        self.refresh()

    def refresh(self):
        grammar = self.mode.currentData() == "grammar"
        entry = self.words.get(self.language.currentText())
        self.note.setText("Grammatikfragen von Claude, nicht von Muttersprachlern geprüft." if grammar else
                          f"Wortliste: {entry['source']} (CC BY 4.0), teils in Lautschrift." if entry else "")
        running = bool(self.round)
        for button in self.answers:
            button.setVisible(running)
        if not running:
            self.status.setText(f"{len(self.words)} Sprachen mit Wortschatz · {len(self.grammar)} mit Grammatik")
            self.question.setText("Sprache wählen und Runde starten." if self.words or self.grammar
                                  else "Die Daten im Ordner word_quiz fehlen.")
            self.result.setText("")
            self.button.setText("▶  Runde starten")
            return
        _, question, options, right = self.round[self.index]
        self.status.setText(f"Frage {self.index + 1} von {len(self.round)}   ·   {self.score} richtig")
        self.question.setText(question)
        for i, button in enumerate(self.answers):
            button.setText(options[i].replace("&", "&&"))
            color = ""
            if self.chosen is not None and i == right:
                color = "background:#166534; color:white"
            elif self.chosen == i:
                color = "background:#991b1b; color:white"
            button.setStyleSheet(f"font-size:18px; padding:8px; {color}")
        last = self.index + 1 >= len(self.round)
        self.button.setText("▶  Neue Runde" if last else "Weiter  ▶")
        self.button.setEnabled(self.chosen is not None)
        text = ""
        if self.chosen is not None:
            text = "Richtig!" if self.chosen == right else f"Richtig ist: {options[right]}"
            if last:
                text += f"\nRunde beendet: {self.score} von {len(self.round)} richtig."
        self.result.setText(text)
