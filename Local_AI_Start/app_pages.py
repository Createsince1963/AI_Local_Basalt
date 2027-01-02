"""Page of the duel and the frame of all further pages. Same look as the quiz page; model texts are only set with textContent."""
import quiz_voice
from quiz_page import HUD, PAST_SCRIPT, STYLE, header

COMMON = PAST_SCRIPT + """
const $ = id => document.getElementById(id);
let token = "";
try { token = sessionStorage.getItem("token") || ""; } catch (e) {}
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
async function call(path, body) {
  const options = { headers: { "X-Token": token } };
  if (body) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (response.status === 401) { token = ""; $("login").hidden = false; $("app").hidden = true; }
  if (!response.ok) throw new Error(data.error);
  return data;
}
$("loginForm").onsubmit = async event => {
  event.preventDefault();
  try {
    token = (await call("/api/login", { pin: $("pin").value.trim() })).token;
    try { sessionStorage.setItem("token", token); } catch (e) {}
    $("lost").textContent = "";
    refresh();
  } catch (e) { $("lost").textContent = e.message; }
};
const fmt = value => value.toLocaleString("de-DE");
function hud(num, total, title, sub, points, right, streak) {
  $("hudRingText").textContent = `${num}/${total}`;
  $("hudRing").style.setProperty("--share", total ? 100 * num / total : 0);
  $("hudTitle").textContent = title;
  $("hudSub").textContent = sub;
  $("hudPoints").textContent = fmt(points);
  $("hudRight").textContent = right;
  $("hudStreak").textContent = streak;
}
function hexButton(index, text, cls) {
  const button = el("button", undefined, "hex " + cls), outer = el("span"), inner = el("i");
  button.type = "button";
  inner.append(el("b", "ABCD"[index]), document.createTextNode(text));
  outer.append(inner);
  button.append(outer);
  return button;
}
// player chips of the phone quizzes; the choice is remembered like on the quiz page
let player = "";
async function loadPlayers() {
  let names;
  try { names = (await call("/api/players")).players; } catch (e) { $("lost").textContent = e.message; return; }
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem("quizDefaults")) || {}; } catch (e) {}
  const wanted = player || saved.player;
  if (wanted && wanted !== "*" && !names.includes(wanted)) names = [...names, wanted];
  const pick = name => {
    player = name;
    for (const b of $("players").children) {
      b.classList.toggle("primary", b.dataset.name === name);
      if (b.dataset.name === name) b.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    try {
      const values = JSON.parse(localStorage.getItem("quizDefaults")) || {};
      values.player = name;
      localStorage.setItem("quizDefaults", JSON.stringify(values));
    } catch (e) {}
    loadPast(name, true);
    if (typeof playerChanged === "function") playerChanged();
  };
  $("players").replaceChildren(...["*", ...names].map(name => {
    const button = el("button", name === "*" ? "➕ Neuer Name" : "👤 " + name);
    button.type = "button";
    button.dataset.name = name;
    button.onclick = () => {
      if (name !== "*") { pick(name); return; }
      const own = (prompt("Name") || "").trim().slice(0, 40);
      if (own) { player = own; loadPlayers(); }
    };
    return button;
  }));
  pick(wanted && names.includes(wanted) ? wanted : names[0]);
}
async function saveRound(kind, area, right, total, points) {
  try {
    await call("/api/result", { kind, area, player, right, total, points });
    loadPast(player, true);
  } catch (e) { $("lost").textContent = "Ergebnis nicht gespeichert: " + e.message; }
}
function fill(select, values) {
  const key = JSON.stringify(values);
  if (select.dataset.key === key) return;
  const old = select.value;
  select.dataset.key = key;
  select.replaceChildren(...values.map(v => new Option(v, v)));
  if (values.includes(old)) select.value = old;
}
"""

