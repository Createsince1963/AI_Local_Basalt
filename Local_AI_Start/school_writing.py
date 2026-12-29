"""Writing workshop of the school window: own texts in German, English and French with help from the model.

The student writes; the model checks, explains, suggests words and continues single sentences on request.
Drafts are saved by themselves, one JSON file per text in quiz_data/texte/<profile>/.
"""
import json
import re
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                               QPushButton, QSplitter, QTextBrowser, QVBoxLayout, QWidget)

import school_ai as ai
import textsize
from theme import field
from ui_common import MUTED, RED

LANGUAGES = ("Deutsch", "Englisch", "Französisch")

# text type -> what belongs to it (part of every prompt)
KINDS = {
    "Aufsatz / Erörterung": "Einleitung, Hauptteil mit Argumenten und Beispielen, Schluss mit eigener Meinung",
    "Erzählung": "Einleitung, Spannungsbogen mit Höhepunkt, Schluss; anschaulich, wörtliche Rede",
    "Bericht / Report": "sachlich, W-Fragen, zeitliche Reihenfolge, keine Meinung",
    "Protokoll": "Kopf (Anlass, Datum, Ort, Teilnehmende), Tagesordnung, Ergebnisse, sachlich im Präsens",
    "Zeitungsartikel": "Überschrift, Vorspann mit den W-Fragen, Haupttext vom Wichtigsten zum Unwichtigen",
    "Präsentation": "Titel, Gliederung, pro Folie eine Überschrift mit wenigen Stichpunkten, Schlussfolie",
    "Aufstellung / Liste": "klare Überschrift, einheitlich formulierte Punkte, sinnvoll geordnet",
    "Beschreibung": "vom Gesamteindruck zum Detail, genaue Adjektive, Präsens",
    "Inhaltsangabe": "Einleitungssatz mit Titel, Autor und Thema, Hauptteil knapp im Präsens, keine wörtliche Rede",
    "Brief / E-Mail": "Anrede, Anliegen, Gruß; Ton passend zum Empfänger",
    "Gedicht": "Verse und Strophen, Rhythmus, Reim nur wenn gewollt, sprachliche Bilder",
    "Liedtext": "Strophen und Refrain, gleichmäßiger Rhythmus, Reime",
    "Freier Text": "keine Vorgaben",
}

# action -> (button, what the model has to do, needs own text)
ACTIONS = {
    "grammar": ("✔  Grammatik prüfen",
                "Prüfe Grammatik, Rechtschreibung und Zeichensetzung. Nenne jeden Fehler so: falsch → richtig, "
                "dazu in einem kurzen Satz die Regel. Schreibe den Text nicht neu. Gibt es keine Fehler, sage das.",
                True),
    "order": ("↔  Satzstellung",
              "Prüfe nur die Satzstellung. Zeige jeden Satz, der besser gebaut werden kann, mit dem Vorschlag "
              "und der Regel dahinter. Ist alles richtig, sage das.", True),
    "style": ("🎨  Ausdruck verbessern",
              "Gib höchstens sechs Vorschläge zu Ausdruck und Stil: Wortwiederholungen, schwache Wörter, "
              "Satzanfänge, Übergänge. Jeweils Stelle → Vorschlag → warum. Schreibe den Text nicht neu.", True),
    "tip": ("💡  Wie geht es weiter?",
            "Hilf weiter, ohne den Text zu schreiben: zwei Leitfragen, zwei Ideen in Stichworten und drei "
            "passende Satzanfänge in der Sprache des Textes.", False),
    "continue": ("➡  Satz weiterschreiben",
                 "Schreibe den Text an seinem Ende um ein bis zwei Sätze weiter (bei Gedicht oder Lied: ein bis "
                 "zwei Verse), im gleichen Stil. Antworte nur mit der Fortsetzung, ohne Erklärung und ohne "
                 "Anführungszeichen.", True),
    "outline": ("🧭  Aufbau-Hilfe",
                "Erkläre kurz, wie diese Textsorte zu diesem Thema aufgebaut wird: eine Gliederung in "
                "Stichpunkten und zu jedem Teil ein Satzanfang in der Sprache des Textes. Schreibe den Text "
                "nicht selbst.", False),
    "words": ("🔗  Passende Wörter",
              "Nenne passende Wörter zum markierten Wort oder, ohne Markierung, zum Thema: Synonyme, Verben, "
              "Adjektive und Wendungen, gruppiert, jeweils mit deutscher Bedeutung.", False),
}
CONTEXT = 8000                                 # characters of the own text that go to the model


