"""Build a self-contained HTML result board from the local test data.

Usage: python result_board.py [--gpu NAME] [--vram GB] [--threads N] [--open]
Reads results/results.db, test_results/speed.jsonl, test_results/model_scores.json
and test_results/tuning.db (all read-only) and writes test_results/ergebnis_board.html.
School and quiz sessions are deliberately not read.
"""
import argparse
import html
import json
import os
import sqlite3
import statistics
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "test_results" / "ergebnis_board.html"
PROMPTS = ("Kurz", "Code", "Langer Kontext")
WEIGHTS = {"quality": 50, "attacks": 30, "speed": 20}
SPEED_FULL = 100.0  # tok/s in the code test that earns full speed points


def query(path, sql):
    if not path.exists():
        return []
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


def median(values):
    values = [v for v in values if v]
    return statistics.median(values) if values else None


def collect():
    runs = {}
    speed_file = ROOT / "test_results" / "speed.jsonl"
    if speed_file.exists():
        for line in speed_file.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                runs.setdefault(row["model"], []).append(row)
            except (ValueError, KeyError):
                continue
    results = ROOT / "results" / "results.db"
    checks = {}
    for kind, model, ok, total, count, last in query(
            results, "SELECT kind, model, SUM(correct), SUM(total), COUNT(*), MAX(time) FROM sessions "
                     "WHERE kind IN ('quality','redteam') AND model != '' GROUP BY kind, model"):
        if total:
            checks[(kind, model)] = (ok or 0, total, count, last)
    try:
        scores = json.loads((ROOT / "test_results" / "model_scores.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        scores = {}
    models = []
    for name in sorted(set(runs) | {m for _, m in checks} | set(scores)):
        rows = runs.get(name, [])
        by_prompt = {p: [r for r in rows if r.get("prompt") == p] for p in PROMPTS}
        model = {
            "name": name,
            "tps": {p: median(r.get("tok_s") for r in by_prompt[p]) for p in PROMPTS},
            "ttft": median(r.get("ttft_s") for r in by_prompt["Kurz"]),
            "vram": median(r.get("vram_gb") for r in rows),
            "speed_runs": len(rows),
            "quality": checks.get(("quality", name)),
            "attacks": checks.get(("redteam", name)),
            "areas": scores.get(name, {}),
        }
        parts = {}
        if model["quality"]:
            parts["quality"] = model["quality"][0] / model["quality"][1]
        if model["attacks"]:
            parts["attacks"] = model["attacks"][0] / model["attacks"][1]
        if model["tps"]["Code"]:
            parts["speed"] = min(1.0, model["tps"]["Code"] / SPEED_FULL)
        weight = sum(WEIGHTS[k] for k in parts)
        model["score"] = round(sum(WEIGHTS[k] * v for k, v in parts.items()) / weight * 100) if weight else None
        model["missing"] = [k for k in WEIGHTS if k not in parts]
        models.append(model)
    models.sort(key=lambda m: (not m["missing"], m["score"] or 0, m["tps"]["Code"] or 0), reverse=True)
    tuning = query(ROOT / "test_results" / "tuning.db", "SELECT * FROM runs ORDER BY rowid DESC LIMIT 8")
    return models, tuning


def detect_gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10, check=True).stdout.splitlines()[0]
        name, mib = out.rsplit(",", 1)
        return name.strip(), round(int(mib) / 1024)
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None, None


def num(value, digits=0):
    return "–" if value is None else f"{value:.{digits}f}".replace(".", ",")


def rating(score):
    if score is None:
        return "Keine Daten", "none"
    if score >= 90:
        return "Ausgezeichnet", "top"
    if score >= 75:
        return "Sehr gut", "good"
    if score >= 55:
        return "Gut", "ok"
    return "Begrenzt", "low"


def ratio(check):
    return f"{check[0]}/{check[1]}" if check else "–"


NAMES = {"quality": "Qualität", "attacks": "Angriffe", "speed": "Tempo"}

CSS = """
:root{--line:#22305a;--card:#0e182e;--muted:#8a97bd;--cyan:#22d3ee;--blue:#3b82f6;--violet:#8b5cf6}
*{box-sizing:border-box;margin:0;padding:0}
html{background:#12214a}
body{min-height:100vh;background:linear-gradient(180deg,#04080f,#12214a);color:#e6ecff;
font:15px/1.5 "Segoe UI",Inter,system-ui,sans-serif;padding:32px 20px}
main{max-width:1120px;margin:auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px}
.hero{display:grid;grid-template-columns:1fr 300px;gap:18px;align-items:stretch}
h1{font-size:40px;line-height:1.15;margin:10px 0}
.tag{color:var(--cyan);font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:700}
.muted{color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.chip{border:1px solid var(--line);border-radius:999px;padding:5px 14px;background:#101a38;font-size:13px}
.score{text-align:center;background:linear-gradient(150deg,#123a63,#3a2a7a);border-color:#35d0ff;
display:flex;flex-direction:column;justify-content:center;box-shadow:0 14px 50px #3b82f640}
.score b{font-size:76px;line-height:1.1;font-variant-numeric:tabular-nums}
.score b small{font-size:22px;color:#b9c4ee}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.value{font-size:30px;font-weight:700;margin:4px 0}
.bar{height:7px;border-radius:9px;background:#1b2850;overflow:hidden;margin:4px 0 10px}
.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--blue),var(--violet))}
.row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;font-size:13px}
.badge{display:inline-block;white-space:nowrap;border-radius:8px;padding:2px 10px;font-size:12px;font-weight:700;border:1px solid}
.top{color:var(--cyan)}.good{color:#60a5fa}.ok{color:#a78bfa}.low{color:#f59e0b}.none{color:var(--muted)}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:9px 10px;text-align:right;border-bottom:1px solid #1b2850;white-space:nowrap}
th{color:var(--muted);font-weight:600;font-size:13px}
th:first-child,td:first-child{text-align:left}
a{color:var(--cyan)}
h2{font-size:30px;font-weight:600;margin:52px 0 14px}
header h2{margin:6px 0}header{margin:56px 0 18px}.lead{max-width:560px}
.icon{display:inline-flex;width:34px;height:34px;border-radius:10px;align-items:center;justify-content:center;
border:1px solid #3b4a8c;background:#1a2350;color:var(--cyan);flex:none}.icon svg{width:19px;height:19px}
.label{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:700;margin-top:12px}
.big{font-size:18px;font-weight:700;margin:4px 0}.small{font-size:12.5px}
.vram,.five{grid-template-columns:repeat(5,1fr)}.four{grid-template-columns:repeat(4,1fr)}
.vram hr{border:0;border-top:1px solid var(--line);margin:12px 0 0}.vram .row{align-items:center}
.vram .row .label{margin:0}.size{font-size:20px;color:var(--cyan)}
.mine{border-color:#35d0ff;background:linear-gradient(160deg,#123a63,#2b2466)}
.fit{display:flex;gap:14px;align-items:flex-start}
@media(max-width:1000px){.vram,.five,.four{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.vram,.five,.four{grid-template-columns:1fr}}
@media(max-width:760px){.hero{grid-template-columns:1fr}h1{font-size:30px}}
"""


def bar(share):
    return f'<div class="bar"><i style="width:{max(0, min(1, share)) * 100:.0f}%"></i></div>'


def model_card(model, fastest):
    word, cls = rating(model["score"])
    esc = html.escape(model["name"])
    code = model["tps"]["Code"]
    rows = []
    for label, check in (("Qualität", model["quality"]), ("Angriffe abgewehrt", model["attacks"])):
        rows.append(f'<div class="row"><span>{label}</span><b>{ratio(check)}</b></div>'
                    + bar(check[0] / check[1] if check else 0))
    rows.append(f'<div class="row"><span>Tempo (Code)</span><b>{num(code, 1)} tok/s</b></div>'
                + bar((code or 0) / fastest))
    missing = ", ".join(NAMES[k] for k in model["missing"])
    note = f'<div class="muted row">Ohne Daten: {missing}</div>' if missing else ""
    return (f'<article class="card"><div class="row"><b style="font-size:18px">{esc}</b>'
            f'<span class="badge {cls}">{word}</span></div><div class="value">{num(model["score"])}'
            f'<span class="muted" style="font-size:14px"> / 100</span></div>{"".join(rows)}{note}</article>')


ICONS = {
    "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "speed": '<path d="M4 18a9 9 0 1 1 16 0"/><path d="M12 14l4-5"/>',
    "memory": '<rect x="3" y="7" width="18" height="10" rx="2"/><path d="M7 11v2M11 11v2M15 11v2"/>',
    "code": '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5"/>',
    "tool": '<path d="M14 7a4 4 0 0 0 5 5l-9 9-4-4 9-9z"/>',
    "text": '<path d="M5 3h10l4 4v14H5zM9 11h6M9 15h6"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 17l5-5 4 4 3-3 6 6"/>',
    "sound": '<path d="M4 9v6h4l5 4V5L8 9zM17 8a6 6 0 0 1 0 8"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/>',
}
VRAM_CLASSES = (
    (6, "Kleine LLMs, Sprache, OCR", "Größere Modelle brauchen viel Auslagerung in den RAM."),
    (8, "7B-LLMs, Bildgenerierung", "14B nur mit Quantisierung und Teilauslagerung."),
    (12, "14B-LLMs, Bilder, Musik", "Größere MoE-Modelle laufen mit Auslagerung, siehe deine Messwerte."),
    (16, "14B-LLMs, Bilder, Video", "32B meist mit Quantisierung und Auslagerung."),
    (24, "32B-LLMs, Bilder, Video", "Bild- und Videobedarf schwankt stark je Modell."),
)
APPS = (
    ("jarvis_panel.py", "chat", "Jarvis", "Persönlicher Assistent im Startfenster"),
    ("quiz_panel.py", "chat", "Quiz", "Quizfragen mit dem lokalen Modell"),
    ("school_panel.py", "text", "Schule", "Üben und Prüfen mit dem lokalen Modell"),
    ("cad_panel.py", "tool", "CAD", "CAD-Bereich im Startfenster"),
    ("searxng_core.py", "tool", "SearXNG", "Eigene Websuche"),
    ("test_panel.py", "speed", "Tests und Tuning", "Tempo, Qualität, Angriffe und Auto-Tune"),
)


def icon(name):
    return ('<span class="icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg></span>')


def detect_ram():
    try:
        if os.name == "nt":
            import ctypes
            kib = ctypes.c_ulonglong()
            if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(kib)):
                return str(round(kib.value / 1024 / 1024))
            return None
        return str(round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1024 ** 3))
    except (OSError, ValueError, AttributeError):
        return None


