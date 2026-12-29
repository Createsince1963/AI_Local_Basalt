"""Wrapping rows for head and menu areas: widgets move to the next line when the window gets narrow."""
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLayout, QSizePolicy, QVBoxLayout, QWidget

LINE = "#2c3d6e"


class FlowLayout(QLayout):
    """Left to right, wrapping. Widgets added with right=True are pushed to the right end of their line."""

    def __init__(self, parent=None, spacing=12, align=Qt.AlignTop):
        super().__init__(parent)
        self._items, self._right, self._align = [], [], align
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(spacing)

    def add(self, widget, right=False):
        self.addWidget(widget)
        if right:
            self._right.append(widget)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations()

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._arrange(QRect(0, 0, width, 0), move=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._arrange(rect, move=True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            if not item.isEmpty():
                size = size.expandedTo(self._size(item))
        return size

    @staticmethod
    def _size(item):
        size = item.sizeHint().expandedTo(item.minimumSize()).boundedTo(item.maximumSize())
        widget = item.widget()
        wanted = widget.property("flowwidth") if widget else None
        if wanted:                              # the usual width, more if the content needs it
            size.setWidth(max(wanted, widget.minimumSizeHint().width()))
        return size

    def _lines(self, width):
        """Visible items with their sizes, grouped into the lines that fit into the width."""
        lines, used = [], 0
        for item in self._items:
            if item.isEmpty():                  # hidden widgets take no room
                continue
            size = self._size(item)
            if not lines or used + self.spacing() + size.width() > width:
                lines.append([])
                used = -self.spacing()
            lines[-1].append((item, size))
            used += self.spacing() + size.width()
        return lines

    def _arrange(self, rect, move):
        y = rect.y()
        for number, line in enumerate(self._lines(rect.width())):
            y += self.spacing() if number else 0
            height = max(size.height() for _, size in line)
            if move:
                self._place(line, rect, y, height)
            y += height
        return y - rect.y()

    def _place(self, line, rect, y, height):
        x = rect.x()
        free = rect.width() - sum(size.width() for _, size in line) - self.spacing() * (len(line) - 1)
        for item, size in line:
            if item.widget() in self._right and free > 0:
                x, free = x + free, 0
            drop = height - size.height() if self._align == Qt.AlignBottom else 0
            item.setGeometry(QRect(QPoint(x, y + drop), size))
            x += size.width() + self.spacing()


def rule():
    """Thin horizontal line between a menu area and the content below it."""
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background:{LINE};border:none")
    return line


def group(*widgets, spacing=8):
    """Buttons that belong together and wrap as one block."""
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(spacing)
    for widget in widgets:
        row.addWidget(widget)
    box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
    return box


class MenuArea(QWidget):
    """Wrapping menu row with the separating line underneath."""

    def __init__(self):
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 4)
        column.setSpacing(10)
        self.row = FlowLayout()
        column.addLayout(self.row)
        column.addWidget(rule())

    def add(self, widget, width=0, right=False):
        if width:
            widget.setProperty("flowwidth", width)
        self.row.add(widget, right)
