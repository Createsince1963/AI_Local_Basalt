"""School module of the Local AI Start GUI: learn, check, write a test and see the history.

SchoolCard sits in the left column of the main window; SchoolWindow holds the tabs. All questions and
gradings come from the server that is already running.
"""
import csv
import html
import sqlite3
import time
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QEvent, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QSizePolicy, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QMenu, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QTabBar, QTabWidget,
                               QTextBrowser, QVBoxLayout, QWidget)

import quiz_bank
import auto_next
import school_ai as ai
import school_import
import school_motivation as motivation
import school_writing
import textsize
from loading_view import LoadingView
from quiz_board import AnswerButton, QuestionBox as QuestionBar, arrange
from quiz_idle import IdleShow
from results_db import percent
from school_store import DEFAULT_PROFILES, Store, grade
from score_panel import ScoreBoard, TrendChart
from speed_test import Stopped
from theme import STYLE as EXTRA_STYLE, Header, Stepper, field
from ui_common import GREEN, MUTED, RED, add_row, table
from work_time import WorkTime, duration

AMBER = "#f59e0b"
STYLE = EXTRA_STYLE + """
QScrollArea#page, QWidget#pagebody, QScrollArea#sheetarea, QWidget#sheet { background:transparent; border:none }
QTextBrowser { background:#0d1630; border:1px solid #22305a; border-radius:12px; padding:10px; font-size:16px }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { padding:4px 8px; min-height:22px; font-size:14px }
QPushButton { padding:7px 12px; font-size:14px }
QPushButton#step { font-size:18px; padding:0; min-width:30px; min-height:32px }
QPushButton#big { font-size:17px; padding:11px 26px; font-weight:700;
                  background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0e7490,stop:1 #6d28d9); border-color:#35d0ff }
QPushButton#big:disabled { background:#101a38; border-color:#22305a; color:#8a97bd }
QTabBar::tab { padding:7px 16px; margin-right:6px }
QScrollBar:vertical { background:#101a38; width:16px; margin:0; border-radius:8px }
QScrollBar::handle:vertical { background:#4a68b8; border-radius:6px; min-height:48px; margin:2px }
QScrollBar:horizontal { background:#101a38; height:16px; margin:0; border-radius:8px }
QScrollBar::handle:horizontal { background:#4a68b8; border-radius:6px; min-width:48px; margin:2px }
QScrollBar::handle:hover { background:#35d0ff }
QScrollBar::add-line, QScrollBar::sub-line { width:0; height:0 }
QScrollBar::add-page, QScrollBar::sub-page { background:transparent }
QFrame#question { background:transparent; border:none }
"""

# the loop shown while nothing is running: school questions in the look of the quiz
DEMO = (("Was ist die Ableitung von x²?", ("x", "2x", "x³", "2"), 1),
        ("she ___ to school every day.", ("go", "going", "goes", "gone"), 2),
        ("la bibliothèque  =  ?", ("die Bibliothek", "die Buchhandlung", "das Büro", "die Schule"), 0),
        ("Welches Gas atmen Pflanzen ein?", ("Sauerstoff", "Stickstoff", "Helium", "Kohlendioxid"), 3))
# one click, one way to have the topic explained: (button, instruction for the model)
STYLES = (("✨  Erklär's mir", "Erkläre das Schritt für Schritt mit einem Beispiel."),
          ("🧒  Ganz einfach", "Erkläre das so einfach wie möglich, mit Alltagssprache und kurzen Sätzen."),
          ("🎮  Mit Gaming-Beispiel", "Erkläre das mit einem Beispiel aus Videospielen."),
          ("⚽  Mit Sport-Beispiel", "Erkläre das mit einem Beispiel aus dem Sport."),
          ("⚡  In 3 Punkten", "Fasse das Wichtigste in genau drei kurzen Punkten zusammen."))


class Job(QThread):
    """Runs one function in the background. It gets stopped() and tell(text) as arguments."""
    told = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, work):
        super().__init__()
        self.work, self.stopping = work, False

    def run(self):
        try:
            self.done.emit(self.work(lambda: self.stopping, self.told.emit))
        except Stopped:
            self.failed.emit("Abgebrochen.")
        except Exception as err:  # show every failure in the window instead of ending the thread silently
            self.failed.emit(f"Fehler: {err}")


def mark_color(points, most):
    return GREEN if points == most else AMBER if points else RED


class Options(QWidget):
    """Four answers as quiz hexagons; the chosen one stays marked."""
    chosen = Signal(int)

    def __init__(self, options):
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(8)
        self.picked, self.buttons = -1, []
        self.grid, self.texts = grid, options
        for i, option in enumerate(options):
            button = AnswerButton("ABCD"[i])
            button.setText(option.replace("&", "&&"))
            button.clicked.connect(lambda _=False, n=i: self.pick(n))
            self.buttons.append(button)
        for button in self.buttons:
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            button.setMaximumHeight(340)              # they grow into free space, but not without end
        arrange(grid, self.buttons, options)

    def resizeEvent(self, event):
        super().resizeEvent(event)                    # on a wide screen always two answers side by side
        arrange(self.grid, self.buttons, self.texts, 100000 if self.width() >= 1400 else 38)

    def mark(self, index, result):
        self.buttons[index].setProperty("result", result)
        self.buttons[index].update()

    def pick(self, index):
        self.picked = index
        for i in range(len(self.buttons)):
            self.mark(i, "picked" if i == index else "")
        self.chosen.emit(index)

    def reveal(self, correct):
        for i, button in enumerate(self.buttons):
            button.setEnabled(False)
            self.mark(i, "right" if i == correct else "wrong" if i == self.picked else "")


class QuestionBox(QFrame):
    """One question with the input that fits its type."""
    changed = Signal()

    def __init__(self, number, question, level=""):
        super().__init__()
        self.setObjectName("question")
        self.question = question
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 10)
        unit = "Punkt" if question["points"] == 1 else "Punkte"
        head = QLabel(f"{number}. {ai.TYPES[question['type']]}  ·  {question['points']} {unit}  ·  "
                      f"+{question['points'] * motivation.XP_PER_POINT} XP" + (f"  ·  Stufe {level}" if level else ""))
        head.setStyleSheet(f"color:{MUTED}")
        layout.addWidget(head)
        text = QuestionBar()
        text.reading = 1500
        text.setText(question["question"])
        layout.addWidget(text)
        kind = question["type"]
        if kind == "mc":
            self.options = Options(question["options"])
            self.options.chosen.connect(lambda _: self.changed.emit())
            layout.addWidget(self.options, 1)
        elif kind == "short":
            self.input = QLineEdit()
            self.input.setPlaceholderText("Deine Antwort")
            textsize.follow(self.input, 16)
            self.input.textChanged.connect(lambda _: self.changed.emit())
            layout.addWidget(self.input)
        else:
            self.input = QPlainTextEdit()
            self.input.setPlaceholderText("Lösungsweg und Ergebnis" if kind == "calc" else "Dein Text")
            textsize.follow(self.input, 16)
            self.input.setMinimumHeight(110 if kind == "calc" else 200)
            self.input.textChanged.connect(self.changed.emit)
            layout.addWidget(self.input)

    def answered(self):
        value = self.answer()
        return value >= 0 if self.question["type"] == "mc" else bool(value.strip())

    def answer(self):
        kind = self.question["type"]
        if kind == "mc":
            return self.options.picked
        return self.input.text() if kind == "short" else self.input.toPlainText()


