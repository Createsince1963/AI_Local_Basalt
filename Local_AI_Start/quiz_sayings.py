"""Built-in quiz area "Redensarten": a saying is shown, the player guesses the country."""

from __future__ import annotations

import json
import random

import quiz_data as data
import quiz_sayings_more as more
from quiz_sayings_data import DATA

AREA = "Redensarten"
SOURCE = "Eingebaut: Redensarten weltweit"


def entries():
    """(country_de, country_en, group, saying_de, saying_en, meaning_de, meaning_en) per saying."""
    country = None
    for line in DATA.strip().splitlines():
        if line.startswith("#"):
            country = line[1:].strip().split("|")
        elif line:
            yield (*country, *line.split("|"))
    known = {}
    for item in DATA.strip().splitlines():
        if item.startswith("#"):
            name, english, group = item[1:].strip().split("|")
            known[name] = (english, group)
    known.update(more.COUNTRIES)
    for line in more.DATA.strip().splitlines():
        name, saying, meaning, _original = line.split("|")
        yield (name, *known[name], saying, "", meaning, "")


def add(db):
    items = list(entries())
    db.execute("UPDATE questions SET area = ? WHERE source = ? AND area <> ?", (AREA, SOURCE, AREA))   # former name
    wanted = len(items) + sum(1 for item in items if item[4])          # German, and English where written
    if db.execute("SELECT COUNT(*) FROM questions WHERE source = ?", (SOURCE,)).fetchone()[0] >= wanted:
        return
    countries = list(dict.fromkeys(item[:3] for item in items))
    insert = ("INSERT OR IGNORE INTO questions (language,area,level,question,answer,wrong,explanation,source,uid)"
              " VALUES (?,?,?,?,?,?,?,?,?)")
    for name_de, name_en, group, saying_de, saying_en, meaning_de, meaning_en in items:
        pick = random.Random(saying_de)  # stable wrong answers
        wrong = pick.sample([c for c in countries if c[2] != group], 3)
        question_de = f"In welchem Land sagt man: „{saying_de}“?"
        db.execute(insert, ("Deutsch", AREA, data.LEVELS[1], question_de, name_de,
                            json.dumps([c[0] for c in wrong], ensure_ascii=False),
                            f"Bedeutung: {meaning_de}", SOURCE, None))
        uid = db.execute("SELECT uid FROM questions WHERE language = ? AND question = ?",
                         ("Deutsch", question_de)).fetchone()[0]
        if not saying_en:
            continue
        db.execute(insert, ("Englisch", AREA, data.LEVELS[1], f"In which country do people say “{saying_en}”?",
                            name_en, json.dumps([c[1] for c in wrong], ensure_ascii=False),
                            f"Meaning: {meaning_en}", SOURCE, uid))