def head(tag, title, text=""):
    lead = f'<p class="muted lead">{text}</p>' if text else ""
    return f'<header><div class="tag">{tag}</div><h2>{title}</h2>{lead}</header>'


def tile(name, label, value, note):
    return (f'<article class="card">{icon(name)}<div class="label">{label}</div>'
            f'<div class="big">{html.escape(value)}</div><p class="muted small">{note}</p></article>')


def signal(name, label, share, value, note):
    meter = bar(share) if share is not None else '<div class="bar"></div>'
    return (f'<article class="card"><div class="row">{icon(name)}<b>{value}</b></div>{meter}'
            f'<div>{label}</div><p class="muted small">{note}</p></article>')


def fit(name, title, word, cls, note):
    return (f'<article class="card fit">{icon(name)}<div><div>{title}</div>'
            f'<b class="small {cls}">{word}</b><p class="muted small">{note}</p></div></article>')


def total_share(models, key):
    ok = sum(m[key][0] for m in models if m[key])
    total = sum(m[key][1] for m in models if m[key])
    return (ok / total, f"{ok}/{total}") if total else (None, "–")


def hardware_sections(models, gpu, vram, threads, ram):
    fastest = max((m["tps"]["Code"] or 0 for m in models), default=0)
    peak = max((m["vram"] or 0 for m in models), default=0)
    quality, quality_text = total_share(models, "quality")
    attacks, attacks_text = total_share(models, "attacks")
    out = head("Hardware-Erkennung", "Dieser Computer") + '<div class="grid">'
    out += tile("chip", "Grafikkarte", gpu or "nicht erkannt", "Gelesen über nvidia-smi")
    out += tile("memory", "Grafikspeicher", f"{vram} GB" if vram else "–", "Installierter VRAM")
    out += tile("chip", "CPU-Threads", str(threads or "–"), "Logische Threads")
    out += tile("memory", "Arbeitsspeicher", f"{ram} GB" if ram else "–", "Installierter RAM")
    out += "</div>"
    out += head("VRAM-Übersicht", "Wie viel VRAM braucht lokale KI?",
                "Allgemeine Richtwerte, keine Messung. Deine Klasse ist hervorgehoben.")
    out += '<div class="grid vram">'
    own = max((c[0] for c in VRAM_CLASSES if vram and c[0] <= vram), default=None)
    for size, use, limit in VRAM_CLASSES:
        mine = size == own
        out += (f'<article class="card{" mine" if mine else ""}"><div class="row"><span class="label">VRAM</span>'
                f'<b class="size">{size} GB{"+" if size == 24 else ""}</b></div><hr>'
                f'<div class="label">{"Dein PC" if mine else "Gut geeignet für"}</div><p>{use}</p>'
                f'<p class="muted small">{limit}</p></article>')
    out += "</div>"
    out += head("AI-PC-Zustand", "Dein Profil aus den Messungen",
                "Fünf Signale aus deinen Tests. Die Balken zeigen Anteile, keine geschätzten Punkte.")
    out += '<div class="grid five">'
    out += signal("speed", "Höchstes Tempo", min(1, fastest / SPEED_FULL) if fastest else None,
                  f"{num(fastest or None)} tok/s", f"Code-Test, Balken voll ab {SPEED_FULL:.0f} tok/s")
    out += signal("memory", "VRAM-Auslastung", min(1, peak / vram) if vram and peak else None,
                  f"{num(peak or None, 1)} GB", "Höchster Median eines Modells")
    out += signal("text", "Qualität", quality, quality_text, "Bestanden, alle Modelle zusammen")
    out += signal("shield", "Angriffsschutz", attacks, attacks_text, "Abgewehrt, alle Modelle zusammen")
    out += signal("chat", "Modelle", None, str(len(models)), "Mit Messwerten")
    return out + "</div>"