def coach(language):
    return (ai.SYSTEM + f" Du hilfst beim Schreiben eines Textes auf {language}. Erklärungen gibst du auf "
            "Deutsch in einfachen, kurzen Sätzen, Beispiele und Vorschläge in der Sprache des Textes. Der "
            "Schüler schreibt selbst: Liefere nie den ganzen Text.")


def request(language, kind, title, level, task, text):
    """Messages for one question about the current text."""
    described = f"Textsorte: {kind} ({KINDS[kind]})\nSprache: {language}\nNiveau: {level}"
    if title:
        described += f"\nThema/Titel: {title}"
    body = f"\n\nText des Schülers:\n\"\"\"\n{text}\n\"\"\"" if text.strip() else "\n\nEs gibt noch keinen Text."
    return [{"role": "system", "content": coach(language)},
            {"role": "user", "content": f"{described}{body}\n\nAufgabe: {task}"}]


def word_task(language, wanted):
    source = "Deutsch" if language != "Deutsch" else "einer Umschreibung"
    return (f"Dem Schüler fällt ein Wort nicht ein. Gesucht (in {source}): „{wanted}“. Nenne das passendste Wort "
            f"auf {language} (bei Nomen mit Artikel), bis zu drei Alternativen mit dem Unterschied und je einen "
            "kurzen Beispielsatz passend zum Text.")


