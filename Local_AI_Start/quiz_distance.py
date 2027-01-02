"""Page "Entfernungen" for the phone: how far away is a city from where you are? No Qt imports here.

Everything about the player's position is worked out inside the page. The position is never sent to the PC,
and the name of the place comes from quiz_places.json.gz (GeoNames data, no internet needed).
"""
import gzip
import json
from pathlib import Path

FILE = Path(__file__).resolve().parent / "quiz_places.json.gz"


def places():
    with gzip.open(FILE, "rt", encoding="utf-8") as stream:
        return json.load(stream)


DISTANCE_BODY = """
<section class="card"><label>Wer spielt?</label><div id="players" class="row" role="group"></div><div id="past" class="muted past"></div></section>
<section class="card">
  <div id="status" class="muted">Wie weit ist es von dir bis …? Luftlinie in km, je näher, desto mehr Punkte.</div>
  <div id="where" class="pre" style="font-size:20px;font-weight:700">Wo bist du?</div>
  <div class="row"><button id="locate" class="primary" hidden>📍 Standort verwenden</button></div>
  <div class="row"><input id="place" list="suggest" autocomplete="off" placeholder="oder Ort eintippen">
    <datalist id="suggest"></datalist><button id="setPlace">Ort übernehmen</button></div>
  <p id="note" class="muted" role="status"></p>
  <label for="set">Ziele</label><select id="set">
    <option value="mixed">Gemischt: Städte nah und fern</option>
    <option value="top">Die 20 wichtigsten Städte der Welt</option>
    <option value="capitals">Hauptstädte aller Länder</option>
    <option value="states">Landeshauptstädte (Deutschland, Österreich)</option></select>
  <label for="mode">Antwortart</label><select id="mode">
    <option value="mixed">Gemischt</option><option value="choice">Auswählen</option><option value="type">Eintippen</option>
  </select>
</section>
HUDHERE
<section class="card">
  <div id="progress" class="muted">10 Ziele pro Runde</div>
  <div id="question" class="hex"><span><i id="qtext"></i></span></div>
  <div id="answers"></div>
  <form id="answerForm" hidden><input id="guess" inputmode="numeric" autocomplete="off" maxlength="7"
    placeholder="Kilometer"></form>
  <p id="result" class="pre" role="status"></p>
  <div class="row"><button id="go" class="primary" disabled>▶ Runde starten</button></div>
</section>
"""

