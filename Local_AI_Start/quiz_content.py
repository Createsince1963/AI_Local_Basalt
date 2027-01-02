"""Built-in picture quizzes and imported JSON quizzes of "Quiz Laura". No Qt imports here.

The built-in questions live in quiz_inhalte.json.gz. Flag pictures come from flag-icons
(https://github.com/lipis/flag-icons, MIT licence). Own quizzes are JSON files in
quiz_data/import; new and changed files are read while the program runs.
"""
import base64
import gzip
import json
import math
import re
from pathlib import Path

import quiz_data as data

SOURCE = "Eingebautes Bildquiz"
IMPORT_SOURCE = "JSON-Import"
AREAS = ["Flaggen", "Berühmte Zitate", "Zitate: Wann?", "Schätzen mit Zahl"]
FILE = Path(__file__).resolve().parent / "quiz_inhalte.json.gz"
FOLDER = "import"                       # below quiz_data
# second folder for quiz files, next to the program folder
EXTRA_FOLDER = Path(__file__).resolve().parent.parent / "Workspace" / "source"
SUB = "▸"                                # marks an area that is a subcategory
GERMAN_LEVELS = {"einfach": 0, "mittel": 1, "schwer": 2}      # -> data.LEVELS
IMAGE_TYPES = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".webp": "image/webp"}
MAX_IMAGE = 600_000                     # characters of a data URI; the phone gets it with every update


def load():
    """(images by key, question rows) of the built-in quizzes; empty without the data file."""
    try:
        with gzip.open(FILE, "rt", encoding="utf-8") as file:
            content = json.load(file)
        return content["images"], content["questions"]
    except (OSError, ValueError, KeyError):
        return {}, []


def insert(db, source, area, level, question, answer, wrong, explanation, image, extra):
    """Add one German question or bring the stored one up to date. True when it is new."""
    values = (area, level, answer, json.dumps(wrong, ensure_ascii=False), explanation, image,
              json.dumps(extra, ensure_ascii=False) if extra else "")
    new = db.execute("INSERT OR IGNORE INTO questions (language,question,source,area,level,answer,wrong,"
                     "explanation,image,extra) VALUES ('Deutsch',?,?,?,?,?,?,?,?,?)",
                     (question, source, *values)).rowcount > 0
    if not new:                          # only rows of the same source are ever overwritten
        old = db.execute("SELECT area FROM questions WHERE language='Deutsch' AND question=? AND source=?",
                         (question, source)).fetchone()
        if old and SUB in old[0] and SUB not in area:     # a file without categories keeps the subcategory
            values = (old[0], *values[1:])
        db.execute("UPDATE questions SET area=?, level=?, answer=?, wrong=?, explanation=?, image=?, extra=? "
                   "WHERE language='Deutsch' AND question=? AND source=?", (*values, question, source))
    return new


def add(db):
    """Put the built-in questions into the bank; cheap when they are there already."""
    have = db.execute("SELECT COUNT(*) FROM questions WHERE source = ?", (SOURCE,)).fetchone()[0]
    images, rows = load()
    if have >= len(rows):
        return
    for row in rows:
        insert(db, SOURCE, row["area"], data.LEVELS[1], row["question"], row["answer"], row["wrong"],
               row["explanation"], images.get(row["image"], ""), row["extra"])


# how well known a flag is, set by hand: stage 1 (easiest) to 3; every other flag is stage 4
FLAG_STAGES = (
    ("Deutschland", "Österreich", "Schweiz", "Frankreich", "Italien", "Spanien", "Vereinigte Staaten",
     "Vereinigtes Königreich", "Japan", "China", "Kanada", "Brasilien", "Griechenland", "Türkei", "Schweden",
     "Niederlande", "Polen", "Russland", "Australien", "Dänemark"),
    ("Portugal", "Norwegen", "Finnland", "Belgien", "Irland", "Ukraine", "Israel", "Indien", "Mexiko", "Argentinien",
     "Südafrika", "Ägypten", "Südkorea", "Kroatien", "Tschechien", "Ungarn", "Island", "Neuseeland", "Marokko",
     "Jamaika", "Kuba", "Thailand", "Vietnam", "Rumänien", "Saudi-Arabien"),
    ("Albanien", "Algerien", "Bulgarien", "Serbien", "Slowakei", "Slowenien", "Estland", "Lettland", "Litauen",
     "Luxemburg", "Chile", "Kolumbien", "Peru", "Venezuela", "Uruguay", "Kenia", "Nigeria", "Iran", "Irak",
     "Pakistan", "Indonesien", "Philippinen", "Nepal", "Libanon", "Tunesien", "Katar", "Georgien", "Zypern",
     "Malta", "Monaco", "Nordkorea", "Kasachstan", "Liechtenstein", "Panama", "Malaysia", "Singapur"),
)


