"""Fixed vocabulary for the language quiz: the school word stock and own CSV lists. No Qt imports here.

Everything lives in the folder "Vokabeln" next to the program. A CSV file put there shows up as its own
word source; its first line names the columns: Deutsch;Englisch;Französisch;Mandarin;Pinyin
"""
import csv
import io
import json
import random
from pathlib import Path

import quiz_data as data

FOLDER = "Vokabeln"
SCHOOL = "Schulwortschatz"
PREFIX = "Liste: "
BUSINESS = "Business English"          # management vocabulary and sentences by field and stage
BUSINESS_FILE = Path("Business") / "business_english.csv"
CEFR = {"Anfänger": "A1", "Normal": "A2", "Spezialist": "B1", "Besserwisser": "B2", "Unmöglich": "C1"}
HEADERS = {"deutsch": "Deutsch", "german": "Deutsch", "englisch": "Englisch", "english": "Englisch",
           "französisch": "Französisch", "french": "Französisch", "français": "Französisch",
           "spanisch": "Spanisch", "italienisch": "Italienisch", "rumänisch": "Rumänisch",
           "mandarin": "Mandarin", "chinesisch": "Mandarin", "chinese": "Mandarin", "pinyin": "Pinyin"}


def sources(folder):
    """Names of the fixed word sources found in the program folder."""
    base = Path(folder) / FOLDER
    names = [SCHOOL] if (base / "schulwortschatz.json").exists() else []
    names += [BUSINESS] if (base / BUSINESS_FILE).exists() else []
    return names + [PREFIX + p.stem for p in sorted(base.glob("*.csv"))]


def _business_rows(folder):
    with open(Path(folder) / FOLDER / BUSINESS_FILE, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter=";"))


def business_areas(folder):
    """"Alle Bereiche" and then the fields in the order of the file."""
    return [data.MIXED, *dict.fromkeys(row["Bereich"] for row in _business_rows(folder))]


def business_words(folder, area, level, kind):
    """Rows of one field (or all), stage and kind ("Wörter" or "Sätze"), in the shape of the other lists."""
    words = []
    for row in _business_rows(folder):
        if row["Stufe"] == level and row["Art"] == kind and area in (data.MIXED, row["Bereich"]):
            parts = {name: [p.strip() for p in row[name].split(" / ")] for name in ("Deutsch", "Englisch")}
            words.append(dict({n: p[0] for n, p in parts.items()}, also={n: p[1:] for n, p in parts.items()}))
    return words


def business_distractors(folder, meaning, count=3):
    """Wrong answers that cannot be spotted by their topic: same field, kind and stage, similar length."""
    rows = _business_rows(folder)
    for column in ("Deutsch", "Englisch"):
        for right in rows:
            if right[column].split(" / ")[0].strip() != meaning:
                continue
            near = [r[column].split(" / ")[0].strip() for r in rows
                    if r is not right and all(r[k] == right[k] for k in ("Bereich", "Art", "Stufe"))]
            near = sorted((n for n in near if n != meaning), key=lambda n: abs(len(n) - len(meaning)))[:count + 2]
            return random.sample(near, min(count, len(near)))
    return []


def read_csv(path):
    """Rows of one list. Excel writes "CSV" as cp1252 and "CSV UTF-8" with a byte order mark; both work."""
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    first = text.split("\n", 1)[0]
    delimiter = max(";\t,", key=first.count)
    lines = csv.reader(io.StringIO(text), delimiter=delimiter)
    header = [HEADERS.get(cell.strip().casefold()) for cell in next(lines, [])]
    if sum(h not in (None, "Pinyin") for h in header) < 2:
        raise ValueError(f"{Path(path).name}: Die erste Zeile braucht zwei Sprachen, z. B. Deutsch;Englisch")
    rows = []
    for line in lines:
        row, also = {}, {}
        for name, cell in zip(header, line):
            parts = [p.strip() for p in cell.split(" / ") if p.strip()]
            if name and parts:
                row[name] = parts[0]
                also[name] = parts[1:]
        if row:
            rows.append(dict(row, also=also))
    return rows


def import_list(folder, path):
    """Check a CSV or text list and copy it into the folder "Vokabeln".

    Returns (name of the word source, number of rows, languages in the list).
    """
    path = Path(path)
    rows = read_csv(path)
    languages = [name for name in dict.fromkeys(HEADERS.values())
                 if name != "Pinyin" and sum(name in row for row in rows) >= 4]
    if len(languages) < 2:
        raise ValueError(f"{path.name}: Es braucht mindestens 4 Zeilen mit zwei Sprachen.")
    base, raw = Path(folder) / FOLDER, path.read_bytes()
    base.mkdir(exist_ok=True)
    target, number = base / (path.stem + ".csv"), 1
    while target.exists() and target.read_bytes() != raw:        # never replace another list
        number += 1
        target = base / f"{path.stem} {number}.csv"
    target.write_bytes(raw)
    return PREFIX + target.stem, len(rows), languages


def pairs(folder, source, target, base, level, area=None, kind="Wörter"):
    """[{"term", "meaning", "reading", "also", "locale"}] for one language pair, without repeats.

    The school stock is filtered by the stage, own lists are used as a whole.
    """
    path = Path(folder) / FOLDER
    if source == BUSINESS:
        words = business_words(folder, area or data.MIXED, level, kind)
    elif source == SCHOOL:
        words = json.loads((path / "schulwortschatz.json").read_text(encoding="utf-8"))["words"]
        words = [w for w in words if w["level"] == CEFR.get(level, "A2")]
    else:
        words = read_csv(path / (source[len(PREFIX):] + ".csv"))
    locale = data.LANGUAGES.get(target, ("", ""))[1]
    items, terms, meanings = [], set(), set()
    random.shuffle(words)
    for word in words:
        term, meaning = word.get(target), word.get(base)
        if not term or not meaning or term in terms or meaning in meanings:
            continue
        terms.add(term)
        meanings.add(meaning)
        reading = word.get("Pinyin", "") if target == "Mandarin" else ""
        if base == "Mandarin" and word.get("Pinyin"):
            meaning = f"{meaning} ({word['Pinyin']})"
        items.append({"term": term, "meaning": meaning, "reading": reading, "locale": locale,
                      "also": word.get("also", {}).get(target, [])})
    return items


def pick(items, count, seen):
    """The words this player has seen least often come first; `seen` is {term: times}."""
    return sorted(items, key=lambda i: seen.get(i["term"], 0))[:count]
