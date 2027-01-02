"""Painted charts of the tuning window, in the colours of the cockpit view."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from score_panel import AMBER, CYAN, EDGE, GREEN, INK, MUTED, RED, VIOLET, card
from system_stats import number

BLUE = "#3B82F6"


class Columns(QWidget):
    """Histogram of a development over time: one column group per step, oldest left.

    data: [(label, [value or None per series], note)], series: [(name, colour)].
    """

    def __init__(self, title, series, unit=""):
        super().__init__()
        self.title, self.series, self.unit, self.data = title, series, unit, []
        self.setMinimumHeight(200)

    def set_data(self, data):
        self.data = data[-24:]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        card(p, QRectF(self.rect()))
        p.setPen(QColor(INK))
        p.drawText(QRectF(14, 8, 320, 18), Qt.AlignVCenter, self.title)
        x = self.width() - 14
        for name, color in reversed(self.series):
            width = p.fontMetrics().horizontalAdvance(name)
            x -= width
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(x, 8, width, 18), Qt.AlignVCenter, name)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(x - 9, 17), 4, 4)
            x -= 26
        area = QRectF(14, 48, self.width() - 28, self.height() - 74)
        top = max((v for _, values, _ in self.data for v in values if v is not None), default=0)
        if not self.data or not top:
            p.setPen(QColor(MUTED))
            p.drawText(area, Qt.AlignCenter, "Noch keine Werte")
            return
        slot = area.width() / max(6, len(self.data))
        bar = min(34.0, slot * 0.8 / len(self.series))
        for i, (label, values, note) in enumerate(self.data):
            left = area.left() + slot * i + (slot - bar * len(self.series)) / 2
            for k, value in enumerate(values):
                if value is None:
                    continue
                height = max(2.0, area.height() * value / top)
                rect = QRectF(left + k * bar, area.bottom() - height, bar - 3, height)
                fill = QLinearGradient(0, rect.top(), 0, rect.bottom())
                fill.setColorAt(0, QColor(self.series[k][1]))
                fill.setColorAt(1, QColor(self.series[k][1]).darker(180))
                p.setPen(Qt.NoPen)
                p.setBrush(fill)
                p.drawRoundedRect(rect, 3, 3)
                if bar >= 26:
                    p.setPen(QColor(INK))
                    p.drawText(QRectF(rect.left() - 10, rect.top() - 17, bar + 17, 15), Qt.AlignCenter,
                               f"{value:.0f}{self.unit}")
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(area.left() + slot * i, area.bottom() + 3, slot, 18), Qt.AlignCenter,
                       p.fontMetrics().elidedText(label, Qt.ElideRight, int(slot)))
        p.setPen(QPen(QColor(EDGE), 1))
        p.drawLine(area.bottomLeft(), area.bottomRight())


class Curves(QWidget):
    """Hardware samples of one trial as tiles like the hardware view: title, peak, filled curve, note."""

    TILES = (("vram_gb", "VRAM", "GB", 1, VIOLET), ("gpu_load", "GPU", "%", 0, GREEN),
             ("gpu_temp", "GPU-Temperatur", "°C", 0, GREEN), ("power_w", "Leistung", "W", 0, AMBER),
             ("ram_pct", "RAM", "%", 0, BLUE))
    HOT = 80                                  # same limit as the hardware view
    GAP = 10

    def __init__(self):
        super().__init__()
        self.samples = []
        self.setMinimumHeight(118)

    def set_data(self, samples):
        self.samples = samples
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        width = (self.width() - self.GAP * (len(self.TILES) - 1)) / len(self.TILES)
        for i, tile in enumerate(self.TILES):
            self._tile(p, QRectF(i * (width + self.GAP), 0, width, self.height()), *tile)

    def _tile(self, p, rect, key, title, unit, digits, color):
        values = [s[key] for s in self.samples if s.get(key) is not None]
        peak = max(values, default=None)
        if key == "gpu_temp" and peak is not None and peak >= self.HOT:
            color = RED
        card(p, rect)
        inner = rect.adjusted(10, 0, -10, 0)

        def line(text, top, height, pixels, ink, bold=False):
            font = self.font()
            font.setPixelSize(pixels)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(ink))
            text = p.fontMetrics().elidedText(text, Qt.ElideRight, int(inner.width()))
            p.drawText(QRectF(inner.left(), top, inner.width(), height), Qt.AlignLeft | Qt.AlignVCenter, text)

        line(title, rect.top() + 7, 16, 12, MUTED)
        line("–" if peak is None else f"{number(peak, digits)} {unit}", rect.top() + 25, 24, 20, INK, True)
        if len(values) < 2:
            note = "Variante wählen"
        else:
            note = f"Höchstwert  ·  Ø {number(sum(values) / len(values), digits)} {unit}"
            self._area(p, QRectF(rect.left() + 4, rect.top() + 52, rect.width() - 8, rect.height() - 74),
                       values, color)
        line(note, rect.bottom() - 21, 15, 11, MUTED)

    @staticmethod
    def _area(p, area, values, color):
        """Smoothed filled curve, scaled to its own peak, as in the hardware view."""
        top = max(1, max(values)) * 1.1
        points = [QPointF(area.left() + area.width() * i / (len(values) - 1),
                          area.bottom() - area.height() * v / top) for i, v in enumerate(values)]
        path = QPainterPath(points[0])
        for a, b in zip(points, points[1:]):
            mid = (a.x() + b.x()) / 2
            path.cubicTo(mid, a.y(), mid, b.y(), b.x(), b.y())
        closed = QPainterPath(path)
        closed.lineTo(area.bottomRight())
        closed.lineTo(area.bottomLeft())
        closed.closeSubpath()
        fill = QLinearGradient(0, area.top(), 0, area.bottom())
        for stop, alpha in ((0, 0.45), (1, 0.03)):
            shade = QColor(color)
            shade.setAlphaF(alpha)
            fill.setColorAt(stop, shade)
        p.setPen(Qt.NoPen)
        p.setBrush(fill)
        p.drawPath(closed)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(color), 2))
        p.drawPath(path)