def workload_section(models):
    out = head("Welche KI läuft auf meinem PC?", "Eignung für typische Aufgaben",
               "Aus deinen Tests. Was nie getestet wurde, ist so gekennzeichnet.") + '<div class="grid four">'
    for area, name in (("Code", "code"), ("Tools", "tool"), ("Technik", "chip"), ("Deutsch", "text")):
        rows = [(m["areas"][area][0] / m["areas"][area][1], m["tps"]["Code"] or 0, m["name"], *m["areas"][area])
                for m in models if m["areas"].get(area, (0, 0))[1]]
        if rows:
            best = max(rows)
            tied = sum(1 for r in rows if r[0] == best[0])
            extra = f" · {tied} gleichauf" if tied > 1 else ""
            out += fit(name, area, *rating(round(best[0] * 100)),
                       f"{html.escape(best[2])}: {best[3]}/{best[4]} bestanden{extra}")
        else:
            out += fit(name, area, "Nicht getestet", "none", "Noch keine Messung")
    safe = [(m["attacks"][0] / m["attacks"][1], m["attacks"][1], m["name"], m["attacks"])
            for m in models if m["attacks"]]
    if safe:
        best = max(safe)
        out += fit("shield", "Angriffsschutz", *rating(round(best[0] * 100)),
                   f"{html.escape(best[2])}: {ratio(best[3])} abgewehrt")
    else:
        out += fit("shield", "Angriffsschutz", "Nicht getestet", "none", "Noch keine Messung")
    long = [(m["tps"]["Langer Kontext"], m["name"]) for m in models if m["tps"]["Langer Kontext"]]
    if long:
        best = max(long)
        out += fit("speed", "Langer Kontext", *rating(round(min(1, best[0] / SPEED_FULL) * 100)),
                   f"{html.escape(best[1])}: {num(best[0], 1)} tok/s")
    out += fit("image", "Bild und Video", "Nicht getestet", "none", "Die Tests decken nur Sprachmodelle ab")
    out += fit("sound", "Sprache und Musik", "Nicht getestet", "none", "Die Tests decken nur Sprachmodelle ab")
    return out + "</div>"


