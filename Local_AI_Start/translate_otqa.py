"""Batches for translating OpenTriviaQA into German; "Persönlichkeiten" and "Länder und Welt" come first.

Same commands and line format as translate_rest.py: next [count] | save <file> | status
"""
import json
import sys
from pathlib import Path

import quiz_bank
import translate_rest as rest

rest.SOURCES = "source LIKE 'OpenTriviaQA%' AND language = 'Englisch'"
rest.OPEN = rest.SOURCES + " AND NOT EXISTS (SELECT 1 FROM translated t WHERE t.question_id = questions.id)"
FIRST = "uid IN (SELECT uid FROM topics WHERE topic IN ('Persönlichkeiten', 'Länder und Welt'))"


def show_next(bank, count):
    with bank.connect() as db:
        rows = db.execute(f"SELECT * FROM questions WHERE {rest.OPEN} ORDER BY {FIRST} DESC, id LIMIT ?",
                          (count,)).fetchall()
    for r in rows:
        extra = [r["explanation"]] if r["explanation"] else []
        print("|".join([str(r["id"]), r["question"], r["answer"], *json.loads(r["wrong"]), *extra]))


if __name__ == "__main__":
    bank = quiz_bank.Bank(Path(__file__).resolve().parent)
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command == "next":
        show_next(bank, int(sys.argv[2]) if len(sys.argv) > 2 else 80)
    elif command == "save":
        rest.save(bank, sys.argv[2])
    else:
        rest.status(bank)