def feedback_html(number, question, answer, result, asked=True):
    """`asked`: repeat the question; not needed where it is still on screen."""
    if question["type"] == "mc":
        given = question["options"][answer] if answer >= 0 else "keine Antwort"
    else:
        given = answer or "keine Antwort"
    esc = lambda t: html.escape(textsize.lines(t)).replace("\n", "<br>")
    if result is None:
        head = f"<b>{number}. Nicht bewertet</b>"
    else:
        color = GREEN if result["points"] == question["points"] else AMBER if result["points"] else RED
        head = (f"<b style='color:{color}'>{number}. {result['points']:g} von {question['points']} Punkten</b> "
                f"<span style='color:{MUTED}'>({result['checked']} bewertet)</span>")
    parts = [head, *([esc(question["question"])] if asked else []), f"<b>Deine Antwort</b><br>{esc(given)}"]
    if result:
        parts.append(f"<b>Rückmeldung</b><br>{esc(result['feedback'])}")
    if question["solution"]:
        parts.append(f"<b>Musterlösung der KI</b><br>{esc(question['solution'])}")
    return "".join(f"<p style='margin:0 0 12px 0; line-height:135%'>{part}</p>" for part in parts)


# shown in the waiting animation
TIPS = ("Kurz üben bringt mehr als lange pauken.",
        "Wer sich selbst abfragt, merkt sich mehr als durch bloßes Lesen.",
        "Erklär es jemand anderem, dann sitzt es.",
        "Fehler zeigen dir genau, was du als Nächstes lernen kannst.",
        "Die AI kann sich irren. Denk mit und frag nach.",
        "Schlaf hilft deinem Gehirn, Gelerntes zu behalten.")


def group(*widgets):
    """Widgets side by side as one cell of the selection grid."""
    box = QWidget()
    line = QHBoxLayout(box)
    line.setContentsMargins(0, 0, 0, 0)
    line.setSpacing(6)
    for widget in widgets:
        line.addWidget(widget)
    return box


