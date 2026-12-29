"""Stored quiz questions: from the AI, from CSV files and from the Open Trivia Database. No Qt imports here.

Open Trivia Database (https://opentdb.com) questions are licensed CC BY-SA 4.0.
"""
import csv
import json
import random
import sqlite3
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import quiz_data as data
import quiz_guess
import quiz_uid

API = "https://opentdb.com/"
PAUSE = 5.5                       # the service accepts one request every five seconds
CREDIT = "Open Trivia Database (CC BY-SA 4.0)"
STAGES = {"easy": "Anfänger", "medium": "Normal", "hard": "Spezialist"}
# start of the English category name -> area of the quiz
CATEGORIES = (("Geography", "Geographie"), ("History", "Geschichte"), ("Sports", "Sport"),
              ("Animals", "Natur und Tiere"), ("Science & Nature", "Natur und Tiere"),
              ("Science: Mathematics", "Mathematik"), ("Science:", "Wissenschaft und Technik"),
              ("Entertainment: Music", "Musik"), ("Entertainment: Film", "Film und Bücher"),
              ("Entertainment: Books", "Film und Bücher"), ("Entertainment: Television", "Film und Bücher"),
              ("Art", "Kunst und Kultur"), ("Mythology", "Kunst und Kultur"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY, language TEXT NOT NULL, area TEXT NOT NULL, level TEXT NOT NULL,
    question TEXT NOT NULL, answer TEXT NOT NULL, wrong TEXT NOT NULL, explanation TEXT DEFAULT '',
    source TEXT DEFAULT '', uid INTEGER, UNIQUE (language, question));
CREATE TABLE IF NOT EXISTS seen_uid (player TEXT NOT NULL, uid INTEGER NOT NULL, times INTEGER NOT NULL,
    answered INTEGER NOT NULL DEFAULT 0, "right" INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (player, uid));
CREATE TABLE IF NOT EXISTS seen (player TEXT NOT NULL, question_id INTEGER NOT NULL, times INTEGER NOT NULL,
    PRIMARY KEY (player, question_id));
CREATE TABLE IF NOT EXISTS pool (
    id INTEGER PRIMARY KEY, kind TEXT NOT NULL, grp TEXT NOT NULL, name TEXT NOT NULL, data TEXT NOT NULL,
    UNIQUE (kind, grp, name));
CREATE TABLE IF NOT EXISTS pool_seen (player TEXT NOT NULL, item_id INTEGER NOT NULL, times INTEGER NOT NULL,
    PRIMARY KEY (player, item_id));
"""


class Bank:
    def __init__(self, folder):
        folder = Path(folder) / "quiz_data"
        folder.mkdir(exist_ok=True)
        ignore = folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
        self.path = folder / "questions.db"
        with self.connect() as db:
            db.executescript(SCHEMA)
            columns = [c["name"] for c in db.execute("PRAGMA table_info(seen)")]
            for name in ("answered", "right"):               # older databases
                if name not in columns:
                    db.execute(f'ALTER TABLE seen ADD COLUMN "{name}" INTEGER NOT NULL DEFAULT 0')
            quiz_uid.upgrade(db)
            quiz_uid.add_business(db, folder.parent)
            quiz_guess.add(db)

    @contextmanager
    def connect(self):
        """One short transaction, so that the window and the tablet server can share the file."""
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, language, questions, source):
        """questions: dicts with area, level, question, options, correct, explanation. Returns how many are new."""
        rows = []
        for q in questions:
            wrong = [o for i, o in enumerate(q["options"]) if i != q["correct"]]
            rows.append((language, q.get("area") or "Allgemeinwissen", q.get("level") or data.LEVELS[1],
                         q["question"], q["options"][q["correct"]], json.dumps(wrong, ensure_ascii=False),
                         q.get("explanation", ""), source, q.get("uid")))
        new = 0
        with self.connect() as db:
            for row in rows:
                uid = row[-1]                        # a translation keeps the number of its original
                if db.execute("INSERT OR IGNORE INTO questions (language,area,level,question,answer,wrong,"
                              "explanation,source,uid) VALUES (?,?,?,?,?,?,?,?,?)", row).rowcount > 0:
                    new += 1
                elif uid:                            # the text is there already: then it is the same question
                    old = db.execute("SELECT uid, answer FROM questions WHERE language = ? AND question = ?",
                                     (row[0], row[3])).fetchone()
                    if old and data.text_key(old["answer"]) == data.text_key(row[4]):
                        quiz_uid.merge(db, old["uid"], uid)
            quiz_uid.tag_topics(db)
        return new

    @staticmethod
    def _filter(area, level, four):
        if area == data.BUSINESS_AREA:                       # "high skill" has its own stages
            query, values = "area = ?", [area]
        elif area == quiz_guess.AREA:                        # built-in sentences, the same on every stage
            query, values = "source = ?", [quiz_guess.SOURCE]
        else:
            query = "level = ? AND area <> ? AND uid NOT IN (SELECT uid FROM topics WHERE topic = ?)"
            values = [level, data.BUSINESS_AREA, "Videospiele"]           # video games are never asked
            if area not in ("Allgemeinwissen", data.MIXED):
                query += " AND (area = ? OR uid IN (SELECT uid FROM topics WHERE topic = ?))"
                values += [area, area]
        if four:                                             # the million quiz and its jokers need four answers
            query += " AND wrong LIKE '%,%'"
        return query, values

    def draw(self, language, area, level, count, player, four=False):
        """Up to `count` questions by chance that this player has never had, in no language.

        One round never holds the same question twice and, while there is enough choice, no answer twice.
        The areas "Allgemeinwissen" and "Alle Bereiche" take questions from every area.
        "Fragenverlauf zurücksetzen" makes all questions new again.
        """
        query, values = self._filter(area, level, four)
        with self.connect() as db:
            found = db.execute(f"SELECT * FROM questions WHERE language = ? AND {query} "
                               "AND uid NOT IN (SELECT uid FROM seen_uid WHERE player = ?) ORDER BY RANDOM()",
                               [language, *values, player]).fetchall()
        keys = {data.text_key(q) for q in self.asked(player, language)}
        fresh = [r for r in found if data.text_key(r["question"]) not in keys]
        return [self.shape(r) for r in self._unlike(fresh, count)]

    @staticmethod
    def shape(r):
        """A stored row as a question of a round, the answers in random order."""
        options = [r["answer"], *json.loads(r["wrong"])]
        random.shuffle(options)
        return {"question": r["question"], "options": options, "correct": options.index(r["answer"]),
                "explanation": r["explanation"], "level": r["level"], "area": r["area"], "uid": r["uid"]}

    def untranslated(self, language, area, level, count, player, four=False):
        """German or English rows the player has never had and that do not exist in `language` yet."""
        if area in (data.BUSINESS_AREA, quiz_guess.AREA):     # a translation would give the answer away
            return []
        query, values = self._filter(area, level, four)
        with self.connect() as db:
            rows = db.execute(
                f"SELECT * FROM questions WHERE language IN ('Englisch','Deutsch') AND language <> ? AND {query} "
                "AND uid NOT IN (SELECT uid FROM seen_uid WHERE player = ?) "
                "AND uid NOT IN (SELECT uid FROM questions WHERE language = ?) "
                "ORDER BY language <> 'Englisch', RANDOM() LIMIT ?",
                [language, *values, player, language, count * 2]).fetchall()
        return list({r["uid"]: r for r in rows}.values())[:count]

    def by_uid(self, language, uid):
        with self.connect() as db:
            row = db.execute("SELECT * FROM questions WHERE language = ? AND uid = ?", (language, uid)).fetchone()
        return self.shape(row) if row else None

    @staticmethod
    def _unlike(found, count):
        """The first `count` rows with different questions and, if possible, different answers."""
        rows, spare, questions, answers = [], [], set(), set()
        for r in found:
            if len(rows) == count:
                break
            question, answer = data.text_key(r["question"]), data.text_key(r["answer"])
            if question in questions or r["uid"] in [x["uid"] for x in rows]:
                continue
            yes_no = len(json.loads(r["wrong"])) == 1       # true or false: answers repeat by nature
            if answer in answers and not yes_no:
                spare.append(r)
                continue
            rows.append(r)
            questions.add(question)
            answers.add(answer)
        for r in spare:                                     # too little choice for different answers
            if len(rows) < count and data.text_key(r["question"]) not in questions:
                rows.append(r)
                questions.add(data.text_key(r["question"]))
        return rows

    @staticmethod
    def _uid(db, language, question):
        """Number of a question; the text is looked up in its own language first."""
        row = db.execute("SELECT uid FROM questions WHERE question = ? ORDER BY language = ? DESC LIMIT 1",
                         (question, language)).fetchone()
        return row["uid"] if row else None

    def answered(self, player, language, question, right):
        """Count one answer of a question this player has been shown."""
        with self.connect() as db:
            db.execute('UPDATE seen_uid SET answered = answered + 1, "right" = "right" + ? '
                       "WHERE player = ? AND uid = ?",
                       (int(bool(right)), player, self._uid(db, language, question)))

    def history(self, player, language, question):
        """(how often shown, how often answered, how often right) of one question, in any language."""
        with self.connect() as db:
            row = db.execute('SELECT times, answered, "right" FROM seen_uid WHERE player = ? AND uid = ?',
                             (player, self._uid(db, language, question))).fetchone()
        return tuple(row) if row else (0, 0, 0)

    def asked(self, player, language):
        """Texts in `language` of the questions this player has had; the AI must not write them again."""
        with self.connect() as db:
            rows = db.execute("SELECT q.question FROM seen_uid s JOIN questions q ON q.uid = s.uid "
                              "WHERE s.player = ? AND q.language = ?", (player, language)).fetchall()
        return [r["question"] for r in rows]

    def reset(self, player):
        """Start over: forget which questions and words this player has had."""
        with self.connect() as db:
            db.execute("DELETE FROM seen WHERE player = ?", (player,))
            db.execute("DELETE FROM seen_uid WHERE player = ?", (player,))
            db.execute("DELETE FROM pool_seen WHERE player = ? AND item_id IN "
                       "(SELECT id FROM pool WHERE kind = 'word')", (player,))

    def seen(self, player, language, question):
        with self.connect() as db:
            uid = self._uid(db, language, question)
            if uid:
                db.execute("INSERT INTO seen_uid (player, uid, times) VALUES (?,?,1) "
                           "ON CONFLICT (player, uid) DO UPDATE SET times = times + 1", (player, uid))

    @staticmethod
    def _group(group):
        return json.dumps([str(part).strip().casefold() for part in group], ensure_ascii=False)

    def put(self, kind, group, items, name):
        """Keep vocabulary or school questions; `name` is the field that makes an item unique."""
        rows = [(kind, self._group(group), item[name], json.dumps(item, ensure_ascii=False)) for item in items]
        with self.connect() as db:
            db.executemany("INSERT OR IGNORE INTO pool (kind, grp, name, data) VALUES (?,?,?,?)", rows)

    def times(self, player, kind, group):
        """{name: how often this player has seen it} for the items of one group."""
        with self.connect() as db:
            rows = db.execute("SELECT p.name, s.times FROM pool p JOIN pool_seen s ON s.item_id = p.id "
                              "WHERE s.player = ? AND p.kind = ? AND p.grp = ?",
                              (player, kind, self._group(group))).fetchall()
        return {r["name"]: r["times"] for r in rows}

    def take(self, kind, group, count, player, unseen=False):
        """Stored items, least seen by this player first; with `unseen` only ones never shown to the player."""
        query = ("SELECT p.data FROM pool p LEFT JOIN pool_seen s ON s.item_id = p.id AND s.player = ? "
                 "WHERE p.kind = ? AND p.grp = ?" + (" AND s.times IS NULL" if unseen else "")
                 + " ORDER BY COALESCE(s.times, 0), RANDOM() LIMIT ?")
        with self.connect() as db:
            rows = db.execute(query, (player, kind, self._group(group), count)).fetchall()
        return [json.loads(row["data"]) for row in rows]

    def mark(self, player, kind, group, name):
        with self.connect() as db:
            db.execute("INSERT INTO pool_seen (player, item_id, times) SELECT ?, id, 1 FROM pool "
                       "WHERE kind = ? AND grp = ? AND name = ? "
                       "ON CONFLICT (player, item_id) DO UPDATE SET times = times + 1",
                       (player, kind, self._group(group), name))

    def count(self, language=None):
        with self.connect() as db:
            if language:
                return db.execute("SELECT COUNT(*) FROM questions WHERE language = ?", (language,)).fetchone()[0]
            return db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]


def read_csv(path):
    """(complete questions, incomplete ones, number of unusable lines) of a CSV file saved by Excel.

    Columns: Bereich, Stufe, Frage, Richtig, Falsch1, Falsch2, Falsch3, Erklärung, Sprache (optional).
    Incomplete ones have a question and its answer but not three wrong answers.
    """
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")                     # "CSV" of a German Excel
    lines = text.splitlines()
    delimiter = ";" if lines and lines[0].count(";") >= lines[0].count(",") else ","
    complete, incomplete, unusable = [], [], 0
    for row in csv.DictReader(lines, delimiter=delimiter):
        row = {(k or "").strip().casefold(): v.strip() for k, v in row.items() if isinstance(v, str)}
        question, answer = row.get("frage", ""), row.get("richtig", "")
        if not question or not answer:
            unusable += 1
            continue
        level = row.get("stufe", "")
        item = {"language": row.get("sprache") or "Deutsch", "area": row.get("bereich") or "Allgemeinwissen",
                "level": level if level in data.LEVELS else data.LEVELS[1], "question": question,
                "answer": answer, "explanation": row.get("erklärung", "")}
        wrong = [row.get(f"falsch{i}", "") for i in (1, 2, 3)]
        if all(wrong) and len({answer, *wrong}) == 4:
            complete.append(dict(item, options=[answer, *wrong], correct=0))
        else:
            incomplete.append(item)
    return complete, incomplete, unusable


def _get(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.loads(response.read(2_000_000))


def convert(item):
    """One entry of the service (url3986 encoded) as a question of the bank."""
    text = {k: urllib.parse.unquote(item[k]) for k in ("category", "difficulty", "question", "correct_answer")}
    wrong = [urllib.parse.unquote(w) for w in item["incorrect_answers"]]
    area = next((a for start, a in CATEGORIES if text["category"].startswith(start)), "Allgemeinwissen")
    return {"area": area, "level": STAGES.get(text["difficulty"], "Normal"), "question": text["question"],
            "options": [text["correct_answer"], *wrong], "correct": 0, "explanation": ""}


def fetch_english(bank, amount, stopped=lambda: False, tell=lambda text: None, get=_get, wait=time.sleep):
    """Load up to `amount` English questions (four answers or true/false); returns how many were new."""
    token = get(API + "api_token.php?command=request").get("token", "")
    new, loaded, limited, size = 0, 0, 0, 50
    while loaded < amount and not stopped():
        tell(f"Englische Fragen werden geladen: {loaded} bisher …")
        wait(PAUSE)
        answer = get(f"{API}api.php?amount={size}&encode=url3986&token={token}")
        code = answer.get("response_code")
        if code == 5 and limited < 5:                    # asked too fast
            limited += 1
            continue
        if code in (1, 4) and size > 1:                  # fewer left than asked for: take smaller portions
            size //= 2
            continue
        if code != 0 or not answer.get("results"):       # the service has nothing further
            break
        limited = 0
        items = [convert(item) for item in answer["results"]]
        new += bank.add("Englisch", items, CREDIT)
        loaded += len(items)
    return new
