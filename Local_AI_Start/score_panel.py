"""Painted score dashboard and progress chart for school and quiz, in the colours of the cockpit view."""
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QSizePolicy, QWidget

import app_icons

from splash import draw_text

CYAN, VIOLET, GREEN, AMBER, RED = "#22D3EE", "#8B5CF6", "#22C55E", "#F59E0B", "#EF4444"
INK, MUTED, EDGE, TRACK = "#E8EFFB", "#8A97BD", "#22305A", "#1D2D52"

# icon of a tile by its label
TILE_ICONS = {"Runden": "history", "Bestwert": "trophy", "Richtig": "target", "Serie": "flame", "Ø Ergebnis": "chart"}


def draw_icon(p, rect, name, colour):
    """Line icon of app_icons in a rounded badge."""
    shade = QColor(colour)
    shade.setAlpha(36)
    p.setPen(QPen(QColor(colour), 1))
    p.setBrush(shade)
    p.drawRoundedRect(rect, rect.width() / 3.4, rect.width() / 3.4)
    edge = rect.width() * 0.2
    QSvgRenderer(app_icons.svg(name, colour).encode("utf-8")).render(p, rect.adjusted(edge, edge, -edge, -edge))


def clock_text(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def card(p, rect):
    gradient = QLinearGradient(0, rect.top(), 0, rect.bottom())
    gradient.setColorAt(0, QColor("#0E182E"))
    gradient.setColorAt(1, QColor("#14244A"))
    p.setPen(QPen(QColor(EDGE), 1))
    p.setBrush(gradient)
    p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)


def line_chart(p, rect, values, color=CYAN):
    """Percent values (0..100), oldest first, as a line with a soft area below."""
    values = values[-30:]
    if not values:
        return
    step = rect.width() / max(1, len(values) - 1)
    points = [QPointF(rect.left() + (i * step if len(values) > 1 else rect.width() / 2),
                      rect.bottom() - rect.height() * max(0, min(100, v)) / 100) for i, v in enumerate(values)]
    line = QPainterPath(points[0])
    for point in points[1:]:
        line.lineTo(point)
    area = QPainterPath(line)
    area.lineTo(points[-1].x(), rect.bottom())
    area.lineTo(points[0].x(), rect.bottom())
    fill = QColor(color)
    fill.setAlpha(40)
    p.fillPath(area, fill)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(color), 2))
    p.drawPath(line)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    for point in points:
        p.drawEllipse(point, 3, 3)