DISTANCE_SCRIPT = """
const ROUND = 10, COUNTRY = new Intl.DisplayNames(["de"], {type: "region"});
let data = null, here = null, list = [], index = 0, score = 0, answered = true, pending = null, right = 0, streak = 0;
function head() { hud(list.length ? index + 1 : 0, ROUND, `${player} · Entfernungen`, "ab 50 Punkten zählt als gewusst", score, right, streak); }
function playerChanged() { head(); }
const label = (name, cc) => name + " (" + COUNTRY.of(cc) + ")";
const km = (value) => Math.round(value).toLocaleString("de-DE") + " km";
function distance(a, b, c, d) {
  const r = Math.PI / 180;
  const h = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
}
function points(guess, value) {
  return Math.max(0, Math.round(100 * (1 - Math.abs(guess - value) / value / 0.5)));
}
function nice(value) {
  const step = value < 100 ? 5 : value < 1000 ? 10 : 50;
  return Math.max(step, Math.round(value / step) * step);
}
function shuffle(items) {
  for (let i = items.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [items[i], items[j]] = [items[j], items[i]];
  }
  return items;
}
function parseKm(text) {
  const s = text.replace(/km/i, "").replace(/[\\s.']/g, "").replace(",", ".");
  return /^\\d+(\\.\\d+)?$/.test(s) ? Number(s) : null;
}
function nearest(lat, lon) {
  let best = null, least = 1e9;
  for (const p of data.places) {
    const d = distance(lat, lon, p[2], p[3]);
    if (d < least) { least = d; best = p; }
  }
  return [best, least];
}
function setHere(lat, lon, text) {
  here = [lat, lon];
  answered = true;
  list = [];
  $("where").textContent = text;
  $("note").textContent = "";
  $("question").hidden = true;
  $("result").textContent = "";
  $("answers").replaceChildren();
  score = right = streak = 0;
  head();
  $("answerForm").hidden = true;
  $("go").textContent = "▶ Runde starten";
  $("go").disabled = false;
}
window.hubLocation = (lat, lon) => {
  if (!data) return;
  const [place, away] = nearest(lat, lon);
  setHere(lat, lon, "📍 " + (away < 5 ? "Du bist in " : "Du bist in der Nähe von ") + label(place[0], place[1]));
};
window.hubLocationFailed = (reason) => {
  $("note").textContent = (reason || "Kein Standort.") + " Bitte den Ort eintippen.";
};
const fold = (text) => text.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").trim();
function findPlace(text) {
  const wanted = fold(text.split("(")[0]);
  if (!wanted) return null;
  const country = text.includes("(") ? fold(text.split("(")[1].replace(")", "")) : "";
  const fits = (p) => !country || fold(COUNTRY.of(p[1])) === country;
  return data.places.find((p) => fold(p[0]) === wanted && fits(p)) ||
    data.places.find((p) => fold(p[0]).startsWith(wanted) && fits(p)) || null;
}
$("place").addEventListener("input", () => {
  const wanted = fold($("place").value);
  const found = wanted.length < 2 || !data ? [] : data.places.filter((p) => fold(p[0]).startsWith(wanted)).slice(0, 8);
  $("suggest").replaceChildren(...found.map((p) => {
    const option = document.createElement("option");
    option.value = label(p[0], p[1]);
    return option;
  }));
});
$("setPlace").addEventListener("click", () => {
  if (!data) return;
  const p = findPlace($("place").value);
  if (p) setHere(p[2], p[3], "📍 Startort: " + label(p[0], p[1]));
  else $("note").textContent = "Diesen Ort kenne ich nicht. Versuche die nächste größere Stadt.";
});
if (navigator.userAgent.includes("AIHubLocation")) {
  $("locate").hidden = false;
  $("locate").addEventListener("click", () => {
    $("note").textContent = "Standort wird gesucht …";
    location.href = "hub://location";
  });
} else {
  $("note").textContent = "Automatischer Standort geht nur in der neuen Handy-App. Bitte den Ort eintippen.";
}
function newRound() {
  const all = data.sets[$("set").value]
    .map((t) => ({name: t[0], cc: t[1], region: t[4], km: distance(here[0], here[1], t[2], t[3])}))
    .filter((t) => t.km >= 20);
  const near = shuffle(all.filter((t) => t.km < 400)), mid = shuffle(all.filter((t) => t.km >= 400 && t.km < 1800));
  const far = shuffle(all.filter((t) => t.km >= 1800));
  const picked = [...near.slice(0, 3), ...mid.slice(0, 4), ...far.slice(0, 3)];
  const rest = shuffle(all.filter((t) => !picked.includes(t)));
  while (picked.length < ROUND) picked.push(rest.pop());
  list = shuffle(picked);
  index = 0;
  score = 0;
  right = 0;
  streak = 0;
}
function ask() {
  const t = list[index], mode = $("mode").value;
  const choice = mode === "choice" || (mode === "mixed" && index % 2 === 0);
  answered = false;
  $("progress").textContent = "";
  head();
  $("question").hidden = false;
  $("qtext").textContent = "Wie weit ist es bis " +
    (t.region ? t.name + " (" + t.region + ", " + COUNTRY.of(t.cc) + ")" : label(t.name, t.cc)) + "?";
  $("result").textContent = "";
  $("answers").replaceChildren();
  $("answerForm").hidden = choice;
  $("guess").value = "";
  $("guess").disabled = false;
  $("go").textContent = "Antworten";
  $("go").hidden = choice;
  if (!choice) { $("guess").focus(); return; }
  const values = [nice(t.km)];
  for (const factor of shuffle([0.45, 0.65, 0.8, 1.3, 1.6, 2.2])) {
    const other = nice(t.km * factor);
    if (values.length < 4 && !values.includes(other)) values.push(other);
  }
  values.sort((a, b) => a - b).forEach((value, i) => {
    const button = hexButton(i, km(value), "");
    button.dataset.value = value;
    button.addEventListener("click", () => solve(value, button));
    $("answers").appendChild(button);
  });
}
function solve(guess, pressed) {
  if (answered) return;
  answered = true;
  const t = list[index];
  const best = nice(t.km);
  const earned = pressed && guess === best ? 100 : points(guess, t.km);
  score += earned;
  $("result").textContent = "Richtig: " + km(t.km) + " · du: " + km(guess) + " · +" + earned + " Punkte";
  for (const button of $("answers").children) {
    button.disabled = true;
    if (Number(button.dataset.value) === best) button.classList.add("right");
    else if (button === pressed) button.classList.add("wrong");
  }
  $("guess").disabled = true;
  right += earned >= 50 ? 1 : 0;
  streak = earned >= 50 ? streak + 1 : 0;
  head();
  if (index + 1 >= ROUND) saveRound("Entfernungen", $("set").selectedOptions[0].textContent, right, ROUND, score);
  $("go").hidden = false;
  if (index + 1 < ROUND) $("go").textContent = "Weiter ▶";
  else {
    $("result").textContent += "\\nRunde beendet: " + score + " von " + ROUND * 100 + " Punkten.";
    $("go").textContent = "▶ Neue Runde";
  }
}
function go() {
  if (!here) return;
  if (!answered) {
    if ($("answerForm").hidden) return;
    const guess = parseKm($("guess").value);
    if (guess === null) { $("result").textContent = "Bitte eine Zahl in Kilometern eingeben."; return; }
    solve(guess, null);
  } else if (list.length && index + 1 < ROUND) {
    index++;
    ask();
  } else {
    newRound();
    ask();
  }
}
$("set").addEventListener("change", () => { if (here) setHere(here[0], here[1], $("where").textContent); });
$("go").addEventListener("click", go);
$("answerForm").addEventListener("submit", (event) => { event.preventDefault(); go(); });
$("question").hidden = true;
head();
async function refresh() {
  $("login").hidden = true; $("app").hidden = false;
  loadPlayers();
  try { data = await call("/api/places"); $("lost").textContent = ""; }
  catch (e) { $("lost").textContent = e.message; }
}
$("login").hidden = !!token; $("app").hidden = !token;
if (token) refresh();
"""
