"""Batches for translating the Trivia API and Open Trivia Database questions (done by Claude).

Usage:
    python translate_rest.py next [count]   save nothing, print the next open questions
    python translate_rest.py save <file>    line format: id|question|right|wrong...|[explanation]
    python translate_rest.py status
The explanation field is only present when the English question has one.
"""
import json
import sys
from pathlib import Path

import quiz_bank

SOURCES = "(source LIKE 'The Trivia API%' OR source LIKE 'Open Trivia Data%') AND language = 'Englisch'"
OPEN = SOURCES + " AND NOT EXISTS (SELECT 1 FROM translated t WHERE t.question_id = questions.id)"
CREDIT_SUFFIX = ", übersetzt von Claude"


def status(bank):
    with bank.connect() as db:
        total = db.execute(f"SELECT COUNT(*) FROM questions WHERE {SOURCES}").fetchone()[0]
        left = db.execute(f"SELECT COUNT(*) FROM questions WHERE {OPEN}").fetchone()[0]
    print(f"{100 * (total - left) / total:.1f} % fertig: {total - left} von {total}, offen {left}")


def show_next(bank, count):
    with bank.connect() as db:
        rows = db.execute(f"SELECT * FROM questions WHERE {OPEN} ORDER BY id LIMIT ?", (count,)).fetchall()
    for r in rows:
        extra = [r["explanation"]] if r["explanation"] else []
        print("|".join([str(r["id"]), r["question"], r["answer"], *json.loads(r["wrong"]), *extra]))


def save(bank, path):
    stored, rejected = 0, []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("|")]
        with bank.connect() as db:
            row = db.execute(f"SELECT * FROM questions WHERE id = ? AND {OPEN}", (int(parts[0]),)).fetchone()
        if not row:
            continue
        n = len(json.loads(row["wrong"])) + 1
        fields = 2 + n + (1 if row["explanation"] else 0)
        options = parts[2:2 + n]
        if len(parts) != fields or not all(parts[:2 + n]) or len(set(options)) != n:
            rejected.append(parts[0])
            continue
        bank.add("Deutsch", [{"area": row["area"], "level": row["level"], "question": parts[1],
                              "options": options, "correct": 0, "uid": row["uid"],
                              "explanation": parts[2 + n] if row["explanation"] else ""}],
                 row["source"] + CREDIT_SUFFIX)
        with bank.connect() as db:
            db.execute("INSERT OR IGNORE INTO translated (question_id) VALUES (?)", (row["id"],))
        stored += 1
    print(f"gespeichert: {stored}, abgelehnt: {rejected}")
    status(bank)


if __name__ == "__main__":
    bank = quiz_bank.Bank(Path(__file__).resolve().parent)
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command == "next":
        show_next(bank, int(sys.argv[2]) if len(sys.argv) > 2 else 80)
    elif command == "save":
        save(bank, sys.argv[2])
    else:
        status(bank)
