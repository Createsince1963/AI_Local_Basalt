"""Small table helpers and colours shared by the tabs of the test window."""
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem

GREEN, RED, MUTED = "#22c55e", "#ef4444", "#8a97bd"


def table(columns):
    widget = QTableWidget(0, len(columns))
    widget.setHorizontalHeaderLabels(columns)
    widget.verticalHeader().setVisible(False)
    widget.setEditTriggers(QTableWidget.NoEditTriggers)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    widget.horizontalHeader().setStretchLastSection(True)
    return widget


def add_row(widget, values, color=None):
    row = widget.rowCount()
    widget.insertRow(row)
    for column, value in enumerate(values):
        item = QTableWidgetItem(str(value))
        item.setToolTip(str(value))
        if color:
            item.setForeground(QColor(color))
        widget.setItem(row, column, item)
    widget.scrollToBottom()


def figure(value, digits=1):
    return "–" if value is None else f"{value:.{digits}f}"
