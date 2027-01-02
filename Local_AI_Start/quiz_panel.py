"""Quiz Laura: knowledge quiz (points, time, ladder with jokers) and a language quiz with speech output."""
import csv
import json
import random
import sqlite3
import time
from pathlib import Path

from PySide6.QtCore import QLocale, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (QMenu, QTabBar, QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                                                              QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

import auto_next
import quiz_ai as quiz
import quiz_bank
import quiz_catalog
import quiz_content
import quiz_countries
import quiz_estimate
import quiz_lang
import quiz_sound
import quiz_topics
import quiz_stats
import quiz_travel
import quiz_words
import quiz_vocab
import textsize
from quiz_lang import Combo, t
from quiz_idle import WORDS, IdleShow
from quiz_pictures import EstimateRow, FlagOverview, PictureBox
from quiz_dialogs import JokerDialog, ProfileDialog, ScoreDialog, ScreenDialog
import quiz_extra
import quiz_jokers
import quiz_data as data
from flow import FlowLayout, MenuArea, group, rule
from ladder_view import Ladder, Poll
from stairs_view import StairsView
from loading_view import LoadingView
from quiz_board import arrange, AnswerButton, QuestionBox, TimeBar
from results_db import ResultsDB, german, iso, percent
from school_panel import STYLE, Job
from score_panel import ScoreBoard, TrendChart
from tablet_panel import TabletPanel
from theme import Header, Stepper, field
from ui_common import GREEN, MUTED, RED, add_row, table

try:
    from PySide6.QtTextToSpeech import QTextToSpeech
except ImportError:                    # without the Qt add-on the words are only shown
    QTextToSpeech = None

QUIZ_STYLE = STYLE + """
QScrollArea#page, QWidget#pagebody { background:transparent; border:none }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { padding:4px 8px; min-height:22px; font-size:14px }
QPushButton { padding:7px 12px; font-size:14px }
QPushButton#step { font-size:18px; padding:0; min-width:30px; min-height:32px }
QTabBar::tab { padding:6px 16px; margin-right:6px }
QComboBox { combobox-popup:0 }
"""

MODES = ["Punkte-Quiz", "Quiz auf Zeit", "Wer wird Millionär"]
PLAYER = data.PLAYERS[0]
EVERY = "Alle"                  # filter entry of the results page
SOURCES = ("Vorrat, Rest von der KI", "Nur Vorrat", "Nur neu von der KI")
ANSWER_KINDS = ("4 Antworten", "Zahl eingeben")


def amount(mode, points):
    """Points, or the play money won on the ladder."""
    return f"{int(points or 0):,}".replace(",", ".") + (" €" if mode == "Wer wird Millionär" else "")


class Saves:
    """Missed questions in quiz_data/laura.json, results in the database; both folders ignore themselves in git."""

    def __init__(self, folder):
        self.folder = Path(folder) / "quiz_data"
        self.folder.mkdir(exist_ok=True)
        (self.folder / ".gitignore").write_text("*\n", encoding="utf-8")
        self.path = self.folder / "laura.json"
        self.data = {"results": [], "missed": []}
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                self.path.replace(self.path.with_suffix(".damaged"))

        self.db = ResultsDB(folder)
        self.db.import_once("quiz_json", self._old_results)

    def _old_results(self):
        """Results that earlier versions kept in laura.json."""
        for r in self.data.get("results", []):
            yield "quiz", {"time": iso(r.get("time")), "profile": PLAYER, "mode": r.get("mode", ""),
                           "area": r.get("area", ""), "correct": r.get("right"), "total": r.get("total"),
                           "points": r.get("points")}

    def write(self):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.path)

    def own(self, kind):
        """The user's own languages or areas, newest last."""
        return self.data.get(kind, [])

    def keep(self, kind, text):
        if text not in self.own(kind):
            self.data[kind] = (self.own(kind) + [text])[-30:]
            self.write()

    def players(self):
        """Fixed and stored names, followed by everyone who has saved a round (app, web or PC)."""
        names = [*data.PLAYERS, *self.data.get("players", [])]
        try:
            recorded = sorted({r["profile"] for r in self.db.rows("quiz") if r["profile"]}, key=str.casefold)
        except sqlite3.Error:
            recorded = []
        known = {n.casefold() for n in names}
        for name in recorded:
            if name.casefold() not in known:
                known.add(name.casefold())
                names.append(name)
        return names

    def add_player(self, name):
        """The stored spelling of the name; unknown names are kept as new profiles."""
        name = " ".join(str(name).split())[:40] or PLAYER
        for known in self.players():
            if known.casefold() == name.casefold():
                return known
        self.data["players"] = self.data.get("players", []) + [name]
        self.write()
        return name

    def rows(self, player=None):
        return self.db.rows("quiz", profile=player)

    def results(self, player=None):
        return [{"time": german(r["time"]), "player": r["profile"], "mode": r["mode"], "level": r["level"] or "",
                 "area": r["area"], "right": r["correct"], "total": r["total"], "points": int(r["points"] or 0)}
                for r in self.rows(player)]

    def result(self, mode, area, right, total, points, player=PLAYER, **values):
        self.db.add("quiz", profile=self.add_player(player), mode=mode, area=area, correct=right, total=total,
                    points=points, **values)

    def missed(self, question, wrong):
        """Keep a missed question for repetition by its player; drop it once it is answered correctly."""
        key = (question["question"], question.get("player", PLAYER))
        rest = [q for q in self.data["missed"] if (q["question"], q.get("player", PLAYER)) != key]
        self.data["missed"] = (rest + [question])[-200:] if wrong else rest
        self.write()

    def missed_of(self, player):
        return [q for q in self.data["missed"] if q.get("player", PLAYER) == player]


class Choice(QWidget):
    """Drop-down with a last entry that opens a text field for the user's own value."""

    def __init__(self, items, custom_label, placeholder, extra=()):
        super().__init__()
        self.custom_label = custom_label
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(6)
        self.box = Combo()
        self.box.addItems([*items, *(e for e in extra if e not in items), custom_label])
        self.box.setMinimumWidth(200)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.edit.setMaxLength(80)
        column.addWidget(self.box)
        column.addWidget(self.edit)
        self.picked, self.subs = {}, {}                      # choices of the submenus (countries, sports)
        for entry, (_, tree, first) in quiz_countries.MENUS.items():
            button = QPushButton()
            menu = QMenu(button)
            for head, names in tree.items():
                sub = menu.addMenu(t(head))
                sub.menuAction().setData(head)
                for name in (head, *names):
                    action = sub.addAction(t(name))
                    action.setData(name)
                    action.triggered.connect(lambda _=False, m=entry, n=name: self.pick(m, n))
            button.setMenu(menu)
            column.addWidget(button)
            self.subs[entry] = button
            self.pick(entry, first)
        self.box.currentTextChanged.connect(self.changed)
        self.changed(self.box.currentText())

    def pick(self, entry, name):
        self.picked[entry] = name
        icon = "🌍  " if entry == quiz_countries.MENU else "🏅  "
        self.subs[entry].setText(icon + t(name))

    def retranslate_menus(self):
        for entry, button in self.subs.items():
            for sub in button.menu().actions():
                sub.setText(t(sub.data()))
                for action in sub.menu().actions():
                    action.setText(t(action.data()))
            self.pick(entry, self.picked[entry])

    def changed(self, _shown):
        text = self.box.currentText()                # the signal carries the translated text
        for entry, button in self.subs.items():
            button.setVisible(text == entry)
        self.edit.setVisible(text == self.custom_label)
        if text == self.custom_label:
            self.edit.setFocus()

    def value(self):
        if self.box.currentText() == self.custom_label:
            return self.edit.text().strip()
        entry = self.box.currentText()
        if entry in self.subs:
            return quiz_countries.MENUS[entry][0] + self.picked[entry]
        return self.box.currentText()

    def add(self, text):
        """Put an entry into the list without changing the selection."""
        if self.box.findText(text) < 0:
            self.box.insertItem(self.box.count() - 1, text)

    def select(self, text):
        self.add(text)
        self.box.setCurrentText(text)
        self.edit.clear()


def scrolling(page):
    """Keeps a tab usable on small screens."""
    area = QScrollArea()
    area.setObjectName("page")
    page.setObjectName("pagebody")
    area.setWidgetResizable(True)
    area.setWidget(page)
    return area