def grade_flags(db):
    """Give the built-in flag questions their difficulty stage."""
    stages = {country: number for number, group in enumerate(FLAG_STAGES, 1) for country in group}
    rows = db.execute("SELECT uid, answer FROM questions WHERE source = ? AND area = 'Flaggen'", (SOURCE,)).fetchall()
    db.executemany("INSERT OR REPLACE INTO stages (uid, stage) VALUES (?, ?)",
                   [(row[0], stages.get(row[1], 4)) for row in rows if row[0] is not None])


# ------------------------------------------------------------ free number input
def parse_number(text):
    """A typed number in German writing ("1.234,5"); None when it is not a number."""
    value = re.sub(r"[\s’']", "", str(text))
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", value):
        value = value.replace(".", "")
    value = value.replace(",", ".")
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def hit(extra, text, before_christ=False):
    """True when the typed estimate is within the tolerance of the question."""
    value = parse_number(text)
    if value is None:
        return False
    if before_christ:
        value = -abs(value)
    right = extra["number"]
    tolerance = extra.get("tolerance")
    if tolerance is None:
        tolerance = abs(right) * 0.1
    return abs(value - right) <= tolerance + 1e-9


# ------------------------------------------------------------ JSON import
def picture(value, folder):
    """A data URI from a data URI or from an image file next to the quiz file; "" when unusable.

    Web addresses are ignored, so a quiz file cannot make the program or the phone load anything.
    """
    value = str(value or "")
    if value.startswith("data:image/"):
        return value if len(value) <= MAX_IMAGE else ""
    if not value or "://" in value:
        return ""
    base = Path(folder).resolve()
    path = (base / value).resolve()
    kind = IMAGE_TYPES.get(path.suffix.lower())
    if not kind or base not in path.parents or not path.is_file() or path.stat().st_size > MAX_IMAGE * 3 // 4:
        return ""
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _entry(item, default_area, folder):
    """One question of a file as arguments of insert(); raises ValueError when it is incomplete."""
    question = str(item.get("question") or "").strip()
    answer = str(item.get("answer", "")).strip()
    wrong = [str(w).strip() for w in item.get("wrong") or []]
    if not question or not answer or len(wrong) not in (1, 3) or not all(wrong) or answer in wrong \
            or len(set(wrong)) != len(wrong):
        raise ValueError('"question", "answer" und drei verschiedene falsche Antworten in "wrong" nötig')
    extra = {}
    if "number" in item:
        number = item["number"]
        if not isinstance(number, (int, float)) or isinstance(number, bool) or not math.isfinite(number):
            raise ValueError('"number" muss eine Zahl sein')
        extra = {"number": number, "unit": str(item.get("unit") or "")[:30], "year": bool(item.get("year"))}
        tolerance = item.get("tolerance")
        if isinstance(tolerance, (int, float)) and math.isfinite(tolerance) and tolerance >= 0:
            extra["tolerance"] = tolerance
    level = item.get("level") if item.get("level") in data.LEVELS else data.LEVELS[1]
    area = str(item.get("area") or default_area).strip()[:80] or "Allgemeinwissen"
    return (area, level, question, answer, wrong, str(item.get("explanation") or ""),
            picture(item.get("image"), folder), extra)


def _categories(content):
    """{subcategory id: area name} of a file with "auswahlstruktur"."""
    areas, head = {}, str(content.get("bereich") or "Sprachen").strip()     # main category of the file
    for group in content.get("auswahlstruktur") or []:
        parts = group.get("unterkategorien") or []
        for part in parts:                   # a single subcategory goes by the name of its category
            name = (group if len(parts) == 1 else part).get("titel")
            if name:
                areas[part.get("id")] = f"{head} {SUB} {name}"
    return areas


def _one_each(items):
    """One entry per question text. Of several copies the n-th text takes the n-th copy,
    so that the file's mix of levels stays (otherwise the last and hardest copy would win)."""
    copies = {}
    for number, item in enumerate(items):
        key = str(item.get("frage")) if isinstance(item, dict) else number
        copies.setdefault(key, []).append(item)
    return [same[number % len(same)] for number, same in enumerate(copies.values())]


