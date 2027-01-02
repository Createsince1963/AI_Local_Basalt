"""Animated leaderboard as a staircase: the profiles climb from fifth place on the left to the winner on the right."""
import math

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from quiz_board import AMBER, CYAN, INK

PLACE_COLORS = ("#F59E0B", "#CBD5E1", "#D97745", "#3B82F6", "#8B5CF6")      # gold, silver, bronze, then the rest
MUTED = "#8A97BD"
RISE, STAGGER = 0.8, 0.22            # seconds a step needs to grow, and the delay between two steps


def ease_back(value):
    """Runs slightly past the end and settles, like a step snapping into place."""
    value = max(0.0, min(1.0, value)) - 1.0
    return 1.0 + value * value * (2.7 * value + 1.7)


class StairsView(QWidget):
    def __init__(self):
        super().__init__()
        self.rows, self.current, self.title, self.unit = [], "", "", ""
        self.setMinimumHeight(300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)

    def set_rows(self, title, rows, current="", unit=""):
        """rows: (name, value) pairs, best first; at most five are shown."""
        self.title, self.rows, self.current, self.unit = title, list(rows)[:5], current, unit
        self.replay()

    def replay(self):
        self.clock.restart()
        self.update()

    def showEvent(self, event):            # the animation only costs time while it can be seen
        self.timer.start(33)
        self.replay()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def text(self, p, rect, text, size, color, bold=True, align=Qt.AlignCenter):
        font = QFont(self.font())
        font.setPixelSize(max(9, int(size)))
        font.setBold(bold)
        p.setFont(font)
        p.setPen(QColor(color))
        p.drawText(rect, align, QFontMetrics(font).elidedText(text, Qt.ElideRight, int(rect.width())))

    def paintEvent(self, _event):
        if not self.rows:
            return
        now = self.clock.elapsed() / 1000
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        width, height = self.width(), self.height()
        zoom = max(0.8, min(2.0, width / 900, height / 360))
        p.scale(zoom, zoom)
        width, height = width / zoom, height / zoom

        count = len(self.rows)
        board = min(width - 30, 170 * count)
        column = board / count
        left, floor = (width - board) / 2, min(height - 16, max(330, height / 2 + 190))
        top = floor - 330
        self.text(p, QRectF(0, top, width, 30), f"🏆  {self.title}", 20, INK)

        values = sorted({value for _, value in self.rows}, reverse=True)       # equal values share a step height
        ranks = [values.index(value) + 1 for _, value in self.rows]
        lowest, tallest = 58.0, 190.0
        tops = []
        for slot in range(count):                          # slot 0 is on the left: the last place
            place = count - 1 - slot
            name, value = self.rows[place]
            rank = ranks[place]
            full = tallest - (rank - 1) * (tallest - lowest) / max(1, len(values) - 1)
            grown = (now - slot * STAGGER) / RISE
            rise = full * ease_back(grown)
            shown = max(0.0, min(1.0, grown))
            color = QColor(PLACE_COLORS[min(rank, 5) - 1])
            step = QRectF(left + slot * column + 3, floor - rise, column - 6, max(0.0, rise))
            tops.append(QPointF(step.center().x(), floor - full))
            if step.height() < 2:
                continue

            fill = QLinearGradient(step.topLeft(), step.bottomLeft())
            upper, lower = QColor(color), QColor(color)
            upper.setAlpha(150)
            lower.setAlpha(25)
            fill.setColorAt(0, upper)
            fill.setColorAt(1, lower)
            path = QPainterPath()
            path.addRoundedRect(step, 10, 10)
            p.setPen(QPen(color, 1.5))
            p.setBrush(fill)
            p.drawPath(path)
            if rank == 1:                                  # a light runs up the winner's step
                sweep = (now % 2.6) / 1.1
                if sweep < 1:
                    p.save()
                    p.setClipPath(path)
                    light = QColor("#FFFFFF")
                    light.setAlpha(int(60 * math.sin(math.pi * sweep)))
                    p.fillRect(QRectF(step.left(), step.bottom() - sweep * (step.height() + 30), step.width(), 22), light)
                    p.restore()
            if name == self.current:                       # who has just played
                glow = QColor(CYAN)
                glow.setAlpha(int(140 + 110 * math.sin(now * 4)))
                p.setPen(QPen(glow, 3))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(step.adjusted(-2, -2, 2, 2), 11, 11)

            p.setOpacity(shown)
            if step.height() > 30:
                self.text(p, QRectF(step.left(), step.top() + 6, step.width(), 34), f"{rank}.", 26, INK)
            amount = f"{int(round(value * shown)):,}".replace(",", ".") + self.unit       # counts up while rising
            self.text(p, QRectF(step.left(), step.top() - 24, step.width(), 20), amount, 16,
                      AMBER if rank == 1 else INK)
            self.text(p, QRectF(step.left(), step.top() - 44, step.width(), 18), name, 14,
                      CYAN if name == self.current else MUTED)
            if rank == 1:
                bob = math.sin(now * 3) * 4
                self.text(p, QRectF(step.left(), step.top() - 80 + bob, step.width(), 30), "👑", 24, AMBER)
                for spark in range(5):                     # small sparks rising around the crown
                    phase = (now * 0.5 + spark / 5) % 1
                    glint = QColor(AMBER)
                    glint.setAlpha(int(220 * math.sin(math.pi * phase)))
                    p.setPen(Qt.NoPen)
                    p.setBrush(glint)
                    x = step.center().x() + (spark - 2) * step.width() * 0.17
                    p.drawEllipse(QPointF(x, step.top() - 46 - phase * 40), 2.2, 2.2)
            p.setOpacity(1)

        self.paint_hopper(p, now - count * STAGGER - RISE, tops)
        p.setPen(QPen(QColor("#22305A"), 2))
        p.drawLine(QPointF(left, floor), QPointF(left + board, floor))
        p.end()

    def paint_hopper(self, p, now, tops):
        """A glowing ball hops up the stairs to the winner, again and again."""
        if now < 0 or len(tops) < 2:
            return
        leg = now % (0.55 * len(tops) + 1.0) / 0.55
        index = int(leg)
        if index >= len(tops) - 1:
            return
        start, end, share = tops[index], tops[index + 1], leg - index
        x = start.x() + (end.x() - start.x()) * share
        y = start.y() + (end.y() - start.y()) * share - 62 - math.sin(math.pi * share) * 34
        halo = QColor(CYAN)
        halo.setAlpha(60)
        p.setPen(Qt.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(x, y), 9, 9)
        p.setBrush(QColor(CYAN))
        p.drawEllipse(QPointF(x, y), 4, 4)
