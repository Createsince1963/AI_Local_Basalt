"""HTML report of the tuning database. No Qt imports."""
import html
import json

STYLE = ("body{background:#0a1024;color:#e8effb;font:14px Segoe UI,sans-serif;margin:24px}"
         "table{border-collapse:collapse;margin:8px 0 26px;background:#111c36}"
         "td,th{border-bottom:1px solid #22305a;padding:6px 12px;text-align:left}th{color:#8a97bd}"
         ".bad{color:#ef4444}.good{color:#22c55e}"
         ".bar{height:10px;border-radius:5px;background:linear-gradient(90deg,#22d3ee,#8b5cf6)}")
STATUS = {"ok": "in Ordnung", "done": "fertig", "load_failed": "nicht geladen", "crashed": "abgestürzt",
          "timeout": "keine Antwort", "overheated": "zu heiß", "too_slow": "zu langsam", "error": "Fehler",
          "cancelled": "abgebrochen", "failed": "fehlgeschlagen", "interrupted": "unterbrochen", "running": "läuft"}


def _cell(value, digits=1):
    if value is None:
        return "–"
    return f"{value:.{digits}f}" if isinstance(value, float) else html.escape(str(value))


def _table(head, rows):
    return ("<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows) + "</table>")


def _status(row):
    css = "good" if row["status"] in ("ok", "done") else "bad"
    return f'<span class="{css}">{STATUS.get(row["status"], html.escape(row["status"]))}</span>'


def write(store, path):
    runs = store.runs()
    top = max((r["best_tps"] or 0 for r in runs), default=0) or 1
    parts = [f"<!doctype html><meta charset='utf-8'><title>Tuning-Bericht</title><style>{STYLE}</style>"
             "<h1>Basalt Tuning-Bericht</h1><h2>Entwicklung</h2>"]
    parts.append(_table(["Lauf", "Start", "Modell", "Status", "Start tok/s", "Beste tok/s", "", "Qualität", "Empfehlung"], [
        [r["id"], r["started"], html.escape(r["model"]), _status(r), _cell(r["base_tps"]), _cell(r["best_tps"]),
         f'<div class="bar" style="width:{220 * (r["best_tps"] or 0) / top:.0f}px"></div>',
         "–" if r["best_passed"] is None else f'{r["base_passed"]} → {r["best_passed"]}/{r["total"]}',
         _recommendation(r)] for r in runs]))
    for r in reversed(runs):
        parts.append(f"<h2>Lauf {r['id']}: {html.escape(r['model'])}, {r['started']}</h2>")
        if r["reason"]:
            parts.append(f"<p class='bad'>{html.escape(r['reason'])}</p>")
        parts.append(_table(["Variante", "Status", "tok/s", "Prompt tok/s", "Qualität", "Laden s", "VRAM GB", "GPU °C",
                             "Watt", "Grund / nicht bestanden", "Log"], [
            [_cell(t["label"]), _status(t), _cell(t["gen_tps"]), _cell(t["prompt_tps"]),
             "–" if t["passed"] is None else f'{t["passed"]}/{t["total"]}', _cell(t["load_s"]), _cell(t["vram_max_gb"]),
             _cell(t["gpu_temp_max"], 0), _cell(t["power_max"], 0), _note(store, t), _cell(t["log_file"])]
            for t in store.trials(r["id"])]))
    path.write_text("".join(parts), encoding="utf-8")
    return path


def _note(store, trial):
    if trial["reason"]:
        return html.escape(trial["reason"])
    return html.escape(", ".join(sorted({c["name"] for c in store.cases(trial["id"]) if not c["passed"]})))


def _recommendation(run):
    if run["status"] != "done" or not run["best_settings"]:
        return "–"
    settings = json.loads(run["best_settings"])
    text = ", ".join(f"{k} {settings[k]}" for k in ("kv", "spec", "max-context") if settings.get(k) is not None)
    if run["temperature"] is not None:
        text += f", temperature {run['temperature']}"
    return html.escape(text)