DUEL_BODY = """
<section id="join" class="card" hidden>
  <div class="grid"><div><label for="name">Wer bist du?</label><select id="name"></select></div>
    <div><label for="own">oder neuer Name</label><input id="own" maxlength="40"></div></div>
  <div class="row"><button id="enter" class="primary">Mitspielen</button></div>
</section>
<div id="people" class="row"></div>
<section id="lobby" class="card" hidden>
  <div id="settings" class="grid">
    <div><label for="area">Bereich</label><select id="area"></select></div>
    <div><label for="level">Stufe</label><select id="level"></select></div>
    <div><label for="count">Fragen</label><input id="count" type="number" min="3" max="30" value="10"></div>
  </div>
  <div class="row"><button id="start" class="primary">▶ Duell starten</button><span id="hint" class="muted"></span></div>
</section>
<section id="play" hidden>
  DUELHUD
  JARVISBAR
  <img id="picture" class="picture" alt="Bild zur Frage" hidden>
  <div id="question" class="hex"><span><i></i></span></div>
  <div id="answers"></div>
  <p id="info" role="status"></p>
  <div class="row"><button id="reveal">Auflösen</button><button id="next" class="primary">Weiter ▶</button></div>
</section>
<p id="notice" role="status"></p>
<div class="row"><button id="leave" hidden>Duell verlassen</button></div>
"""

DUEL_BODY = DUEL_BODY.replace("DUELHUD", HUD).replace("JARVISBAR", quiz_voice.BAR)

DUEL_SCRIPT = """
let state = null, drawn = "", duelStreak = 0, duelSeen = 0;
async function send(action, body) {
  try { show(await call("/api/duel/" + action, body || {})); } catch (e) { $("lost").textContent = e.message; }
}
$("enter").onclick = () => send("join", { name: $("own").value.trim() || $("name").value });
$("start").onclick = () => send("start", { area: $("area").value, level: $("level").value, count: $("count").value });
$("reveal").onclick = () => send("reveal", { number: state.number });
$("next").onclick = () => send("next", { number: state.number });
$("leave").onclick = () => send("leave");

//JARVIS
function show(s) {
  state = s;
  $("login").hidden = true; $("app").hidden = false;
  const shown = s.phase === "reveal" || s.phase === "done";
  fill($("name"), s.names);
  fill($("area"), s.areas);
  const first = !$("level").dataset.key;
  fill($("level"), s.levels);
  if (first) $("level").value = s.levels[1];
  $("join").hidden = s.joined || (s.phase !== "lobby" && s.phase !== "done");
  $("people").replaceChildren(...s.players.map(p => el("div",
    `${p.me ? "👉 " : ""}${p.name}: ${p.score}` + (s.phase === "question" ? (p.locked ? "  🔒" : "  …") : ""), "card")));
  $("lobby").hidden = !s.joined || (s.phase !== "lobby" && s.phase !== "done");
  $("settings").hidden = !s.host;
  $("start").hidden = !s.host;
  $("start").disabled = s.players.length < 2;
  $("hint").textContent = s.host ? (s.players.length < 2 ? "Warte auf Mitspieler …" : "")
                                 : "Der erste Spieler startet.";
  $("play").hidden = !s.joined || !s.question;
  $("leave").hidden = !s.joined;
  $("notice").textContent = s.notice;
  if (!s.question || !s.joined) { jarvisReset(); return; }
  const me = s.players.find(p => p.me) || {};
  if (s.number === 1 && s.phase === "question") { duelStreak = 0; duelSeen = 0; }
  if (shown && duelSeen !== s.number) { duelSeen = s.number; duelStreak = me.choice === s.correct ? duelStreak + 1 : 0; }
  loadPast(me.name, s.phase === "done" && drawn.indexOf('"done"') < 0);
  hud(s.number, s.total, `${me.name || ""} · Quiz-Duell`, `Frage ${s.number} von ${s.total}`, me.score || 0, me.score || 0,
      s.players.filter(p => p.me).length ? duelStreak : 0);
  $("question").querySelector("i").textContent = s.question;
  const picture = (s.image || "").startsWith("data:image/") ? s.image : "";
  if ($("picture").getAttribute("src") !== picture) $("picture").setAttribute("src", picture);
  $("picture").hidden = !picture;
  const key = JSON.stringify([s.number, s.question, s.phase, s.players.map(p => [p.name, p.choice])]);
  if (key !== drawn) {
    drawn = key;
    $("answers").replaceChildren(...s.options.map((text, i) => {
      const who = s.players.filter(p => p.choice === i).map(p => p.name);
      const cls = shown ? (i === s.correct ? "right" : who.length ? "wrong" : "")
                        : (me.choice === i ? "picked" : "");
      const button = el("button", undefined, "hex " + cls), outer = el("span"), inner = el("i");
      inner.append(el("b", "ABCD"[i]), document.createTextNode(text));
      if (who.length) inner.append(el("small", "◀ " + who.join(", ")));
      outer.append(inner); button.append(outer);
      button.disabled = s.phase !== "question" || me.locked;
      button.onclick = () => send("answer", { number: s.number, choice: i });
      return button;
    }));
  }
  if (s.phase === "question")
    $("info").textContent = me.locked ? "Eingeloggt. Warte auf die anderen …" : "Tippe deine Antwort an.";
  else {
    const best = Math.max(...s.players.map(p => p.score));
    const end = s.phase === "done" ? "🏆 " + s.players.filter(p => p.score === best).map(p => p.name).join(" und ") +
                ` mit ${best} von ${s.total}. ` : "";
    $("info").textContent = end + s.players.map(p =>
      `${p.name}: ${p.choice === null ? "keine Antwort" : "ABCD"[p.choice] + (p.choice === s.correct ? " ✔" : " ✘")}`
    ).join(" · ") + `  ·  Richtig: ${"ABCD"[s.correct]}  ${s.explanation ? "💡 " + s.explanation : ""}`;
  }
  jarvisSay("duel", { question: "question", reveal: "result", done: "final" }[s.phase], `${s.number}|${s.question}`,
            s.phase === "question" ? 0 : 500);
  $("reveal").hidden = !(s.host && s.phase === "question" && me.locked);
  $("next").hidden = !(s.host && s.phase === "reveal");
}
async function refresh() {
  try { show(await call("/api/duel/state")); $("lost").textContent = ""; }
  catch (e) { if (token) $("lost").textContent = "Keine Verbindung zum PC."; }
}
async function loop() { if (token) await refresh(); setTimeout(loop, 900); }
if (!token) { $("login").hidden = false; $("app").hidden = true; }
loop();
"""