class ScoreBoard(QWidget):
    words = staticmethod(lambda text: text)      # translation hook of the quiz window

    """Ring (countdown or progress), big score, tiles, trend and one segment per question.

    marks: one colour per question, None while it is open. tiles: (label, value, colour).
    """

    def __init__(self):
        super().__init__()
        self.setFixedHeight(124)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.state = {}
        self.slide = 0                          # which result of the info display is shown
        self.fade = QVariantAnimation(self)
        self.fade.setStartValue(0.0)
        self.fade.setEndValue(1.0)
        self.fade.setDuration(500)
        self.fade.valueChanged.connect(lambda _: self.update())
        self.turner = QTimer(self)
        self.turner.timeout.connect(self.next_slide)
        self.turner.start(3500)
        self.set_state()

    def next_slide(self):
        if self.isVisible() and len(self.state.get("slides", ())) > 1:
            self.slide += 1
            self.fade.stop()
            self.fade.start()

    def draw_slides(self, p, area, slides):
        """One result at a time: caption, big value, a note, optionally a bar, and a dot per result."""
        label, value, note, tone, share = slides[self.slide % len(slides)]
        grown = float(self.fade.currentValue() or 0) if self.fade.state() == QVariantAnimation.Running else 1.0
        p.save()
        p.setOpacity(grown)
        shift = (1 - grown) * 10
        draw_text(p, area.adjusted(0, shift, 0, 0).adjusted(0, 0, 0, 18 - area.height()), self.words(label), 12, QColor(tone), 0.5)
        draw_text(p, QRectF(area.left(), area.top() + 18 + shift, area.width(), 36), str(value), 28, QColor(INK))
        draw_text(p, QRectF(area.left(), area.top() + 56 + shift, area.width(), 16), note, 11, QColor(MUTED))
        if share is not None:
            bar = QRectF(area.left() + 30, area.top() + 76, area.width() - 60, 6)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TRACK))
            p.drawRoundedRect(bar, 3, 3)
            p.setBrush(QColor(tone))
            p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * max(0, min(1, share)) * grown, 6), 3, 3)
        p.restore()
        p.setPen(Qt.NoPen)
        left = area.center().x() - (len(slides) - 1) * 5
        for i in range(len(slides)):
            p.setBrush(QColor(tone if i == self.slide % len(slides) else TRACK))
            p.drawEllipse(QPointF(left + i * 10, area.top() + 90), 2.5, 2.5)

    def set_state(self, points="–", caption="Punkte", marks=(), tiles=(), trend=(), time_left=None, time_total=0, ring=None,
                  slides=()):
        self.state = {"points": points, "caption": caption, "marks": list(marks), "tiles": list(tiles),
                      "trend": list(trend), "time_left": time_left, "time_total": time_total, "ring": ring,
                      "slides": list(slides)}
        self.update()

    def paintEvent(self, _event):
        s = self.state
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        card(p, QRectF(self.rect()))
        done = sum(m is not None for m in s["marks"])
        if s["time_total"]:
            share = max(0, s["time_left"]) / s["time_total"]
            color = CYAN if share > 0.5 else AMBER if share > 0.2 else RED
            big, small = clock_text(s["time_left"]), "Restzeit"
        else:
            share = done / len(s["marks"]) if s["marks"] else 0
            color, big, small = VIOLET, f"{done}/{len(s['marks'])}" if s["marks"] else "–", "Fragen"
        if s["ring"]:                                   # evaluation without a running round: (share, text, label)
            share, big, small = s["ring"]
            color = CYAN
        ring = QRectF(20, 12, 84, 84)
        p.setPen(QPen(QColor(TRACK), 8, Qt.SolidLine, Qt.FlatCap))
        p.drawEllipse(ring)
        if share > 0:
            p.setPen(QPen(QColor(color), 8, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ring, 90 * 16, -int(360 * 16 * min(1, share)))
        draw_text(p, ring.adjusted(0, -8, 0, -8), big, 20, QColor(INK))
        draw_text(p, ring.adjusted(0, 20, 0, 20), self.words(small), 11, QColor(MUTED))

        left = Qt.AlignLeft | Qt.AlignVCenter
        draw_text(p, QRectF(124, 16, 170, 50), str(s["points"]), 38, QColor(INK), 0, left)
        draw_text(p, QRectF(126, 68, 170, 20), self.words(s["caption"]), 12, QColor(MUTED), 1, left)

        wide = 280 if s["slides"] and self.width() > 1100 else 180
        chart_w = wide if self.width() > 800 else 0
        x, room = 300, self.width() - 300 - chart_w - 20
        if s["tiles"]:
            width = min(160, room / len(s["tiles"]) - 8)
            for label, value, tone in s["tiles"]:
                tile = QRectF(x, 18, width, 66)
                p.setPen(QPen(QColor(EDGE), 1))
                p.setBrush(QColor("#111C36"))
                p.drawRoundedRect(tile, 10, 10)
                p.fillRect(QRectF(x + 12, 18, width - 24, 3), QColor(tone))
                inset = 0
                if width >= 112:                          # narrow tiles keep their whole width for the text
                    draw_icon(p, QRectF(x + 9, 36, 32, 32), TILE_ICONS.get(label, "bulb"), tone)
                    inset = 38
                draw_text(p, QRectF(x + inset, 28, width - inset, 18), self.words(label), 11, QColor(MUTED))
                draw_text(p, QRectF(x + inset, 48, width - inset, 28), str(value), 19, QColor(INK))
                x += width + 8
        if chart_w and s["slides"]:
            self.draw_slides(p, QRectF(self.width() - chart_w - 16, 8, chart_w, 94), s["slides"])
        elif chart_w:
            start = self.width() - chart_w - 16
            draw_text(p, QRectF(start, 10, chart_w, 16), self.words("Verlauf in %"), 11, QColor(MUTED))
            line_chart(p, QRectF(start + 6, 32, chart_w - 12, 56), s["trend"])

        if s["marks"]:
            gap = 3
            width = (self.width() - 40 - gap * (len(s["marks"]) - 1)) / len(s["marks"])
            p.setPen(Qt.NoPen)
            for i, mark in enumerate(s["marks"]):
                p.setBrush(QColor(mark or TRACK))
                p.drawRoundedRect(QRectF(20 + i * (width + gap), 106, width, 8), 3, 3)


class TrendChart(QWidget):
    words = staticmethod(lambda text: text)

    """Progress over all saved sessions: percent per session with grid and dates."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(170)
        self.rows = []

    def set_rows(self, rows):
        """rows: (date text, percent), oldest first."""
        self.rows = [r for r in rows if r[1] is not None][-30:]
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        card(p, QRectF(self.rect()))
        left = Qt.AlignLeft | Qt.AlignVCenter
        draw_text(p, QRectF(16, 8, 300, 18), self.words("FORTSCHRITT IN PROZENT"), 12, QColor(MUTED), 1.5, left)
        plot = QRectF(48, 36, self.width() - 68, self.height() - 62)
        for value in (0, 50, 100):
            y = plot.bottom() - plot.height() * value / 100
            p.setPen(QPen(QColor(TRACK), 1))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            draw_text(p, QRectF(8, y - 8, 32, 16), str(value), 11, QColor(MUTED), 0, Qt.AlignRight | Qt.AlignVCenter)
        if not self.rows:
            draw_text(p, plot, self.words("Noch keine Ergebnisse."), 14, QColor(MUTED))
            return
        line_chart(p, plot, [v for _, v in self.rows])
        below = QRectF(plot.left(), plot.bottom() + 6, plot.width(), 18)
        draw_text(p, below, self.rows[0][0], 11, QColor(MUTED), 0, left)
        draw_text(p, below, self.rows[-1][0], 11, QColor(MUTED), 0, Qt.AlignRight | Qt.AlignVCenter)
