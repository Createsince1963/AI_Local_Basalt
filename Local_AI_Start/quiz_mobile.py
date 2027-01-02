"""Pages "Schätzfragen", "Urlaubssätze" and "Entfernungen" for tablet and phone. No Qt imports here.

The pages come without content; the questions are only given to a device that has entered the PIN.
Scoring happens in the page and follows quiz_estimate.points and quiz_estimate.parse.
"""
import random
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from app_pages import page
from quiz_page import HUD
from quiz_distance import DISTANCE_BODY, DISTANCE_SCRIPT, places
from quiz_estimate_data import DATA

ROUND = 10
FOLDER = Path(__file__).resolve().parent / "travel_phrases"


def estimate_round():
    lines = random.sample(DATA.strip().splitlines(), ROUND)
    keys = ("de", "en", "value", "unit")
    return {"questions": [dict(zip(keys, (de, en, float(value), unit)))
                          for de, en, value, unit in (line.split("|") for line in lines)]}


def phrases(name):
    text = (FOLDER / f"{name}.txt").read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]


def travel_round(name, reverse):
    """Ten phrases with four answers each; only names of files in the folder are accepted."""
    languages = sorted(f.stem for f in FOLDER.glob("*.txt") if f.stem != "Basis")
    if name not in languages:
        name = "Spanisch" if "Spanisch" in languages else languages[0]
    base = [line.split("|")[0] for line in phrases("Basis")]
    foreign = phrases(name)
    shown, answers = (foreign, base) if reverse else (base, foreign)
    questions = []
    for i in random.sample(range(len(base)), ROUND):
        options = random.sample(sorted({a for a in answers if a != answers[i]}), 3) + [answers[i]]
        random.shuffle(options)
        questions.append({"shown": shown[i], "options": options, "right": options.index(answers[i])})
    return {"languages": languages, "language": name, "questions": questions}


def api(path):
    """The answer to a request of one of the two pages, None for any other path."""
    parts = urlsplit(path)
    query = parse_qs(parts.query)
    if parts.path == "/api/estimate":
        return estimate_round()
    if parts.path == "/api/travel":
        return travel_round(query.get("language", [""])[0], query.get("reverse", [""])[0] == "1")
    if parts.path == "/api/places":
        return places()
    return None


ESTIMATE_BODY = """
<section class="card"><label>Wer spielt?</label><div id="players" class="row" role="group"></div><div id="past" class="muted past"></div></section>
HUDHERE
<section class="card">
  <div id="status" class="muted">10 Fragen: Zahl schätzen, je näher, desto mehr Punkte.</div>
  <div id="question" class="hex"><span><i id="qtext"></i></span></div>
  <form id="answerForm" hidden><div class="row">
    <input id="guess" inputmode="decimal" autocomplete="off" maxlength="20" placeholder="Deine Schätzung">
    <button type="button" id="minus">±</button></div></form>
  <p id="result" class="pre" role="status"></p>
  <div class="row"><button id="go" class="primary">▶ Runde starten</button></div>
</section>
"""

ESTIMATE_SCRIPT = """
let list = [], index = 0, score = 0, answered = false, right = 0, streak = 0;
function head() { hud(list.length ? index + 1 : 0, list.length || 10, `${player} · Schätzfragen`, "ab 50 Punkten zählt als gewusst", score, right, streak); }
function playerChanged() { head(); }
function parse(text, value) {
  let s = text.replace(/[\\s']/g, "");
  if (s.includes(",") && s.includes(".")) {
    s = s.split(s.lastIndexOf(",") > s.lastIndexOf(".") ? "." : ",").join("");
  } else if (s.split(".").length > 2 || s.split(",").length > 2) {
    s = s.replace(/[.,]/g, "");
  } else {
    const [head, tail] = s.replace(",", ".").split(".");
    if (tail !== undefined && tail.length === 3 && Math.abs(value) >= 1000 && !["", "-", "0", "-0"].includes(head))
      s = head + tail;
  }
  s = s.replace(",", ".");
  return /^-?(\\d+(\\.\\d*)?|\\.\\d+)$/.test(s) ? Number(s) : null;
}
function points(guess, value, unit) {
  if (unit === "y") return Math.max(0, Math.round(100 - 2 * Math.abs(guess - value)));
  if (guess === value) return 100;
  return Math.max(0, Math.round(100 * (1 - Math.abs(guess - value) / (Math.abs(value) || 1) / 0.5)));
}
function number(n, unit) {
  const text = unit === "y" ? String(n)
    : n.toLocaleString("de-DE", { maximumFractionDigits: 3, useGrouping: Math.abs(n) >= 10000 });
  return unit && unit !== "y" ? text + " " + unit : text;
}
function draw() {
  const q = list[index];
  head();
  $("status").textContent = "";
  $("question").hidden = false;
  $("qtext").textContent = q.de;
  $("guess").placeholder = "Deine Schätzung" + (q.unit ? ` (${q.unit === "y" ? "Jahr" : q.unit})` : "");
  $("go").textContent = !answered ? "Prüfen" : index + 1 < list.length ? "Weiter ▶" : "▶ Neue Runde";
}
async function step() {
  if (!list.length || (answered && index + 1 >= list.length)) {
    try { list = (await call("/api/estimate")).questions; } catch (e) { $("lost").textContent = e.message; return; }
    index = 0; score = 0; answered = false; right = 0; streak = 0;
  } else if (answered) {
    index += 1; answered = false;
  } else {
    const q = list[index], guess = parse($("guess").value, q.value);
    if (guess === null) { $("result").textContent = "Bitte eine Zahl eingeben."; return; }
    const gain = points(guess, q.value, q.unit);
    score += gain; answered = true;
    right += gain >= 50 ? 1 : 0; streak = gain >= 50 ? streak + 1 : 0;
    if (index + 1 >= list.length) saveRound("Schätzfragen", "Schätzfragen", right, list.length, score);
    $("guess").readOnly = true;
    $("result").textContent = `Richtig: ${number(q.value, q.unit)} · du: ${number(guess, q.unit)} · +${gain} Punkte` +
      (index + 1 >= list.length ? `\\nRunde beendet: ${score} von ${100 * list.length} Punkten.` : "");
    draw();
    return;
  }
  $("answerForm").hidden = false;
  $("guess").value = ""; $("guess").readOnly = false; $("result").textContent = "";
  draw();
  $("guess").focus();
}
$("go").onclick = step;
$("answerForm").onsubmit = event => { event.preventDefault(); step(); };
$("minus").onclick = () => {
  const v = $("guess").value;
  if (!$("guess").readOnly) $("guess").value = v.startsWith("-") ? v.slice(1) : "-" + v;
};
$("question").hidden = true;
head();
function refresh() { $("login").hidden = true; $("app").hidden = false; loadPlayers(); }
$("login").hidden = !!token; $("app").hidden = !token;
if (token) loadPlayers();
"""

