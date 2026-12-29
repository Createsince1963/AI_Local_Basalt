"""SQLite store for all results (school, practice, quiz, model tests). No Qt imports here.

The database is results/results.db next to the program. The folder ignores itself in git, so that names and
results of family members never reach the public repository.
"""
import csv
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY, time TEXT NOT NULL, kind TEXT NOT NULL, profile TEXT NOT NULL DEFAULT '',
    mode TEXT DEFAULT '', subject TEXT DEFAULT '', area TEXT DEFAULT '', topic TEXT DEFAULT '',
    points REAL, max_points REAL, correct INTEGER, total INTEGER, grade REAL, seconds REAL, model TEXT DEFAULT '', level TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS sessions_kind ON sessions (kind, profile, time);
CREATE TABLE IF NOT EXISTS items (
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE, number INTEGER, question TEXT,
    type TEXT, answer TEXT, solution TEXT, points REAL, max_points REAL, feedback TEXT);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS activity (
    profile TEXT NOT NULL, day TEXT NOT NULL, seconds REAL NOT NULL DEFAULT 0, PRIMARY KEY (profile, day));
"""
COLUMNS = ("time", "kind", "profile", "mode", "subject", "area", "topic", "points", "max_points", "correct",
           "total", "grade", "seconds", "model", "level")
ITEM_COLUMNS = ("question", "type", "answer", "solution", "points", "max_points", "feedback")


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def iso(german):
    """'dd.mm.yyyy HH:MM' of the old JSON files to the sortable form; unknown text becomes now."""
    try:
        return time.strftime("%Y-%m-%d %H:%M:00", time.strptime(german, "%d.%m.%Y %H:%M"))
    except (ValueError, TypeError):
        return now()


def german(stamp):
    return f"{stamp[8:10]}.{stamp[5:7]}.{stamp[:4]} {stamp[11:16]}"


def percent(row):
    """Share of one session in percent, from points if a maximum exists, else from right answers."""
    if row.get("max_points"):
        return 100 * (row.get("points") or 0) / row["max_points"]
    if row.get("total"):
        return 100 * (row.get("correct") or 0) / row["total"]
    return None


class ResultsDB:
    def __init__(self, folder):
        self.folder = Path(folder) / "results"
        self.folder.mkdir(exist_ok=True)
        ignore = self.folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
        self.path = self.folder / "results.db"
        with self.connect() as db:
            db.executescript(SCHEMA)
            if "level" not in [c["name"] for c in db.execute("PRAGMA table_info(sessions)")]:
                db.execute("ALTER TABLE sessions ADD COLUMN level TEXT DEFAULT ''")      # older databases

    @contextmanager
    def connect(self):
        """One short transaction; the file is never held open, so several windows can share it."""
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def _insert(self, db, kind, items, values):
        row = {"time": now(), "profile": "", **values, "kind": kind}
        names = [c for c in COLUMNS if c in row]
        cursor = db.execute(f"INSERT INTO sessions ({','.join(names)}) VALUES ({','.join('?' * len(names))})",
                            [row[c] for c in names])
        db.executemany(f"INSERT INTO items (session_id,number,{','.join(ITEM_COLUMNS)}) VALUES (?,?,?,?,?,?,?,?,?)",
                       [(cursor.lastrowid, n, *(item.get(c) for c in ITEM_COLUMNS)) for n, item in enumerate(items, 1)])
        return cursor.lastrowid

    def add(self, kind, items=(), **values):
        with self.connect() as db:
            return self._insert(db, kind, items, values)

    def import_once(self, key, rows):
        """Take over old data exactly once. rows: function returning (kind, values) pairs."""
        with self.connect() as db:
            if db.execute("SELECT 1 FROM meta WHERE key=?", (key,)).fetchone():
                return
            for kind, values in rows():
                self._insert(db, kind, (), values)
            db.execute("INSERT INTO meta VALUES (?,?)", (key, now()))

    def add_activity(self, profile, day, seconds):
        """Add actively worked seconds to one day ('yyyy-mm-dd') of a profile."""
        with self.connect() as db:
            db.execute("INSERT INTO activity (profile, day, seconds) VALUES (?,?,?) "
                       "ON CONFLICT (profile, day) DO UPDATE SET seconds = seconds + excluded.seconds",
                       (profile, day, seconds))

    def activity(self, profile):
        """{day: seconds} of a profile."""
        with self.connect() as db:
            found = db.execute("SELECT day, seconds FROM activity WHERE profile=? ORDER BY day", (profile,))
            return {row["day"]: row["seconds"] for row in found}

    def delete_activity(self, profile):
        with self.connect() as db:
            db.execute("DELETE FROM activity WHERE profile=?", (profile,))

    def rows(self, *kinds, profile=None):
        """Sessions of the given kinds as dicts, oldest first."""
        query = f"SELECT * FROM sessions WHERE kind IN ({','.join('?' * len(kinds))})"
        values = list(kinds)
        if profile is not None:
            query += " AND profile=?"
            values.append(profile)
        with self.connect() as db:
            return [dict(r) for r in db.execute(query + " ORDER BY time, id", values)]

    def items(self, session_id):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM items WHERE session_id=? ORDER BY number",
                                                (session_id,))]

    def delete_profile(self, profile, *kinds):
        with self.connect() as db:
            db.execute(f"DELETE FROM sessions WHERE profile=? AND kind IN ({','.join('?' * len(kinds))})",
                       (profile, *kinds))

    def export_activity(self, name, days):
        """Working time per day for Excel: day; minutes."""
        safe = "".join(c if c.isalnum() or c in " _-" else "_" for c in name).strip() or "zeit"
        path = self.folder / f"{safe}.csv"
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(("day", "minutes"))
            writer.writerows((day, str(round(seconds / 60, 1)).replace(".", ",")) for day, seconds in days.items())
        return path

    def export_csv(self, name, rows):
        """Write rows for Excel (semicolon, decimal comma) into the results folder; returns the path."""
        safe = "".join(c if c.isalnum() or c in " _-" else "_" for c in name).strip() or "export"
        path = self.folder / f"{safe}.csv"
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(COLUMNS)
            for row in rows:
                writer.writerow([str(v).replace(".", ",") if isinstance(v, float) else
                                 "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v
                                 for v in (row.get(c) for c in COLUMNS)])
        return path
