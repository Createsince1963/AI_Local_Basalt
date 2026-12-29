"""Profiles, test history and user-defined subjects of the school module. No Qt imports here.

Everything lives in school_data/ next to the program. The folder ignores itself in git, so that names and
results of family members never reach the public repository.
"""
import json
import time
from pathlib import Path

from results_db import ResultsDB, german, iso
from school_subjects import SUBJECTS

DEFAULT_PROFILES = ("David", "Mama", "Papa")          # the first one is selected when the window opens


class Store:
    def __init__(self, folder):
        self.folder = Path(folder) / "school_data"
        self.folder.mkdir(exist_ok=True)
        ignore = self.folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
        self.profiles = self._load("profiles.json", {})
        self.custom = self._load("subjects.json", {})
        self.db = ResultsDB(folder)
        self.db.import_once("school_json", self._old_results)
        self.db.import_once("school_default_profiles", self._default_profiles)

    def _default_profiles(self):
        """Created once; a profile that is deleted later stays deleted."""
        for name in DEFAULT_PROFILES:
            self.add_profile(name)
        return ()                       # no old results to take over

    def _old_results(self):
        """Histories that earlier versions kept in profiles.json (the file stays as it is)."""
        for name, profile in self.profiles.items():
            for r in profile.get("history", []):
                yield "school", {"time": iso(r.get("time")), "profile": name, "subject": r.get("subject", ""),
                                 "area": r.get("area", ""), "topic": r.get("topic", ""), "points": r.get("points"),
                                 "max_points": r.get("max"), "grade": r.get("grade"), "model": r.get("model", "")}

    def _load(self, name, default):
        path = self.folder / name
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            path.replace(path.with_suffix(".damaged"))      # keep the file instead of overwriting it
            return default

    def _save(self, name, data):
        temp = self.folder / (name + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.folder / name)

    # -------------------------------------------------------- subjects
    def subjects(self):
        """Defaults merged with the user's own entries: subject -> area -> topics."""
        merged = {s: {a: list(t) for a, t in areas.items()} for s, areas in SUBJECTS.items()}
        for subject, areas in self.custom.items():
            for area, topics in areas.items():
                known = merged.setdefault(subject, {}).setdefault(area, [])
                known.extend(t for t in topics if t not in known)
        return merged

    def remember(self, subject, area, topic):
        areas = self.custom.setdefault(subject, {})
        if area:
            topics = areas.setdefault(area, [])
            if topic and topic not in topics:
                topics.append(topic)
        self._save("subjects.json", self.custom)

    def last(self, profile):
        """What this profile learned last time: {subject, area, topic, level}."""
        return self._load("last.json", {}).get(profile, {})

    def set_last(self, profile, where):
        data = self._load("last.json", {})
        if profile and data.get(profile) != where:
            data[profile] = where
            self._save("last.json", data)

    # -------------------------------------------------------- profiles
    def add_profile(self, name):
        self.profiles.setdefault(name, {"history": []})
        self._save("profiles.json", self.profiles)

    def delete_profile(self, name):
        self.profiles.pop(name, None)
        self._save("profiles.json", self.profiles)
        self.db.delete_profile(name, "school", "practice")
        self.db.delete_activity(name)

    def add_result(self, name, result, items=(), kind="school"):
        self.add_profile(name)
        values = dict(result)
        values["max_points"] = values.pop("max")
        self.db.add(kind, items, profile=name, **values)

    def sessions(self, name):
        """Tests and checked practice questions of one profile, oldest first."""
        return self.db.rows("school", "practice", profile=name)

    def history(self, name):
        return [{**r, "time": german(r["time"]), "max": int(r["max_points"] or 0)} for r in self.sessions(name)]

    def weak_areas(self, name):
        """(percent, subject, area) per learning area, weakest first."""
        totals = {}
        for r in self.history(name):
            got, most = totals.get((r["subject"], r["area"]), (0, 0))
            totals[(r["subject"], r["area"])] = (got + r["points"], most + r["max"])
        return sorted((100 * got / most, s, a) for (s, a), (got, most) in totals.items() if most)


def grade(points, most):
    """Linear estimate of a German school grade (1.0 to 6.0). Teachers use their own scales."""
    return round(6 - 5 * points / most, 1) if most else None