def _english_keys(content):
    """A file with German keys (titel, fragen, frage, optionen/antworten) in the usual form."""
    if not isinstance(content, dict) or "questions" in content or not isinstance(content.get("fragen"), list):
        return content
    areas, questions = _categories(content), []
    for item in _one_each(content["fragen"]):
        if not isinstance(item, dict):
            questions.append(item)
            continue
        answer = str(item.get("antwort", item.get("richtige_antwort", "")))
        stage = GERMAN_LEVELS.get(item.get("level", item.get("schwierigkeitsgrad")))
        questions.append({"question": item.get("frage"), "answer": answer,
                          "wrong": [o for o in item.get("optionen") or item.get("antworten") or [] if str(o) != answer],
                          "explanation": item.get("erklaerung") or "",
                          "area": areas.get(item.get("unterkategorie_id")),
                          "level": None if stage is None else data.LEVELS[stage]})
    title = str(content.get("titel") or "").split(" – Quiz")[0]
    return {"title": title, "questions": questions}


def _work_order(content):
    """True for a work order: it describes questions to be made and holds none."""
    return (isinstance(content, dict) and "questions" not in content and "fragen" not in content
            and ("claude_auftrag" in content or "Arbeitsauftrag" in str(content.get("dokument_typ"))))


def read_json(path):
    """All questions of one quiz file; raises ValueError or OSError with a readable reason."""
    path = Path(path)
    if path.stat().st_size > 20_000_000:
        raise ValueError("Datei ist größer als 20 MB")
    content = json.loads(path.read_text(encoding="utf-8-sig"))
    if _work_order(content):             # a task description lying next to the quiz files
        return []
    content = _english_keys(content)
    if not isinstance(content, dict) or not isinstance(content.get("questions"), list):
        raise ValueError('Es fehlt die Liste "questions"')
    title = str(content.get("title") or path.stem)
    entries = []
    for number, item in enumerate(content["questions"], 1):
        try:
            if not isinstance(item, dict):
                raise ValueError("kein Objekt")
            entries.append(_entry(item, title, path.parent))
        except (ValueError, TypeError) as err:
            raise ValueError(f"Frage {number}: {err}") from None
    return entries


def import_file(bank, path):
    """Read one file into the bank. Returns (new questions, questions in the file, areas)."""
    entries = read_json(path)
    with bank.connect() as db:
        new = sum(insert(db, IMPORT_SOURCE, *entry) for entry in entries)
        bank.tag(db)
        stage_levels(db, [entry[2] for entry in entries])
    return new, len(entries), sorted({entry[0] for entry in entries})


def stage_levels(db, questions):
    """Use the level of an imported file as difficulty stage; an existing rating stays."""
    for question in questions:
        row = db.execute("SELECT uid, area, level FROM questions WHERE language='Deutsch' AND question=? "
                         "AND source=?", (question, IMPORT_SOURCE)).fetchone()
        if row is None or row[0] is None or row[1] == "Schätzen mit Zahl" or row[2] not in data.LEVELS:
            continue
        db.execute("INSERT OR IGNORE INTO stages (uid, stage) VALUES (?, ?)",
                   (row[0], data.LEVELS.index(row[2]) + 1))


class Watcher:
    """Reads new and changed JSON files of the import folder."""

    def __init__(self, bank):
        self.bank = bank
        self.folder = Path(bank.path).parent / FOLDER
        self.folder.mkdir(exist_ok=True)
        self.stamps = {}

    def scan(self):
        """One message per file that changed since the last call: (text, worked)."""
        messages = []
        for path in [*sorted(self.folder.glob("*.json")), *sorted(EXTRA_FOLDER.glob("*.json"))]:
            try:
                info = path.stat()
                stamp = (info.st_mtime_ns, info.st_size)
                if self.stamps.get(str(path)) == stamp:
                    continue
                self.stamps[str(path)] = stamp
                new, total, _ = import_file(self.bank, path)
                if new:
                    messages.append((f"Quiz {path.name}: {new} neue von {total} Fragen übernommen.", True))
            except (OSError, ValueError, RecursionError) as err:
                messages.append((f"Quiz {path.name} nicht übernommen: {err}", False))
        return messages
