"""Own tabs for the riddles and the languages of the world: everything is chosen with buttons."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import quiz_data as data
from quiz_catalog import LANGUAGES, OWN, RIDDLES, mix, own, stock
from quiz_lang import t
from ui_common import MUTED

COUNTS = (5, 10, 15, 20, 30)
KINDS = ("Punkte-Quiz", "Quiz auf Zeit")        # the million ladder always mixes all areas
COLUMNS = 4

STYLE = f"""
QPushButton#tile {{ background:#0f1a36; border:1px solid #22305a; border-radius:12px; padding:10px 14px;
                    font-size:16px; text-align:left; color:#e8edfb }}
QPushButton#tile:hover {{ border-color:#35d0ff }}
QPushButton#tile:checked {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #123a63,stop:1 #3a2a7a);
                            border:2px solid #22d3ee; font-weight:700 }}
QPushButton#tile:disabled {{ color:#5a6488; border-style:dashed }}
QPushButton#chip {{ color:#e8edfb }}
QPushButton#primary {{ color:#ffffff }}
QLabel#heading {{ color:#e8edfb; font-size:18px; font-weight:700; padding-top:6px }}
QLabel#row {{ color:{MUTED}; font-size:14px }}
"""


def number(value):
    return f"{value:,}".replace(",", ".")


class TopicPage(QWidget):
    def __init__(self, bank, sections, levels, start, picked=None):
        """start(area, level, count, kind) begins the round in the quiz window."""
        super().__init__()
        self.bank, self.sections, self.start = bank, sections, start
        self.picked = picked if picked is not None else {"on": False, "areas": []}
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.headings, self.tiles, self.captions = [], {}, []
        self.areas = QButtonGroup(self)
        top = QHBoxLayout()
        self.multi = QPushButton()
        self.multi.setObjectName("chip")
        self.multi.setCheckable(True)
        self.multi.clicked.connect(self.toggle_multi)
        self.clear = QPushButton()
        self.clear.setObjectName("chip")
        self.clear.clicked.connect(lambda _=False: self.clear_picks())
        top.addWidget(self.multi)
        top.addWidget(self.clear)
        top.addStretch()
        layout.addLayout(top)
        for heading, entries in sections:
            title = QLabel()
            title.setObjectName("heading")
            layout.addWidget(title)
            grid = QGridLayout()
            grid.setSpacing(10)
            for column in range(COLUMNS):
                grid.setColumnStretch(column, 1)
            self.headings.append((title, heading, grid))
            layout.addLayout(grid)
            for area, _, _ in entries:
                tile = QPushButton()
                tile.setObjectName("tile")
                tile.setCheckable(True)
                tile.setMinimumHeight(68)
                tile.clicked.connect(lambda on, area=area: self.pick(area, on))
                self.areas.addButton(tile)
                self.tiles[area] = tile
        self.level = self.row(layout, "Stufe", levels, 1)
        self.count = self.row(layout, "Anzahl Fragen", COUNTS, 1)
        self.kind = self.row(layout, "Spielart", KINDS, 0)
        line = QHBoxLayout()
        self.go = QPushButton()
        self.go.setObjectName("primary")
        self.go.setMinimumSize(220, 48)
        self.go.clicked.connect(lambda _=False: self.press())
        self.chosen = QLabel()
        self.chosen.setObjectName("row")
        self.chosen.setWordWrap(True)
        line.addWidget(self.go)
        line.addSpacing(12)
        line.addWidget(self.chosen, 1)
        layout.addSpacing(8)
        layout.addLayout(line)
        layout.addStretch()
        self.refresh()

    def row(self, layout, caption, values, preset):
        """One line of buttons of which exactly one is pressed."""
        line = QHBoxLayout()
        line.setSpacing(8)
        label = QLabel()
        label.setObjectName("row")
        label.setMinimumWidth(130)
        self.captions.append((label, caption))
        line.addWidget(label)
        group = QButtonGroup(self)
        for i, value in enumerate(values):
            button = QPushButton()
            button.setObjectName("chip")
            button.setCheckable(True)
            button.setMinimumWidth(70)
            button.setProperty("value", value)
            button.setChecked(i == preset)
            button.clicked.connect(lambda _=False: self.show_choice())
            group.addButton(button)
            line.addWidget(button)
        line.addStretch()
        layout.addLayout(line)
        return group

    def pick(self, area, on):
        if self.picked["on"]:
            chosen = self.picked["areas"]
            if on and area not in chosen:
                chosen.append(area)
            elif not on and area in chosen:
                chosen.remove(area)
        self.show_choice()

    def toggle_multi(self, on):
        """Switch between one area and a quiz put together from several areas."""
        if on:
            current = self.area()
            self.picked["areas"] = [current] if current in OWN and not current.endswith(" Alle") else []
        self.picked["on"] = on
        self.refresh()

    def clear_picks(self):
        self.picked["areas"] = []
        self.refresh()

    def refresh(self):
        """Texts in the language of the window and the present stock."""
        found_by_area = stock(self.bank, self.tiles)
        multi = self.picked["on"]
        self.multi.setChecked(multi)
        self.multi.setText(("☑  " if multi else "☐  ") + t("Mehrere auswählen"))
        self.clear.setText(t("Auswahl leeren"))
        self.clear.setVisible(multi)
        was = self.area_checked()
        self.areas.setExclusive(False)
        for area, tile in self.tiles.items():
            tile.setEnabled(not multi or area in OWN)
            tile.setChecked(area in self.picked["areas"] if multi else area == was)
        self.areas.setExclusive(not multi)
        for (title, heading, grid), (_, entries) in zip(self.headings, self.sections):
            title.setText(t(heading))
            shown = 0
            for area, icon, text in entries:
                tile, found = self.tiles[area], found_by_area.get(area, 0)
                grid.removeWidget(tile)
                if found:
                    grid.addWidget(tile, shown // COLUMNS, shown % COLUMNS)
                    shown += 1
                name = t(text).replace("&", "&&")
                tile.setText(f"{icon}  {name}\n{number(found)} {t('Fragen')}")
                tile.setVisible(bool(found))
                if not found:
                    self.areas.setExclusive(False)
                    tile.setChecked(False)
                    self.areas.setExclusive(True)
            title.setVisible(bool(shown))
        if not multi and self.areas.checkedButton() is None:
            first = next((tile for area, tile in self.tiles.items() if found_by_area.get(area)), None)
            if first:
                first.setChecked(True)
        for label, caption in self.captions:
            label.setText(t(caption))
        for group in (self.level, self.count, self.kind):
            for button in group.buttons():
                value = button.property("value")
                button.setText(str(value) if isinstance(value, int) else t(value))
        self.go.setText(t("▶  Quiz starten"))
        self.show_choice()

    def area_checked(self):
        checked = [area for area, tile in self.tiles.items() if tile.isChecked()]
        return checked[0] if len(checked) == 1 else ""

    def area(self):
        return mix(self.picked["areas"]) if self.picked["on"] else self.area_checked()

    def show_choice(self):
        area = self.area()
        self.go.setEnabled(bool(area))
        if not area:
            self.chosen.setText(t("Bitte mindestens einen Bereich antippen.") if self.picked["on"]
                                else t("Noch keine Fragen in diesem Bereich."))
            return
        names = {a: t(text) for _, entries in [*RIDDLES, *LANGUAGES] for a, _, text in entries}
        areas = self.picked["areas"] if self.picked["on"] else [area]
        name = ", ".join(names[a] for a in areas)
        count, level, kind = (g.checkedButton().property("value") for g in (self.count, self.level, self.kind))
        self.chosen.setText(f"{name}  ·  {t(level)}  ·  {count} {t('Fragen')}  ·  {t(kind)}")

    def press(self):
        count, level, kind = (g.checkedButton().property("value") for g in (self.count, self.level, self.kind))
        self.start(self.area(), level, count, kind)

    def showEvent(self, event):
        self.refresh()
        super().showEvent(event)
