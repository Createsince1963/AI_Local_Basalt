"""Build a review sample (uebersetzung_pruefung.md) from all translated questions.

Section A: questions that likely contain work titles (film/book/song/series) - the risky ones.
Section B: a random sample of the rest, so the overall quality can be judged.
Read-only: it never changes the database.
"""
import json
import random
import re
from pathlib import Path

import quiz_bank

BASE = Path(__file__).resolve().parent
TITLE_HINT = re.compile(
    r"\b(movie|film|song|album|book|novel|series|show|band|play|actor|actress|singer|"
    r"director|studio|record|single|musical|TV|television)\b", re.IGNORECASE)


def pairs(bank):
    """All (english, german) question pairs that were translated, ordered by id."""
    out = []
    with bank.connect() as db:
        rows = db.execute(
            "SELECT q.id, q.uid, q.question, q.answer, q.wrong, q.explanation "
            "FROM questions q JOIN translated t ON t.question_id = q.id "
            "WHERE q.language = 'Englisch' ORDER BY q.id").fetchall()
        for r in rows:
            german = db.execute(
                "SELECT question, answer, wrong FROM questions "
                "WHERE uid = ? AND language = 'Deutsch'", (r["uid"],)).fetchone()
            out.append((r, german))
    return out


def fmt(row, german):
    en = f"{row['question']} | {row['answer']} | {' | '.join(json.loads(row['wrong']))}"
    if german is None:
        de = "NOT TRANSLATED"
    else:
        de = f"{german[0]} | {german[1]} | {' | '.join(json.loads(german[2]))}"
    return en, de


TEST_FROM, TEST_TO = 3822, 4211      # ids der Testübersetzungen dieses Auftrags (neue Regeln)


def main():
    bank = quiz_bank.Bank(BASE)
    all_pairs = [(r, g) for r, g in pairs(bank) if TEST_FROM <= r["id"] <= TEST_TO]
    titled = [(r, g) for r, g in all_pairs if TITLE_HINT.search(r["question"] or "")]
    rest = [(r, g) for r, g in all_pairs if not TITLE_HINT.search(r["question"] or "")]
    random.seed(7)
    sample_titled = random.sample(titled, min(50, len(titled)))
    sample_rest = random.sample(rest, min(30, len(rest)))
    titled = sample_titled

    lines = ["# Übersetzungs-Prüfung — Testübersetzungen (neue Regeln)", "",
             f"{len(all_pairs)} Testübersetzungen (ids {TEST_FROM}–{TEST_TO}). "
             f"Teil A: {len(titled)} zufällige Fragen mit Werktitel-Bezug (die riskanten). "
             f"Teil B: {len(sample_rest)} zufällige weitere.", ""]
    lines.append("## Teil A — Fragen mit Werktiteln")
    lines.append("")
    for r, g in titled:
        en, de = fmt(r, g)
        lines.append(f"## id {r['id']}")
        lines.append(f"- EN: {en}")
        lines.append(f"- DE: {de}")
        lines.append("")
    lines.append("## Teil B — Zufallsstichprobe")
    lines.append("")
    for r, g in sample_rest:
        en, de = fmt(r, g)
        lines.append(f"## id {r['id']}")
        lines.append(f"- EN: {en}")
        lines.append(f"- DE: {de}")
        lines.append("")
    (BASE / "uebersetzung_pruefung.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Geschrieben: uebersetzung_pruefung.md — {len(titled)} Titel-Fragen, {len(sample_rest)} Zufallsfragen "
          f"aus {len(all_pairs)} übersetzt.")


if __name__ == "__main__":
    main()