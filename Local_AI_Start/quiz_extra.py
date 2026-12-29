"""Bulk download, German translation and AI export for the question bank. No Qt imports here.

The Trivia API (https://the-trivia-api.com) questions are licensed CC BY-NC 4.0: noncommercial use only.
"""
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import quiz_ai
import quiz_bank

API = "https://the-trivia-api.com/v2/questions"
CREDIT = "The Trivia API (CC BY-NC 4.0)"
TRANSLATED = ", übersetzt von der KI"
PAUSE = 0.5                 # the service allows 20 requests in 5 seconds without a key
BATCH = 8                   # questions per translation request
LEVELS = {"easy": "Anfänger", "medium": "Normal", "hard": "Spezialist"}
AREAS = {"music": "Musik", "sport_and_leisure": "Sport", "film_and_tv": "Film und Bücher",
         "arts_and_literature": "Kunst und Kultur", "history": "Geschichte",
         "science": "Wissenschaft und Technik", "geography": "Geographie",
         "society_and_culture": "Allgemeinwissen", "food_and_drink": "Allgemeinwissen",
         "general_knowledge": "Allgemeinwissen"}


def _get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "QuizLaura/1.0 (private family quiz)"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read(2_000_000))


def convert(item):
    return {"area": AREAS.get(item.get("category"), "Allgemeinwissen"),
            "level": LEVELS.get(item.get("difficulty"), "Normal"),
            "question": item["question"]["text"].strip(),
            "options": [item["correctAnswer"], *item["incorrectAnswers"]], "correct": 0,
            "explanation": item.get("explanation") or ""}


def fetch_trivia_api(bank, stopped=lambda: False, tell=lambda text: None, get=_get, wait=time.sleep):
    """Load family-friendly questions per category and stage; returns how many were new.

    The service returns random questions, so a group is finished once several answers in a row
    bring almost nothing that was not received before.
    """
    known, new = set(), 0
    for category in AREAS:
        for difficulty in LEVELS:
            url = f"{API}?limit=50&contentFilter=family&categories={category}&difficulties={difficulty}"
            dry = failures = 0
            while dry < 4 and not stopped():
                wait(PAUSE)
                try:
                    answer = get(url)
                except urllib.error.HTTPError as err:
                    failures += 1
                    if err.code != 429 or failures > 5:
                        raise RuntimeError(f"The Trivia API antwortet mit Fehler {err.code}.") from err
                    wait(int(err.headers.get("Retry-After") or 10))
                    continue
                failures = 0
                fresh = [item for item in answer if item["id"] not in known]
                known.update(item["id"] for item in fresh)
                new += bank.add("Englisch", [convert(item) for item in fresh], CREDIT)
                tell(f"The Trivia API: {len(known)} Fragen empfangen, {new} neu …")
                if len(answer) < 50:        # the whole group fits into one answer
                    break
                dry = dry + 1 if len(fresh) < 3 else 0
    return new


def _prepare(bank):
    with bank.connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS translated (question_id INTEGER PRIMARY KEY)")


def pending(bank):
    """English questions without a translation; the curated sources come first."""
    _prepare(bank)
    with bank.connect() as db:
        return db.execute(
            "SELECT * FROM questions q WHERE language = 'Englisch' AND NOT EXISTS "
            "(SELECT 1 FROM translated t WHERE t.question_id = q.id) "
            "ORDER BY CASE WHEN source LIKE 'The Trivia API%' THEN 0 WHEN source LIKE 'Open Trivia Data%' THEN 1 "
            "WHEN source LIKE 'OpenTrivia by%' THEN 2 ELSE 3 END, id").fetchall()


def _request(port, model, rows, stopped, language="Deutsch"):
    items = [{"n": i, "q": r["question"], "a": [r["answer"], *json.loads(r["wrong"])], "e": r["explanation"]}
             for i, r in enumerate(rows)]
    prompt = (f"Übersetze diese Quizfragen in diese Sprache: {language}. q ist die Frage, a sind die Antworten, e ist die "
              "Erklärung. Behalte die Reihenfolge und Anzahl der Antworten. Eigennamen und Werktitel nur "
              "übersetzen, wenn es eine übliche deutsche Form gibt. Ergänze nichts.\n"
              f"{json.dumps(items, ensure_ascii=False)}\n"
              'Antworte nur mit JSON: {"items": [{"n": 0, "q": "...", "a": ["..."], "e": "..."}]}')

    def build(data):
        result = {}
        for item in data["items"]:
            index = int(item["n"])
            if not 0 <= index < len(rows):
                continue
            answers = [str(a).strip() for a in item["a"]]
            text = str(item["q"]).strip()
            expected = len(json.loads(rows[index]["wrong"])) + 1
            if text and all(answers) and len(answers) == expected == len(set(answers)):
                result[index] = {"area": rows[index]["area"], "level": rows[index]["level"], "question": text,
                                 "options": answers, "correct": 0, "uid": rows[index]["uid"],
                                 "explanation": str(item.get("e") or "").strip()}
        if not result:
            raise ValueError("keine brauchbare Übersetzung")
        return result

    return quiz_ai.ask(port, model, prompt, build, stopped, temperature=0.2)


