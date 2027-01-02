"""Money ladder of the million quiz with its jokers, and the bar chart of the audience joker."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

import quiz_data as data
import quiz_jokers
from quiz_board import hexagon
from quiz_lang import t
from splash import draw_text

INK, MUTED, GREEN, RED, AMBER, CYAN = "#E8EFFB", "#8A97BD", "#22C55E", "#EF4444", "#F59E0B", "#22D3EE"
TOP, ROW, TIGHT = 82, 29, 24                        # space for the jokers, height of one step, smallest height


def money(value):
    return f"{value:,}".replace(",", ".") + " €"


class JokerButton(QPushButton):
    """Round joker symbol; once used it is crossed out in red."""

    def __init__(self, kind, name):
        super().__init__()
        self.kind, self.name, self.used = kind, name, False
        self.setFixedSize(70, 62)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)
        self.setToolTip(name)

    def set_used(self, used):
        self.used = used
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        active = self.isEnabled() and (self.underMouse() or self.hasFocus())
        ring = QRectF(5, 2, 60, 40)
        p.setPen(QPen(QColor("#35D0FF" if active else "#3B5BA8"), 2.5 if active else 1.5))
        p.setBrush(QColor("#1F3159" if active else "#101A38"))
        p.drawEllipse(ring)
        ink = QColor(MUTED if self.used else INK)
        if self.kind == "half":
            draw_text(p, ring, "50:50", 14, ink)
        elif self.kind == "swap":
            draw_text(p, ring, "⇄", 24, QColor(MUTED if self.used else CYAN))
        elif self.kind == "estimate":
            draw_text(p, ring, "≈ ?", 19, QColor(MUTED if self.used else AMBER))
        elif self.kind == "hint":
            draw_text(p, ring, "💡", 20, ink)
        else:                                       # audience: three people
            p.setPen(Qt.NoPen)
            p.setBrush(ink)
            for x, y, size in ((22, 17, 3.6), (48, 17, 3.6), (35, 14, 4.6)):
                p.drawEllipse(QPointF(x, y), size, size)
                p.drawRoundedRect(QRectF(x - size * 1.5, y + size + 2, size * 3, size * 2.2), size, size)
        if self.used:
            p.setPen(QPen(QColor(RED), 4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(17, 8), QPointF(53, 36))
            p.drawLine(QPointF(53, 8), QPointF(17, 36))
        draw_text(p, QRectF(0, 45, 70, 16), t(self.name), 11, QColor(MUTED))


class Ladder(QWidget):
    """Steps up to 1.000.000 (special edition: 1.500.000); passed steps show a green or red diamond."""

    def __init__(self):
        super().__init__()
        self.current, self.results = -1, []
        self.set_rules(data.LADDER, data.SAFE_STEPS)
        self.jokers = [JokerButton(kind, {"swap": "Tauschen", "estimate": "Schätzen"}.get(kind, name))
                       for kind, name in quiz_jokers.KINDS.items()]
        self.setFixedWidth(250)
        column = QVBoxLayout(self)
        column.setContentsMargins(10, 10, 10, 10)
        line = QHBoxLayout()
        line.setSpacing(6)
        for joker in self.jokers:
            line.addWidget(joker)
            joker.setVisible(joker.kind in quiz_jokers.DEFAULT)
        column.addLayout(line)
        column.addStretch()

    def set_rules(self, amounts, safe):
        """The money steps and the safe step numbers of this game."""
        self.amounts, self.safe = list(amounts), tuple(safe)
        self.setMinimumHeight(TOP + len(self.amounts) * TIGHT + 12)
        self.update()

    def pick(self, kinds):
        """Show the jokers of this game; four of them need a wider ladder."""
        self.setFixedWidth(320 if len(kinds) > 3 else 250)
        for joker in self.jokers:
            joker.setVisible(joker.kind in kinds)

    def set_state(self, current=-1, results=()):
        """current: step being asked (0 based); results: True, False or None per step."""
        self.current, self.results = current, list(results)
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        steps = len(self.amounts)
        height = min(ROW, (self.height() - TOP - 12) / steps)
        bottom = TOP + steps * height + 6
        back = QLinearGradient(0, 0, 0, bottom)
        back.setColorAt(0, QColor("#17264A"))
        back.setColorAt(1, QColor("#0B1330"))
        p.setPen(QPen(QColor("#22305A"), 1))
        p.setBrush(back)
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, bottom), 12, 12)
        for step, amount in enumerate(self.amounts):
            row = QRectF(6, bottom - 6 - (step + 1) * height, self.width() - 12, height - 1)
            result = self.results[step] if step < len(self.results) else None
            current = step == self.current
            if current:
                shade = QLinearGradient(0, row.top(), 0, row.bottom())
                shade.setColorAt(0, QColor("#FBBF24"))
                shade.setColorAt(1, QColor("#C2650A"))
                p.setPen(QPen(QColor("#FDE68A"), 1.5))
                p.setBrush(shade)
                p.drawPath(hexagon(row, 14))
            elif result is not None:
                tint = QColor(GREEN if result else RED)
                tint.setAlpha(45)
                p.setPen(Qt.NoPen)
                p.setBrush(tint)
                p.drawPath(hexagon(row, 14))
            safe = step + 1 in self.safe or step + 1 == steps
            color = QColor("#FFFFFF" if current or safe else AMBER)
            left, right = Qt.AlignLeft | Qt.AlignVCenter, Qt.AlignRight | Qt.AlignVCenter
            draw_text(p, QRectF(row.left(), row.top(), 34, row.height()), str(step + 1), 15, color, 0, right)
            if result is not None or current:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#FFFFFF" if current else GREEN if result else RED))
                x, y = row.left() + 48, row.center().y()
                diamond = QPainterPath(QPointF(x - 6, y))
                for dx, dy in ((0, -5), (6, 0), (0, 5)):
                    diamond.lineTo(x + dx, y + dy)
                p.drawPath(diamond)
            if result is not None:
                draw_text(p, QRectF(row.left() + 60, row.top(), 20, row.height()), "✔" if result else "✘", 14,
                          QColor(GREEN if result else RED), 0, left)
            draw_text(p, row.adjusted(0, 0, -22, 0), money(amount), 16, color, 0, right)


class Poll(QWidget):
    """Result of the audience joker: one bar per answer."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(150)
        self.shares = []
        self.hide()

    def show_shares(self, shares):
        self.shares = list(shares)
        self.show()
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        draw_text(p, QRectF(0, 0, 300, 20), t("PUBLIKUMSJOKER (simuliert)"), 12, QColor(MUTED), 1.5,
                  Qt.AlignLeft | Qt.AlignVCenter)
        width = min(120, self.width() / 4)
        for i, share in enumerate(self.shares):
            x = i * width + 8
            bar = 90 * share / 100
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(CYAN if share == max(self.shares) else "#3B5BA8"))
            p.drawRoundedRect(QRectF(x + width / 2 - 26, 128 - bar, 36, max(2, bar)), 4, 4)
            draw_text(p, QRectF(x, 112 - bar, width - 16, 16), f"{share} %", 13, QColor(INK))
            draw_text(p, QRectF(x, 130, width - 16, 18), "ABCD"[i], 14, QColor(INK))