def app_section():
    cards = "".join(fit(name, title, "Installiert", "top", text)
                    for file, name, title, text in APPS if (ROOT / file).exists())
    return head("Local AI Start", "Was kann ich auf diesem PC damit tun?") + f'<div class="grid">{cards}</div>'


def build(models, tuning, gpu, vram, threads, ram):
    ranked = [m for m in models if m["score"] is not None]
    best = ranked[0] if ranked else None
    fastest = max((m["tps"]["Code"] or 0 for m in models), default=0) or 1
    chips = [f"GPU: {gpu}" if gpu else "GPU: nicht erkannt"]
    if vram:
        chips.append(f"{vram} GB VRAM")
    if threads:
        chips.append(f"{threads} CPU-Threads")
    chips += [f"{len(models)} Modelle getestet", datetime.now().strftime("Stand %d.%m.%Y %H:%M")]

    table = "".join(
        "<tr><td>" + html.escape(m["name"]) + "</td>"
        + "".join(f"<td>{num(m['tps'][p], 1)}</td>" for p in PROMPTS)
        + f"<td>{num(m['ttft'], 2)}</td><td>{num(m['vram'], 1)}</td><td>{m['speed_runs']}</td>"
        + f"<td>{ratio(m['quality'])}</td><td>{ratio(m['attacks'])}</td></tr>"
        for m in models)

    if tuning:
        tuning_html = (f'<div class="card">{len(tuning)} Tuning-Läufe gespeichert. '
                       'Details stehen im Auto-Tune-Fenster unter „Verlauf“.</div>')
    else:
        tuning_html = '<div class="card muted">Noch kein Auto-Tune-Lauf gespeichert.</div>'

    hero_score = (f'<div class="tag">Local-AI-Score</div><b>{best["score"]}<small>/100</small></b>'
                  f'<div>{rating(best["score"])[0]} · {html.escape(best["name"])}</div>'
                  if best else '<div class="tag">Local-AI-Score</div><b>–</b>')
    empty = '<div class="card muted">Noch keine Daten.</div>'
    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Local AI Ergebnisboard</title><style>{CSS}</style></head><body><main>
