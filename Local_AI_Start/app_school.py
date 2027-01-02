"""School on the phone with everything of the PC window: learn, practise, test, progress, writing. No Qt imports here.

It works on the same data as school_panel.py: profiles and results in school_data/ and results/results.db,
stored questions in the question bank, drafts in quiz_data/texte/<profile>/. Model work runs in a thread per
phone session; the page polls while "busy" is set. Solutions leave the PC only after an answer.
"""
import re
import threading
import time
from datetime import date, datetime

import school_ai as ai
import school_import
import school_texts as texts
from school_rank import DAILY_GOAL, RANKS, stats
from school_store import Store, grade

SOURCES = ("Vorrat, Rest von der KI", "Nur Vorrat", "Nur neu von der KI")
STYLES = (("✨ Erklär's mir", "Erkläre das Schritt für Schritt mit einem Beispiel."),
          ("🧒 Ganz einfach", "Erkläre das so einfach wie möglich, mit Alltagssprache und kurzen Sätzen."),
          ("🎮 Gaming-Beispiel", "Erkläre das mit einem Beispiel aus Videospielen."),
          ("⚽ Sport-Beispiel", "Erkläre das mit einem Beispiel aus dem Sport."),
          ("⚡ In 3 Punkten", "Fasse das Wichtigste in genau drei kurzen Punkten zusammen."))
ASKING = ("explain", "follow", "why", "hint", "help")           # answers that are shown while they are written


class Cancelled(Exception):
    pass


def fresh():
    return {"busy": False, "stop": False, "note": "", "error": "", "profile": "", "lesson": "", "messages": [],
            "practice": None, "streak": 0, "session": [0, 0], "test": None, "out": "", "proposal": "",
            "seen": 0.0, "job": 0}


def number(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError, OverflowError):
        return default