DUEL_SCRIPT = DUEL_SCRIPT.replace("//JARVIS", quiz_voice.SCRIPT)

EXTRA = """
.hex.picked { --edge:#F59E0B; --fill:#4A3208 }
.hex small { margin-left:auto; color:#FBBF24; font-size:14px; font-weight:700 }
#people .card { margin:0; flex:1; text-align:center }
.pre { white-space:pre-wrap; overflow-wrap:anywhere }
#choices { flex-direction:column; align-items:stretch }
textarea { width:100%; font:inherit; color:inherit; background:#0D1630; border:1px solid #2C3D6E;
           border-radius:10px; padding:12px }
"""


def page(title, body, script, active):
    return ('<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">'
            f'<title>{title} · Family Quiz</title><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{STYLE}{EXTRA}</style></head><body><main>{header(active)}'
            '<div id="lost" class="muted" role="alert"></div>'
            '<section id="login" class="card" hidden><form id="loginForm"><label for="pin">PIN vom PC</label>'
            '<input id="pin" inputmode="numeric" autocomplete="off" maxlength="8">'
            '<div class="row"><button class="primary">Verbinden</button></div></form></section>'
            f'<div id="app">{body}<a class="overviewLink" href="/uebersicht">🏆 Übersicht · Bestenliste</a></div></main><script>{COMMON}{script}</script></body></html>')


DUEL_PAGE = page("Quiz-Duell", DUEL_BODY, DUEL_SCRIPT, "/duell")
