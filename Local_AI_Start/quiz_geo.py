"""Built-in quiz area "Geo-Quiz weltweit": capitals, cities, neighbours, currencies, size.

The questions were generated from GeoNames data (via geonamescache) with country and currency names from
Unicode CLDR. They are stored ready-made in quiz_geo_data.json.gz. Population and area are rough figures,
so the comparison questions only use clear cases.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import quiz_data as data

AREA = "Geo-Quiz weltweit"
SOURCE = "Eingebaut: Geo-Quiz weltweit"
FILE = Path(__file__).resolve().parent / "quiz_geo_data.json.gz"


def entries():
    """(kind, question_de, question_en, answer_de, answer_en, wrong_de, wrong_en, note_de, note_en)."""
    with gzip.open(FILE, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def add(db):
    items = entries()
    # a few questions exist already under another source, so there are fewer than two rows per entry
    if db.execute("SELECT COUNT(*) FROM questions WHERE source = ?", (SOURCE,)).fetchone()[0] >= len(items):
        return
    insert = ("INSERT OR IGNORE INTO questions (language,area,level,question,answer,wrong,explanation,source,uid)"
              " VALUES (?,?,?,?,?,?,?,?,?)")
    for _kind, de, en, answer_de, answer_en, wrong_de, wrong_en, note_de, note_en in items:
        if db.execute(insert, ("Deutsch", AREA, data.LEVELS[1], de, answer_de,
                               json.dumps(wrong_de, ensure_ascii=False), note_de, SOURCE, None)).rowcount < 1:
            continue
        uid = db.execute("SELECT uid FROM questions WHERE language = ? AND question = ?",
                         ("Deutsch", de)).fetchone()[0]
        db.execute(insert, ("Englisch", AREA, data.LEVELS[1], en, answer_en,
                            json.dumps(wrong_en, ensure_ascii=False), note_en, SOURCE, uid))