class Answers(QWidget):
    """Four answer buttons in a 2x2 grid."""

    def __init__(self, choose):
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(0)                  # the connecting lines of the hexagons meet
        grid.setVerticalSpacing(8)
        self.buttons, self.grid = [], grid
        for i in range(4):
            button = AnswerButton(quiz.LETTERS[i])
            button.clicked.connect(lambda _=False, n=i: choose(n))
            grid.addWidget(button, i // 2, i % 2)
            self.buttons.append(button)

    def mark(self, button, result):
        button.setProperty("result", result)
        button.update()

    def take_away(self, index):
        """50:50 joker: the answer disappears and cannot be chosen."""
        self.buttons[index].gone = True
        self.buttons[index].setEnabled(False)

    def show_options(self, options):
        arrange(self.grid, self.buttons, options)
        for i, button in enumerate(self.buttons):
            button.setVisible(i < len(options))
            button.setEnabled(True)
            button.gone = False
            if i < len(options):
                button.setText(options[i].replace("&", "&&"))
                button.fit()
            self.mark(button, "")

    def reveal(self, chosen, correct):
        for button in self.buttons:
            button.setEnabled(False)
        if 0 <= chosen != correct:
            self.mark(self.buttons[chosen], "wrong")
        self.mark(self.buttons[correct], "right")


def label(size=15, color="#e8edfb", bold=False, plain=False):
    widget = QLabel() if plain else quiz_lang.Label()
    widget.setWordWrap(True)
    widget.setTextFormat(Qt.PlainText)
    widget.setStyleSheet(f"font-size:{size}px;color:{color};font-weight:{700 if bold else 400}")
    return widget


class QuizWindow(QWidget):
    def __init__(self, target, folder):
        super().__init__()
        self.target = target
        self.folder = Path(folder)
        self.saves = Saves(folder)
        quiz_lang.load(folder)
        self.bank = quiz_bank.Bank(folder)
        self.job = None
        self.game = None
        self.round = None              # language quiz
        self.closing = False           # the program is shutting down: save, but show no card
        self.player = PLAYER           # whose best values are shown
        self.checked = {}              # (model, language) -> prompt name and locale, None if rejected
        self.speech = QTextToSpeech(self) if QTextToSpeech else None
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.answer_clock, self.word_clock = QTimer(self), QTimer(self)      # time limit per answer
        self.answer_clock.timeout.connect(self.answer_tick)
        self.word_clock.timeout.connect(self.word_tick)

        self.setObjectName("tests")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Quiz Laura")
        self.setStyleSheet(QUIZ_STYLE)
        QShortcut(QKeySequence(Qt.Key_F11), self, self.toggle_full_screen)
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(min(1180, screen.width()), min(940, screen.height() - 40))
        layout = QVBoxLayout(self)
        textsize.load(folder)
        self.head = Header("QUIZ LAURA")
        self.head.setMinimumWidth(620)
        tabs = QTabWidget()
        tabs.addTab(scrolling(self.knowledge_page()), "Wissensquiz")
        picked = {"on": False, "areas": []}          # multiple choice, shared by both tabs
        self.riddles = quiz_topics.TopicPage(self.bank, quiz_topics.RIDDLES, data.LEVELS[:4], self.start_topic, picked)
        tabs.addTab(scrolling(self.riddles), "Scherzfragen")
        self.world = quiz_topics.TopicPage(self.bank, quiz_topics.LANGUAGES, data.LEVELS, self.start_topic, picked)
        tabs.addTab(scrolling(self.world), "Sprachen der Welt")
        tabs.addTab(scrolling(self.language_page()), "Sprachquiz")
        self.estimate = quiz_estimate.EstimatePage()
        tabs.addTab(scrolling(self.estimate), "Schätzfragen")
        self.travel = quiz_travel.TravelPage()
        tabs.addTab(scrolling(self.travel), "Urlaubssätze")
        self.wordlists = quiz_words.WordsPage(lambda: self.player, self.folder / "quiz_data")
        tabs.addTab(scrolling(self.wordlists), "Wortschatz")
        tabs.addTab(self.results_page(), "Ergebnisse")
        self.pages = tabs
        self.tablet = TabletPanel(self.target, self.saves, self.save_result, self.say, self.bank)
        tabs.addTab(self.tablet, "Tablet")
        bar = QTabBar()
        for i in range(tabs.count()):
            bar.addTab(tabs.tabText(i))
        bar.setExpanding(False)
        bar.setDrawBase(False)
        bar.currentChanged.connect(tabs.setCurrentIndex)
        tabs.currentChanged.connect(bar.setCurrentIndex)
        tabs.tabBar().hide()
        self.ui_language = QComboBox()
        self.ui_language.setMinimumWidth(140)
        for code, name in quiz_lang.CHOICES:
            self.ui_language.addItem("🌐  " + name, code)
        self.ui_language.setCurrentIndex(self.ui_language.findData(quiz_lang.language()))
        self.ui_language.currentIndexChanged.connect(lambda _: self.switch_language())
        top = FlowLayout(align=Qt.AlignBottom)       # one line on wide windows, otherwise wraps
        top.add(self.head)
        top.add(bar)
        self.usage = QLabel()
        self.usage.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.usage.setStyleSheet(f"font-size:12px;color:{MUTED}")
        self.player_button = self.button(f"👤  {self.player}  ▾", self.choose_player)
        self.player_button.setToolTip("Spieler wählen")
        top.add(group(self.usage, self.player_button, textsize.Buttons(), self.ui_language), right=True)
        layout.addLayout(top)
        layout.addWidget(rule())
        layout.addWidget(tabs)
        self.message = QLabel("Die Fragen stammen von einer KI. Auch mit Gegencheck kann eine falsch sein.")
        self.message_source, self.message_color = self.message.text(), MUTED
        self.message.setWordWrap(True)
        self.message.setStyleSheet(f"color:{MUTED}")
        layout.addWidget(self.message)
        self.show_results()
        self.refresh_head()
        self.follow_window_language()
        self.translate_window()
        self.watcher = quiz_content.Watcher(self.bank)          # own quizzes from quiz_data/import
        self.watch_clock = QTimer(self)
        self.watch_clock.timeout.connect(self.read_quiz_folder)
        self.watch_clock.start(3000)
        self.read_quiz_folder()

    # -------------------------------------------------------- language of the window
    def switch_language(self):
        quiz_lang.choose(self.ui_language.currentData())
        self.follow_window_language()
        self.translate_window()

    def follow_window_language(self):
        """Questions come in the language of the window; "Sprache" can still be changed afterwards."""
        self.language.select("Englisch" if quiz_lang.language() == "en" else "Deutsch")

    def translate_window(self):
        quiz_lang.retranslate(self, skip=(AnswerButton,))
        self.area.retranslate_menus()
        self.riddles.refresh()
        self.world.refresh()
        self.estimate.refresh()
        self.travel.refresh()
        self.say(self.message_source, self.message_color)
        self.refresh_head()
        self.show_stock()
        self.show_results()
        if self.round:
            self.show_word_board()
        elif self.game:
            self.show_board()
        for widget in (self.board, self.word_board, self.chart, self.ladder):
            widget.update()

    # -------------------------------------------------------- common
        self.show_usage()

    def say(self, text, color=MUTED):
        self.message.setStyleSheet(f"color:{color}")
        self.message_source, self.message_color = text, color
        self.message.setText(t(text))

    def show_usage(self, player=None):
        """Top right: the question stock of the active player, all numbers in one size."""
        player = player or (self.game["player"] if self.game else self.player)
        self.player_button.setText(f"👤  {player}  ▾".replace("&", "&&"))
        try:
            total, used = self.bank.usage_of(player)
        except sqlite3.Error:
            return
        number = lambda n: f"{n:,}".replace(",", ".")
        self.usage.setText(f"{number(total)} {t('Fragen')}\n👤 {player}:  {number(used)} {t('verbraucht')}  ·  "
                           f"{number(total - used)} {t('frei')}")

    def refresh_head(self):
        model = self.target()
        note = t("  ·  ⚠ Uncensored-Modell: bitte ein Standardmodell wählen") if model.get("uncensored") else ""
        self.head.set_info(t(f"{model['title']}  ·  {'bereit' if model['ready'] else 'Server nicht bereit'}{note}"),
                           "#f59e0b" if note else None)

    def ready(self):
        self.refresh_head()
        target = self.target()
        if self.job:
            self.say("Die KI arbeitet noch.", RED)
        elif not target["ready"]:
            self.say("Zuerst den Server starten und warten, bis das Modell bereit ist.", RED)
        else:
            return target
        return None

    def choose_player(self):
        """Header button: pick the active player without starting a round."""
        if self.game or self.round:
            self.say("Erst die laufende Runde beenden.", RED)
        else:
            self.ask_player()

    def ask_player(self, question="Wer spielt?"):
        """Profile buttons, the last player preselected; None when the card is closed."""
        rows = self.saves.rows()
        profiles = []
        for name in self.saves.players():
            rounds = sum(r["profile"] == name for r in rows)
            profiles.append((name, f"{rounds} {t('Runden')}" if rounds else t("neu")))
        card = ProfileDialog(self, question, profiles, self.player)
        if not card.exec() or not card.name:
            return None
        self.player = self.saves.add_player(card.name)
        self.show_results()
        self.show_usage()
        return self.player

    def show_score(self, mode, player, right, asked, points, again, knowledge=False):
        """Card with the final score; "Neue Runde" starts over with the profile buttons."""
        if self.closing:
            return
        rows = [r for r in self.saves.rows() if r["mode"] == mode]
        mine = [r for r in rows if r["profile"] == player]
        best = dict(self.best_of(mode))
        total, correct = sum(r["total"] or 0 for r in mine), sum(r["correct"] or 0 for r in mine)
        facts = [t(f"{right} von {asked} richtig"),
                 t(f"Bisher: {len(mine)} Runden, {correct} von {total} richtig"),
                 f"{t('Bestwert')}: {amount(mode, best.get(player, 0))}"]
        try:                                                 # only the knowledge quizzes have stages
            stages = data.stage_rows(self.bank.stage_stats(player)) if knowledge else []
        except sqlite3.Error:
            stages = []
        self.score_card = ScoreDialog(self, player, amount(mode, points), facts, stages, [])
        self.score_card.accepted.connect(again)
        if knowledge:                                       # the stairs climb once the card is out of the way
            self.score_card.rejected.connect(self.stairs.replay)
        self.score_card.open()                              # does not block timers or the tablet server

    def run(self, work, done, note, failed=None, loader=None, total=0, hide=()):
        """Background job; with a loader its animation replaces the widgets in `hide` until the job ends."""
        job = self.job = Job(work)
        job.told.connect(self.say)
        hidden = [w for w in hide if not w.isHidden()]
        if loader:
            job.told.connect(loader[0].step)
            loader[0].start(total)
            loader[1].show()
            for widget in hidden:
                widget.hide()

        def finish(value=None, error=None):
            self.job = None
            self.busy(False)
            if loader:
                loader[0].stop()
                loader[1].hide()
                for widget in hidden:
                    widget.show()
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
        for button in (self.start_button, self.word_button, self.repeat_button, self.fetch_button,
                       self.import_button,
                       self.translate_button, self.export_button):
            button.setEnabled(not on)
        for button in (self.stop_button, self.word_stop):
            button.setEnabled(on)

    def stop(self):
        if self.job:
            self.job.stopping = True
            self.say("Breche ab …")

    def loader(self, layout):
        """Animation plus its cancel button, hidden until a job uses them."""
        view = LoadingView()
        view.words = t
        cancel = self.button("Abbrechen", self.stop)
        cancel.hide()
        layout.addWidget(view)
        layout.addWidget(cancel, 0, Qt.AlignHCenter)
        return view, cancel

    def button(self, text, action, enabled=True):
        widget = QPushButton(text)
        widget.clicked.connect(lambda _=False: action())
        widget.setEnabled(enabled)
        return widget

    # -------------------------------------------------------- knowledge quiz
    def knowledge_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.setup = MenuArea()
        self.language = self.language_choice()
        self.area = Choice([*data.AREAS, *quiz_countries.MENUS], data.CUSTOM_AREA, "z. B. Vulkane, Harry Potter, Freiburg",
                           [*(a for a in self.bank.areas() if not quiz_topics.own(a)), *self.saves.own("areas")])
        self.level, self.mode = Combo(), Combo()
        self.level.addItems(data.LEVELS)
        self.level.setCurrentIndex(1)
        self.mode.addItems(MODES)
        self.count = Stepper(3, 30, 10)
        self.total_time = label(18, "#c7d2fe")
        self.total_time.setMinimumHeight(34)          # in line with the input fields beside it
        self.total_time.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.answer_minutes = self.limit_input()
        self.area.box.setMinimumWidth(150)
        self.language.box.setMinimumWidth(150)
        self.area_field = field("Bereich", self.area)
        self.mixed_field = field("Bereich", label(14, "#c7d2fe"))
        self.mixed_field.findChildren(QLabel)[-1].setText("Alle Bereiche gemischt")
        self.level_field = field("Stufe", self.level)
        self.count_field = field("Anzahl Fragen", self.count)
        self.minutes_field = field("Gesamtzeit (+5 %)", self.total_time)
        self.source = Combo()
        self.source.addItems(SOURCES)
        self.answer_kind = Combo()
        self.answer_kind.addItems(ANSWER_KINDS)
        self.kind_field = field("Antwortart", self.answer_kind)
        self.area.box.currentTextChanged.connect(lambda _: self.show_kind())
        self.start_button = self.button("▶  Quiz starten", self.start)
        self.start_button.setObjectName("primary")
        self.repeat_button = self.button("↻  Fehler wiederholen", self.repeat)
        self.stop_button = self.button("Abbrechen", self.stop, False)
        self.stock = QPushButton("📚  Vorrat")               # one menu instead of a row of tool buttons
        menu = QMenu(self.stock)
        self.stock.setMenu(menu)
        self.fetch_button = menu.addAction("⬇  Alle englischen Fragen laden")
        self.translate_button = menu.addAction("🌐  Ins Deutsche übersetzen")
        self.export_button = menu.addAction("📤  Für AI exportieren")
        self.import_button = menu.addAction("📄  Fragen aus CSV importieren")
        self.json_button = menu.addAction("🧩  Quiz aus JSON importieren")
        self.flags_button = menu.addAction("🏳  Flaggenübersicht")
        menu.addSeparator()
        self.reset_button = menu.addAction("↺  Fragenverlauf zurücksetzen")
        for action, run in ((self.fetch_button, self.load_english), (self.translate_button, self.translate_bank),
                            (self.export_button, self.export_bank), (self.import_button, self.import_questions),
                            (self.json_button, self.import_quiz), (self.flags_button, self.show_flags),
                            (self.reset_button, self.reset_asked)):
            action.triggered.connect(lambda _=False, call=run: call())
        self.sound_box = QCheckBox("🔊  Ton")
        self.sound_box.setChecked(bool(self.saves.data.get("sound", True)))
        self.sound_box.toggled.connect(self.set_sound)
        self.sound_field = field(" ", self.sound_box)
        for widget, width in ((field("Sprache", self.language), 170), (self.area_field, 220),
                              (self.mixed_field, 220), (field("Spielart", self.mode), 180),
                              (self.level_field, 160), (self.sound_field, 110), (field("Fragen aus", self.source), 230),
                              (self.kind_field, 170),
                              (self.count_field, 160),
                              (field("Zeit pro Antwort", self.answer_minutes), 190), (self.minutes_field, 170)):
            self.setup.add(widget, width)
        self.setup.add(field(" ", group(self.start_button, self.repeat_button, self.stop_button)))
        self.setup.add(field(" ", self.stock), right=True)
        layout.addWidget(self.setup)
        self.show_stock()
        for stepper in (self.count, self.answer_minutes):
            stepper.spin.valueChanged.connect(lambda _: self.show_total_time())
        self.mode.currentTextChanged.connect(lambda _: self.mode_changed(self.mode.currentText()))
        self.quiz_loader = self.loader(layout)

        body = QHBoxLayout()
        play = QVBoxLayout()
        self.board = ScoreBoard()
        self.board.words = t
        layout.addWidget(self.board)
        self.status = label(16, "#8a97bd", bold=True)
        self.question = QuestionBox()
        self.picture = PictureBox()
        self.estimate_row = EstimateRow()
        self.estimate_row.guessed.connect(self.guess)
        self.answers = Answers(self.answer)
        self.info = label(16, "#c7d2fe", plain=True)
        self.poll = Poll()
        self.time_bar = TimeBar()
        play.addWidget(self.status)
        play.addWidget(self.time_bar)
        play.addWidget(self.picture)
        play.addWidget(self.question)
        play.addWidget(self.estimate_row)
        play.addWidget(self.answers)
        line = QHBoxLayout()
        self.ladder = Ladder()                        # carries the three joker symbols
        actions = {"half": self.half, "audience": lambda: self.ask_audience("audience"),
                   "swap": self.swap_question, "hint": self.ask_hint, "estimate": self.ask_estimate}
        for joker in self.ladder.jokers:
            joker.clicked.connect(lambda _=False, run=actions[joker.kind]: run())
        self.next_button = QPushButton("Weiter  ▶")
        self.auto = auto_next.AutoNext(self.next_button, self.next_question, words=t)
        self.quit_button = self.button("Aufhören und Punkte sichern", lambda: self.finish(quit=True))
        line.addWidget(self.quit_button)
        line.addStretch()
        line.addWidget(self.next_button)
        play.addLayout(line)
        textsize.follow(self.info, 17, "color:#c7d2fe", column=880)
        play.addWidget(self.info)
        play.addWidget(self.poll)
        self.demo = IdleShow()
        play.addWidget(self.demo, 1)
        self.stairs = StairsView()                       # the leaderboard where the questions stand in a game
        play.addWidget(self.stairs, 1)
        self.stairs.hide()
        self.stage_swap = QTimer(self)                   # while idle, leaderboard and demo take turns
        self.stage_swap.timeout.connect(self.swap_stage)
        play.addStretch()
        body.addLayout(play, 1)
        body.addWidget(self.ladder, 0, Qt.AlignTop)
        layout.addLayout(body, 1)
        self.mode_changed(self.mode.currentText())
        self.idle()
        return page

    def language_choice(self):
        return Choice(data.LANGUAGES, data.CUSTOM_LANGUAGE, "z. B. Polnisch, Türkisch, Latein",
                      self.saves.own("languages"))

    def limit_input(self):
        return Stepper(0, 60, 0, " min", "ohne Limit", step=0.5)

    def mode_changed(self, mode):
        ladder = mode == "Wer wird Millionär"          # mixed areas and always fifteen questions
        self.area_field.setVisible(not ladder)
        self.mixed_field.setVisible(ladder)
        self.sound_field.setVisible(ladder)          # the switch for the show's music and sounds
        self.count_field.setVisible(not ladder)
        self.minutes_field.setVisible(mode == "Quiz auf Zeit")
        self.show_kind()
        if mode == "Quiz auf Zeit" and not self.answer_minutes.value():
            self.answer_minutes.setValue(0.5)        # the total time is worked out from the time per answer
        self.show_total_time()
        if hasattr(self, "ladder") and not self.game:         # preview of the money ladder
            self.ladder.set_state()
            self.ladder.setVisible(ladder)
        if hasattr(self, "stage_swap") and not self.game:
            self.show_stage()

    def swap_stage(self):
        if not self.job and not self.game:               # never over a loading animation or a question
            self.show_stage(self.stairs.isHidden())

    def best_of(self, mode):
        """(profile, best points) of one game type, best first."""
        best = {}
        for r in self.saves.rows():
            if r["mode"] == mode:
                best[r["profile"]] = max(best.get(r["profile"], 0), r["points"] or 0)
        return sorted(best.items(), key=lambda item: -item[1])

    def show_stage(self, board=True, player="", mode=""):
        """The free area between two games: the leaderboard, or the demo if there are no results yet."""
        mode = mode or self.mode.currentText()
        rows = self.best_of(mode)
        board = board and bool(rows)
        if board:
            self.stairs.set_rows(t("Bestenliste") + "  ·  " + t(mode), rows, player,
                                 " €" if mode == "Wer wird Millionär" else "")
        self.stairs.setVisible(board)
        self.demo.setVisible(not board)
        self.stage_swap.start(20000)

    def muted(self, mode):
        return mode == "Wer wird Millionär" and not self.sound_box.isChecked()

    def set_sound(self, on):
        self.saves.data["sound"] = on
        self.saves.write()
        if not on and self.game and self.game["mode"] == "Wer wird Millionär":
            quiz_sound.stop()
            self.game["music"] = False

    def question_music(self):
        """The looping music of the current money stage, if the show's sounds are on."""
        g = self.game
        name = f"question_{quiz_sound.stage(g['index'])}"
        g["music"] = g["mode"] == "Wer wird Millionär" and not self.muted(g["mode"]) and quiz_sound.has(name)
        if g["music"]:
            quiz_sound.play(name, loop=True)

    def cue(self, name):
        """A joker sound; afterwards the question music comes back."""
        g = self.game
        if not g or self.muted(g["mode"]) or not quiz_sound.has(name):
            return
        quiz_sound.play(name)
        g["cue"] = ticket = g.get("cue", 0) + 1
        step = g["index"]

        def resume():
            if self.game is g and g["open"] and g["index"] == step and g["cue"] == ticket:
                self.question_music()

        QTimer.singleShot(int(quiz_sound.seconds(name) * 1000) + 100, resume)

    def quiz_seconds(self):
        return data.quiz_seconds(self.count.value(), round(self.answer_minutes.value() * 60))

    def show_total_time(self):
        minutes, seconds = divmod(self.quiz_seconds(), 60)
        self.total_time.setText(f"{minutes}:{seconds:02d} min")

    def language_info(self, target, name, stopped, tell):
        """Prompt name and locale of a language; runs in the job thread. Unknown languages are refused."""
        if name in data.TRUSTED:
            return data.LANGUAGES[name]
        key = (target["alias"], name.casefold())
        if key not in self.checked:
            tell(f"Prüfe, ob die KI {name} kann …")
            found = quiz.check_language(target["port"], target["alias"], name, stopped)
            known = data.LANGUAGES.get(name)
            self.checked[key] = found and (known or (found["name"], found["locale"]))
        if not self.checked[key]:
            raise RuntimeError(f"„{name}“ wird abgelehnt: Das Modell „{target['alias']}“ beherrscht diese "
                               "Sprache nicht sicher genug.")
        return self.checked[key]

    def remember(self, *choices):
        """Keep own languages and areas that worked, in all lists of the same kind."""
        for kind, value in choices:
            if (not value or value in data.LANGUAGES or value in data.AREAS or value in data.WORD_AREAS
                    or value.startswith((quiz_countries.PREFIX, quiz_countries.SPORT_PREFIX))):
                continue
            self.saves.keep(kind, value)
            lists = {"languages": (self.language, self.learn, self.base), "areas": (self.area,),
                     "word_areas": (self.word_area,)}[kind]
            for choice in lists:
                if choice.value() == value:
                    choice.select(value)                    # was typed: now a normal entry
                else:
                    choice.add(value)

    def idle(self):
        self.clock.stop()
        self.game = None
        self.status.setText("Wähle Sprache, Bereich und Spielart.")
        self.answer_clock.stop()
        self.time_bar.set_time(0, 0)
        self.setup.show()
        if hasattr(self, "stage_swap"):
            self.show_stage()
        self.show_board()
        self.question.clear()
        self.picture.set_picture("")
        self.estimate_row.hide()
        self.answers.show()
        self.info.clear()
        self.poll.hide()
        self.answers.show_options([])
        for joker in self.ladder.jokers:
            joker.set_used(False)
            joker.setEnabled(False)
        self.next_button.hide()
        self.quit_button.hide()
        self.ladder.setVisible(self.mode.currentText() == "Wer wird Millionär")

    # -------------------------------------------------------- question bank
    def show_stock(self):
        self.stock.setText(t(f"📚  Vorrat: {self.bank.count('Deutsch')} DE · {self.bank.count('Englisch')} EN"))

    def reset_asked(self):
        """All questions count as new again for one profile; results stay."""
        if self.job or self.game or self.round:
            self.say("Zuerst die laufende Runde beenden.", RED)
            return
        player = self.ask_player("Wessen Fragenverlauf zurücksetzen?")
        if not player:
            return
        try:
            self.bank.reset(player)
            self.show_results()
            self.show_usage()
        except sqlite3.Error as err:
            self.say(f"Zurücksetzen nicht möglich: {err}", RED)
            return
        self.say(f"Fragenverlauf von {player} zurückgesetzt.", GREEN)

    def load_english(self):
        if self.job:
            return

        def done(result):
            new, errors = result
            self.show_stock()
            note = f"{new} neue englische Fragen gespeichert. Quellen: {quiz_bank.CREDIT}, {quiz_extra.CREDIT}."
            self.say(note + "".join(f" Fehler: {e}" for e in errors), RED if errors else GREEN)

        def work(stopped, tell):
            new, errors = 0, []
            loaders = (lambda: quiz_bank.fetch_english(self.bank, 10000, stopped, tell),   # more than there is
                       lambda: quiz_extra.fetch_trivia_api(self.bank, stopped, tell))
            for load in loaders:                  # one unreachable service must not stop the other
                if stopped():
                    break
                try:
                    new += load()
                except (OSError, ValueError, KeyError, RuntimeError) as err:
                    errors.append(str(err))
            return new, errors

        self.run(work, done, "Lade englische Fragen …", failed=self.show_stock)

    def translate_bank(self):
        target = None if self.job else self.ready()
        if not target:
            return

        def done(new):
            self.show_stock()
            self.say(f"{new} Fragen übersetzt. Noch offen: {len(quiz_extra.pending(self.bank))}. "
                     "Bitte stichprobenartig prüfen.", GREEN)

        def work(stopped, tell):
            return quiz_extra.translate(self.bank, target["port"], target["alias"], stopped, tell)

        self.run(work, done, "Die KI übersetzt …", failed=self.show_stock)

    def export_bank(self):
        if self.job:
            return

        def done(result):
            self.say(f"{result[1]} Fragen exportiert nach {result[0]}", GREEN)

        self.run(lambda stopped, tell: quiz_extra.export_jsonl(self.bank), done, "Exportiere …")

    def import_questions(self):
        if self.job:
            return
        path, _ = QFileDialog.getOpenFileName(self, t("Fragen importieren"), "", t("CSV-Dateien (*.csv)"))
        if path:
            self.import_file(path)

    def import_file(self, path):
        try:
            complete, incomplete, unusable = quiz_bank.read_csv(path)
        except (OSError, ValueError, csv.Error) as err:
            self.say(f"Datei nicht lesbar: {err}", RED)
            return
        new = sum(self.bank.add(q["language"], [q], "CSV") for q in complete)
        self.show_stock()
        note = f"{new} Fragen importiert" + (f", {unusable} Zeilen ohne Frage oder Antwort" if unusable else "")
        target = self.target()
        if not incomplete or not target["ready"]:
            if incomplete:
                note += (f". {len(incomplete)} Fragen ohne drei falsche Antworten: Server starten und die Datei "
                         "noch einmal importieren.")
            self.say(note, GREEN)
            return

        def work(stopped, tell):
            added = 0
            for i, item in enumerate(incomplete):
                if stopped():
                    break
                tell(f"Die KI ergänzt falsche Antworten: {i + 1} von {len(incomplete)} …")
                try:
                    full = quiz.complete(target["port"], target["alias"], item, stopped)
                except RuntimeError:
                    continue                            # one unusable answer must not stop the import
                added += self.bank.add(full["language"], [full], "CSV, ergänzt von der KI")
            return added

        def done(added):
            self.show_stock()
            self.say(f"{note}, {added} weitere von der KI ergänzt. Falsche Antworten bitte kurz prüfen.", GREEN)

        self.run(work, done, "Die KI ergänzt falsche Antworten …", failed=self.show_stock)

    # -------------------------------------------------------- picture quizzes and own quizzes
    def show_kind(self):
        """The choice between four answers and typing the number appears where numbers are asked."""
        if not hasattr(self, "kind_field"):
            return
        area = self.area.box.currentText()
        numbers = area in ("Schätzen mit Zahl", "Zitate: Wann?") or area in self.bank.areas()
        self.kind_field.setVisible(numbers and self.mode.currentText() != "Wer wird Millionär")

    def read_quiz_folder(self):
        try:
            messages = self.watcher.scan()
        except (sqlite3.Error, OSError) as err:
            self.say(f"Quiz-Ordner nicht lesbar: {err}", RED)
            return
        for text, worked in messages:
            self.say(text, GREEN if worked else RED)
        if messages:
            for area in self.bank.areas():
                if not quiz_topics.own(area):              # those have their own tabs
                    self.area.add(area)
            self.riddles.refresh()
            self.world.refresh()
            self.show_stock()
            self.show_kind()

    def import_quiz(self):
        """Copy a JSON quiz into the watched folder and read it."""
        path, _ = QFileDialog.getOpenFileName(self, t("Quiz importieren"), "", t("Quiz-Dateien (*.json)"))
        if not path:
            return
        source = Path(path)
        try:
            quiz_content.read_json(source)                  # check before copying
            target = self.watcher.folder / source.name
            if source.resolve() != target.resolve():
                # pictures are put into the copy, so that it does not depend on the original folder
                content = json.loads(source.read_text(encoding="utf-8-sig"))
                for item in content["questions"]:
                    if item.get("image"):
                        item["image"] = quiz_content.picture(item["image"], source.parent)
                target.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        except (OSError, ValueError, RecursionError) as err:
            self.say(f"Quiz nicht übernommen: {err}", RED)
            return
        self.say(f"{source.name} liegt jetzt in {self.watcher.folder}.", GREEN)
        self.watcher.stamps.pop(source.name, None)
        self.read_quiz_folder()

    def show_flags(self):
        FlagOverview(self, t).exec()

    def start_topic(self, area, level, count, mode):
        """Start button of the tabs "Scherzfragen" and "Sprachen der Welt"; the round runs in the first tab."""
        if self.job or self.game or self.round:
            self.say("Zuerst die laufende Runde beenden.", RED)
            return
        self.mode.setCurrentText(mode)
        if quiz_catalog.parts(area):
            self.mix = area                   # several areas do not fit into the drop-down
        else:
            self.area.select(area)
        self.level.setCurrentText(level)
        self.count.setValue(count)
        self.start()
        if self.game or self.job:
            self.pages.setCurrentIndex(0)

    def start(self):
        if self.job:
            return
        mode, name = self.mode.currentText(), self.language.value()
        mix, self.mix = getattr(self, "mix", ""), ""
        area = data.MIXED if mode == "Wer wird Millionär" else mix or self.area.value()
        if not area or not name:
            self.say("Bitte Sprache und Bereich wählen oder eingeben.", RED)
            return
        if mode == "Quiz auf Zeit" and not self.answer_minutes.value():
            self.answer_minutes.setValue(0.5)
        level = self.level.currentText()
        player = self.ask_player()
        if not player:
            return
        jokers = list(quiz_jokers.DEFAULT)
        amounts, safe = data.LADDER, data.SAFE_STEPS
        if mode == "Wer wird Millionär":
            card = JokerDialog(self)
            if not self.muted(mode) and quiz_sound.has("intro"):
                quiz_sound.play("intro")
            if not card.exec():
                quiz_sound.stop()
                return
            jokers = quiz_jokers.valid(card.picked, card.special)
            amounts = card.ladder()
            safe = data.safe_steps(card.safe, amounts)
        self.jokers, self.rules = jokers, (amounts, safe)
        levels = [level] * (len(amounts) if mode == "Wer wird Millionär" else self.count.value())
        seconds = self.quiz_seconds()
        source = self.source.currentIndex()
        if quiz_topics.own(area):
            source, name = 1, "Deutsch"                      # stored German questions only, no invented riddles
        fixed = area in quiz_content.AREAS                   # picture quizzes are never written by the AI
        if fixed:
            name = "Deutsch"                                  # they exist in German only
        stored = ([] if source == 2 and not fixed
                  else self.bank.draw(name, area, level, len(levels), player, mode == "Wer wird Millionär"))
        self.idle()
        if fixed:
            if not stored:
                self.say("Keine Fragen vorhanden: die Datei quiz_inhalte.json.gz fehlt.", RED)
                return
            levels = levels[:len(stored)]
        if len(stored) == len(levels):                       # nothing to wait for, no server needed
            language = data.LANGUAGES.get(name, (name,))[0]
            self.begin(stored, mode, area, language, self.target(), seconds, player, level, name)
            return
        if source == 1 and len(stored) < len(levels):
            self.say(f"Nur {len(stored)} von {len(levels)} noch nicht gestellten Fragen im Vorrat ({name}, {level}). "
                     "Andere Auswahl treffen oder die KI ergänzen lassen.", RED)
            return
        target = self.ready()
        if not target:
            return

        def work(stopped, tell):
            language = self.language_info(target, name, stopped, tell)[0]
            questions = quiz_extra.fill(self.bank, target["port"], target["alias"], name, language, area,
                                        levels, player, mode == "Wer wird Millionär", stored, stopped, tell)
            return language, questions

        def done(result):
            self.remember(("languages", name), ("areas", "" if area == data.MIXED else area))
            self.show_stock()
            self.begin(result[1], mode, area, result[0], target, seconds, player, level, name)

        self.ladder.set_state()
        self.run(work, done, "Die KI bereitet dein Quiz vor …", loader=self.quiz_loader, total=len(levels),
                 hide=(self.setup, self.board, self.status, self.ladder, self.demo, self.stairs))

    def repeat(self):
        if self.job:
            return
        player = self.ask_player()
        if not player:
            return
        missed = self.saves.missed_of(player)
        if not missed:
            self.say(f"Keine offenen Fehler für {player}. Super!", GREEN)
            return
        questions = random.sample(missed, min(len(missed), self.count.value()))
        self.begin(questions, "Punkte-Quiz", "Wiederholung", "Deutsch", self.target(), 0, player)

    def begin(self, questions, mode, area, language, target, seconds, player, level="", bank_language="Deutsch",
              ai=None):
        self.game = {"questions": questions, "mode": mode, "area": area, "language": language, "target": target,
                     "player": player, "level": level, "bank_language": bank_language,
                     "index": 0, "right": 0, "points": 0, "streak": 0, "left": seconds, "open": True,
                     "seconds": seconds, "marks": [None] * len(questions), "started": time.monotonic(),
                     "limit": round(self.answer_minutes.value() * 60), "answer_left": 0,
                     "duel": ai is not None, "ai_answers": ai or [], "ai": [None] * len(questions),
                     "ai_right": 0,
                     "jokers": getattr(self, "jokers", list(quiz_jokers.DEFAULT)), "used": set()}
        ladder = mode == "Wer wird Millionär"
        self.game["ladder"], self.game["safe"] = getattr(self, "rules", (data.LADDER, data.SAFE_STEPS))
        self.ladder.set_rules(self.game["ladder"], self.game["safe"])
        self.ladder.pick(self.game["jokers"])
        self.ladder.setVisible(ladder)
        self.setup.hide()                                   # more room while playing
        self.demo.hide()
        self.stairs.hide()
        self.stage_swap.stop()
        for joker in self.ladder.jokers:
            joker.set_used(False)
            joker.setEnabled(ladder)
        self.quit_button.show()
        self.say("Los geht's!", GREEN)
        self.show_question()
        if mode == "Quiz auf Zeit":
            self.clock.start(1000)

    def show_status(self):
        g = self.game
        level = g["questions"][g["index"]].get("level")          # older missed questions have none
        self.status.setText(f"{g['player']}  ·  Frage {g['index'] + 1} von {len(g['questions'])}"
                            + (f"  ·  Stufe {level}" if level else "")
                            + (f"  ·  {t('Diese Frage')}: {t(g['history'])}" if g.get("history") else "")
                            + (f"  ·  Duell {g['right']}:{g['ai_right']}" if g.get("duel") else ""))
        self.show_board()

    def result_slides(self, mode, player):
        """The results of this quiz for the info display: (caption, value, note, colour, share for the bar)."""
        everyone = [r for r in self.saves.rows() if r["mode"] == mode]
        rows = [r for r in everyone if r["profile"] == player]
        if not rows:
            return [("Noch keine Ergebnisse.", "–", "", "#8A97BD", None)]
        ladder = mode == "Wer wird Millionär"
        number = lambda value: f"{int(round(value)):,}".replace(",", ".") + (" €" if ladder else "")
        day = lambda r: f"{str(r['time'])[8:10]}.{str(r['time'])[5:7]}.{str(r['time'])[:4]}"
        worth = lambda r: r["points"] or 0
        score = lambda r: t(f"{r['correct'] or 0} von {r['total'] or 0} richtig")
        best, last = max(rows, key=worth), rows[-1]
        record = max(everyone, key=worth)
        right, asked = sum(r["correct"] or 0 for r in rows), sum(r["total"] or 0 for r in rows)
        total = sum(map(worth, rows))
        top = worth(best) or 1
        most = max(rows, key=lambda r: r["correct"] or 0)
        return [("Dein Bestwert", number(worth(best)), day(best), "#F59E0B", None),
                ("Ø Gewinn" if ladder else "Ø Punkte", number(total / len(rows)), f"{len(rows)} × {t('gespielt')}",
                 "#8B5CF6", total / len(rows) / top),
                ("Letzte Runde", number(worth(last)), f"{day(last)}  ·  {score(last)}", "#22D3EE", worth(last) / top),
                ("Trefferquote", f"{100 * right / asked:.0f} %" if asked else "–",
                 t(f"{right} von {asked} richtig"), "#22C55E", right / asked if asked else 0),
                ("Gewinn gesamt" if ladder else "Punkte gesamt", number(total), f"{len(rows)} × {t('gespielt')}",
                 "#22D3EE", None),
                ("Beste Runde", str(most["correct"] or 0), t("richtige Antworten"), "#22C55E",
                 (most["correct"] or 0) / (most["total"] or 1)),
                ("Familienrekord", number(worth(record)), f"{record['profile']}  ·  {day(record)}", "#F59E0B",
                 worth(best) / (worth(record) or 1))]

    def show_board(self):
        """Score dashboard of the knowledge quiz; without a running game it shows the best values."""
        g = self.game
        mode = g["mode"] if g else self.mode.currentText()
        rows = [r for r in self.saves.rows(g["player"] if g else self.player) if r["mode"] == mode]
        best = f"{int(max(r['points'] or 0 for r in rows)):,}".replace(",", ".") if rows else "–"
        trend = [p for p in map(percent, rows) if p is not None]
        if not g:
            right, total = sum(r["correct"] or 0 for r in rows), sum(r["total"] or 0 for r in rows)
            average = f"{sum(trend) / len(trend):.0f} %" if trend else "–"
            ladder = mode == "Wer wird Millionär"                 # its points are euros and are not added up
            points = best if ladder else f"{int(sum(r['points'] or 0 for r in rows)):,}".replace(",", ".") if rows else "–"
            self.board.set_state(points, "BESTER BETRAG €" if ladder else "PUNKTE GESAMT",
                                 tiles=[("Runden", len(rows), "#22D3EE"), ("Bestwert", best, "#F59E0B"),
                                        ("Ø Ergebnis", average, "#8B5CF6"),
                                        ("Richtig", f"{right}/{total}" if total else "–", "#22C55E")],
                                 slides=self.result_slides(mode, self.player), trend=trend, ring=(right / total if total else 0,
                                                    f"{100 * right / total:.0f} %" if total else "–", "richtig"))
            return
        tiles = [("Richtig", g["right"], "#22C55E"), ("Serie", g["streak"], "#F59E0B"), ("Bestwert", best, "#8B5CF6")]
        self.board.set_state(f"{g['points']:,}".replace(",", "."), "EURO (SPIEL)" if mode == "Wer wird Millionär" else "PUNKTE", g["marks"], tiles, trend,
                             g["left"], g["seconds"] if mode == "Quiz auf Zeit" else 0,
                             slides=self.result_slides(mode, g["player"]))

    def save_result(self, mode, area, right, total, points, **values):
        try:
            self.saves.result(mode, area, right, total, points, **values)
        except (sqlite3.Error, OSError) as err:
            self.say(f"Ergebnis nicht gespeichert: {err}", RED)
        self.show_results()

    def show_question(self):
        g = self.game
        q = g["questions"][g["index"]]
        g["open"], g["shown"] = True, time.monotonic()
        before = ""
        try:
            before = data.history_text(*self.bank.history(g["player"], g["bank_language"], q["question"]))
            self.bank.seen(g["player"], g["bank_language"], q["question"])
            self.show_usage()
        except sqlite3.Error:
            pass                                             # only affects which questions come next
        g["history"] = before
        self.show_status()
        self.question.setText(q["question"])
        self.picture.set_picture(q.get("image", ""))
        self.answers.show_options(q["options"])
        g["typed"] = bool(q.get("estimate")) or (
            self.answer_kind.currentIndex() == 1 and g["mode"] != "Wer wird Millionär"
            and "number" in q.get("extra", {}))
        if g["mode"] == "Wer wird Millionär":           # no further joker helps with an estimate question
            for joker in self.ladder.jokers:
                joker.setEnabled(joker.kind not in g["used"] and not q.get("estimate"))
        self.answers.setVisible(not g["typed"])
        if g["typed"]:
            self.estimate_row.ask(q["extra"])
        else:
            self.estimate_row.hide()
        self.info.clear()
        self.poll.hide()
        self.next_button.hide()
        self.show_ladder(g["index"])
        g["cue"] = g.get("cue", 0) + 1                  # a running joker sound is over now
        self.question_music()
        g["answer_left"] = g["limit"]
        self.time_bar.set_time(g["limit"], g["limit"])
        if g["limit"]:
            self.answer_clock.start(1000)

    def show_ladder(self, current):
        results = [None if m is None else m == GREEN for m in self.game["marks"]]
        self.ladder.set_state(current, results)

    def tick(self):
        g = self.game
        if not g or not g["open"]:             # reading the explanation does not cost time
            return
        g["left"] -= 1
        self.show_status()
        if g["left"] <= 0:
            self.finish()

    def answer_tick(self):
        g = self.game
        if not g or not g["open"] or self.job:      # no time passes while a joker is thinking
            return
        g["answer_left"] -= 1
        self.time_bar.set_time(g["answer_left"], g["limit"])
        left = min(g["answer_left"], g["left"]) if g["mode"] == "Quiz auf Zeit" else g["answer_left"]
        if 0 < left <= 10 and not g.get("music") and not self.muted(g["mode"]):   # a tick would cut off the music                          # countdown of the last ten seconds
            quiz_sound.play("tick" if left % 2 == 0 else "tock")
        if g["answer_left"] <= 0:
            self.answer(-1)

    def guess(self, text, before_christ):
        """A typed number instead of one of the four answers."""
        g = self.game
        if not g or not g["open"] or self.job or not g.get("typed"):
            return
        if quiz_content.parse_number(text) is None:
            self.say("Bitte eine Zahl eingeben.", RED)
            return
        q = g["questions"][g["index"]]
        self.answer(q["correct"] if quiz_content.hit(q["extra"], text, before_christ) else -2)

    def answer(self, chosen):
        g = self.game
        if not g or not g["open"] or self.job:
            return
        g["open"] = False
        self.answer_clock.stop()
        q = g["questions"][g["index"]]
        right = chosen == q["correct"]
        self.answers.show()
        self.estimate_row.lock(True)
        self.answers.reveal(chosen, q["correct"])
        g["marks"][g["index"]] = GREEN if right else RED
        self.saves.missed({**q, "player": g["player"]}, not right)
        try:
            self.bank.answered(g["player"], g["bank_language"], q["question"], right)
        except sqlite3.Error:
            pass                                             # only the counts shown to the player
        if right:
            g["right"] += 1
            if g["mode"] == "Wer wird Millionär":
                g["points"] = g["ladder"][g["index"]]
            else:
                g["points"] += data.streak_points(time.monotonic() - g["shown"], g["streak"])
            g["streak"] += 1
        else:
            g["streak"] = 0
            if g["mode"] == "Wer wird Millionär":
                g["points"] = data.safe_points(g["right"], g["ladder"], g["safe"])
        self.show_status()
        if g["mode"] == "Wer wird Millionär":
            self.show_ladder(-1)
        if not self.muted(g["mode"]):
            if g["mode"] == "Wer wird Millionär":
                quiz_sound.play(quiz_sound.result_name(g["index"], right, g["safe"]))
            else:
                quiz_sound.play("right" if right else "wrong")
        else:
            quiz_sound.stop()
        if g["duel"]:
            g["ai"][g["index"]] = g["ai_answers"][g["index"]]
            g["ai_right"] = quiz.duel_score(g["questions"][:g["index"] + 1], g["ai_answers"],
                                            g["mode"] == "Wer wird Millionär")[0]
        verdict = "✔ Richtig!" if right else "⏰ Zeit abgelaufen!" if chosen == -1 else "✘ Leider nein."
        ai_line = ""
        if g["duel"]:
            ai_choice = g["ai"][g["index"]]
            ai_line = (f"\n🤖 Die KI: {'ABCD'[ai_choice] if ai_choice >= 0 else '–'} "
                       + ("✔" if ai_choice == q["correct"] else "✘"))
        self.info.setText(f"{t(verdict)}{ai_line}\n💡 {textsize.lines(q['explanation'])}")
        over = g["index"] + 1 >= len(g["questions"]) or (g["mode"] == "Wer wird Millionär" and not right)
        g["over"] = over
        for widget in self.ladder.jokers:
            widget.setEnabled(False)
        self.quit_button.hide()
        self.auto.hold = self.info
        self.auto.start(auto_next.RIGHT if right else auto_next.WRONG, "Ergebnis  ▶" if over else "Weiter  ▶")

    def next_question(self):
        g = self.game
        if not g or g["open"] or self.job:
            return
        self.auto.cancel()
        if g["over"]:
            self.finish()
            return
        g["index"] += 1
        self.quit_button.show()
        if g["mode"] == "Wer wird Millionär":
            for joker in self.ladder.jokers:
                joker.setEnabled(joker.kind not in g["used"])
        self.show_question()

    def half(self):
        g = self.game
        q = g["questions"][g["index"]]
        wrong = [i for i in range(4) if i != q["correct"]]
        for i in random.sample(wrong, 2):
            self.answers.take_away(i)
        self.use_joker("half")
        self.cue("half")

    def use_joker(self, kind):
        self.game["used"].add(kind)
        for joker in self.ladder.jokers:
            if joker.kind == kind:
                joker.set_used(True)
                joker.setEnabled(False)

    def open_answers(self):
        return [i for i, b in enumerate(self.answers.buttons) if b.isEnabled()]

    def ask_audience(self, kind):
        g = self.game
        if not g or not g["open"] or self.job:
            return
        shares = quiz_jokers.audience(g["questions"][g["index"]], self.open_answers(), g["index"])
        self.use_joker(kind)
        self.cue("audience")
        self.poll.show_shares(shares)
        self.say("Auch das Publikum kann sich irren.")

    def swap_question(self):
        g = self.game
        if not g or not g["open"] or self.job:
            return
        try:
            new = quiz_jokers.swap(self.bank, g["bank_language"], g["player"], g["questions"], g["index"])
        except sqlite3.Error as err:
            self.say(f"Joker nicht möglich: {err}", RED)
            return
        if not new:
            self.say("Keine Ersatzfrage vorhanden.", RED)
            return
        g["questions"][g["index"]] = new
        self.use_joker("swap")
        self.show_question()

    def ask_estimate(self):
        g = self.game
        if not g or not g["open"] or self.job:
            return
        try:
            new = quiz_jokers.estimate(self.bank, g["bank_language"], g["player"], g["questions"], g["index"],
                                       g["ladder"][g["index"]])
        except sqlite3.Error as err:
            self.say(f"Joker nicht möglich: {err}", RED)
            return
        if not new:
            self.say("Schätzfragen gibt es nur auf Deutsch." if g["bank_language"] != "Deutsch"
                     else "Keine Ersatzfrage vorhanden.", RED)
            return
        g["questions"][g["index"]] = new
        self.use_joker("estimate")
        self.show_question()

    def ask_hint(self):
        g = self.game
        if not g or not g["open"] or self.job:
            return
        target = self.target()
        port = target["port"] if target.get("ready") else None
        q, step, open_options = g["questions"][g["index"]], g["index"], self.open_answers()

        def work(stopped, tell):
            return quiz_jokers.hint(port, target.get("alias"), q, open_options, g["language"], stopped)

        def done(text):
            if self.game is g and g["index"] == step and g["open"]:
                self.use_joker("hint")
                self.info.setText(text)
                self.say("")

        self.cue("phone")                               # the hint is our telephone joker
        self.run(work, done, "Der Hinweis wird gesucht …")

    def finish(self, quit=False):
        g = self.game
        if not g or (quit and self.job):
            return
        if g["open"]:                          # ended during a question: the music must not go on
            quiz_sound.stop()
        if (quit and g["mode"] == "Wer wird Millionär" and g["points"] > 0
                and not self.muted(g["mode"]) and quiz_sound.has("win")):
            quiz_sound.play("win")
        self.auto.cancel()
        self.clock.stop()
        self.answer_clock.stop()
        asked = g["index"] + (0 if g["open"] else 1)
        if not asked:                                       # nothing answered: nothing to save or praise
            self.idle()
            self.status.setText("Keine Frage beantwortet, nichts gespeichert.")
            return
        area = "Spezialedition 1,5 Mio" if len(g["ladder"]) > len(data.LADDER) else quiz_catalog.title(g["area"])
        self.save_result(g["mode"], area, g["right"], asked, g["points"],
                         seconds=round(time.monotonic() - g["started"]), model=g["target"].get("alias", ""),
                         player=g["player"], level=g["level"])
        self.show_board()                                   # best value includes this round
        final = dict(self.board.state)
        text = f"{g['right']} von {asked} richtig  ·  {g['points']:,} Punkte".replace(",", ".")
        if g["duel"]:
            ai_right, ai_points = quiz.duel_score(g["questions"][:asked], g["ai_answers"],
                                                  g["mode"] == "Wer wird Millionär")
            mine, theirs = (g["points"], ai_points) if g["mode"] == "Wer wird Millionär" else (g["right"], ai_right)
            verdict = "du liegst vorn 🎉" if mine > theirs else "die KI liegt vorn 🤖" if mine < theirs else "unentschieden 🤝"
            text += f"  ·  Duell gegen KI: {mine} : {theirs} — {verdict}"
        praise = "Fantastisch!" if asked and g["right"] / asked >= 0.8 else "Gut gemacht, weiter so!"
        results = list(self.ladder.results)
        used = [joker.used for joker in self.ladder.jokers]
        self.idle()
        self.show_stage(player=g["player"], mode=g["mode"])
        self.ladder.set_state(-1, results)
        for joker, was_used in zip(self.ladder.jokers, used):
            joker.set_used(was_used)
        self.board.set_state(**{**final, "trend": self.board.state["trend"]})      # keep the final score visible
        self.status.setText(f"🏁 {praise}  {g['player']}: {text}")
        self.show_score(g["mode"], g["player"], g["right"], asked, g["points"], self.start,
                        knowledge=True)

    # -------------------------------------------------------- language quiz
    def language_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.word_setup = MenuArea()
        self.learn, self.base = self.language_choice(), self.language_choice()
        self.learn.select("Englisch")
        self.word_area = Choice(data.WORD_AREAS, data.CUSTOM_AREA, "z. B. Beim Arzt, Im Restaurant",
                                self.saves.own("word_areas"))
        self.kind, self.exercise = Combo(), Combo()
        self.kind.addItems(["Wörter", "Sätze"])
        self.exercise.addItems(["Hören und Bedeutung wählen", "Hören und aufschreiben", "Übersetzen"])
        self.word_count = Stepper(4, 30, 10)
        self.word_level = Combo()
        self.word_level.addItems(data.LEVELS)
        self.word_level.setCurrentIndex(1)
        self.word_minutes = self.limit_input()
        self.word_source = Combo()
        self.word_source.addItems(list(SOURCES))
        self.business_shown = False          # the area list shows the Business English fields
        self.refresh_sources()
        self.word_source.currentTextChanged.connect(self.source_changed)
        self.word_button = self.button("▶  Sprachquiz starten", self.start_words)
        self.word_button.setObjectName("primary")
        self.word_stop = self.button("Abbrechen", self.stop, False)
        for choice in (self.learn, self.base, self.word_area):
            choice.box.setMinimumWidth(150)
        for widget, width in ((field("Ich lerne", self.learn), 180), (field("Ich spreche", self.base), 180),
                              (field("Bereich", self.word_area), 220), (field("Wörter oder Sätze", self.kind), 160),
                              (field("Übung", self.exercise), 260), (field("Stufe", self.word_level), 160),
                              (field("Anzahl", self.word_count), 160),
                              (field("Zeit pro Antwort", self.word_minutes), 190),
                              (field("Wörter aus", self.word_source), 230)):
            self.word_setup.add(widget, width)
        self.word_import = self.button("📥  Vokabeln importieren", self.import_words)
        self.word_setup.add(field(" ", group(self.word_button, self.word_stop)))
        self.word_setup.add(field(" ", self.word_import), right=True)
        layout.addWidget(self.word_setup)
        self.word_loader = self.loader(layout)
        self.word_board = ScoreBoard()
        self.word_board.words = t
        layout.addWidget(self.word_board)
        self.word_demo = IdleShow(WORDS)
        layout.addWidget(self.word_demo, 1)
        self.word_status = label(16, "#8a97bd", bold=True)
        self.prompt = label(30, bold=True, plain=True)
        layout.addWidget(self.word_status)
        self.word_time = TimeBar()
        layout.addWidget(self.word_time)
        textsize.follow(self.prompt, 28, "color:#e8edfb;font-weight:700")
        layout.addWidget(self.prompt)
        line = QHBoxLayout()
        self.listen = self.button("🔊  Anhören", self.speak)
        self.slow = QCheckBox("langsam")
        line.addWidget(self.listen)
        line.addWidget(self.slow)
        line.addStretch()
        layout.addLayout(line)
        self.choices = Answers(self.choose_word)
        layout.addWidget(self.choices)
        self.typed = QLineEdit()
        self.typed.setPlaceholderText("Deine Antwort, dann Enter")
        self.typed.returnPressed.connect(self.check_typed)
        layout.addWidget(self.typed)
        self.word_info = label(17, "#c7d2fe", plain=True)
        textsize.follow(self.word_info, 18, "color:#c7d2fe", column=880)
        layout.addWidget(self.word_info)
        line = QHBoxLayout()
        self.word_next = QPushButton("Weiter  ▶")
        self.word_auto = auto_next.AutoNext(self.word_next, self.next_word, words=t)
        self.word_quit = self.button("Beenden", self.end_words)
        line.addWidget(self.word_next)
        line.addStretch()
        line.addWidget(self.word_quit)
        layout.addLayout(line)
        layout.addStretch()
        for widget in (self.word_board, self.listen, self.slow, self.choices, self.typed, self.word_next,
                       self.word_quit):
            widget.hide()
        return page

    def voice_ready(self, locale):
        """Select a voice for the language; False when the computer has none."""
        if not self.speech:
            return False
        wanted = QLocale(locale)
        for candidate in self.speech.availableLocales():
            if candidate.language() == wanted.language():
                self.speech.setLocale(candidate)
                return True
        return False

    def speak(self):
        r = self.round
        if r and r["voice"]:
            self.speech.setRate(-0.4 if self.slow.isChecked() else 0.0)
            self.speech.say(r["items"][r["index"]]["term"])

    def refresh_sources(self):
        """The fixed word stock and the CSV lists of the folder "Vokabeln" follow the three sources."""
        wanted = list(SOURCES) + quiz_vocab.sources(self.folder)
        if [self.word_source.itemText(i) for i in range(self.word_source.count())] == [t(n) for n in wanted]:
            return
        chosen = self.word_source.currentText()
        self.word_source.clear()
        self.word_source.addItems(wanted)
        if chosen in wanted:
            self.word_source.setCurrentText(chosen)

    def import_words(self):
        if self.job or self.round:
            return
        path, _ = QFileDialog.getOpenFileName(self, t("Vokabeln importieren"), "", t("Vokabellisten (*.csv *.txt)"))
        if path:
            self.import_word_file(path)

    def import_word_file(self, path):
        try:
            source, count, languages = quiz_vocab.import_list(self.folder, path)
        except (OSError, ValueError, csv.Error) as err:
            self.say(f"Datei nicht lesbar: {err}", RED)
            return
        self.refresh_sources()
        self.word_source.setCurrentText(source)
        if not {self.learn.value(), self.base.value()} <= set(languages) or self.learn.value() == self.base.value():
            base = "Deutsch" if "Deutsch" in languages else languages[0]
            self.base.select(base)
            self.learn.select(next(name for name in languages if name != base))
        self.say(f"{count} Vokabeln aus „{Path(path).name}“ importiert ({', '.join(languages)}).", GREEN)

    def source_changed(self, _text):
        """Fixed lists have their own words: only Business English has areas and sentences, own lists no stages."""
        fixed = self.word_source.currentIndex() >= len(SOURCES)
        business = self.word_source.currentText() == quiz_vocab.BUSINESS
        self.show_business(business)
        self.word_area.setEnabled(business or not fixed)
        self.kind.setEnabled(business or not fixed)
        self.word_level.setEnabled(not self.word_source.currentText().startswith(quiz_vocab.PREFIX))

    def show_business(self, business):
        """Swap the area list between the usual topics and the Business English fields."""
        if business == self.business_shown:
            return
        box = self.word_area.box
        if business:
            try:
                areas = quiz_vocab.business_areas(self.folder)
            except (OSError, ValueError, KeyError) as err:
                self.say(f"Wortliste nicht lesbar: {err}", RED)
                return
            self.usual_areas = [box.itemData(i) for i in range(box.count())], box.currentText()
            box.clear()
            box.addItems(areas)
            if {self.learn.value(), self.base.value()} != {"Deutsch", "Englisch"}:
                self.learn.select("Englisch")
                self.base.select("Deutsch")
        else:
            items, chosen = self.usual_areas
            box.clear()
            box.addItems(items)
            box.setCurrentText(chosen)
        self.business_shown = business

    def start_fixed(self, source, name, base_name, count, level, player, area, kind):
        """(group, locale, items, area) from the word stock or a CSV list, or None with a message."""
        try:
            found = quiz_vocab.pairs(self.folder, source, name, base_name, level, area, kind)
        except (OSError, ValueError, KeyError) as err:
            self.say(f"Wortliste nicht lesbar: {err}", RED)
            return None
        business = source == quiz_vocab.BUSINESS
        if len(found) < 4 and business:
            self.say("Business English gibt es nur für Deutsch und Englisch.", RED)
            return None
        if len(found) < 4:
            self.say(f"„{source}“ hat für {name} / {base_name} weniger als 4 Wörter. Der Schulwortschatz kennt "
                     "Deutsch, Englisch, Französisch und Mandarin.", RED)
            return None
        label_ = f"Business: {area}" if business else source
        group = (name, base_name, label_, kind if business else "Wörter", level)
        items = quiz_vocab.pick(found, count, self.bank.times(player, "word", group))
        self.bank.put("word", group, items, "term")
        return group, items[0]["locale"], items, label_

    def start_words(self):
        if self.job:
            return
        self.refresh_sources()
        area, name, base_name = self.word_area.value(), self.learn.value(), self.base.value()
        source = self.word_source.currentText()
        fixed = self.word_source.currentIndex() >= len(SOURCES)
        field_name = area                                    # the Business English field, if that source is on
        if fixed:
            area = source
        if not area or not name or not base_name or name.casefold() == base_name.casefold():
            self.say("Bitte zwei verschiedene Sprachen und einen Bereich wählen oder eingeben.", RED)
            return
        kind, count, exercise = self.kind.currentText(), self.word_count.value(), self.exercise.currentIndex()
        source = self.word_source.currentIndex()
        limit = round(self.word_minutes.value() * 60)
        level = self.word_level.currentText()
        player = self.ask_player()
        if not player:
            return

        group = (name, base_name, area, kind, level)
        chosen = None
        if fixed:
            chosen = self.start_fixed(self.word_source.currentText(), name, base_name, count, level, player,
                                      field_name, kind)
            if not chosen:
                return
            group, area = chosen[0], chosen[3]
        stored = [] if fixed or source == 2 else self.bank.take("word", group, count, player)

        def work(stopped, tell):
            learn, locale = self.language_info(target, name, stopped, tell)
            base = self.language_info(target, base_name, stopped, tell)[0]
            tell("Die KI stellt die Wörter zusammen …")
            fresh = quiz.vocabulary(target["port"], target["alias"], area, learn, base, kind, count - len(stored),
                                    stopped, level, avoid=[i["term"] for i in stored])
            terms, meanings = {i["term"] for i in stored}, {i["meaning"] for i in stored}
            fresh = [dict(i, locale=locale) for i in fresh
                     if i["term"] not in terms and i["meaning"] not in meanings]
            self.bank.put("word", group, fresh, "term")
            return locale, stored + fresh

        def done(result):
            locale, items = result
            self.remember(("languages", name), ("languages", base_name),
                          *([] if fixed else [("word_areas", area)]))
            voice = self.voice_ready(locale)
            self.round = {"group": group, "items": items, "index": 0, "right": 0, "exercise": exercise, "voice": voice,
                          "area": f"{area} ({name})", "level": level, "player": player, "marks": [None] * len(items), "streak": 0,
                          "model": target.get("alias", ""), "started": time.monotonic(), "limit": limit}
            if voice:
                self.say("Gut zuhören!", GREEN)
            else:
                self.say(f"Keine Stimme für {name} gefunden, der Text wird angezeigt. Windows: Einstellungen → "
                         "Zeit und Sprache → Sprache, die Sprache mit Sprachausgabe hinzufügen.", RED)
            self.word_setup.hide()
            self.word_demo.hide()
            self.word_board.show()
            self.word_quit.show()
            self.show_word()

        if fixed:                                            # fixed lists need no server
            target = self.target()
            done((chosen[1], chosen[2]))
            return
        if len(stored) == count:                             # nothing to wait for, no server needed
            target = self.target()
            done((stored[0]["locale"], stored))
            return
        if source == 1:
            self.say(f"Nur {len(stored)} von {count} passenden Einträgen im Vorrat. Andere Auswahl treffen "
                     "oder die KI ergänzen lassen.", RED)
            return
        target = self.ready()
        if not target:
            return
        self.run(work, done, "Die KI bereitet dein Sprachquiz vor …", loader=self.word_loader,
                 hide=(self.word_setup, self.word_status, self.word_demo))

    def show_word_board(self):
        r = self.round
        rows = [x for x in self.saves.rows(r["player"]) if x["mode"] == "Sprachquiz"]
        trend = [p for p in map(percent, rows) if p is not None]
        tiles = [("Richtig", r["right"], "#22C55E"), ("Serie", r["streak"], "#F59E0B"),
                 ("Bestwert", f"{max(trend):.0f} %" if trend else "–", "#8B5CF6")]
        self.word_board.set_state(r["right"] * 100, "PUNKTE", r["marks"], tiles, trend)

    def show_word(self):
        r = self.round
        item, exercise = r["items"][r["index"]], r["exercise"]
        r["open"] = True
        self.bank.mark(r["player"], "word", r["group"], item["term"])
        self.word_status.setText(f"{r['player']}  ·  {r['index'] + 1} von {len(r['items'])}  ·  Stufe {r['level']}")
        self.show_word_board()
        listening = exercise in (0, 1)
        if exercise == 2:
            self.prompt.setText(item["meaning"])
        else:                                   # heard exercises hide the text while a voice can say it
            self.prompt.setText(t("👂 Hör gut zu …") if r["voice"] else self.spelled(item))
        self.listen.setVisible(listening and r["voice"])
        self.slow.setVisible(listening and r["voice"])
        self.choices.setVisible(exercise == 0)
        self.typed.setVisible(exercise != 0)
        self.typed.clear()
        self.typed.setEnabled(True)
        self.word_info.clear()
        self.word_next.hide()
        if exercise == 0:
            others = [i["meaning"] for i in r["items"] if i is not item]
            wrong = random.sample(others, min(3, len(others)))
            if r["group"][2].startswith("Business: "):    # other fields would give the answer away
                wrong = quiz_vocab.business_distractors(self.folder, item["meaning"]) or wrong
            r["options"] = wrong + [item["meaning"]]
            random.shuffle(r["options"])
            self.choices.show_options(r["options"])
        else:
            self.typed.setFocus()
        if listening:
            self.speak()
        r["answer_left"] = r["limit"]
        self.word_time.set_time(r["limit"], r["limit"])
        if r["limit"]:
            self.word_clock.start(1000)

    def word_tick(self):
        r = self.round
        if not r or not r["open"]:
            return
        r["answer_left"] -= 1
        self.word_time.set_time(r["answer_left"], r["limit"])
        if r["answer_left"] > 0:
            return
        if r["exercise"] == 0:
            self.choices.reveal(-1, r["options"].index(r["items"][r["index"]]["meaning"]))
        else:
            self.typed.setEnabled(False)
        self.solve(False, timeout=True)

    def choose_word(self, chosen):
        r = self.round
        if r and r["open"]:
            item = r["items"][r["index"]]
            correct = r["options"].index(item["meaning"])
            self.choices.reveal(chosen, correct)
            self.solve(chosen == correct)

    def check_typed(self):
        r = self.round
        if r and r["open"] and self.typed.text().strip():
            self.typed.setEnabled(False)
            result = quiz.check_answer(self.typed.text(), r["items"][r["index"]])
            self.solve(bool(result), result == "close")

    @staticmethod
    def spelled(item):
        """The word, with its Latin transcription for other scripts."""
        return item["term"] + (f"  ({item['reading']})" if item.get("reading") else "")

    def solve(self, right, close=False, timeout=False):
        r = self.round
        self.word_clock.stop()
        item = r["items"][r["index"]]
        r["open"] = False
        r["right"] += right
        r["streak"] = r["streak"] + 1 if right else 0
        r["marks"][r["index"]] = GREEN if right else RED
        self.show_word_board()
        verdict = t("✔ Richtig!" if right else "⏰ Zeit abgelaufen!" if timeout else "✘ Noch nicht ganz.")
        if close:
            verdict += t(" Achte auf die genaue Schreibweise (Akzente, Sonderzeichen, Schriftzeichen).")
        if not right and not timeout and r["exercise"] == 2:
            verdict += t(" (Andere Übersetzungen können auch stimmen.)")
        self.word_info.setText(f"{verdict}\n{self.spelled(item)}  =  {item['meaning']}")
        self.prompt.setText(self.spelled(item))
        self.listen.setVisible(r["voice"])
        self.word_auto.hold = self.word_info
        self.word_auto.start(auto_next.RIGHT if right else auto_next.WRONG,
                             "Ergebnis  ▶" if r["index"] + 1 >= len(r["items"]) else "Weiter  ▶")

    def next_word(self):
        r = self.round
        if not r or r["open"]:
            return
        self.word_auto.cancel()
        if r["index"] + 1 < len(r["items"]):
            r["index"] += 1
            self.show_word()
            return
        self.end_words()

    def end_words(self):
        """Save what was answered and show the setup again."""
        r = self.round
        if not r or self.job:
            return
        self.word_auto.cancel()
        asked = sum(mark is not None for mark in r["marks"])
        if asked:
            self.save_result("Sprachquiz", r["area"], r["right"], asked, r["right"] * 100,
                             seconds=round(time.monotonic() - r["started"]), model=r["model"],
                             player=r["player"], level=r["level"])
        self.round = None
        if asked:
            self.show_score("Sprachquiz", r["player"], r["right"], asked, r["right"] * 100, self.start_words)
        self.word_clock.stop()
        self.word_time.set_time(0, 0)
        for widget in (self.listen, self.slow, self.choices, self.typed, self.word_next, self.word_quit):
            widget.hide()
        self.word_setup.show()
        self.word_demo.show()
        self.prompt.clear()
        self.word_info.clear()
        self.word_status.setText(f"🏁 {r['player']}: {r['right']} von {asked} richtig!  ·  Stufe {r['level']}" if asked else
                                 "Keine Frage beantwortet, nichts gespeichert.")

    # -------------------------------------------------------- results
    def results_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        filters = MenuArea()
        self.who, self.which = Combo(), Combo()
        self.who.addItems([EVERY])
        self.which.addItems([EVERY, *MODES, "Sprachquiz"])
        for caption, box in (("Spieler", self.who), ("Spielart", self.which)):
            box.currentTextChanged.connect(lambda _: self.show_results())
            filters.add(field(caption, box), 200)
        layout.addWidget(filters)
        self.best = label(17, bold=True)
        layout.addWidget(self.best)
        self.totals = table(["Spieler", "Millionär-Runden", "Bester Gewinn", "Gewinn gesamt", "Ø Gewinn",
                             "Fragen verbraucht", "Fragen frei"])       # all players
        self.totals.setMinimumHeight(190)
        layout.addWidget(self.totals)
        self.chart = TrendChart()
        self.chart.words = t
        layout.addWidget(self.chart)
        export = self.button("Als CSV exportieren", self.export)
        layout.addWidget(export, 0, Qt.AlignRight)
        self.results_table = table(["Zeit", "Spieler", "Spielart", "Stufe", "Bereich", "Richtig", "Punkte / Gewinn"])
        layout.addWidget(self.results_table, 1)
        return page

    def filtered_rows(self):
        who, which = self.who.currentText(), self.which.currentText()
        return [r for r in self.saves.rows(None if who == EVERY else who) if which in (EVERY, r["mode"])]

    def export(self):
        who = self.who.currentText()
        try:
            path = self.saves.db.export_csv(f"quiz_{who}", self.filtered_rows())
        except OSError as err:
            self.say(f"Export nicht möglich (Datei noch in Excel geöffnet?): {err}", RED)
            return
        self.say(f"Exportiert: {path}", GREEN)

    def show_results(self):
        self.show_totals()
        for name in self.saves.players():
            if self.who.findText(name) < 0:
                self.who.addItem(name)
        rows = self.filtered_rows()
        self.chart.set_rows([(german(r["time"])[:10], percent(r)) for r in rows])
        self.results_table.setRowCount(0)
        for r in reversed(rows):                                        # newest first
            add_row(self.results_table, [german(r["time"]), r["profile"], t(r["mode"]), t(r["level"] or ""), t(r["area"]),
                                         f"{r['correct']} / {r['total']}", amount(r["mode"], r["points"])])
        best = []
        for mode in MODES:
            found = [r for r in rows if r["mode"] == mode]
            if found:
                top = max(found, key=lambda r: r["points"] or 0)
                best.append(f"{t(mode)}: {amount(mode, top['points'])} ({top['profile']})")
        self.best.setText(t("Bestwert") + " 🏆   " + "   ·   ".join(best) if best else "Hier erscheinen die Ergebnisse.")

    def show_totals(self):
        """One line per player: winnings of the million quiz and used questions."""
        try:
            total, _, players = self.bank.usage()
        except sqlite3.Error:
            return
        used = dict(players)
        won = {p["player"]: p for p in quiz_stats.overview(self.saves.rows())["players"]}
        number = lambda n: f"{n:,}".replace(",", ".")
        self.totals.setRowCount(0)
        for name in sorted({*used, *won}, key=lambda n: (-won.get(n, {}).get("euros_total", 0), n)):
            mine = won.get(name, {})
            add_row(self.totals, [name, str(mine.get("euros_rounds", 0)),
                                  *(number(mine.get(k, 0)) + " €" for k in ("euros", "euros_total", "euros_average")),
                                  number(used.get(name, 0)), number(total - used.get(name, 0))])

    def toggle_full_screen(self):
        """F11: without title bar and task bar, and back."""
        self.showMaximized() if self.isFullScreen() else self.showFullScreen()

    def closeEvent(self, event):
        """Closing during a round first saves the score and shows it; the next close shuts the window."""
        running = self.game or self.round
        if running:
            if self.job:
                self.job.stopping = True
            if self.game:
                self.finish()
            else:
                self.end_words()
            if not self.closing and not (self.game or self.round):
                score = getattr(self, "score_card", None)
                if score and score.isVisible():
                    event.ignore()
                    return
        super().closeEvent(event)

    def shutdown(self):
        self.closing = True
        if self.game:
            self.finish()
        elif self.round:
            self.end_words()
        self.clock.stop()
        self.tablet.stop()
        if self.speech:
            self.speech.stop()
        if self.job:
            job = self.job
            job.blockSignals(True)
            job.stopping = True
            if not job.wait(5000):
                job.terminate()
                job.wait(1000)
        self.close()


class QuizCard(QWidget):
    """Body of the "Quiz Laura" entry in the section list of the main window."""

    def __init__(self, target, folder):
        super().__init__()
        self.args = (target, folder)
        self.window_ = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        button = QPushButton("🎲  Quiz öffnen")
        button.clicked.connect(self.open)
        layout.addWidget(button)

    def open(self):
        if not self.window_:
            self.window_ = QuizWindow(*self.args)
        window = self.window_
        window.refresh_head()
        if not window.isVisible():
            screen = self.choose_screen()
            if not screen:
                return
            window.setGeometry(screen.availableGeometry())      # moves it there before maximising
            window.showMaximized()
        elif window.isMinimized():
            window.showMaximized()
        window.raise_()
        window.activateWindow()

    def choose_screen(self):
        """The only monitor, or the one picked on the card; None when the card is closed."""
        screens, primary = QGuiApplication.screens(), QGuiApplication.primaryScreen()
        if len(screens) < 2:
            return primary
        card = ScreenDialog(QUIZ_STYLE, screens, primary)
        return card.screen if card.exec() else None

    def shutdown(self):
        if self.window_:
            self.window_.shutdown()