def _pause(seconds, stopped, wait):
    for _ in range(seconds):
        if stopped():
            return
        wait(1)


def translate(bank, port, model, stopped=lambda: False, tell=lambda text: None, wait=time.sleep):
    """Translate until no question is left open. Returns how many were translated.

    Errors never end the run: failed questions come back in the next pass, one by one, and a silent
    server is asked again every 30 seconds. Only the user (stopped) ends it early, or three passes in
    which a responding model could not translate any of the remaining questions.
    """
    done = stuck = 0
    size = BATCH
    while not stopped():
        rows = pending(bank)
        if not rows:
            break
        stored = failures = start = 0
        while start < len(rows) and not stopped():
            total = done + len(rows) - start
            tell(f"Übersetzung: {100 * done / total:.1f} % ({done} fertig, {total - done} offen) …")
            batch = rows[start:start + size]
            start += size
            try:
                result = _request(port, model, batch, stopped)
            except (RuntimeError, OSError):
                failures += 1
                if failures >= 5 and not stopped():     # server probably gone: give it time
                    tell("Die KI antwortet nicht, neuer Versuch in 30 Sekunden …")
                    _pause(30, stopped, wait)
                continue
            failures = 0
            for index, question in result.items():
                bank.add("Deutsch", [question], batch[index]["source"] + TRANSLATED)
            with bank.connect() as db:
                db.executemany("INSERT OR IGNORE INTO translated (question_id) VALUES (?)",
                               [(batch[index]["id"],) for index in result])
            stored += len(result)
            done += len(result)
        stuck = stuck + 1 if not stored and size == 1 and failures < 5 else 0
        if stuck >= 3:
            break
        size = 1 if len(rows) - stored < 200 or not stored else BATCH
    return done


def fill(bank, port, model, name, language, area, levels, player, four, stored, stopped, tell):
    """Complete a round to len(levels) questions that the player never had.

    First stored German or English questions are translated into `name` (they keep their number), only
    then the model writes new ones.
    """
    result = list(stored)
    rows = bank.untranslated(name, area, levels[0], len(levels) - len(result), player, four)
    for start in range(0, len(rows), BATCH):
        if stopped():
            break
        batch = rows[start:start + BATCH]
        tell(f"Fragen werden übersetzt: {len(result)} von {len(levels)} fertig …")
        try:
            found = _request(port, model, batch, stopped, language)
        except (RuntimeError, OSError):
            continue
        for index, question in found.items():
            row = batch[index]
            bank.add(name, [question], row["source"] + TRANSLATED)
            if name == "Deutsch" and row["language"] == "Englisch":
                _prepare(bank)
                with bank.connect() as db:
                    db.execute("INSERT OR IGNORE INTO translated (question_id) VALUES (?)", (row["id"],))
            kept = bank.by_uid(name, row["uid"])
            if kept and len(result) < len(levels):
                result.append(kept)
    if len(result) < len(levels) and not stopped():
        result += quiz_ai.make_questions(
            port, model, area, language, levels[len(result):], stopped, tell,
            avoid=[*bank.asked(player, name), *(q["question"] for q in result)],
            checked=lambda found: bank.add(name, found, "KI"))
    return result


def export_jsonl(bank):
    """All questions as one JSON object per line, for use by an AI. Returns (path, count)."""
    path = Path(bank.path).parent / "fragen_export.jsonl"
    temp = path.with_suffix(".tmp")
    count = 0
    with bank.connect() as db, open(temp, "w", encoding="utf-8") as out:
        for r in db.execute("SELECT * FROM questions ORDER BY language, id"):
            out.write(json.dumps({"id": r["uid"], "language": r["language"], "area": r["area"], "level": r["level"],
                                  "question": r["question"], "answer": r["answer"],
                                  "wrong": json.loads(r["wrong"]), "explanation": r["explanation"],
                                  "source": r["source"]}, ensure_ascii=False) + "\n")
            count += 1
    temp.replace(path)
    return path, count
