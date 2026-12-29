"""Strength lines for the model tiles. Only documented features and local measurements, nothing estimated.

Text, images, video: what the model and its current config can do.
Code, tools, engineering, German: 0 to 5 dots, the share of passed cases of the local basic test
(tests/cases.json); a dash means not tested.
Speed: 1 to 5 dots from the median tokens per second of the "Code" prompt in the speed test
(below 30, from 30, from 60, from 90, from 120).
"""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE.parent / "Basalt" / "basalt_config.json"
RESULTS = HERE / "test_results"
EVAL = RESULTS / "last_eval.json"
SPEED = RESULTS / "speed.jsonl"
CACHE = RESULTS / "model_scores.json"      # last_eval.json only holds the latest run, so keep each model's scores

VIDEO = {"qwen4", "qwen4std", "glimmer25", "glimmer20"}    # Basalt docs/models/index.md (video also needs FFmpeg)
IMAGES = VIDEO | {"gemma4", "inkling2"}
GROUPS = (("Code", ("Python", "PySide6", "QML")), ("Tools", ("JSON",)),
          ("Technik", ("Math", "Engineering")), ("Deutsch", ("German", "Instruction")))

_cache = {"stamp": None, "scores": {}, "speed": {}, "vision": set()}


def _json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _scores():
    """alias -> {group: [passed, total]}, merged from the latest test run and the cache."""
    scores = _json(CACHE, {})
    latest = {}
    for row in _json(EVAL, {}).get("results", {}).get("results", []):
        provider = row.get("provider") or {}
        words = (provider.get("label") or provider.get("id") or "").split()
        name = (row.get("testCase") or {}).get("description") or ""
        group = next((g for g, starts in GROUPS if name.startswith(starts)), None)
        if words and group:
            count = latest.setdefault(words[0], {}).setdefault(group, [0, 0])
            count[0] += bool(row.get("success"))
            count[1] += 1
    if latest:
        scores.update(latest)
        try:
            CACHE.write_text(json.dumps(scores, indent=2), encoding="utf-8")
        except OSError:
            pass
    return scores


def _speed():
    values = {}
    try:
        lines = SPEED.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    for line in lines:
        try:
            row = json.loads(line)
            if row["prompt"] == "Code":
                values.setdefault(row["model"], []).append(float(row["tok_s"]))
        except (ValueError, KeyError, TypeError):
            continue
    return {model: statistics.median(found[-6:]) for model, found in values.items()}


def _load():
    stamp = tuple(p.stat().st_mtime if p.exists() else 0 for p in (CONFIG, EVAL, SPEED))
    if stamp != _cache["stamp"]:
        models = _json(CONFIG, {}).get("models", [])
        _cache.update(stamp=stamp, scores=_scores(), speed=_speed(),
                      vision={m.get("alias") for m in models if m.get("vision")}
                      | ({"glimmer20"} - {m.get("alias") for m in models}))     # not in the config yet


def dots(level):
    return "●" * level + "○" * (5 - level)


def strengths_text(alias, engine):
    """Short lines for one tile; no line is longer than the tile is wide."""
    _load()
    if engine != "basalt":
        lines = ["Text ✓  Bilder/Video: nicht geprüft"]
    else:
        images = "✗" if alias not in IMAGES else "✓" if alias in _cache["vision"] else "aus"
        video = "✗" if alias not in VIDEO else "✓" if alias in _cache["vision"] else "aus"
        lines = [f"Text ✓  Bilder {images}  Video {video}"]
    scores = _cache["scores"].get(alias, {})
    parts = [f"{g} {dots(round(5 * scores[g][0] / scores[g][1])) if g in scores else '–'}" for g, _ in GROUPS]
    lines += ["   ".join(parts[i:i + 2]) for i in range(0, len(parts), 2)]
    speed = _cache["speed"].get(alias)
    level = 1 + sum(speed >= limit for limit in (30, 60, 90, 120)) if speed else 0
    lines.append(f"Tempo {dots(level)} {speed:.0f} Token/s" if speed else "Tempo –")
    return "\n".join(lines)
