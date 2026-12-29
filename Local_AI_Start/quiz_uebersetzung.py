"""Progress and batches for the German translation of the OpenTrivia questions (done by Claude).

Usage:
    python quiz_uebersetzung.py status          show progress
    python quiz_uebersetzung.py next [count]    print the next open questions, one per line
    python quiz_uebersetzung.py save <file>     store translations; line format:
                                                id|question|right answer|wrong|wrong|wrong|explanation
"""
import json
import sys
from pathlib import Path

import quiz_bank
import quiz_extra

SOURCE = "OpenTrivia by%"
CREDIT_SUFFIX = ", übersetzt von Claude"
OPEN = ("language = 'Englisch' AND source LIKE ? AND NOT EXISTS "
        "(SELECT 1 FROM translated t WHERE t.question_id = questions.id)")


def status(bank):
    with bank.connect() as db:
        total = db.execute("SELECT COUNT(*) FROM questions WHERE language = 'Englisch' AND source LIKE ?",
                           (SOURCE,)).fetchone()[0]
        left = db.execute(f"SELECT COUNT(*) FROM questions WHERE {OPEN}", (SOURCE,)).fetchone()[0]
    percent = 100 * (total - left) / total if total else 0
    print(f"{percent:.1f} % fertig: {total - left} von {total} übersetzt, {left} fehlen bis 100 %")


def show_next(bank, count):
    with bank.connect() as db:
        rows = db.execute(f"SELECT * FROM questions WHERE {OPEN} ORDER BY id LIMIT ?", (SOURCE, count)).fetchall()
    for r in rows:
        print("|".join([str(r["id"]), r["question"], r["answer"], *json.loads(r["wrong"]), r["explanation"]]))


def save(bank, path):
    stored, rejected = 0, []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 7 or not all(parts[:6]) or len(set(parts[2:6])) != 4:
            rejected.append(parts[0])
            continue
        with bank.connect() as db:
            row = db.execute(f"SELECT * FROM questions WHERE id = ? AND {OPEN}", (int(parts[0]), SOURCE)).fetchone()
        if not row:
            continue
        bank.add("Deutsch", [{"area": row["area"], "level": row["level"], "question": parts[1],
                              "options": parts[2:6], "correct": 0, "uid": row["uid"], "explanation": parts[6]}],
                 row["source"] + CREDIT_SUFFIX)
        with bank.connect() as db:
            db.execute("INSERT OR IGNORE INTO translated (question_id) VALUES (?)", (row["id"],))
        stored += 1
    print(f"gespeichert: {stored}, abgelehnt: {rejected}")
    status(bank)


if __name__ == "__main__":
    question_bank = quiz_bank.Bank(Path(__file__).resolve().parent)
    quiz_extra._prepare(question_bank)
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command == "next":
        show_next(question_bank, int(sys.argv[2]) if len(sys.argv) > 2 else 50)
    elif command == "save":
        save(question_bank, sys.argv[2])
    else:
        status(question_bank)
