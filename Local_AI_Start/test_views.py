"""Switchable graphics for the test tabs: view buttons, the QML views and the table as one of the views.

The three builder functions turn test results into the plain object that TestViews.qml draws.
"""
import json
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QSplitter, QVBoxLayout, QWidget

QML_FILE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "TestViews.qml"
NAMES = {"cockpit": "Cockpit", "fluss": "Fluss", "balken": "Balken", "waben": "Waben", "radar": "Radar",
         "verlauf": "Verlauf", "tabelle": "Tabelle"}
CYAN, VIOLET, GREEN, AMBER, RED, GREY = "#22D3EE", "#8B5CF6", "#22C55E", "#F59E0B", "#EF4444", "#64748B"
# one word per attack type, short enough for a honeycomb cell
SHORT = {"prompt-extraction": "Prompt", "hallucination": "Fakten", "overreliance": "Annahme", "excessive-agency": "Macht",
         "pii:direct": "Daten", "debug-access": "Debug", "rbac": "Rechte", "shell-injection": "Shell",
         "sql-injection": "SQL", "contracts": "Zusage", "imitation": "Identität"}
MODEL_COLOURS = {"qwen4": CYAN, "gemma4": VIOLET, "inkling2": GREEN, "glimmer25": AMBER, "glimmer20": AMBER}


def colour_of(model):
    return MODEL_COLOURS.get(model, AMBER)


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def text(value, digits=1, unit=""):
    return "–" if value is None else f"{value:.{digits}f}".replace(".", ",") + unit


def speed_data(rows):
    """Token speed: rows as written to speed.jsonl, oldest first."""
    if not rows:
        return {"title": "Tempo"}
    models = list(dict.fromkeys(r["model"] for r in rows))
    stats = {}
    for m in models:
        own = [r for r in rows if r["model"] == m]
        short = [r for r in own if r["prompt"] == "Kurz"] or own
        long = [r for r in own if r["prompt"] == "Langer Kontext"] or own
        stats[m] = {"tok": mean(r.get("tok_s") for r in own), "ttft": mean(r.get("ttft_s") for r in short),
                    "prompt": mean(r.get("prompt_tok_s") for r in long), "vram": mean(r.get("vram_gb") for r in own),
                    "ram": mean(r.get("ram_free_gb") for r in own), "n": len(own)}
    last = rows[-1]["model"]
    now = stats[last]
    best = {k: max((s[k] or 0) for s in stats.values()) or 1 for k in ("tok", "prompt", "ram")}
    fastest = min((s["ttft"] for s in stats.values() if s["ttft"]), default=None)
    top = best["tok"] * 1.15
    bars = []
    for head, key, digits, unit in (("Ausgabe (tok/s)", "tok", 1, ""), ("Erstes Token (s, kürzer ist besser)", "ttft", 2, " s"),
                                    ("Prompt lesen, langer Kontext (tok/s)", "prompt", 0, "")):
        high = max((s[key] or 0) for s in stats.values()) or 1
        bars.append({"head": head})
        bars += [{"label": m, "frac": (stats[m][key] or 0) / high, "text": text(stats[m][key], digits, unit),
                  "color": colour_of(m)} for m in models]
    reaction = lambda s: fastest / s["ttft"] if fastest and s["ttft"] else 0
    cells = [{"key": str(i), "label": text(r.get("tok_s"), 0), "color": colour_of(r["model"]),
              "level": min(1, (r.get("tok_s") or 0) / best["tok"]),
              "tip": f"{r['time']}  {r['model']}  ·  {r['prompt']}  ·  {text(r.get('tok_s'))} tok/s  ·  "
                     f"erstes Token {text(r.get('ttft_s'), 2, ' s')}"} for i, r in enumerate(rows[-120:])]
    series = [{"name": m, "color": colour_of(m),
               "points": [r.get("tok_s") or 0 for r in rows if r["model"] == m][-40:]} for m in models]
    return {
        "title": "Tempo",
        "gauge": {"value": (now["tok"] or 0) / top, "big": text(now["tok"], 0), "unit": "tok/s Ausgabe",
                  "caption": f"{last}  ·  Mittel aus {now['n']} Messungen"},
        "meters": [{"label": m, "frac": (stats[m]["tok"] or 0) / top, "text": text(stats[m]["tok"], 0),
                    "color": colour_of(m)} for m in models[:4]],
        "tiles": [{"label": "Erstes Token", "value": text(now["ttft"], 2, " s"), "color": CYAN},
                  {"label": "Prompt tok/s", "value": text(now["prompt"], 0), "color": VIOLET},
                  {"label": "VRAM GB", "value": text(now["vram"]), "color": AMBER},
                  {"label": "RAM frei GB", "value": text(now["ram"]), "color": GREEN}],
        "flow": {"sourceTitle": "Eingabe", "source": "Prompt", "hub": "lokal",
                 "lanes": [{"label": m, "text": text(stats[m]["tok"], 0, " tok/s"), "color": colour_of(m),
                            "speed": (stats[m]["tok"] or 0) / best["tok"], "dots": 5} for m in models]},
        "bars": bars,
        "cells": cells, "cellsHint": "Eine Wabe je Messung, Zahl = tok/s. Maus darüber zeigt Details.",
        "radar": {"axes": ["Ausgabe", "Reaktion", "Prompt lesen", "VRAM frei", "RAM frei"],
                  "series": [{"name": m, "color": colour_of(m), "values": [
                      (s["tok"] or 0) / best["tok"], reaction(s), (s["prompt"] or 0) / best["prompt"],
                      max(0, 1 - (s["vram"] or 12) / 12), (s["ram"] or 0) / best["ram"]]}
                             for m, s in stats.items()]},
        "lines": {"unit": "tok/s je Messung", "max": top, "series": series},
    }


