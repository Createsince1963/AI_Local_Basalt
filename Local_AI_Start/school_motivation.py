"""Motivation parts of the school window: XP and rank, day streak, daily goal, praise and confetti.

All numbers come from the saved results, nothing is invented.
"""
import random
from datetime import date, timedelta

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from score_panel import AMBER, CYAN, EDGE, GREEN, INK, MUTED, TRACK, VIOLET, card
from splash import draw_text

DAILY_GOAL = 10                       # questions per day
XP_PER_POINT = 10
RANKS = ((0, "Starter"), (100, "Entdecker"), (300, "Checker"), (700, "Profi"), (1500, "Mastermind"),
         (3000, "AI-Legende"))
PRAISE = ("Stark! Genau richtig. 💪", "Boom, sitzt! 🎯", "Du hast es drauf! ⚡", "Sauber gelöst! 🚀",
          "Richtig! Dein Gehirn läuft warm. 🔥")
COMFORT = ("Knapp daneben. Genau daraus lernst du am meisten.", "Noch nicht. Schau kurz rein, dann sitzt es. 💡",
           "Kein Stress, die nächste holst du dir. 💪", "Fehler sind Level-Training. Weiter geht's!")
COLOURS = (CYAN, VIOLET, GREEN, AMBER, "#F472B6")


def cheer(right, streak):
    text = random.choice(PRAISE if right else COMFORT)
    return f"{text}   {streak} richtige in Folge!" if right and streak >= 3 else text


def stats(sessions, today=None):
    """XP, level, rank, progress to the next rank, day streak and today's questions of one profile."""
    today = today or date.today()
    xp = round(XP_PER_POINT * sum(r["points"] or 0 for r in sessions))
    level = max(i for i, (need, _) in enumerate(RANKS) if xp >= need)
    low, rank = RANKS[level]
    high = RANKS[level + 1][0] if level + 1 < len(RANKS) else None
    days = {r["time"][:10] for r in sessions}
    day = today if today.isoformat() in days else today - timedelta(days=1)      # today is not over yet
    streak = 0
    while day.isoformat() in days:
        streak, day = streak + 1, day - timedelta(days=1)
    done = sum(r["total"] or 0 for r in sessions if r["time"][:10] == today.isoformat())
    return {"xp": xp, "level": level + 1, "rank": rank, "next": high,
            "share": 1.0 if high is None else (xp - low) / (high - low), "streak": streak, "today": done}


class HeroBar(QWidget):
    """Rank with XP bar on the left, streak, daily goal and working time as tiles."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(92)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.name, self.data, self.active = "", stats([]), "0 min"

    def set_stats(self, name, data):
        self.name, self.data = name, data
        self.update()

    def set_active(self, text):
        self.active = text
        self.update()

    def paintEvent(self, _event):
        d = self.data
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        card(p, QRectF(self.rect()))
        left = Qt.AlignLeft | Qt.AlignVCenter
        ring = QRectF(18, 14, 64, 64)
        p.setPen(QPen(QColor(TRACK), 7))
        p.drawEllipse(ring)
        p.setPen(QPen(QColor(CYAN), 7, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(ring, 90 * 16, -int(360 * 16 * max(0.02, min(1.0, d["share"]))))
        draw_text(p, ring, str(d["level"]), 26, QColor(INK))

        width = max(200, self.width() - 100 - 3 * 150 - 20)
        draw_text(p, QRectF(100, 12, width, 30), f"{self.name or 'Du'}  ·  {d['rank']}", 21, QColor(INK), 0, left)
        bar = QRectF(100, 50, width - 20, 10)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(TRACK))
        p.drawRoundedRect(bar, 5, 5)
        p.setBrush(QColor(VIOLET))
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), max(10.0, bar.width() * d["share"]), 10), 5, 5)
        goal = f"{d['xp']} XP" + (f"  ·  noch {d['next'] - d['xp']} XP bis zum nächsten Rang" if d["next"] else
                                  "  ·  höchster Rang")
        draw_text(p, QRectF(100, 64, width, 20), goal, 12, QColor(MUTED), 0, left)

        reached = d["today"] >= DAILY_GOAL
        tiles = (("🔥 Tage in Folge", str(d["streak"]), AMBER),
                 ("🎯 Tagesziel" + (" geschafft" if reached else ""), f"{d['today']}/{DAILY_GOAL}",
                  GREEN if reached else CYAN),
                 ("⏱ Heute aktiv", self.active, VIOLET))
        x = self.width() - 3 * 150 - 8
        for label, value, tone in tiles:
            tile = QRectF(x, 12, 140, 68)
            p.setPen(QPen(QColor(EDGE), 1))
            p.setBrush(QColor("#111C36"))
            p.drawRoundedRect(tile, 10, 10)
            p.fillRect(QRectF(x + 14, 12, 112, 3), QColor(tone))
            draw_text(p, QRectF(x, 22, 140, 20), label, 12, QColor(MUTED))
            draw_text(p, QRectF(x, 44, 140, 30), value, 22, QColor(INK))
            x += 150


class Confetti(QWidget):
    """Short rain of confetti over the whole window; clicks pass through."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.pieces, self.clock = [], QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)
        self.hide()

    def burst(self, amount=90):
        self.setGeometry(self.parentWidget().rect())
        self.pieces = [(random.random(), random.uniform(-0.35, 0), random.uniform(0.45, 1.0),
                        random.uniform(-40, 40), random.choice(COLOURS)) for _ in range(amount)]
        self.clock.start()
        self.show()
        self.raise_()
        self.timer.start(30)

    def step(self):
        if self.clock.elapsed() > 1800:
            self.timer.stop()
            self.hide()
        self.update()

    def paintEvent(self, _event):
        seconds = self.clock.elapsed() / 1000
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(max(0.0, min(1.0, (1.8 - seconds) / 0.6)))
        p.setPen(Qt.NoPen)
        for x, start, speed, drift, colour in self.pieces:
            point = QPointF(x * self.width() + drift * seconds, (start + speed * seconds) * self.height())
            p.setBrush(QColor(colour))
            p.drawRoundedRect(QRectF(point.x(), point.y(), 8, 12), 2, 2)