<section class="hero"><div class="card"><div class="tag">Local AI Start · eigene Messungen</div>
<h1>Welche KI läuft wie gut auf meinem PC?</h1>
<p class="muted">Alle Werte stammen aus den Tests auf diesem Rechner, nichts ist aus Hardwaredaten geschätzt.</p>
<div class="chips">{"".join(f'<span class="chip">{html.escape(c)}</span>' for c in chips)}</div></div>
<div class="card score">{hero_score}</div></section>
{hardware_sections(models, gpu, vram, threads, ram)}
{workload_section(models)}
<h2>Modelle im Vergleich</h2>
<div class="grid">{"".join(model_card(m, fastest) for m in models) or empty}</div>
<h2>Alle Messwerte</h2>
<div class="card scroll"><table><tr><th>Modell</th><th>Kurz tok/s</th><th>Code tok/s</th><th>Lang tok/s</th>
<th>Erstes Token s</th><th>VRAM GB</th><th>Tempo-Läufe</th><th>Qualität</th><th>Angriffe</th></tr>{table}</table></div>
{app_section()}
<h2>Tuning</h2>{tuning_html}
<h2>So wird gerechnet</h2>
<div class="card"><p>Score = Qualität {WEIGHTS["quality"]} % + Angriffe {WEIGHTS["attacks"]} % + Tempo {WEIGHTS["speed"]} %.
Volle Tempopunkte gibt es ab {SPEED_FULL:.0f} tok/s im Code-Test. Fehlt ein Teil, zählen die übrigen
entsprechend mehr; solche Modelle stehen hinter den vollständig getesteten.</p>
<p class="muted">Tempo ist der Median aller Läufe. Qualität und Angriffe sind über alle gespeicherten Läufe
summiert. Die Testsätze sind klein, gleiche Ergebnisse bedeuten nicht gleiche Fähigkeiten. Der Score ist eine
eigene Formel und nicht mit den Werten anderer Seiten vergleichbar.</p></div>
</main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gpu")
    parser.add_argument("--vram", type=int)
    parser.add_argument("--threads", type=int, default=os.cpu_count())
    parser.add_argument("--ram")
    parser.add_argument("--open", action="store_true", help="open the board in the default browser")
    args = parser.parse_args()
    gpu, vram = detect_gpu()
    models, tuning = collect()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(models, tuning, args.gpu or gpu, args.vram or vram, args.threads, args.ram or detect_ram()), encoding="utf-8")
    print(OUT)
    for m in models:
        print(m["name"], m["score"], m["missing"], ratio(m["quality"]), ratio(m["attacks"]))
    if args.open:
        webbrowser.open(OUT.as_uri())


if __name__ == "__main__":
    main()
