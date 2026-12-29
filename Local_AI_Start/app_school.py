"""School on the phone: explain a topic, or one question at a time with grading. No Qt imports here."""
import json
import threading

import quiz_data as data
import school_ai
from school_subjects import SUBJECTS


class School:
    def __init__(self, here):
        self.folder = here
        self.lock = threading.RLock()
        self.sessions = {}

    def subjects(self):
        merged = {s: {a: list(t) for a, t in areas.items()} for s, areas in SUBJECTS.items()}
        try:
            own = json.loads((self.folder / "school_data" / "subjects.json").read_text(encoding="utf-8"))
            for subject, areas in own.items():
                for area, topics in areas.items():
                    known = merged.setdefault(subject, {}).setdefault(area, [])
                    known.extend(t for t in topics if t not in known)
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        return merged

    def session(self, key):
        return self.sessions.setdefault(key, {"busy": False, "text": "", "question": None, "where": None,
                                              "result": None, "previous": [], "error": ""})

    def view(self, key, target):
        with self.lock:
            s = self.session(key)
            q = s["question"]
            state = {"busy": s["busy"], "text": s["text"], "error": s["error"], "ready": bool(target.get("ready")),
                     "model": target.get("title", ""), "subjects": self.subjects(), "levels": data.LEVELS,
                     "question": None, "result": s["result"]}
            if q:                                            # the solution only after the answer
                state["question"] = {"text": q["question"], "options": q.get("options"), "type": q["type"]}
                if s["result"]:
                    state["solution"] = q["solution"]
            return state

    def act(self, key, action, request, target):
        with self.lock:
            s = self.session(key)
            if s["busy"]:
                return self.view(key, target)
            if not target.get("ready"):
                s["error"] = "Am PC zuerst das Modell starten."
                return self.view(key, target)
            port, model = target["port"], target["alias"]
            if action in ("explain", "ask"):
                subjects = self.subjects()
                subject = request.get("subject")
                if subject not in subjects:
                    return self.view(key, target)
                level = request.get("level")
                where = {"subject": subject, "area": str(request.get("area") or "")[:80],
                         "topic": str(request.get("topic") or "")[:200],
                         "level": level if level in data.LEVELS else data.LEVELS[1]}
                kind = request.get("kind") if request.get("kind") in school_ai.TYPES else "mc"
                s.update(where=where, question=None, result=None, text="", error="")
                if action == "explain":
                    work = lambda: {"text": school_ai.chat(
                        port, model, [{"role": "system", "content": school_ai.SYSTEM},
                                      {"role": "user", "content": school_ai.context(where) +
                                       "\n\nErkläre das Thema verständlich mit einem Beispiel."}])}
                else:
                    previous = list(s["previous"])
                    work = lambda: {"question": school_ai.make_question(port, model, where, kind, previous)}
            elif action == "answer" and s["question"] and not s["result"]:
                question, where, answer = s["question"], s["where"], request.get("answer")
                if question["type"] != "mc":
                    answer = str(answer or "")[:4000]
                s["error"] = ""
                work = lambda: {"result": school_ai.grade_answer(port, model, where, question, answer)}
            else:
                return self.view(key, target)
            s["busy"] = True
            threading.Thread(target=self.run, args=(s, work), daemon=True).start()
            return self.view(key, target)

    def run(self, s, work):
        try:
            found = work()
        except Exception as err:             # shown on the phone; the server must keep running
            found = {"error": str(err)}
        with self.lock:
            s.update(found, busy=False)
            if found.get("question"):
                s["previous"] = (s["previous"] + [found["question"]["question"]])[-10:]