class School:
    def __init__(self, here, bank=None, clock=time.monotonic):
        self.folder, self.bank, self.clock = here, bank, clock
        self.lock = threading.RLock()
        self.sessions = {}
        self._store = None

    @property
    def store(self):
        if self._store is None:
            self._store = Store(self.folder)
        return self._store

    def session(self, key):
        s = self.sessions.setdefault(key, fresh())
        if s["profile"] not in self.profiles():
            names = self.profiles()
            s.update(profile="David" if "David" in names else names[0] if names else "")
        return s

    def profiles(self):
        with self.lock:
            self.store.profiles = self.store._load("profiles.json", self.store.profiles)   # the PC may add some
            return sorted(self.store.profiles)

    # -------------------------------------------------------- what the page may see
    def view(self, key, target):
        with self.lock:
            s = self.session(key)
            state = {"busy": s["busy"], "note": s["note"], "error": s["error"], "ready": bool(target.get("ready")),
                     "model": target.get("title", ""), "profile": s["profile"], "lesson": s["lesson"],
                     "asked": bool(s["messages"]), "out": s["out"], "proposal": s["proposal"],
                     "practice": self.practice_view(s), "test": self.test_view(s),
                     "streak": s["streak"], "session": s["session"]}
            state["hero"] = self.hero(s["profile"])
            return state

    def hero(self, profile):
        if not profile:
            return None
        found = stats(self.store.sessions(profile))
        minutes = round(self.store.db.activity(profile).get(date.today().isoformat(), 0) / 60)
        low = RANKS[found["level"] - 1][0]
        return {**found, "goal": DAILY_GOAL, "minutes": minutes, "low": low}

    def setup(self, key):
        """Everything that changes seldom: lists for the fields and the last choice of the profile."""
        with self.lock:
            s = self.session(key)
            return {"profiles": self.profiles(), "profile": s["profile"], "subjects": self.store.subjects(),
                    "levels": list(ai.LEVEL_HINTS), "grades": ai.GRADES, "sources": SOURCES, "types": ai.TYPES,
                    "styles": [name for name, _ in STYLES], "last": self.store.last(s["profile"]),
                    "languages": texts.LANGUAGES, "kinds": list(texts.KINDS),
                    "actions": [[k, v[0]] for k, v in texts.ACTIONS.items()]}

    def practice_view(self, s):
        p = s["practice"]
        if not p:
            return None
        q, result = p["question"], p["result"]
        shown = {"number": p["number"], "text": q["question"], "type": q["type"], "options": q.get("options"),
                 "result": result, "answer": p["answer"]}
        if result:                                              # the solution only after the answer
            shown.update(solution=q["solution"], correct=q.get("correct"), most=q["points"])
        return shown

    def test_view(self, s):
        t = s["test"]
        if not t:
            return None
        shown = {"number": t["number"], "left": None,
                 "questions": [{"text": q["question"], "type": q["type"], "options": q.get("options"),
                                "points": q["points"]} for q in t["questions"]]}
        if t["limit"] and not t["results"]:
            shown["left"] = max(0, round(t["started"] + t["limit"] - self.clock()))
        if t["results"]:
            shown.update(summary=t["summary"], results=[
                {"result": r, "answer": self.given(q, a), "solution": q["solution"], "most": q["points"]}
                for q, a, r in zip(t["questions"], t["answers"], t["results"])])
        return shown

    @staticmethod
    def given(question, answer):
        if question["type"] == "mc":
            return question["options"][answer] if type(answer) is int and 0 <= answer < 4 else ""
        return str(answer or "")

    # -------------------------------------------------------- history and drafts
    def history(self, key):
        with self.lock:
            name = self.session(key)["profile"]
            rows = self.store.history(name) if name else []
            weak = [f"{s} – {a} ({p:.0f} %)" for p, s, a in self.store.weak_areas(name) if p < 70][:3] if name else []
        listed = [{"time": r["time"], "mode": r["mode"] or "Test", "subject": r["subject"], "area": r["area"],
                   "level": r["level"] or "", "points": r["points"], "max": r["max"], "grade": r["grade"]}
                  for r in rows]
        tests = [round(100 * r["points"] / r["max"]) for r in rows if r["kind"] == "school" and r["max"]]
        subjects = {}
        for r in rows:
            if r["max"]:
                found = subjects.setdefault(r["subject"], [0, 0])
                found[0] += r["points"] or 0
                found[1] += r["max"]
        notes = [r["grade"] for r in rows if r["kind"] == "school" and r["grade"]]
        return {"rows": listed[::-1][:60], "weak": weak, "trend": tests[-20:], "total": len(listed),
                "tests": len(tests), "average": round(sum(tests) / len(tests)) if tests else None,
                "best": min(notes, default=None),
                "share": round(100 * sum(p for p, _ in subjects.values()) / sum(m for _, m in subjects.values()))
                if subjects else None,
                "subjects": sorted(([name, round(100 * p / m)] for name, (p, m) in subjects.items()),
                                   key=lambda x: x[1])}

    def drafts(self, key, request):
        """List, open and save the own texts of the writing workshop."""
        with self.lock:
            name = self.session(key)["profile"]
            store = texts.Drafts(self.folder)
            if not name:
                return {"drafts": [], "name": "", "draft": None}
            wanted = str(request.get("name") or "")
            if wanted and not re.fullmatch(r"[\w-]{1,60}\.json", wanted):
                wanted = ""
            draft = None
            if request.get("do") == "save":
                text = str(request.get("text") or "")[:60_000]
                language, kind = request.get("language"), request.get("kind")
                if text.strip() or wanted:
                    wanted = wanted or datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json"
                    try:
                        store.save(name, wanted, {
                            "title": str(request.get("title") or "")[:200].strip(), "text": text,
                            "language": language if language in texts.LANGUAGES else texts.LANGUAGES[0],
                            "kind": kind if kind in texts.KINDS else list(texts.KINDS)[-1],
                            "changed": datetime.now().isoformat(timespec="seconds")})
                    except OSError as err:
                        return {"error": f"Text nicht gespeichert: {err}"}
            elif request.get("do") == "open" and wanted:
                draft = store.load(name, wanted)
            return {"drafts": store.names(name), "name": wanted, "draft": draft}

    # -------------------------------------------------------- actions
    def act(self, key, action, request, target):
        if action == "setup":
            return self.setup(key)
        if action == "history":
            return self.history(key)
        if action == "drafts":
            return self.drafts(key, request)
        with self.lock:
            s = self.session(key)
            self.work_time(s)
            if action == "profile":
                name = " ".join(str(request.get("name") or "").split())[:40]
                if name and not s["busy"]:
                    self.store.add_profile(name)
                    self.sessions[key] = {**fresh(), "profile": name}
                return self.setup(key)
            if action == "stop":
                s.update(stop=True, busy=False, note="Abgebrochen.", job=s["job"] + 1)
            elif not s["busy"]:
                s.update(error="", note="")
                work = getattr(self, "do_" + action, None) if action.isalpha() or action.startswith("test_") else None
                if work:
                    work(s, request, target)
            return self.view(key, target)

    def work_time(self, s):
        """Active time for "Heute aktiv": gaps between actions, idle pauses are not counted."""
        now = self.clock()
        gap, s["seen"] = now - s["seen"], now
        if s["profile"] and 0 < gap <= 120:
            self.store.db.add_activity(s["profile"], date.today().isoformat(), gap)

    def where(self, request):
        """The chosen subject, area, topic and level, or None."""
        subject = " ".join(str(request.get("subject") or "").split())[:80]
        area = " ".join(str(request.get("area") or "").split())[:80]
        if not subject or not area:
            return None
        level = request.get("level")
        return {"subject": subject, "area": area, "topic": " ".join(str(request.get("topic") or "").split())[:200],
                "level": level if level in ai.LEVEL_HINTS else "Normal", "klasse": ai.grade_of(request)}

    def model(self, s, target):
        if target.get("ready"):
            return True
        s["error"] = "Am PC zuerst den Server starten und warten, bis das Modell bereit ist."
        return False

    def start(self, s, note, work, done):
        """Run work(stopped, tell) in a thread; done(result) is called with the lock held."""
        s.update(busy=True, stop=False, note=note, job=s["job"] + 1)
        job = s["job"]

        def stopped():
            return s["job"] != job

        def tell(text):
            with self.lock:
                if not stopped():
                    s["note"] = text

        def run():
            try:
                result = work(stopped, tell)
            except Exception as err:             # shown on the phone; the server must keep running
                with self.lock:
                    if not stopped():
                        s.update(busy=False, note="", error=str(err) or "Abgebrochen.")
                return
            with self.lock:
                if not stopped():
                    s.update(busy=False, note="")
                    try:
                        done(result)
                    except Exception as err:
                        s["error"] = f"Fehler: {err}"

        threading.Thread(target=run, daemon=True).start()

    def write(self, s, target, messages, field, head="", thinking=None, done=lambda text: None):
        """A streamed answer of the model, shown while it grows in s[field]."""
        def work(stopped, tell):
            def show(text):
                with self.lock:
                    if not stopped():
                        s[field] = head + text
            return ai.chat(target["port"], target["alias"], messages, stopped=stopped, on_text=show,
                           thinking=thinking)

        def finished(text):
            s[field] = head + text
            done(text)

        self.start(s, "Die KI schreibt …", work, finished)

    # ---------------------------------------- learn
    def lesson(self, s, target, prompt, head=""):
        messages = s["messages"] + [{"role": "user", "content": prompt}]

        def done(text):
            s["messages"] = (messages + [{"role": "assistant", "content": text}])[:1] + messages[1:][-6:] + \
                            [{"role": "assistant", "content": text}]

        self.write(s, target, messages, "lesson", head, done=done)

    def do_explain(self, s, request, target):
        where = self.where(request)
        if not where:
            s["error"] = "Bitte Fach und Lernbereich wählen."
            return
        if not self.model(s, target):
            return
        how = STYLES[number(request.get("how"), 0, len(STYLES) - 1, 0)][1]
        self.store.set_last(s["profile"], where)
        s.update(messages=[{"role": "system", "content": ai.SYSTEM}], lesson="")
        self.lesson(s, target, ai.context(where) + f"\n\n{how} "
                    "Stelle am Ende zwei kurze Verständnisfragen, ohne die Lösung zu verraten. "
                    "Schreibe kurze Sätze, gliedere in kleine Absätze mit Zwischenüberschriften und Listen.")

    def do_follow(self, s, request, target):
        text = str(request.get("text") or "").strip()[:2000]
        if not text:
            return
        if not s["messages"]:
            s["error"] = "Zuerst ein Thema erklären lassen."
        elif self.model(s, target):
            self.lesson(s, target, text, head=s["lesson"] + f"\n\n---\n\n**Frage:** {text}\n\n")

    def do_why(self, s, request, target):
        p = s["practice"]
        if not p or not self.model(s, target):
            return
        q = p["question"]
        right = q["options"][q["correct"]] if q["type"] == "mc" else q["solution"]
        s.update(messages=[{"role": "system", "content": ai.SYSTEM}], lesson="")
        self.lesson(s, target, ai.context(p["where"]) + f"\n\nFrage: {q['question']}\nRichtige Antwort: {right}\n"
                    "Erkläre kurz und motivierend, warum das so ist, und gib eine Eselsbrücke. Ist die "
                    "angegebene Antwort falsch, sage das.")

    # ---------------------------------------- practise
    @staticmethod
    def stock_group(where, kind):
        # the same keys as the PC window, so that both use one stock
        return (where["subject"], where["area"], where["topic"], ai.stock_level(where), kind)

    def stored(self, player, where, kind, count, source):
        if source == 2 or not self.bank:
            return []
        found = self.bank.take("school", school_import.group(where, kind), count, player)
        if len(found) < count:
            found += self.bank.take("school", self.stock_group(where, kind), count - len(found), player, unseen=True)
        return found

    def mark_seen(self, player, where, question):
        if self.bank:
            for group in (self.stock_group(where, question["type"]), school_import.group(where, question["type"])):
                self.bank.mark(player, "school", group, question["question"])

    def keep(self, where, question):
        if self.bank:
            try:
                self.bank.put("school", self.stock_group(where, question["type"]), [question], "question")
            except Exception:
                pass                                    # it is still used, only not stored

    def do_ask(self, s, request, target):
        where = self.where(request)
        if not where:
            s["error"] = "Bitte Fach und Lernbereich wählen."
            return
        kind = request.get("kind") if request.get("kind") in ai.TYPES else "mc"
        source = number(request.get("source"), 0, 2, 0)
        number_now = s["practice"]["number"] + 1 if s["practice"] else 1
        previous = [s["practice"]["question"]["question"]] if s["practice"] else []
        self.store.set_last(s["profile"], where)

        def show(question):
            self.mark_seen(s["profile"], where, question)
            s["practice"] = {"number": number_now, "question": question, "where": where, "result": None,
                             "answer": None}
            s["out"] = ""

        found = self.stored(s["profile"], where, kind, 1, source)
        if found:
            show(found[0])
        elif source == 1:
            s["error"] = "Keine neue Frage dazu im Vorrat."
        elif self.model(s, target):
            def work(stopped, tell):
                question = ai.make_question(target["port"], target["alias"], where, kind, previous, stopped)
                self.keep(where, question)
                return question
            self.start(s, "Deine nächste Frage entsteht …", work, show)

    def do_hint(self, s, request, target):
        p = s["practice"]
        if not p or p["result"] or not self.model(s, target):
            return
        q, where = p["question"], p["where"]
        language = ai.LANGUAGES.get(where["subject"], "Deutsch")
        options = ("\nAntwortmöglichkeiten: " + " | ".join(q["options"])) if q["type"] == "mc" else ""
        prompt = (f"{ai.context(where)}\n\nEin Schüler braucht eine Hilfestellung zu dieser Aufgabe:\n"
                  f"{q['question']}{options}\n\nSchreibe die Hilfe vollständig auf {language}, in sehr "
                  "einfachen Worten: Umschreibe, worum es geht, erkläre schwierige Wörter mit anderen Wörtern und "
                  "gib einen Denkanstoß. Verrate auf keinen Fall die Lösung und sage nicht, welche Antwort richtig "
                  "ist. Höchstens vier kurze Sätze, jeder Satz in einer eigenen Zeile.")
        s["out"] = ""
        self.write(s, target, [{"role": "system", "content": ai.SYSTEM}, {"role": "user", "content": prompt}],
                   "out", f"### 💡 Hilfe ({language})\n\n", thinking=0)

    def item(self, question, answer, result):
        return {"question": question["question"], "type": question["type"], "answer": self.given(question, answer),
                "solution": question["solution"], "points": result["points"], "max_points": question["points"],
                "feedback": result["feedback"]}

    def save_result(self, s, profile, values, items, kind):
        if not profile:
            return
        try:
            self.store.add_result(profile, values, items, kind)
        except Exception as err:
            s["error"] = f"Ergebnis nicht gespeichert: {err}"

    def do_answer(self, s, request, target):
        p = s["practice"]
        if not p or p["result"] or request.get("number") != p["number"]:
            return
        q, where, answer = p["question"], p["where"], request.get("answer")
        if q["type"] == "mc":
            if type(answer) is not int or not 0 <= answer < 4:
                return
        else:
            answer = str(answer or "")[:4000]
        profile = s["profile"]

        def done(result):
            right = result["points"] == q["points"]
            p.update(result=result, answer=answer)
            s["streak"] = s["streak"] + 1 if right else 0
            s["session"] = [s["session"][0] + right, s["session"][1] + 1]
            self.save_result(s, profile, {**where, "mode": "Prüfen", "points": result["points"], "max": q["points"],
                                          "correct": int(right), "total": 1, "model": target.get("alias", "")},
                             [self.item(q, answer, result)], "practice")

        if q["type"] == "mc":                               # graded without the model
            done(ai.grade_answer(None, None, where, q, answer))
        elif self.model(s, target):
            self.start(s, "Die KI prüft die Antwort …", lambda stopped, tell: ai.grade_answer(
                target["port"], target["alias"], where, q, answer, stopped), done)

    # ---------------------------------------- test
    def do_test_start(self, s, request, target):
        where = self.where(request)
        if not where:
            s["error"] = "Bitte Fach und Lernbereich wählen."
            return
        if not s["profile"]:
            s["error"] = "Zuerst ein Profil anlegen, damit das Ergebnis gespeichert wird."
            return
        chosen = request.get("kinds") if isinstance(request.get("kinds"), list) else []
        kinds = [k for k in ai.TYPES if k in chosen]
        if where["subject"] not in ai.CALC_SUBJECTS and len(kinds) > 1:
            kinds = [k for k in kinds if k != "calc"]
        if not kinds:
            s["error"] = "Mindestens einen Fragetyp wählen."
            return
        count, minutes = number(request.get("count"), 1, 30, 8), number(request.get("minutes"), 0, 180, 0)
        source, profile = number(request.get("source"), 0, 2, 0), s["profile"]
        wanted = [kinds[i % len(kinds)] for i in range(count)]
        stock = {kind: self.stored(profile, where, kind, wanted.count(kind), source) for kind in kinds}
        missing = sum(max(0, wanted.count(kind) - len(stock[kind])) for kind in kinds)
        if source == 1 and missing:
            s["error"] = f"Im Vorrat fehlen {missing} von {count} neuen Fragen."
            return
        if missing and not self.model(s, target):
            return
        self.store.set_last(profile, where)
        s["test"] = None

        def work(stopped, tell):
            questions = []
            for i, kind in enumerate(wanted):
                if stopped():
                    raise Cancelled()
                tell(f"Frage {i + 1} von {count} wird erstellt …")
                if stock[kind]:
                    questions.append(stock[kind].pop())
                    continue
                previous = [q["question"][:160] for q in questions + [x for found in stock.values() for x in found]]
                questions.append(ai.make_question(target["port"], target["alias"], where, kind, previous, stopped))
                self.keep(where, questions[-1])
            return questions

        def done(questions):
            for question in questions:
                self.mark_seen(profile, where, question)
            s["test"] = {"number": s["job"], "questions": questions, "where": where, "profile": profile,
                         "limit": minutes * 60, "started": self.clock(), "answers": None, "results": None,
                         "summary": ""}

        if missing:
            self.start(s, "Der Test wird erstellt …", work, done)
        else:
            done(work(lambda: False, lambda text: None))

    def do_test_submit(self, s, request, target):
        t = s["test"]
        if not t or t["results"] or request.get("number") != t["number"]:
            return
        given = request.get("answers")
        if not isinstance(given, list) or len(given) != len(t["questions"]):
            return
        answers = [(a if type(a) is int else -1) if q["type"] == "mc" else str(a or "")[:4000]
                   for q, a in zip(t["questions"], given)]
        if any(q["type"] != "mc" and a.strip() for q, a in zip(t["questions"], answers)) and not self.model(s, target):
            return
        seconds = round(self.clock() - t["started"])

        def work(stopped, tell):
            results = []
            for i, (q, a) in enumerate(zip(t["questions"], answers)):
                if stopped():
                    raise Cancelled()
                tell(f"Bewerte Frage {i + 1} von {len(answers)} …")
                try:
                    results.append(ai.grade_answer(target.get("port"), target.get("alias"), t["where"], q, a, stopped))
                except Exception:
                    if stopped():
                        raise
                    results.append(None)          # one failed grading must not lose the whole test
            return results

        def done(results):
            graded = [(q, r) for q, r in zip(t["questions"], results) if r]
            if len(graded) < len(results):
                s["error"] = "Nicht alle Fragen wurden bewertet. „Abgeben“ versucht es erneut."
                return
            points, most = sum(r["points"] for _, r in graded), sum(q["points"] for q, _ in graded)
            note = grade(points, most)
            t.update(answers=answers, results=results,
                     summary=f"{points:g} von {most} Punkten" + (f" · Notenschätzung {note}" if note else ""))
            right = sum(r["points"] == q["points"] for q, r in graded)
            self.save_result(s, t["profile"], {
                **t["where"], "mode": "Test", "points": points, "max": most, "grade": note, "correct": right,
                "total": len(graded), "seconds": seconds, "model": target.get("alias", "")},
                [self.item(q, a, r) for q, a, r in zip(t["questions"], answers, results)], "school")

        if all(q["type"] == "mc" or not a.strip() for q, a in zip(t["questions"], answers)):
            done(work(lambda: False, lambda text: None))
        else:
            self.start(s, "Der Test wird bewertet …", work, done)

    def do_test_close(self, s, request, target):
        s["test"] = None

    # ---------------------------------------- writing
    def do_help(self, s, request, target):
        language = request.get("language") if request.get("language") in texts.LANGUAGES else texts.LANGUAGES[0]
        kind = request.get("kind") if request.get("kind") in texts.KINDS else list(texts.KINDS)[-1]
        level = request.get("level") if request.get("level") in ai.LEVEL_HINTS else "Normal"
        title = str(request.get("title") or "")[:200].strip()
        text = str(request.get("text") or "")[:60_000]
        marked = str(request.get("marked") or "")[:texts.CONTEXT]
        action = request.get("action")
        excerpt = (marked or text)[:texts.CONTEXT]
        if action in texts.ACTIONS:
            _, task, needs_text = texts.ACTIONS[action]
            if action == "continue":
                excerpt = text.rstrip()[-texts.CONTEXT:]
            elif action == "words" and marked:
                excerpt = f"{text[:texts.CONTEXT]}\n\nMarkiert: {marked}"
            if needs_text and not excerpt.strip():
                s["error"] = "Schreib zuerst ein paar Sätze, dann kann ich helfen."
                return
        elif action == "word" and str(request.get("wanted") or "").strip():
            task = texts.word_task(language, str(request["wanted"]).strip()[:200])
        elif action == "question" and str(request.get("question") or "").strip():
            task = f"Beantworte diese Frage des Schülers kurz: {str(request['question']).strip()[:500]}"
        else:
            return
        if not self.model(s, target):
            return
        s.update(out="", proposal="")
        self.write(s, target, texts.request(language, kind, title, level, task, excerpt), "out", thinking=0,
                   done=lambda answer: s.update(proposal=answer.strip() if action == "continue" else ""))
