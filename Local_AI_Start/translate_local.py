"""Translate the open English quiz questions into German with the local model server.

Reuses quiz_extra.translate; built-in questions (which already have a German version) are skipped.

Usage:
    python translate_local.py status
    python translate_local.py test [count]   translate a sample and write uebersetzung_probe.md
    python translate_local.py run            translate everything that is still open
Progress is stored batch by batch; stop with Ctrl+C and start again at any time.
"""
import json
import sqlite3
import sys
import time
from pathlib import Path

import quiz_ai
import quiz_bank
import quiz_extra
import school_ai

BASE = Path(__file__).resolve().parent
SERVERS = ((8081, "qwen4std"), (8080, "qwen4-35b-a3b-compact"))      # Basalt, Strata
WANTED = ("OpenTriviaQA", "The Trivia API", "Who Wants to Be a Millionaire", "millionaire-quiz-game")
FIRST_TOPICS = ("Persönlichkeiten", "Länder und Welt")
TITLE_RULE = ("\nWichtig:\n"
              "- Werktitel (Filme, Bücher, Serien, Lieder) nur in der offiziellen deutschen Fassung angeben. "
              "Im Zweifel den Originaltitel stehen lassen, nicht raten; niemals wörtlich übersetzen, niemals Titel "
              "erfinden und auch keinen Untertitel oder Zusatz dazuerfinden.\n"
              "- Namen und kaputte Sonderzeichen reparieren, aber niemals eine neue Schreibweise erfinden.\n"
              "- Treu übersetzen: den Satz nicht umformulieren, den Satztyp nicht ändern (Aussage bleibt Aussage), "
              "nichts hinzufügen oder weglassen.\n"
              "- Redensarten sinngemäß übertragen, nicht wörtlich.\n"
              "- Wortspiele, Buchstabenrätsel und Fragen zur englischen Sprache nicht übersetzen, im Original "
              "stehen lassen.\n"
              "- Die Reihenfolge der Antworten und welche Antwort richtig ist, nicht verändern; die erste "
              "Antwort bleibt die richtige.\n"
              "- Maßeinheiten (Fuß, Zoll, Meilen, Pfund, Grad Fahrenheit usw.) nur umrechnen, wenn alle "
              "Antwortoptionen danach noch eindeutig sind; sonst originals stehen lassen.\n"
              "- Alles ins Deutsche übersetzen, außer Eigennamen, Werktitel und den Ausnahmen oben; keine "
              "englischen Wörter stehen lassen.\n"
              "- Songtexte und Zitate in Fragen (z. B. Lyric-Zitate) niemals übersetzen, im Original stehen lassen.\n"
              "- Auf das Geschlecht achten: bei einer Frau 'ihre/ihr', niemals 'seine/sein'.")

_all_pending = quiz_extra.pending
_ask = quiz_ai.ask


def wanted(bank):
    """Open questions from the sources without a German version, preferred topics first."""
    rows = [r for r in _all_pending(bank) if r["source"].startswith(WANTED)]
    with bank.connect() as db:
        marks = ",".join("?" * len(FIRST_TOPICS))
        first = {r[0] for r in db.execute(f"SELECT uid FROM topics WHERE topic IN ({marks})", FIRST_TOPICS)}
    return sorted(rows, key=lambda r: r["uid"] not in first)


def find_server():
    for port, model in SERVERS:
        try:
            quiz_ai.ai.chat(port, model, [{"role": "user", "content": "Antworte nur mit: ok"}],
                            max_tokens=20, thinking=0, timeout=120)
            return port, model
        except Exception as err:                                     # try the next server
            print(f"Port {port}: {err}")
    sys.exit("No local model server answers. Start Basalt (8081) or Strata (8080) first.")


def backup(bank):
    target = bank.path.with_name("questions_vor_ki_uebersetzung.db")
    if target.exists():
        return
    source, copy = sqlite3.connect(bank.path), sqlite3.connect(target)
    with copy:
        source.backup(copy)
    source.close()
    copy.close()
    print(f"Backup written: {target.name}")


def keep_awake():
    """Stop Windows from going to sleep while this process runs."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)


def write_sample(bank, rows):
    lines = ["# Translation sample", ""]
    with bank.connect() as db:
        for r in rows:
            german = db.execute("SELECT question, answer, wrong FROM questions WHERE uid = ? AND language = "
                                "'Deutsch'", (r["uid"],)).fetchone()
            lines.append(f"## id {r['id']}")
            lines.append(f"- EN: {r['question']} | {r['answer']} | {' | '.join(json.loads(r['wrong']))}")
            lines.append("- DE: NOT TRANSLATED" if german is None else
                         f"- DE: {german[0]} | {german[1]} | {' | '.join(json.loads(german[2]))}")
            lines.append("")
    (BASE / "uebersetzung_probe.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    bank = quiz_bank.Bank(BASE)
    rows = wanted(bank)
    print(f"Open: {len(rows)}")
    if command not in ("test", "run"):
        return
    backup(bank)
    keep_awake()
    port, model = find_server()
    print(f"Server: port {port}, model {model}")
    school_ai.reset_usage()

    def tell(text):
        used = school_ai.usage()
        print(f"{text} | Tokens: {used['prompt'] + used['completion']:,}", flush=True)
    sample = rows[:int(sys.argv[2]) if len(sys.argv) > 2 else 100] if command == "test" else None
    if sample is None:
        quiz_extra.pending = wanted
    else:
        ids = {r["id"] for r in sample}
        quiz_extra.pending = lambda b: [r for r in wanted(b) if r["id"] in ids]
    quiz_ai.ask = lambda port, model, prompt, *a, **k: _ask(port, model, prompt + TITLE_RULE, *a, **k)
    started = time.time()
    try:
        done = quiz_extra.translate(bank, port, model, tell=tell)
    except KeyboardInterrupt:
        print("Stopped. Everything translated so far is saved.")
        return
    finally:
        if sample is not None:
            write_sample(bank, sample)
    seconds = time.time() - started
    print(f"Translated {done} questions in {seconds / 60:.1f} minutes. Still open: {len(wanted(bank))}")
    used = school_ai.usage()
    entry = (f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {command}: {done} Fragen | "
             f"Prompt {used['prompt']:,} + Completion {used['completion']:,} = "
             f"{used['prompt'] + used['completion']:,} Tokens | {seconds / 60:.1f} min | "
             f"{used['calls']} Aufrufe\n")
    with open(BASE / "token_protokoll.txt", "a", encoding="utf-8") as log:
        log.write(entry)
    print(f"Token-Protokoll: {entry.strip()}")
    if sample is not None and done:
        print(f"Estimate for the rest: {seconds / done * len(wanted(bank)) / 3600:.1f} hours. "
              "See uebersetzung_probe.md")


if __name__ == "__main__":
    main()