TRAVEL_BODY = """
<section class="card"><label>Wer spielt?</label><div id="players" class="row" role="group"></div><div id="past" class="muted past"></div></section>
<section class="card"><div class="grid">
  <div><label for="language">Sprache</label><select id="language"></select></div>
  <div><label for="reverse">Richtung</label><select id="reverse">
    <option value="0">Satz übersetzen</option><option value="1">Satz verstehen</option></select></div>
</div>
<div class="row"><button id="start" class="primary">▶ Runde starten</button></div></section>
HUDHERE
<section id="play" class="card" hidden>
  <div id="question" class="hex"><span><i id="qtext"></i></span></div>
  <div id="answers"></div>
  <p id="result" class="pre" role="status"></p>
  <div class="row"><button id="next" class="primary">Weiter ▶</button></div>
</section>
"""

TRAVEL_SCRIPT = """
let list = [], index = 0, score = 0, chosen = null, language = "", reverse = false, streak = 0;
function head() { hud(list.length ? index + 1 : 0, list.length || 10, `${player} · Urlaubssätze`, language, score, score, streak); }
function playerChanged() { head(); }
function draw() {
  const q = list[index];
  $("play").hidden = false;
  head();
  $("qtext").textContent = reverse ? `Was bedeutet (${language}): „${q.shown}“` : `Wie sagt man auf ${language}: „${q.shown}“`;
  $("answers").replaceChildren(...q.options.map((text, i) => {
    const button = hexButton(i, text, chosen === null ? "" : i === q.right ? "right" : chosen === i ? "wrong" : "");
    button.onclick = () => {
      if (chosen !== null) return;
      chosen = i; score += i === q.right ? 1 : 0;
      streak = i === q.right ? streak + 1 : 0;
      if (index + 1 >= list.length) saveRound("Urlaubssätze", language, score, list.length, score);
      draw();
    };
    return button;
  }));
  const end = chosen !== null && index + 1 >= list.length ? `\\nRunde beendet: ${score} von ${list.length} richtig.` : "";
  $("result").textContent = chosen === null ? "" : (chosen === q.right ? "Richtig!" : "Richtig ist: " + q.options[q.right]) + end;
  $("next").hidden = chosen === null || index + 1 >= list.length;
}
async function load(start) {
  const back = $("reverse").value === "1";
  let data;
  try { data = await call(`/api/travel?reverse=${back ? 1 : 0}&language=${encodeURIComponent($("language").value)}`); }
  catch (e) { $("lost").textContent = e.message; return; }
  fill($("language"), data.languages);
  $("language").value = data.language;
  if (!start) return;
  list = data.questions; language = data.language; reverse = back;
  index = 0; score = 0; chosen = null; streak = 0;
  draw();
}
$("start").onclick = () => load(true);
$("next").onclick = () => { index += 1; chosen = null; draw(); };
$("language").onchange = $("reverse").onchange = () => { $("play").hidden = true; };
head();
function refresh() { $("login").hidden = true; $("app").hidden = false; loadPlayers(); load(false); }
$("login").hidden = !!token; $("app").hidden = !token;
if (token) { loadPlayers(); load(false); }
"""

ESTIMATE_BODY = ESTIMATE_BODY.replace("HUDHERE", HUD)
TRAVEL_BODY = TRAVEL_BODY.replace("HUDHERE", HUD)
DISTANCE_BODY = DISTANCE_BODY.replace("HUDHERE", HUD)

PAGES = {"/entfernung": page("Entfernungen", DISTANCE_BODY, DISTANCE_SCRIPT, "/entfernung"),
         "/schaetzen": page("Schätzfragen", ESTIMATE_BODY, ESTIMATE_SCRIPT, "/schaetzen"),
         "/urlaub": page("Urlaubssätze", TRAVEL_BODY, TRAVEL_SCRIPT, "/urlaub")}
