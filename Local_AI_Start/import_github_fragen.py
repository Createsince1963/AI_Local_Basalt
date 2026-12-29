"""Import the converted GitHub question collections into the quiz bank (safe to run twice).

OpenTrivia by David Dingess, CC BY 4.0, https://github.com/David-Dingess/OpenTrivia
OpenTriviaQA, CC BY-SA 4.0, https://github.com/uberspot/OpenTriviaQA
Changes: filtered to four-answer questions and assigned to the quiz areas and stages.
"""
import json
import sqlite3
from pathlib import Path

import quiz_bank

CREDITS = {"OpenTrivia": "OpenTrivia by David Dingess (CC BY 4.0)",
           "OpenTriviaQA": "OpenTriviaQA (CC BY-SA 4.0)"}

folder = Path(__file__).resolve().parent
bank = quiz_bank.Bank(folder)
backup = folder / "quiz_data" / "questions_vor_github.db"
if not backup.exists():
    source, target = sqlite3.connect(bank.path), sqlite3.connect(backup)
    with target:
        source.backup(target)
    source.close()
    target.close()

items = json.loads((folder / "github_fragen.json").read_text(encoding="utf-8"))
before = bank.count("Englisch")
for key, credit in CREDITS.items():
    print(key, "neu:", bank.add("Englisch", [q for q in items if q["source"] == key], credit))
print("Englisch vorher:", before, "jetzt:", bank.count("Englisch"))