class SchoolWindow(QWidget):
    AHEAD = 3                  # questions prepared while the current one is answered
    def __init__(self, target, folder):
        super().__init__()
        self.target = target
        self.store = Store(folder)
        textsize.load(folder)
        self.bank = quiz_bank.Bank(folder)
        self.job = None
        self.boxes = []
        self.practice = None
        self.messages = []
        self.test = None              # context of the running test
        self.seconds_left = 0
        self.seconds_total = 0
        self.started = 0.0
        self.drill = []               # results of the practice questions since the window was opened
        self.rank_level = None        # to notice a new rank
        self.again = QTimer(self)     # new question shortly after the selection changed
        self.again.setSingleShot(True)
        self.again.setInterval(600)
        self.again.timeout.connect(self.fresh_question)
        self.ahead = None             # background job that prepares the next questions
        self.ahead_key = None
        self.waiting = None           # key of the question the screen is waiting for
        self.cache = {}               # prepared questions when only new ones are wanted
        self.retired = set()          # stopped background jobs that are still running
        self.helper = None            # job that writes a hint for the current question
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)

        self.setObjectName("tests")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Local AI Start – Schule ab Klasse 9")
        self.setStyleSheet(STYLE)
        self.resize(1180, 900)
        layout = QVBoxLayout(self)                     # full width: the window is used full screen
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(10)
        top = QHBoxLayout()
        self.head = Header("SCHULE  ·  LERNEN MIT AI")
        self.head.setMinimumWidth(540)
        top.addWidget(self.head)
        layout.addLayout(top)
        self.hero = motivation.HeroBar()
        layout.addWidget(self.hero)
        layout.addLayout(self.selector())
        self.tabs = QTabWidget()
        bar = QTabBar()
        bar.setExpanding(False)
        bar.setDrawBase(False)
        for page, name in ((self.learn_page(), "💡  Lernen"), (self.check_page(), "🎯  Üben"),
                           (self.test_page(), "🏆  Test"), (self.history_page(), "📈  Fortschritt"),
                           (self.writing_page(folder), "✍️  Schreiben")):
            area = QScrollArea()
            area.setObjectName("page")
            page.setObjectName("pagebody")
            area.setWidgetResizable(True)
            area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            area.setWidget(page)
            self.tabs.addTab(area, name)
            bar.addTab(name)
        bar.currentChanged.connect(self.tabs.setCurrentIndex)
        self.tabs.currentChanged.connect(bar.setCurrentIndex)
        self.tabs.tabBar().hide()
        top.addWidget(bar, 0, Qt.AlignBottom)
        top.addWidget(textsize.Buttons(), 0, Qt.AlignBottom)
        layout.addWidget(self.tabs, 1)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.confetti = motivation.Confetti(self)
        for view in (self.lesson, self.practice_feedback, self.result_view):
            textsize.follow(view, 16)
        textsize.follow(self.follow, 15)
        self.practice_feedback.document().documentLayout().documentSizeChanged.connect(    # no inner scrolling
            lambda size: self.practice_feedback.setMinimumHeight(max(150, int(size.height()) + 30)))
        self.tabs.currentChanged.connect(self.tab_opened)
        for box in (self.subject, self.area, self.level, self.klasse, self.kind):
            box.currentTextChanged.connect(self.selection_changed)
        self.topic.activated.connect(self.selection_changed)
        self.topic.lineEdit().returnPressed.connect(self.selection_changed)
        self.work_time = WorkTime(self, self.work_context, self.save_work_time)
        self.time_refresh = QTimer(self)
        self.time_refresh.timeout.connect(self.show_work_time)
        self.time_refresh.start(5000)
        self.keep_wheel(self.profile, self.subject, self.area, self.topic, self.level, self.klasse, self.source, self.kind,
                        self.count.spin, self.limit.spin, self.writing.language, self.writing.kind,
                        self.writing.stored)
        QShortcut(QKeySequence("F11"), self).activated.connect(self.toggle_full_screen)
        self.fill_profiles(DEFAULT_PROFILES[0])
        self.fill_subjects()
        self.say("Such dir ein Thema aus und leg los. KI-Antworten und Bewertungen können falsch sein.")
        self.refresh_head()
        self.refresh_hero()

    # -------------------------------------------------------- selector
    def selector(self):
        rows = QGridLayout()
        rows.setHorizontalSpacing(12)
        rows.setVerticalSpacing(6)
        self.profile, self.subject, self.area, self.topic = QComboBox(), QComboBox(), QComboBox(), QComboBox()
        self.profile.currentTextChanged.connect(self.profile_changed)
        self.level = QComboBox()
        self.level.addItems(list(ai.LEVEL_HINTS))
        self.level.setCurrentText("Normal")
        self.klasse = QComboBox()
        self.klasse.addItems(ai.GRADES)
        self.source = QComboBox()
        self.source.addItems(["Vorrat, Rest von der KI", "Nur Vorrat", "Nur neu von der KI"])
        for box in (self.subject, self.area, self.topic):
            box.setEditable(True)
            box.setInsertPolicy(QComboBox.NoInsert)
        self.topic.lineEdit().setPlaceholderText("frei wählbar, z. B. Urlaub")
        more = QPushButton("⚙  Mehr")
        menu = QMenu(more)
        for text, action in (("Neues Profil", self.new_profile), ("Profil löschen", self.delete_profile),
                             ("Fach / Thema merken", self.remember)):
            menu.addAction(text).triggered.connect(lambda _=False, run=action: run())
        more.setMenu(menu)
        self.import_button = QPushButton("📥  Importieren")
        imports = QMenu(self.import_button)
        for text, source in (("Vokabelliste (CSV)", "vocab"), ("Fragen mit Antworten (CSV)", "questions"),
                             ("Schulmaterial (PDF oder Foto)", "material")):
            imports.addAction(text).triggered.connect(lambda _=False, what=source: self.import_file(what))
        self.import_button.setMenu(imports)
        more = group(self.import_button, more)
        fields = (("Wer lernt?", self.profile), ("Fach", self.subject), ("Lernbereich", self.area),
                  ("Thema", self.topic), ("Stufe", self.level), ("Fragen aus", self.source), ("Klasse", self.klasse))
        for name, box in fields:
            box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            box.setMinimumContentsLength(10)
        self.fields = [field(name, box) for name, box in fields]
        self.more, self.field_rows, self.columns = more, rows, 0
        self.shown_fields = list(self.fields)
        self.place_fields(4)
        self.subject.currentTextChanged.connect(self.fill_areas)
        self.area.currentTextChanged.connect(self.fill_topics)
        return rows

    def place_fields(self, columns):
        """All selection fields in one row (columns=8) or wrapped into two (columns=4)."""
        if columns == self.columns:
            return
        self.columns, grid = columns, self.field_rows
        for widget in [*self.fields, self.more]:
            grid.removeWidget(widget)
        for i, widget in enumerate([*self.shown_fields, self.more]):
            align = Qt.AlignLeft | Qt.AlignBottom if widget is self.more else Qt.Alignment()
            grid.addWidget(widget, i // columns, i % columns, align)
        for column in range(8):
            grid.setColumnStretch(column, 1 if column < min(columns, len(self.shown_fields)) else 0)

    def fields_for(self, writing):
        """While writing, subject, area, topic and source do not apply: only student and level stay."""
        keep = [self.fields[0], self.fields[4]] if writing else list(self.fields)
        if keep == self.shown_fields:
            return
        for widget in self.fields:
            widget.setVisible(widget in keep)
        self.shown_fields, columns, self.columns = keep, self.columns, 0
        self.place_fields(columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.place_fields(8 if self.width() >= 1400 else 4)

    # -------------------------------------------------------- mouse wheel
    def keep_wheel(self, *widgets):
        """The wheel scrolls the page; it must not change a selection that happens to be under it."""
        for widget in widgets:
            widget.setFocusPolicy(Qt.StrongFocus)
            widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Wheel:
            self.wheelEvent(event)
            return True
        return super().eventFilter(watched, event)

    def wheelEvent(self, event):
        """Also the wheel over the head, the rank bar and the selection fields scrolls the page."""
        bar = self.tabs.currentWidget().verticalScrollBar()
        if not bar.maximum() and self.tabs.currentIndex() == 2 and self.sheet_scroll.isVisible():
            bar = self.sheet_scroll.verticalScrollBar()           # the running test has its own list
        bar.setValue(bar.value() - event.angleDelta().y())
        event.accept()

    # -------------------------------------------------------- motivation
    def refresh_hero(self):
        if not hasattr(self, "hero"):
            return None
        name = self.profile.currentText()
        data = motivation.stats(self.store.sessions(name))
        self.hero.set_stats(name, data)
        return data

    def celebrate(self):
        """Confetti, and a big cheer when the last result reached a new rank."""
        data = self.refresh_hero()
        self.confetti.burst()
        if self.rank_level and data["level"] > self.rank_level:
            self.say(f"🎉  Level up! Du bist jetzt {data['rank']}.", GREEN)
            self.confetti.burst(220)
        self.rank_level = data["level"]

    # -------------------------------------------------------- working time
    def work_context(self):
        """Who is working, and how long no input is still work (a running test means thinking)."""
        if self.waiting or (self.job and not self.test_loader.isHidden()):     # only waiting for the AI
            return None, 0
        if self.submit_button.isEnabled():                        # a test is being written
            return self.test["profile"], 600
        return self.profile.currentText() or None, 180

    def save_work_time(self, profile, day, seconds):
        try:
            self.store.db.add_activity(profile, day, seconds)
        except (sqlite3.Error, OSError) as err:
            self.say(f"Arbeitszeit nicht gespeichert: {err}", RED)
            return False
        return True

    def work_days(self):
        """{day: seconds} of the selected profile including what is not saved yet."""
        name = self.profile.currentText()
        days = self.store.db.activity(name)
        for day, seconds in self.work_time.unsaved(name).items():
            days[day] = days.get(day, 0) + seconds
        return days

    def show_work_time(self):
        if not hasattr(self, "hero"):
            return
        days = self.work_days()
        self.hero.set_active(duration(days.get(date.today().isoformat(), 0)))
        if hasattr(self, "day_label"):
            recent = [f"{d[8:]}.{d[5:7]}.: {duration(s)}" for d, s in sorted(days.items())[-7:]]
            self.day_label.setText("Aktive Arbeitszeit je Tag:  " + ("   ·   ".join(recent) or "noch keine")
                                   + f"   ·   gesamt {duration(sum(days.values()))}")

    def toggle_full_screen(self):
        self.showMaximized() if self.isFullScreen() else self.showFullScreen()

    def showEvent(self, event):
        super().showEvent(event)
        self.work_time.watch()

    def hideEvent(self, event):
        self.writing.save()
        self.work_time.flush()
        super().hideEvent(event)

    def fill_profiles(self, select=None):
        self.profile.clear()
        self.profile.addItems(sorted(self.store.profiles))
        if select:
            self.profile.setCurrentText(select)

    def profile_changed(self, _name):
        self.drill = []
        self.restore(_name)
        if hasattr(self, "writing"):
            self.writing.set_profile(_name)
        self.work_time.flush()
        self.show_work_time()
        self.show_history()
        data = self.refresh_hero()
        self.rank_level = data["level"] if data else None
        if hasattr(self, "drill_board"):
            self.show_drill()
        if hasattr(self, "test_board") and not self.boxes:
            self.show_test_board()

    def restore(self, name):
        last = self.store.last(name)
        if not last or not hasattr(self, "topic"):
            return
        self.subject.setCurrentText(last.get("subject", ""))
        self.area.setCurrentText(last.get("area", ""))
        self.topic.setCurrentText(last.get("topic", ""))
        self.level.setCurrentText(last.get("level", "Normal"))
        self.klasse.setCurrentText(last.get("klasse", ai.GRADES[0]))

    def trend(self, kind, where=None):
        """Percent of the saved sessions, optionally only for the chosen subject and area."""
        rows = [r for r in self.store.sessions(self.profile.currentText()) if r["kind"] == kind]
        if where:
            rows = [r for r in rows if (r["subject"], r["area"]) == (where["subject"], where["area"])]
        return [p for p in map(percent, rows) if p is not None]

    def show_test_board(self, results=None):
        """Countdown, answered questions and, after grading, the points of the running test."""
        where = self.test["where"] if self.test else None
        trend = self.trend("school", where)
        best = f"{max(trend):.0f} %" if trend else "–"
        total = sum(b.question["points"] for b in self.boxes)
        tiles = [("Beantwortet", f"{sum(b.answered() for b in self.boxes)}/{len(self.boxes)}", "#22D3EE"),
                 ("Erreichbar", total or "–", "#8B5CF6"), ("Bestwert", best, GREEN)]
        marks = ["#22D3EE" if b.answered() else None for b in self.boxes]
        points, caption = "–", "PUNKTE"
        if results:
            graded = [(b.question, r) for b, r in zip(self.boxes, results) if r]
            got, most = sum(r["points"] for _, r in graded), sum(q["points"] for q, _ in graded)
            points, caption = f"{got:g}", f"VON {most} PUNKTEN"
            tiles[0] = ("Note (Schätzung)", grade(got, most) or "–", AMBER)
            tiles[1] = ("Ergebnis", f"{100 * got / most:.0f} %" if most else "–", "#22D3EE")
            marks = [mark_color(r["points"], b.question["points"]) if r else None
                     for b, r in zip(self.boxes, results)]
        timed = self.seconds_total if self.boxes else 0
        self.test_board.set_state(points, caption, marks, tiles, trend, self.seconds_left, timed)

    def show_drill(self):
        got, most = sum(r for r, _ in self.drill), sum(m for _, m in self.drill)
        streak = 0
        for r, m in reversed(self.drill):
            if r < m:
                break
            streak += 1
        marks = [mark_color(r, m) for r, m in self.drill][-20:]
        tiles = [("Fragen", len(self.drill), "#22D3EE"), ("Serie", streak, AMBER),
                 ("Quote", f"{100 * got / most:.0f} %" if most else "–", GREEN)]
        self.drill_board.set_state(f"{got:g}", f"VON {most} PUNKTEN" if most else "ÜBUNGSPUNKTE", marks, tiles,
                                   self.trend("practice"))

    def fill_subjects(self):
        self.subject.clear()
        self.subject.addItems(self.store.subjects())

    def fill_areas(self, subject):
        self.area.clear()
        self.area.addItems(self.store.subjects().get(subject, {}))

    def fill_topics(self, area):
        self.topic.clear()
        self.topic.addItems([""] + self.store.subjects().get(self.subject.currentText(), {}).get(area, []))

    def where(self):
        return {"subject": self.subject.currentText().strip(), "area": self.area.currentText().strip(),
                "topic": self.topic.currentText().strip(),
                "level": self.level.currentText(), "klasse": self.klasse.currentText()}

    def remember(self):
        where = self.where()
        if not where["subject"] or not where["area"]:
            self.say("Zum Merken mindestens Fach und Lernbereich eingeben.", RED)
            return
        self.store.remember(where["subject"], where["area"], where["topic"])
        self.fill_subjects()
        self.subject.setCurrentText(where["subject"])
        self.area.setCurrentText(where["area"])
        self.topic.setCurrentText(where["topic"])
        self.say("Gespeichert.", GREEN)

    def new_profile(self):
        name, ok = QInputDialog.getText(self, "Neues Profil", "Name oder Kürzel:")
        if ok and name.strip():
            self.store.add_profile(name.strip())
            self.fill_profiles(name.strip())

    def delete_profile(self):
        name = self.profile.currentText()
        if name and QMessageBox.question(self, "Profil löschen",
                                         f"Profil „{name}“ mit allen Ergebnissen löschen?") == QMessageBox.Yes:
            self.work_time.forget(name)
            self.store.delete_profile(name)
            self.fill_profiles()
            self.show_history()

    # -------------------------------------------------------- import
    def import_file(self, source):
        """A file becomes questions of the current subject; its name is the topic."""
        if self.job:
            self.say("Die KI arbeitet noch.", RED)
            return
        if not self.profile.currentText():
            self.say("Zuerst ein Profil wählen.", RED)
            return
        where = self.where()
        if not where["subject"]:
            self.say("Zuerst ein Fach wählen.", RED)
            return
        target = self.target()
        if source == "material" and not target["ready"]:
            self.say("Für Schulmaterial zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
            return
        filters = ("PDF und Bilder (*.pdf *.png *.jpg *.jpeg *.bmp *.webp)" if source == "material"
                   else "CSV-Dateien (*.csv)")
        path, _ = QFileDialog.getOpenFileName(self, f"Importieren für {where['subject']}", "", filters)
        if not path:
            return
        where["topic"] = Path(path).stem
        if source == "vocab":
            where["area"] = school_import.VOCAB_AREA.get(where["subject"], "Vocabulary")
        elif not where["area"]:
            where["area"] = "Import"
        try:
            if source == "vocab":
                questions, rows = school_import.vocab_questions(path, where["subject"])
                self.imported(where, questions, f"{rows} Vokabeln")
                return
            if source == "questions":
                questions, rows = school_import.csv_questions(path)
                self.imported(where, questions, f"{rows} Fragen")
                return
            parts, note = school_import.read_material(path)
        except (OSError, ValueError, csv.Error) as err:
            self.say(f"Import nicht möglich: {err}", RED)
            return

        def work(stopped, tell):
            return school_import.material_questions(target["port"], target["alias"], where, parts, stopped, tell)

        def done(questions):
            count = f"{len(questions)} Fragen von der KI" + (f" ({note})" if note else "")
            self.imported(where, questions, count + ". Bitte kurz prüfen, die KI kann sich irren")

        self.run(work, done, "Die KI liest das Material …")

    def imported(self, where, questions, count):
        """Store the questions and select them, so that "Üben" and "Test" ask them."""
        kinds = {q["type"] for q in questions}
        try:
            for kind in kinds:
                self.bank.put("school", school_import.group(where, kind),
                              [q for q in questions if q["type"] == kind], "question")
            self.store.remember(where["subject"], where["area"], where["topic"])
        except (sqlite3.Error, OSError) as err:
            self.say(f"Import nicht gespeichert: {err}", RED)
            return
        self.store.set_last(self.profile.currentText(), where)
        self.cache.clear()
        self.source.setCurrentIndex(0)
        self.fill_subjects()
        self.subject.setCurrentText(where["subject"])
        self.area.setCurrentText(where["area"])
        self.topic.setCurrentText(where["topic"])
        self.kind.setCurrentIndex(self.kind.findData("mc" if "mc" in kinds else "short"))
        self.selection_changed()
        self.say(f"Importiert: {count}. Thema „{where['topic']}“ ist ausgewählt, jetzt „Üben“ oder „Test“.", GREEN)

    # -------------------------------------------------------- common
    def say(self, text, color=MUTED):
        big = color in (GREEN, AMBER)
        textsize.follow(self.message, 18 if big else 14, f"color:{color};font-weight:{700 if big else 400}")
        self.message.setText(text)

    def refresh_head(self):
        t = self.target()
        text = f"{t['title']}  ·  {'bereit' if t['ready'] else 'Server nicht bereit'}"
        if t.get("uncensored"):
            text += "  ·  ⚠ Uncensored-Modell: für Schüler ein Standardmodell wählen"
        self.head.set_info(text, AMBER if t.get("uncensored") else None)

    def ready(self, server=True):
        """Target and subject selection, or None with a message."""
        self.refresh_head()
        target, where = self.target(), self.where()
        if self.job:
            self.say("Die KI arbeitet noch.", RED)
        elif server and not target["ready"]:
            self.say("Zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
        elif not where["subject"] or not where["area"]:
            self.say("Bitte Fach und Lernbereich wählen oder eingeben.", RED)
        else:
            return target, where
        return None

    def run(self, work, done, note, failed=None, told=None):
        self.drop_ahead()
        if self.waiting:
            self.no_question()
        job = self.job = Job(work)
        job.told.connect(told or self.say)

        def finish(value=None, error=None):
            self.job = None
            self.busy(False)
            if error is None:
                done(value)
                return
            self.say(error, RED)
            if failed:
                failed()

        job.done.connect(lambda value: finish(value))
        job.failed.connect(lambda error: finish(error=error))
        job.finished.connect(job.deleteLater)
        self.busy(True)
        self.say(note)
        job.start()

    def busy(self, on):
        for button in (self.ask_button, self.new_button, self.check_button, self.start_button, self.import_button,
                       *self.style_buttons):
            button.setEnabled(not on)
        self.check_button.setEnabled(not on and self.practice is not None and not self.practice.checked)
        self.writing.busy(on)
        for button in (self.learn_stop, self.check_stop, self.test_stop):
            button.setEnabled(on)
            button.setVisible(on)

    def stop(self):
        if self.waiting:
            self.drop_ahead()
            self.no_question()
            self.say("Abgebrochen.")
        if self.job:
            self.job.stopping = True
            self.say("Breche ab …")

    def stop_button(self):
        button = QPushButton("Abbrechen")
        button.setEnabled(False)
        button.hide()
        button.clicked.connect(self.stop)
        return button

    # -------------------------------------------------------- learn
    def learn_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        line = QGridLayout()
        self.style_buttons = []
        for i, (text, instruction) in enumerate(STYLES):
            button = QPushButton(text)
            button.setObjectName("big" if i == 0 else "")
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _=False, how=instruction: self.explain(how))
            line.addWidget(button, 0, i)
            self.style_buttons.append(button)
        self.explain_button = self.style_buttons[0]
        self.learn_stop = self.stop_button()
        line.addWidget(self.learn_stop, 0, len(STYLES))
        layout.addLayout(line)
        self.learn_demo = IdleShow(DEMO)
        layout.addWidget(self.learn_demo, 1)
        self.lesson = QTextBrowser()
        self.lesson.setMinimumHeight(280)
        self.lesson.hide()
        layout.addWidget(self.lesson, 1)
        line = QHBoxLayout()
        self.follow = QLineEdit()
        self.follow.setPlaceholderText("Frag die AI, z. B. „Gib mir noch ein Beispiel“")
        self.follow.returnPressed.connect(self.follow_up)
        self.ask_button = QPushButton("💬  Fragen")
        self.ask_button.clicked.connect(self.follow_up)
        line.addWidget(self.follow, 1)
        line.addWidget(self.ask_button)
        self.practise_button = QPushButton("🎯  Jetzt üben  ▶")
        self.practise_button.setObjectName("big")
        self.practise_button.clicked.connect(lambda _=False: self.tabs.setCurrentIndex(1))
        self.practise_button.hide()
        line.addWidget(self.practise_button)
        layout.addLayout(line)
        return page

    def explain(self, how=STYLES[0][1]):
        ready = self.ready()
        if ready:
            where = ready[1]
            self.messages = [{"role": "system", "content": ai.SYSTEM}]
            self.lesson.clear()
            self.store.set_last(self.profile.currentText(), where)
            self.talk(ready[0], ai.context(where) + f"\n\n{how} "
                      "Stelle am Ende zwei kurze Verständnisfragen, ohne die Lösung zu verraten. "
                      "Schreibe kurze Sätze, gliedere in kleine Absätze mit Zwischenüberschriften und Listen.")

    def explain_question(self):
        """From a practice question to the explanation of exactly this one."""
        ready = self.ready()
        if not ready or not self.practice:
            return
        question = self.practice.question
        self.auto.cancel()                              # no new question while the old one is explained
        right = question["options"][question["correct"]] if question["type"] == "mc" else question["solution"]
        self.tabs.setCurrentIndex(0)
        self.messages = [{"role": "system", "content": ai.SYSTEM}]
        self.lesson.clear()
        self.talk(ready[0], ai.context(self.practice.where) + f"\n\nFrage: {question['question']}\n"
                  f"Richtige Antwort: {right}\nErkläre kurz und motivierend, warum das so ist, und gib eine "
                  "Eselsbrücke. Ist die angegebene Antwort falsch, sage das.")

    def follow_up(self):
        text = self.follow.text().strip()
        if not text or self.job:
            return
        if not self.messages:
            self.say("Zuerst ein Thema erklären lassen.", RED)
            return
        ready = self.ready()
        if ready:
            self.follow.clear()
            self.talk(ready[0], text, shown=text)

    def talk(self, target, prompt, shown=None):
        before = self.lesson.toMarkdown() if shown else ""
        if shown:
            before += f"\n\n---\n\n**Frage:** {shown}\n\n"
        messages = self.messages + [{"role": "user", "content": prompt}]
        self.learn_demo.hide()
        self.lesson.show()

        def work(stopped, tell):
            return ai.chat(target["port"], target["alias"], messages, stopped=stopped, on_text=tell)

        def show(text):
            self.lesson.setMarkdown(textsize.paragraphs(before + text))
            bar = self.lesson.verticalScrollBar()
            bar.setValue(bar.maximum())

        def done(text):
            self.messages = messages + [{"role": "assistant", "content": text}]
            show(text)
            self.practise_button.show()
            self.say("Fertig. Frag nach oder probier es gleich aus!")

        self.run(work, done, "Die KI schreibt …", told=show)

    # -------------------------------------------------------- check
    def check_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        line = QHBoxLayout()
        self.kind = QComboBox()
        for key, name in ai.TYPES.items():
            self.kind.addItem(name, key)
        self.new_button = QPushButton("▶  Neue Frage")
        self.new_button.setObjectName("big")
        self.new_button.clicked.connect(self.new_question)
        self.check_button = QPushButton("✔  Antwort prüfen")
        self.check_button.setEnabled(False)
        self.check_button.clicked.connect(self.check_answer)
        self.check_button.hide()
        self.why_button = QPushButton("🤖  Warum? Erklär's mir")
        self.why_button.clicked.connect(self.explain_question)
        self.why_button.hide()
        self.next_button = QPushButton("Weiter  ▶")
        self.next_button.setObjectName("big")
        self.next_button.hide()
        self.help_button = QPushButton("💡  Hilfe")
        self.help_button.clicked.connect(self.give_hint)
        self.help_button.hide()
        self.check_stop = self.stop_button()
        for widget in (self.kind, self.new_button, self.check_button, self.help_button, self.why_button,
                       self.next_button, self.check_stop):
            line.addWidget(widget)
        line.addStretch()
        layout.addLayout(line)
        self.practice_demo = IdleShow(DEMO)
        layout.addWidget(self.practice_demo, 1)
        self.practice_loader = LoadingView()
        self.practice_loader._set(stepsShown=False, ownTips=list(TIPS))
        layout.addWidget(self.practice_loader, 1)
        self.practice_area = QVBoxLayout()
        layout.addLayout(self.practice_area, 3)
        self.practice_feedback = QTextBrowser()
        self.practice_feedback.setMinimumHeight(150)
        self.practice_feedback.hide()
        layout.addWidget(self.practice_feedback, 1)
        self.drill_board = ScoreBoard()                # below, so that the question stays at the top
        layout.addWidget(self.drill_board)
        self.show_drill()
        self.auto = auto_next.AutoNext(self.next_button, self.new_question, hold=self.practice_feedback)
        return page

    # -------------------------------------------------------- automatic steps
    def can_ask(self):
        """Is a question to be had right now: from the stock, or from a running model?"""
        where = self.where()
        if self.job or not where["subject"] or not where["area"]:
            return False
        if self.source.currentIndex() != 2 and self.stored_questions(where, self.kind.currentData(), 1):
            return True
        return self.source.currentIndex() != 1 and bool(self.target()["ready"])

    def tab_opened(self, index):
        writing = self.tabs.widget(index).widget() is self.writing
        self.fields_for(writing)
        if writing:
            self.writing.set_profile(self.profile.currentText())
            self.say("Schreib los. Die Hilfe rechts kann sich irren, denk mit.")
        else:
            self.writing.save()
        if index == 1 and not self.practice and self.can_ask():
            self.new_question()

    def selection_changed(self, *_):
        if self.practice:
            self.again.start()

    def fresh_question(self):
        """The selection changed during practice: the old question no longer fits."""
        if self.practice and self.tabs.currentIndex() == 1 and self.can_ask():
            self.auto.cancel()
            self.new_question()

    def keyPressEvent(self, event):
        """1-4 or A-D answer a choice question, Enter goes on. Text fields keep their keys."""
        key, box = event.key(), self.practice
        if self.tabs.currentIndex() == 1 and box:
            if box.checked and key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
                self.new_question()
                return
            if not box.checked and box.question["type"] == "mc":
                for keys in ((Qt.Key_1, Qt.Key_2, Qt.Key_3, Qt.Key_4), (Qt.Key_A, Qt.Key_B, Qt.Key_C, Qt.Key_D)):
                    if key in keys:
                        box.options.buttons[keys.index(key)].click()
                        return
        super().keyPressEvent(event)

    @staticmethod
    def stock_group(where, kind):
        # "2": questions written before the stages were described precisely are not asked again
        return (where["subject"], where["area"], where["topic"], ai.stock_level(where), kind)

    def stored_questions(self, where, kind, count):
        """Questions from the stock that this profile has not seen yet."""
        if self.source.currentIndex() == 2:
            return []
        player = self.profile.currentText()
        # imported questions come first and repeat, the least often asked ones first
        found = self.bank.take("school", school_import.group(where, kind), count, player)
        if len(found) < count:
            found += self.bank.take("school", self.stock_group(where, kind), count - len(found), player, unseen=True)
        return found

    def mark_seen(self, where, question):
        for group_ in (self.stock_group(where, question["type"]), school_import.group(where, question["type"])):
            self.bank.mark(self.profile.currentText(), "school", group_, question["question"])

    # -------------------------------------------------------- prepared questions
    def prepared(self, where, kind):
        """A question that is ready now (taken out of the cache or from the stock), else None."""
        if self.source.currentIndex() == 2:
            queue = self.cache.get(self.stock_group(where, kind))
            return queue.pop(0) if queue else None
        stored = self.stored_questions(where, kind, 1)
        return stored[0] if stored else None

    def fill_cache(self):
        """While a question is on screen, the model writes the following ones."""
        if (not self.AHEAD or self.ahead or self.helper or self.job or not self.practice or not self.isVisible()
                or self.source.currentIndex() == 1):
            return
        where, kind, target = self.where(), self.kind.currentData(), self.target()
        if not where["subject"] or not where["area"] or not target["ready"]:
            return
        key = self.stock_group(where, kind)
        only_new = self.source.currentIndex() == 2
        ready = self.cache.get(key, []) if only_new else self.stored_questions(where, kind, self.AHEAD)
        if len(ready) >= self.AHEAD:
            return
        previous = [q["question"] for q in ready]
        if self.practice.where == where:
            previous.append(self.practice.question["question"])
        self.generate_ahead(target, where, kind, previous)

    def generate_ahead(self, target, where, kind, previous):
        key = self.stock_group(where, kind)

        def work(stopped, tell):
            return ai.make_question(target["port"], target["alias"], where, kind, previous=previous,
                                    stopped=stopped)

        job = self.ahead = Job(work)
        self.ahead_key = key

        def done(question):
            if job is not self.ahead:
                return                                  # stopped meanwhile
            self.ahead = None
            try:
                self.bank.put("school", key, [question], "question")
            except sqlite3.Error:
                pass                                    # it is still used below, only not stored
            if self.waiting == key:
                self.show_question(where, question)
                return
            if self.source.currentIndex() == 2:
                self.cache.setdefault(key, []).append(question)
            # a question the model repeats is not stored twice, so stop here instead of looping
            if question["question"] not in previous:
                QTimer.singleShot(0, self.fill_cache)

        def failed(error):
            if job is not self.ahead:
                return
            self.ahead = None
            if self.waiting == key:                     # only worth a message if somebody waits
                self.no_question()
                self.say(error, RED)

        job.done.connect(done)
        job.failed.connect(failed)
        job.finished.connect(lambda: (self.retired.discard(job), job.deleteLater()))
        job.start()

    def give_hint(self):
        """A hint in the language being learned: the question explained in other words, without the answer."""
        box = self.practice
        if not box or box.checked or self.helper or self.job:
            return
        target = self.target()
        if not target["ready"]:
            self.say("Für die Hilfe muss der Server laufen.", RED)
            return
        self.drop_ahead()                               # the hint has priority
        question, where = box.question, box.where
        language = ai.LANGUAGES.get(where["subject"], "Deutsch")
        options = ("\nAntwortmöglichkeiten: " + " | ".join(question["options"])) if question["type"] == "mc" else ""
        prompt = (f"{ai.context(where)}\n\nEin Schüler braucht eine Hilfestellung zu dieser Aufgabe:\n"
                  f"{question['question']}{options}\n\nSchreibe die Hilfe vollständig auf {language}, in sehr "
                  "einfachen Worten: Umschreibe, worum es geht, erkläre schwierige Wörter mit anderen Wörtern und "
                  "gib einen Denkanstoß. Verrate auf keinen Fall die Lösung und sage nicht, welche Antwort richtig "
                  "ist. Höchstens vier kurze Sätze, jeder Satz in einer eigenen Zeile.")
        messages = [{"role": "system", "content": ai.SYSTEM}, {"role": "user", "content": prompt}]

        def work(stopped, tell):
            return ai.chat(target["port"], target["alias"], messages, stopped=stopped, on_text=tell, thinking=0)

        job = self.helper = Job(work)
        title = f"### 💡 Hilfe ({language})\n\n"

        def show(text):
            if job is self.helper:
                self.practice_feedback.setMarkdown(title + textsize.paragraphs(text))

        def over(text=None, error=None):
            if job is not self.helper:
                return
            self.helper = None
            self.help_button.setEnabled(True)
            if error:
                self.say(error, RED)
            else:
                self.practice_feedback.setMarkdown(title + textsize.paragraphs(text))
                QTimer.singleShot(0, self.fill_cache)

        job.told.connect(show)
        job.done.connect(lambda text: over(text))
        job.failed.connect(lambda error: over(error=error))
        job.finished.connect(lambda: (self.retired.discard(job), job.deleteLater()))
        self.help_button.setEnabled(False)
        self.practice_feedback.setMarkdown(title + "…")
        self.practice_feedback.show()
        job.start()

    def drop_helper(self):
        job, self.helper = self.helper, None
        if job:
            job.stopping = True
            self.retired.add(job)

    def drop_ahead(self):
        """Stop preparing: the model is needed for something the user is waiting for."""
        job, self.ahead = self.ahead, None
        if job:
            job.stopping = True
            self.retired.add(job)

    def wait_screen(self):
        """Animation instead of the old question until the next one is there."""
        if self.practice:
            self.practice.hide()
        for widget in (self.practice_demo, self.practice_feedback, self.why_button, self.next_button,
                       self.check_button, self.new_button, self.help_button):
            widget.hide()
        self.drop_helper()
        self.say("")
        self.practice_loader.start(0)
        self.practice_loader._set(detail="Deine nächste Frage entsteht …")
        self.check_stop.setEnabled(True)
        self.check_stop.show()

    def no_question(self):
        """Generation failed or was cancelled: offer the button again."""
        self.waiting = None
        self.practice_loader.stop()
        self.check_stop.hide()
        self.new_button.setEnabled(True)
        self.new_button.show()
        if self.practice:
            self.practice.show()
            self.help_button.setVisible(not self.practice.checked)
        else:
            self.practice_demo.show()

    # -------------------------------------------------------- practice
    def new_question(self):
        ready = self.ready(server=False)
        if not ready:
            return
        target, where = ready
        self.again.stop()
        self.auto.cancel()
        self.store.set_last(self.profile.currentText(), where)
        kind = self.kind.currentData()
        key = self.stock_group(where, kind)
        if self.waiting == key and self.ahead:
            return                                      # already on its way
        question = self.prepared(where, kind)
        if question:
            self.show_question(where, question)
            return
        if self.source.currentIndex() == 1:
            self.say("Keine neue Frage dazu im Vorrat.", RED)
            return
        if not target["ready"]:
            self.say("Zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
            return
        if not self.ahead or self.ahead_key != key:     # else: the one being prepared is the one wanted
            self.drop_ahead()
            previous = [self.practice.question["question"]] if self.practice else []
            self.generate_ahead(target, where, kind, previous)
        self.waiting = key
        self.wait_screen()

    def show_question(self, where, question):
        self.waiting = None
        self.practice_loader.stop()
        self.check_stop.hide()
        self.drop_helper()
        self.help_button.setEnabled(True)
        self.help_button.show()
        self.auto.cancel()
        self.next_button.hide()
        if self.practice:
            self.practice.deleteLater()
        self.practice = QuestionBox(1, question, where.get("level", ""))
        self.practice.where = where
        self.practice.checked = False
        self.mark_seen(where, question)
        self.practice_demo.hide()
        self.new_button.hide()                          # from now on the questions come by themselves
        self.practice_area.addWidget(self.practice, 1)
        if question["type"] == "short":
            self.practice.input.returnPressed.connect(self.check_answer)
        self.practice_feedback.clear()
        self.practice_feedback.hide()
        self.why_button.hide()
        choice = question["type"] == "mc"
        if choice:                                      # like the quiz: one click answers
            self.practice.changed.connect(self.check_answer)
        self.check_button.setVisible(not choice)
        self.check_button.setEnabled(True)
        self.say("Tipp die richtige Antwort an!" if choice else "Antworte und drück Enter oder „Antwort prüfen“.")
        QTimer.singleShot(0, self.fill_cache)

    def check_answer(self):
        box = self.practice
        if not box or box.checked or self.job:
            return
        self.drop_helper()
        question, answer, where = box.question, box.answer(), box.where
        profile = self.profile.currentText()
        target = self.target()
        if question["type"] != "mc":
            ready = self.ready()
            if not ready:
                return
            target = ready[0]

        def done(result):
            box.checked = True
            self.help_button.hide()
            self.check_button.setEnabled(False)
            self.check_button.hide()
            points, most = result["points"], question["points"]
            right = points == most
            if question["type"] == "mc":
                box.options.reveal(question["correct"])
            self.practice_feedback.setHtml(feedback_html(1, question, answer, result, asked=False))
            self.practice_feedback.show()
            self.why_button.show()
            self.drill.append((points, most))
            streak = 0
            for got, full in reversed(self.drill):
                if got < full:
                    break
                streak += 1
            self.say(motivation.cheer(right, streak), GREEN if right else AMBER)
            if profile:
                self.save_result(profile, {**where, "mode": "Prüfen", "points": points, "max": most,
                                           "correct": int(right), "total": 1, "model": target.get("alias", "")},
                                 [self.item(question, answer, result)], "practice")
                if right:
                    self.celebrate()
            self.show_drill()
            self.setFocus()                             # so that Enter goes on
            self.auto.start(auto_next.RIGHT if right else auto_next.WRONG)
            QTimer.singleShot(0, self.fill_cache)

        if question["type"] == "mc":                    # graded without the model
            done(ai.grade_answer(None, None, where, question, answer))
            return
        self.run(lambda stopped, tell: ai.grade_answer(target["port"], target["alias"], where, question, answer,
                                                       stopped), done, "Die KI prüft die Antwort …")

    # -------------------------------------------------------- test
    def test_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        line = QHBoxLayout()
        line.setSpacing(12)
        self.count = Stepper(1, 30, 8)
        self.limit = Stepper(0, 180, 0, " min", "ohne Limit")
        line.addWidget(field("Anzahl Fragen", self.count))
        line.addWidget(field("Zeitlimit", self.limit))
        self.kinds = {}
        for key, name in ai.TYPES.items():
            chip = QPushButton(name)
            chip.setObjectName("chip")
            chip.setCheckable(True)
            chip.setChecked(key != "essay")
            self.kinds[key] = chip
            line.addWidget(chip, 0, Qt.AlignBottom)
        line.addStretch()
        layout.addLayout(line)
        line = QHBoxLayout()
        self.start_button = QPushButton("▶  Test starten")
        self.start_button.setObjectName("big")
        self.start_button.clicked.connect(self.create_test)
        self.submit_button = QPushButton("✔  Abgeben und bewerten")
        self.submit_button.setEnabled(False)
        self.submit_button.clicked.connect(self.submit)
        self.test_stop = self.stop_button()
        for widget in (self.start_button, self.submit_button, self.test_stop):
            line.addWidget(widget)
        line.addStretch()
        layout.addLayout(line)
        self.test_board = ScoreBoard()
        layout.addWidget(self.test_board)
        self.test_demo = IdleShow(DEMO)
        layout.addWidget(self.test_demo, 1)
        self.test_loader = LoadingView()
        layout.addWidget(self.test_loader, 1)
        self.sheet_scroll = QScrollArea()
        self.sheet_scroll.setObjectName("sheetarea")
        self.sheet_scroll.setWidgetResizable(True)
        self.sheet_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.sheet_scroll.setMinimumHeight(420)
        self.sheet_scroll.hide()
        layout.addWidget(self.sheet_scroll, 1)
        self.result_view = QTextBrowser()
        self.result_view.setMinimumHeight(420)
        self.result_view.hide()
        layout.addWidget(self.result_view, 1)
        return page

    def create_test(self):
        ready = self.ready()
        if not ready:
            return
        target, where = ready
        profile = self.profile.currentText()
        if not profile:
            self.say("Zuerst ein Profil anlegen, damit das Ergebnis gespeichert wird.", RED)
            return
        kinds = [k for k, box in self.kinds.items() if box.isChecked()]
        if where["subject"] not in ai.CALC_SUBJECTS and len(kinds) > 1:
            kinds = [k for k in kinds if k != "calc"]
        if not kinds:
            self.say("Mindestens einen Fragetyp wählen.", RED)
            return
        if self.submit_button.isEnabled() and QMessageBox.question(
                self, "Neuer Test", "Der laufende Test wird verworfen. Fortfahren?") != QMessageBox.Yes:
            return
        count, minutes = self.count.value(), self.limit.value()
        self.store.set_last(profile, where)
        self.clock.stop()
        self.test, self.seconds_total = None, 0
        self.submit_button.setEnabled(False)
        self.boxes = []
        self.show_test_board()
        self.sheet_scroll.takeWidget()
        self.sheet_scroll.show()
        self.result_view.hide()

        wanted = [kinds[i % len(kinds)] for i in range(count)]
        stock = {kind: self.stored_questions(where, kind, wanted.count(kind)) for kind in kinds}
        missing = sum(max(0, wanted.count(kind) - len(stock[kind])) for kind in kinds)
        if self.source.currentIndex() == 1 and missing:
            self.say(f"Im Vorrat fehlen {missing} von {count} neuen Fragen.", RED)
            return

        def work(stopped, tell):
            questions = []
            for i, kind in enumerate(wanted):
                tell(f"Frage {i + 1} von {count} wird erstellt …")
                if stock[kind]:
                    questions.append(stock[kind].pop())
                    continue
                previous = [q["question"][:160] for q in questions + [s for found in stock.values() for s in found]]
                questions.append(ai.make_question(target["port"], target["alias"], where, kind, previous, stopped))
                self.bank.put("school", self.stock_group(where, kind), [questions[-1]], "question")
            return questions

        def done(questions):
            self.sheet_scroll.show()
            sheet = QWidget()
            sheet.setObjectName("sheet")
            column = QVBoxLayout(sheet)
            self.boxes = [QuestionBox(i + 1, q) for i, q in enumerate(questions)]
            for box in self.boxes:
                self.mark_seen(where, box.question)
                column.addWidget(box)
                box.changed.connect(self.show_test_board)
                if box.question["type"] == "mc":
                    box.changed.connect(lambda b=box: self.move_on(b))
                elif box.question["type"] == "short":
                    box.input.returnPressed.connect(lambda b=box: self.move_on(b))
            column.addStretch()
            self.sheet_scroll.setWidget(sheet)
            self.test = {"where": where, "profile": profile, "target": target}
            self.submit_button.setEnabled(True)
            self.seconds_left = self.seconds_total = minutes * 60
            self.started = time.monotonic()
            self.show_test_board()
            if minutes:
                self.clock.start(1000)
            self.say("Viel Erfolg!", GREEN)

        def told(text):
            self.say(text)
            self.test_loader.step(text)

        def ended():
            self.test_loader.stop()
            self.test_board.show()

        def shown(questions):
            ended()
            done(questions)

        self.test_board.hide()
        self.test_demo.hide()
        self.sheet_scroll.hide()
        self.test_loader.start(count)

        def failed():
            ended()
            self.sheet_scroll.show()

        self.run(work, shown, "Der Test wird erstellt …", failed=failed, told=told)

    def move_on(self, box):
        """Scroll to the next open question of the test by itself."""
        later = self.boxes[self.boxes.index(box) + 1:] + self.boxes[:self.boxes.index(box)]
        waiting = next((b for b in later if not b.answered()), None)
        if not waiting:
            self.say("Alles beantwortet. Jetzt „Abgeben und bewerten“! 🏁", GREEN)
            self.submit_button.setObjectName("big")
            self.submit_button.style().polish(self.submit_button)
            return

        def show():
            if waiting in self.boxes:
                self.sheet_scroll.verticalScrollBar().setValue(max(0, waiting.y() - 8))
                if waiting.question["type"] != "mc":
                    waiting.input.setFocus()

        QTimer.singleShot(350, show)

    def tick(self):
        self.seconds_left -= 1
        self.show_test_board()
        if self.seconds_left <= 0:
            self.clock.stop()
            self.sheet_scroll.widget().setEnabled(False)      # time is up: answers stay as they are
            if self.job:
                QTimer.singleShot(1000, self.tick)            # submit as soon as the other task is done
            else:
                self.submit()

    def submit(self):
        if self.job or not self.boxes:
            self.say("Die KI arbeitet noch.", RED)
            return
        self.clock.stop()
        self.submit_button.setEnabled(False)
        self.sheet_scroll.widget().setEnabled(False)
        test, target = self.test, self.test["target"]
        items = [(box.question, box.answer()) for box in self.boxes]
        seconds = round(time.monotonic() - self.started)

        def work(stopped, tell):
            results = []
            for i, (question, answer) in enumerate(items):
                tell(f"Bewerte Frage {i + 1} von {len(items)} …")
                try:
                    results.append(ai.grade_answer(target["port"], target["alias"], test["where"], question,
                                                   answer, stopped))
                except Stopped:
                    raise
                except Exception:
                    results.append(None)           # one failed grading must not lose the whole test
            return results

        def done(results):
            graded = [(q, r) for (q, _), r in zip(items, results) if r]
            points, most = sum(r["points"] for _, r in graded), sum(q["points"] for q, _ in graded)
            note = grade(points, most)
            summary = (f"<h2>{points:g} von {most} Punkten" + (f"  ·  Notenschätzung {note}" if note else "")
                       + "</h2><p>Die Note ist eine lineare Schätzung. Freitext- und Rechenbewertungen der KI "
                         "bitte nachprüfen.</p>")
            self.result_view.setHtml(summary + "".join(
                feedback_html(i + 1, q, a, r) for i, ((q, a), r) in enumerate(zip(items, results))))
            self.sheet_scroll.hide()
            self.result_view.show()
            self.show_test_board(results)
            if len(graded) < len(items):
                self.say("Nicht alle Fragen wurden bewertet. „Abgeben“ versucht es erneut.", AMBER)
                self.submit_button.setEnabled(True)
                return
            saved = self.save_result(test["profile"], {
                **test["where"], "mode": "Test", "points": points, "max": most, "grade": note,
                "correct": sum(r["points"] == q["points"] for q, r in graded), "total": len(graded),
                "seconds": seconds, "model": target["alias"]},
                [self.item(q, a, r) for (q, a), r in zip(items, results)])
            self.show_test_board(results)      # the new result belongs to trend and best value
            if saved:
                self.say(f"Geschafft, {test['profile']}! Ergebnis gespeichert.", GREEN)
                if points >= most / 2:
                    self.celebrate()

        self.run(work, done, "Der Test wird bewertet …",
                 failed=lambda: self.submit_button.setEnabled(True))

    # -------------------------------------------------------- writing
    def writing_page(self, folder):
        self.writing = school_writing.WritingPage(self, folder)
        return self.writing

    # -------------------------------------------------------- history
    @staticmethod
    def item(question, answer, result):
        given = answer
        if question["type"] == "mc":
            given = question["options"][answer] if answer >= 0 else ""
        return {"question": question["question"], "type": question["type"], "answer": given,
                "solution": question["solution"], "points": result["points"], "max_points": question["points"],
                "feedback": result["feedback"]}

    def save_result(self, profile, values, items, kind="school"):
        try:
            self.store.add_result(profile, values, items, kind)
        except (sqlite3.Error, OSError) as err:
            self.say(f"Ergebnis nicht gespeichert: {err}", RED)
            return False
        self.show_history()
        self.refresh_hero()
        return True

    def export(self):
        name = self.profile.currentText()
        if not name:
            self.say("Zuerst ein Profil wählen.", RED)
            return
        try:
            path = self.store.db.export_csv(f"schule_{name}", self.store.sessions(name))
            self.work_time.flush()
            self.store.db.export_activity(f"schule_{name}_zeit", self.store.db.activity(name))
        except OSError as err:
            self.say(f"Export nicht möglich (Datei noch in Excel geöffnet?): {err}", RED)
            return
        self.say(f"Exportiert: {path}", GREEN)

    def history_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.weak = QLabel()
        self.weak.setWordWrap(True)
        self.chart = TrendChart()
        layout.addWidget(self.chart)
        line = QHBoxLayout()
        line.addWidget(self.weak, 1)
        export = QPushButton("Als CSV exportieren")
        export.clicked.connect(self.export)
        line.addWidget(export)
        layout.addLayout(line)
        self.day_label = QLabel()
        self.day_label.setWordWrap(True)
        layout.addWidget(self.day_label)
        self.history_table = table(["Zeit", "Art", "Fach", "Lernbereich", "Thema", "Stufe", "Punkte", "Note", "Modell"])
        layout.addWidget(self.history_table, 1)
        return page

    def show_history(self):
        if not hasattr(self, "history_table"):
            return
        name = self.profile.currentText()
        self.history_table.setRowCount(0)
        for r in self.store.history(name):
            add_row(self.history_table, [r["time"], r["mode"] or "Test", r["subject"], r["area"], r["topic"],
                                         r["level"] or "", f"{r['points']:g} / {r['max']}",
                                         "" if r["grade"] is None else r["grade"], r["model"]])
        self.chart.set_rows([(r["time"][:10], percent(r)) for r in self.store.history(name) if r["kind"] == "school"])
        weak = [f"{s} – {a} ({p:.0f} %)" for p, s, a in self.store.weak_areas(name) if p < 70][:3]
        self.weak.setText("Noch üben: " + ", ".join(weak) if weak else "Hier stehen Tests und geprüfte Übungsfragen.")

    def shutdown(self):
        self.writing.save()
        self.clock.stop()
        self.again.stop()
        self.AHEAD = 0
        self.drop_helper()
        self.drop_ahead()
        for job in list(self.retired):
            job.blockSignals(True)
            if not job.wait(5000):
                job.terminate()
                job.wait(1000)
        self.work_time.flush()
        if self.job:
            job = self.job
            job.blockSignals(True)
            job.stopping = True
            if not job.wait(5000):
                job.terminate()
                job.wait(1000)
        self.close()


class SchoolCard(QWidget):
    """Body of the "Schule" entry in the section list of the main window."""

    def __init__(self, target, folder):
        super().__init__()
        self.args = (target, folder)
        self.window_ = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        button = QPushButton("🎓  Schule öffnen")
        button.clicked.connect(self.open)
        layout.addWidget(button)

    def open(self):
        if not self.window_:
            self.window_ = SchoolWindow(*self.args)
        self.window_.refresh_head()
        if not self.window_.isVisible():
            self.window_.showMaximized()
        self.window_.raise_()

    def shutdown(self):
        if self.window_:
            self.window_.shutdown()