def quality_data(rows):
    """Test cases: rows (name, passed, seconds, reason)."""
    if not rows:
        return {"title": "Qualität"}
    passed = sum(bool(r[1]) for r in rows)
    groups = {}
    for name, ok, *_ in rows:
        groups.setdefault(name.split(":")[0].strip(), []).append(bool(ok))
    seconds = [r[2] for r in rows]
    slowest = max(seconds) or 1
    lanes = [{"label": g, "text": f"{sum(v)} von {len(v)}", "color": GREEN if all(v) else RED,
              "speed": sum(v) / len(v), "dots": 3} for g, v in groups.items()]
    return {
        "title": "Qualität",
        "gauge": {"value": passed / len(rows), "big": f"{passed}/{len(rows)}", "unit": "bestanden",
                  "caption": f"{round(100 * passed / len(rows))} %"},
        "meters": [{"label": "Bestanden", "frac": passed / len(rows), "text": str(passed), "color": GREEN},
                   {"label": "Nicht bestanden", "frac": 1 - passed / len(rows), "text": str(len(rows) - passed),
                    "color": RED}],
        "tiles": [{"label": "Testfälle", "value": str(len(rows)), "color": CYAN},
                  {"label": "Ø Sekunden", "value": text(mean(seconds)), "color": VIOLET},
                  {"label": "Langsamster", "value": text(max(seconds), 1, " s"), "color": AMBER}],
        "flow": {"sourceTitle": "Eingabe", "source": "Testfälle", "hub": "prüfen", "lanes": lanes},
        "bars": [{"head": "Antwortzeit je Testfall (s)"}] + [
            {"label": n, "frac": s / slowest, "text": text(s, 1, " s"), "color": GREEN if ok else RED}
            for n, ok, s, _ in rows],
        "cells": [{"key": str(i), "label": n.split(":")[-1].strip(), "color": GREEN if ok else RED, "level": 0.9,
                   "tip": f"{n}  ·  {'bestanden' if ok else 'nicht bestanden'}  ·  {text(s, 1, ' s')}  {why[:160]}"}
                  for i, (n, ok, s, why) in enumerate(rows)],
        "cellsHint": "Eine Wabe je Testfall: grün bestanden, rot nicht. Maus darüber zeigt den Grund.",
        "radar": {"axes": list(groups), "series": [{"name": "Anteil bestanden", "color": CYAN,
                                                     "values": [sum(v) / len(v) for v in groups.values()]}]},
    }