class Drafts:
    """The saved texts of the profiles."""

    def __init__(self, folder):
        self.root = Path(folder) / "quiz_data" / "texte"

    def _folder(self, profile):
        return self.root / (re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", profile).strip(". ") or "Profil")

    def names(self, profile):
        """[(file name, title)] of a profile, the newest first."""
        found = []
        for path in self._folder(profile).glob("*.json"):
            draft = self.load(profile, path.name)
            if draft:
                title = draft.get("title") or " ".join(draft.get("text", "").split()[:6]) or "ohne Titel"
                found.append((draft.get("changed", ""), path.name, f"{title}  ·  {draft.get('kind', '')}"))
        return [(name, label) for _, name, label in sorted(found, reverse=True)]

    def load(self, profile, name):
        try:
            return json.loads((self._folder(profile) / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def save(self, profile, name, draft):
        folder = self._folder(profile)
        folder.mkdir(parents=True, exist_ok=True)
        temporary = folder / (name + ".tmp")
        temporary.write_text(json.dumps(draft, ensure_ascii=False, indent=1), encoding="utf-8")
        temporary.replace(folder / name)       # never leaves a half written text behind


class WritingPage(QWidget):
    """Editor on the left, help on the right."""

    def __init__(self, window, folder):
        super().__init__()
        self.school = window
        self.drafts = Drafts(folder)
        self.owner, self.name = "", ""         # profile and file of the text in the editor
        self.changed = False
        self.spot = None                       # where a continuation belongs
        self.proposal = ""
        self.autosave = QTimer(self)
        self.autosave.setSingleShot(True)
        self.autosave.setInterval(1500)
        self.autosave.timeout.connect(self.save)
        layout = QVBoxLayout(self)
        layout.addLayout(self._head())
        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.addWidget(self._editor())
        split.addWidget(self._helper())
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        split.setSizes([1500, 1000])
        layout.addWidget(split, 1)
        self.count_words()

    # -------------------------------------------------------- layout
    def _head(self):
        row = QHBoxLayout()
        row.setSpacing(12)
        self.language, self.kind, self.stored = QComboBox(), QComboBox(), QComboBox()
        self.language.addItems(LANGUAGES)
        self.kind.addItems(list(KINDS))
        self.title = QLineEdit()
        self.title.setPlaceholderText("z. B. Unser Skiurlaub")
        self.stored.setMinimumContentsLength(24)
        self.stored.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.stored.activated.connect(self.open_chosen)
        for box in (self.language, self.kind):
            box.currentTextChanged.connect(self.touched)
        self.title.textEdited.connect(self.touched)
        row.addWidget(field("Sprache", self.language))
        row.addWidget(field("Textsorte", self.kind))
        row.addWidget(field("Thema / Titel", self.title), 1)
        row.addWidget(field("Meine Texte", self.stored))
        for text, action in (("＋  Neuer Text", self.new_text), ("⬇  Als .txt speichern", self.export)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, run=action: run())
            row.addWidget(button, 0, Qt.AlignBottom)
        return row

    def _editor(self):
        side = QWidget()
        column = QVBoxLayout(side)
        column.setContentsMargins(0, 0, 0, 0)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Schreib hier deinen Text. Markiere eine Stelle, wenn die Hilfe nur "
                                       "diese prüfen soll.")
        self.editor.setMinimumHeight(260)
        textsize.follow(self.editor, 17)
        self.editor.textChanged.connect(self.touched)
        column.addWidget(self.editor, 1)
        self.info = QLabel()
        self.info.setStyleSheet(f"color:{MUTED}")
        column.addWidget(self.info)
        return side

    def _helper(self):
        side = QWidget()
        column = QVBoxLayout(side)
        column.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        self.buttons = []
        for i, (key, (text, _, _)) in enumerate(ACTIONS.items()):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, action=key: self.help_with(action))
            grid.addWidget(button, i // 2, i % 2)
            self.buttons.append(button)
        column.addLayout(grid)
        self.wanted = self._asking(column, "Wort fällt dir nicht ein? Auf Deutsch oder umschrieben eingeben",
                                   "🔎  Wort finden", self.find_word)
        self.question = self._asking(column, "Eigene Frage, z. B. „Wann benutze ich das passé composé?“",
                                     "💬  Fragen", self.ask)
        self.output = QTextBrowser()
        self.output.setMinimumHeight(180)
        self.output.setPlaceholderText("Hier erscheint die Hilfe. Die AI kann sich irren, denk mit.")
        textsize.follow(self.output, 16)
        column.addWidget(self.output, 1)
        row = QHBoxLayout()
        self.insert_button = QPushButton("⬅  In meinen Text übernehmen")
        self.insert_button.setObjectName("big")
        self.insert_button.clicked.connect(self.insert)
        self.insert_button.hide()
        self.stop_button = self.school.stop_button()
        row.addWidget(self.insert_button)
        row.addWidget(self.stop_button)
        row.addStretch()
        column.addLayout(row)
        return side

    def _asking(self, column, hint, caption, action):
        """One input line with its button."""
        row = QHBoxLayout()
        line = QLineEdit()
        line.setPlaceholderText(hint)
        line.returnPressed.connect(action)
        button = QPushButton(caption)
        button.clicked.connect(lambda _=False: action())
        row.addWidget(line, 1)
        row.addWidget(button)
        column.addLayout(row)
        self.buttons.append(button)
        return line

    # -------------------------------------------------------- drafts
    def touched(self, *_):
        self.changed = True
        self.count_words()
        self.autosave.start()

    def count_words(self, note=""):
        text = self.editor.toPlainText()
        self.info.setText(f"{len(text.split())} Wörter  ·  {len(text)} Zeichen" + (f"  ·  {note}" if note else ""))

    def draft(self):
        return {"title": self.title.text().strip(), "language": self.language.currentText(),
                "kind": self.kind.currentText(), "text": self.editor.toPlainText(),
                "changed": datetime.now().isoformat(timespec="seconds")}

    def save(self):
        """Store the text in the editor; an untouched or still empty new text makes no file."""
        self.autosave.stop()
        if not self.changed or not self.owner:
            return True
        if not self.name:
            if not self.editor.toPlainText().strip():
                return True
            self.name = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json"
        try:
            self.drafts.save(self.owner, self.name, self.draft())
        except OSError as err:
            self.school.say(f"Text nicht gespeichert: {err}", RED)
            return False
        self.changed = False
        self.list_texts()
        self.count_words("gespeichert")
        return True

    def list_texts(self):
        self.stored.clear()
        for name, label in self.drafts.names(self.owner):
            self.stored.addItem(label, name)
        self.stored.setCurrentIndex(self.stored.findData(self.name))

    def show_draft(self, name, draft):
        self.autosave.stop()
        self.name = name
        self.language.setCurrentText(draft.get("language", self.language.currentText()))
        self.kind.setCurrentText(draft.get("kind", self.kind.currentText()))
        self.title.setText(draft.get("title", ""))
        self.editor.setPlainText(draft.get("text", ""))
        self.editor.moveCursor(QTextCursor.End)
        self.forget_help()
        self.changed = False
        self.autosave.stop()
        self.count_words()

    def set_profile(self, profile):
        """Another student: keep the text of the previous one, show the newest of the new one."""
        if profile == self.owner:
            return
        self.save()
        self.owner = profile
        texts = self.drafts.names(profile)
        name = texts[0][0] if texts else ""
        self.show_draft(name, self.drafts.load(profile, name) or {} if name else {})
        self.list_texts()

    def open_chosen(self, index):
        name = self.stored.itemData(index)
        if not self.save():
            return
        draft = self.drafts.load(self.owner, name)
        if draft:
            self.show_draft(name, draft)
            self.list_texts()
        else:
            self.school.say("Dieser Text lässt sich nicht öffnen.", RED)

    def new_text(self):
        if self.save():
            self.show_draft("", {})
            self.list_texts()
            self.editor.setFocus()

    def export(self):
        suggestion = re.sub(r'[<>:"/\\|?*]', "_", self.title.text().strip() or "Text") + ".txt"
        path, _ = QFileDialog.getSaveFileName(self, "Text speichern", suggestion, "Textdatei (*.txt)")
        if not path:
            return
        title = self.title.text().strip()
        try:
            Path(path).write_text((title + "\n\n" if title else "") + self.editor.toPlainText(), encoding="utf-8-sig")
        except OSError as err:
            self.school.say(f"Speichern nicht möglich: {err}", RED)
            return
        self.school.say(f"Gespeichert: {path}")

    # -------------------------------------------------------- help
    def forget_help(self):
        self.output.clear()
        self.proposal, self.spot = "", None
        self.insert_button.hide()

    def selection(self):
        return self.editor.textCursor().selectedText().replace("\u2029", "\n")

    def excerpt(self, action):
        """The part of the text the model sees: the marked passage, else the end or all of it."""
        cursor = self.editor.textCursor()
        text = self.editor.toPlainText()
        if action == "continue":
            end = cursor.selectionEnd() if cursor.hasSelection() else len(text.rstrip())
            return text[:end][-CONTEXT:]
        marked = self.selection()
        if action == "words" and marked:
            return f"{text[:CONTEXT]}\n\nMarkiert: {marked}"
        return (marked or text)[:CONTEXT]

    def help_with(self, action):
        _, task, needs_text = ACTIONS[action]
        text = self.excerpt(action)
        if needs_text and not text.strip():
            self.school.say("Schreib zuerst ein paar Sätze, dann kann ich helfen.", RED)
            return
        spot = None
        if action == "continue":
            cursor = self.editor.textCursor()
            spot = QTextCursor(self.editor.document())     # moves along while the student keeps typing
            spot.setPosition(cursor.selectionEnd() if cursor.hasSelection()
                             else len(self.editor.toPlainText().rstrip()))
            spot.setKeepPositionOnInsert(True)
        self.send(task, text, spot)

    def find_word(self):
        wanted = self.wanted.text().strip()
        if wanted:
            self.send(word_task(self.language.currentText(), wanted), self.excerpt("words"))

    def ask(self):
        question = self.question.text().strip()
        if question:
            self.send(f"Beantworte diese Frage des Schülers kurz: {question}", self.excerpt("ask"))

    def send(self, task, text, spot=None):
        school = self.school
        if school.job:
            school.say("Die KI arbeitet noch.", RED)
            return
        school.refresh_head()
        target = school.target()
        if not target["ready"]:
            school.say("Zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
            return
        messages = request(self.language.currentText(), self.kind.currentText(), self.title.text().strip(),
                           school.level.currentText(), task, text)
        self.forget_help()
        asked_for = (self.owner, self.name)

        def work(stopped, tell):
            return ai.chat(target["port"], target["alias"], messages, stopped=stopped, on_text=tell, thinking=0)

        def show(answer):
            if asked_for == (self.owner, self.name):
                self.output.setMarkdown(textsize.paragraphs(answer))

        def done(answer):
            if asked_for[0] != self.owner:
                return
            show(answer)
            if spot is not None:
                self.proposal, self.spot = answer.strip(), spot
                self.insert_button.show()
            school.say("Fertig.")

        school.run(work, done, "Die KI schreibt …", told=show)

    def insert(self):
        if not self.proposal or self.spot is None:
            return
        position = self.spot.position()
        before = self.editor.toPlainText()[:position]
        verses = self.kind.currentText() in ("Gedicht", "Liedtext")
        gap = "" if not before or before[-1].isspace() else "\n" if verses else " "
        self.spot.insertText(gap + self.proposal)
        self.proposal, self.spot = "", None
        self.insert_button.hide()
        self.editor.setFocus()

    def busy(self, on):
        for button in self.buttons:
            button.setEnabled(not on)
        self.stop_button.setEnabled(on)
        self.stop_button.setVisible(on)
