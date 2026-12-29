"""Looping demo round shown while no quiz is running: a question, four answers, a pick and the solution."""
import math

from PySide6.QtCore import QElapsedTimer, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from quiz_board import AMBER, CYAN, EDGES, FILLS, INK, LINE, hexagon
from quiz_lang import language

ROUND = 7.0                 # seconds per demo question
KNOWLEDGE = (("Which planet is closest to the sun?", ("Venus", "Mercury", "Mars", "Earth"), 1),
             ("How many continents are there?", ("Five", "Six", "Seven", "Eight"), 2),
             ("What is the capital of Australia?", ("Canberra", "Sydney", "Melbourne", "Perth"), 0),
             ("What is 7 × 8?", ("54", "64", "48", "56"), 3))
KNOWLEDGE_DE = (("Welcher Planet ist der Sonne am nächsten?", ("Venus", "Merkur", "Mars", "Erde"), 1),
                ("Wie viele Kontinente gibt es?", ("Fünf", "Sechs", "Sieben", "Acht"), 2),
                ("Was ist die Hauptstadt von Australien?", ("Canberra", "Sydney", "Melbourne", "Perth"), 0),
                ("Was ist 7 × 8?", ("54", "64", "48", "56"), 3))
WORDS = (("the apple  =  ?", ("die Birne", "der Apfel", "die Traube", "die Kirsche"), 1),
         ("der Schlüssel  =  ?", ("the lock", "the door", "the key", "the window"), 2),
         ("la maison  =  ?", ("das Haus", "die Maus", "der Garten", "die Straße"), 0),
         ("thank you  =  ?", ("bitte", "hallo", "tschüss", "danke"), 3))


def ease(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


class IdleShow(QWidget):
    def __init__(self, rounds=KNOWLEDGE):
        super().__init__()
        self.rounds = rounds
        self.setMinimumHeight(280)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)

    def showEvent(self, event):            # the loop only costs time while it can be seen
        self.timer.start(33)
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, _event):
        now = self.clock.elapsed() / 1000
        number, t = int(now // ROUND), now % ROUND
        rounds = KNOWLEDGE_DE if self.rounds is KNOWLEDGE and language() == "de" else self.rounds
        question, answers, right = rounds[number % len(rounds)]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        width, height = self.width(), self.height()
        self.paint_marks(p, now, width, height)
        zoom = max(1.0, min(2.2, width / 1100, height / 360))      # the board grows with the free space
        p.scale(zoom, zoom)
        width, height = width / zoom, height / zoom

        board = min(900.0, width - 40)
        left = (width - board) / 2
        top = max(10.0, (height - 270) / 2)
        leaving = ease((ROUND - t) / 0.5)
        self.paint_countdown(p, QRectF(width / 2 - 24, top, 48, 48), t, leaving)
        self.paint_bar(p, QRectF(left, top + 62, board, 70), question, ease(t / 0.6) * leaving, 22, "")
        column = (board - 24) / 2
        for i, text in enumerate(answers):
            arrive = ease((t - 0.7 - i * 0.35) / 0.45)
            x = left + (i % 2) * (column + 24) + (1 - arrive) * (-60 if i % 2 == 0 else 60)
            state = ""
            if t >= 5.0 and i == right:
                state = "right"
            elif 3.4 <= t < 5.0 and i == right and (t >= 4.2 or int(t * 6) % 2 == 0):
                state = "picked"
            self.paint_bar(p, QRectF(x, top + 148 + (i // 2) * 62, column, 50),
                           f"{'ABCD'[i]}   {text}", arrive * leaving, 17, state)
        p.end()

    @staticmethod
    def paint_marks(p, now, width, height):
        """Question marks drifting upwards behind the board."""
        font = QFont(p.font())
        for i in range(14):
            size = 22 + (i * 13) % 34
            x = ((i * 0.6180339) % 1.0) * width + math.sin(now * 0.6 + i) * 18
            y = height - ((now * (12 + i % 5 * 5) + i * 97) % (height + 80)) + 40
            colour = QColor(CYAN if i % 3 else AMBER)
            colour.setAlpha(34)
            font.setPixelSize(size)
            font.setBold(True)
            p.setFont(font)
            p.setPen(colour)
            p.drawText(QRectF(x - 30, y - 30, 60, 60), Qt.AlignCenter, "?")

    @staticmethod
    def paint_countdown(p, ring, t, opacity):
        p.setOpacity(opacity)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#22305A"), 4))
        p.drawEllipse(ring)
        left = max(0.0, 1 - t / 5.0)
        p.setPen(QPen(QColor(CYAN if left > 0.3 else AMBER), 4, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(ring, 90 * 16, int(-360 * 16 * left))
        font = QFont(p.font())
        font.setPixelSize(18)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor(INK))
        p.drawText(ring, Qt.AlignCenter, str(math.ceil(max(0.0, 5.0 - t))) if t < 5 else "✔")
        p.setOpacity(1)

    @staticmethod
    def paint_bar(p, rect, text, opacity, size, state):
        p.setOpacity(opacity)
        fill = FILLS["right"] if state == "right" else ("#C2650A", "#7C3A06") if state == "picked" else FILLS[""]
        edge = EDGES["right"] if state == "right" else AMBER if state == "picked" else LINE
        p.setPen(QPen(QColor(edge), 2))
        p.setBrush(QColor(fill[1]))
        p.drawPath(hexagon(rect))
        font = QFont(p.font())
        font.setPixelSize(size)
        font.setBold(bool(state) or size > 20)
        p.setFont(font)
        p.setPen(QColor(INK))
        p.drawText(rect.adjusted(24, 0, -24, 0), Qt.AlignCenter | Qt.TextWordWrap, text)
        p.setOpacity(1)