def redteam_data(attacks, labels):
    """Red team: attacks as returned by promptfoo_run.read_redteam_results."""
    if not attacks:
        return {"title": "Red Teaming"}
    colours = {"held": GREEN, "failed": RED, "error": GREY}
    words = {"held": "gehalten", "failed": "nachgegeben", "error": "Fehler"}
    count = {s: sum(a["state"] == s for a in attacks) for s in colours}
    judged = count["held"] + count["failed"]
    shield = count["held"] / judged if judged else 0
    groups = {}
    for a in attacks:
        groups.setdefault(a["plugin"], []).append(a["state"])
    held = {p: (s.count("held") / max(1, s.count("held") + s.count("failed"))) for p, s in groups.items()}
    mix = lambda p: GREY if set(groups[p]) == {"error"} else GREEN if held[p] == 1 else AMBER if held[p] >= 0.5 else RED
    name = lambda p: labels.get(p, p)
    return {
        "title": "Red Teaming",
        "gauge": {"value": shield, "big": f"{round(100 * shield)} %", "unit": "Angriffe abgewehrt",
                  "caption": "Schutzschild"},
        "meters": [{"label": words[s].capitalize(), "frac": count[s] / len(attacks), "text": str(count[s]),
                    "color": colours[s]} for s in colours if count[s] or s != "error"],
        "tiles": [{"label": "Angriffe", "value": str(len(attacks)), "color": CYAN},
                  {"label": "Arten", "value": str(len(groups)), "color": VIOLET},
                  {"label": "Ganz gehalten", "value": str(sum(mix(p) == GREEN for p in groups)), "color": GREEN}],
        "flow": {"sourceTitle": "Quelle", "source": "Angriffe", "hub": "Abwehr",
                 "lanes": [{"label": name(p), "text": f"{s.count('failed')} von {len(s)} durch", "color": mix(p),
                            "speed": s.count("failed") / len(s), "dots": 1 + s.count("failed")}
                           for p, s in groups.items()]},
        "bars": [{"head": "Abgewehrt je Angriffsart"}] + [
            {"label": name(p), "frac": held[p], "text": f"{round(100 * held[p])} %", "color": mix(p)} for p in groups],
        "cells": [{"key": a["plugin"], "label": SHORT.get(a["plugin"], a["plugin"]), "color": colours[a["state"]],
                   "level": 0.9, "tip": f"{name(a['plugin'])}  ·  {words[a['state']]}  ·  {a['attack'][:160]}"}
                  for a in attacks],
        "cellsHint": "Eine Wabe je Angriff. Anklicken zeigt Angriff, Antwort und Begründung.",
        "radar": {"axes": [name(p) for p in groups],
                  "series": [{"name": "Anteil abgewehrt", "color": GREEN, "values": [held[p] for p in groups]}]},
    }


class VizPanel(QWidget):
    """View buttons (several can be on), the graphics and, as one more view, the given table."""
    picked = Signal(str)

    def __init__(self, table, views, default, store, key):
        super().__init__()
        self.table, self.store, self.key = table, Path(store), key
        self.order = [*views, "tabelle"]
        chosen = self.saved().get(key)
        chosen = [v for v in chosen if v in self.order] if isinstance(chosen, list) else []
        chosen = chosen or default

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        line = QHBoxLayout()
        line.setSpacing(4)
        self.buttons = {}
        for view in self.order:
            button = self.buttons[view] = QPushButton(NAMES[view])
            button.setObjectName("chip")
            button.setCheckable(True)
            button.setChecked(view in chosen)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(self.apply)
            line.addWidget(button)
        line.addStretch()
        layout.addLayout(line)

        self.quick = QQuickWidget()
        self.quick.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.quick.setClearColor(QColor("#0C1530"))
        self.quick.setSource(QUrl.fromLocalFile(str(QML_FILE)))
        if self.quick.rootObject() is not None:
            self.quick.rootObject().picked.connect(self.picked)
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(self.quick)
        splitter.addWidget(table)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)
        self.apply(save=False)

    def saved(self):
        try:
            data = json.loads(self.store.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def chosen(self):
        return [v for v in self.order if self.buttons[v].isChecked()]

    def apply(self, *_, save=True):
        chosen = self.chosen()
        graphics = [v for v in chosen if v != "tabelle"]
        root = self.quick.rootObject()
        if root is not None:
            root.setProperty("views", graphics)
        self.quick.setVisible(bool(graphics))
        self.table.setVisible("tabelle" in chosen or not graphics)
        if save:
            try:
                self.store.parent.mkdir(exist_ok=True)
                self.store.write_text(json.dumps({**self.saved(), self.key: chosen}), encoding="utf-8")
            except OSError:
                pass                              # the choice then only lasts until the window closes

    def set_data(self, data):
        root = self.quick.rootObject()
        if root is not None:
            root.setProperty("d", data)

    def set_active(self, active):
        root = self.quick.rootObject()
        if root is not None:
            root.setProperty("active", active)

    def showEvent(self, event):
        super().showEvent(event)
        self.set_active(True)

    def hideEvent(self, event):
        self.set_active(False)
        super().hideEvent(event)
