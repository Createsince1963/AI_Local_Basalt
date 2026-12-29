"""Pages for duel and school. Same look as the quiz page; model texts are only set with textContent."""
from quiz_page import STYLE

COMMON = """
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
  <div id="status" class="muted"></div>
  <div id="question" class="hex"><span><i></i></span></div>
  <div id="answers"></div>
  <p id="info" role="status"></p>
  <div class="row"><button id="reveal">Auflösen</button><button id="next" class="primary">Weiter ▶</button></div>
</section>
<p id="notice" role="status"></p>
<div class="row"><button id="leave" hidden>Duell verlassen</button></div>
"""

DUEL_SCRIPT = """
let state = null, drawn = "";
async function send(action, body) {
  try { show(await call("/api/duel/" + action, body || {})); } catch (e) { $("lost").textContent = e.message; }
}
$("enter").onclick = () => send("join", { name: $("own").value.trim() || $("name").value });
$("start").onclick = () => send("start", { area: $("area").value, level: $("level").value, count: $("count").value });
$("reveal").onclick = () => send("reveal", { number: state.number });
$("next").onclick = () => send("next", { number: state.number });
$("leave").onclick = () => send("leave");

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
  if (!s.question) return;
  const me = s.players.find(p => p.me) || {};
  $("status").textContent = `Frage ${s.number} von ${s.total}`;
  $("question").querySelector("i").textContent = s.question;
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

SCHOOL_BODY = """
<div id="model" class="muted"></div>
<section class="card"><div class="grid">
  <div><label for="subject">Fach</label><select id="subject"></select></div>
  <div><label for="area">Gebiet</label><select id="area"></select></div>
  <div><label for="topic">Thema</label><select id="topic"></select></div>
  <div><label for="level">Stufe</label><select id="level"></select></div>
  <div><label for="kind">Fragetyp</label><select id="kind">
    <option value="mc">Multiple Choice</option><option value="short">Kurzantwort</option>
    <option value="calc">Rechenaufgabe</option></select></div>
</div>
<div class="row"><button id="explain">💡 Erklären</button><button id="ask" class="primary">❓ Frage stellen</button></div>
</section>
<p id="notice" role="status"></p>
<div id="text" class="card pre" hidden></div>
<section id="task" class="card" hidden>
  <div id="qtext" class="pre"></div>
  <div id="choices" class="row"></div>
  <div id="free"><textarea id="reply" rows="4" placeholder="Deine Antwort"></textarea>
    <div class="row"><button id="send" class="primary">Antwort prüfen</button></div></div>
  <p id="graded" class="pre" role="status"></p>
</section>
"""

SCHOOL_SCRIPT = """
let state = null, drawn = "";
async function send(action, body) {
  try { show(await call("/api/school/" + action, body || {})); } catch (e) { $("lost").textContent = e.message; }
}
const where = () => ({ subject: $("subject").value, area: $("area").value, topic: $("topic").value,
                       level: $("level").value, kind: $("kind").value });
$("explain").onclick = () => send("explain", where());
$("ask").onclick = () => send("ask", where());
$("send").onclick = () => send("answer", { answer: $("reply").value });
function lists() {
  const areas = state.subjects[$("subject").value] || {};
  fill($("area"), Object.keys(areas));
  fill($("topic"), areas[$("area").value] || []);
}
$("subject").onchange = lists;
$("area").onchange = lists;
function show(s) {
  state = s;
  $("login").hidden = true; $("app").hidden = false;
  $("model").textContent = s.model + (s.ready ? " · bereit" : " · Modell am PC nicht gestartet");
  fill($("subject"), Object.keys(s.subjects));
  const first = !$("level").dataset.key;
  fill($("level"), s.levels);
  if (first) $("level").value = s.levels[1];
  lists();
  $("explain").disabled = $("ask").disabled = s.busy || !s.ready;
  $("notice").textContent = s.busy ? "⏳ Die KI arbeitet …" : s.error;
  $("text").hidden = !s.text;
  $("text").textContent = s.text;
  const q = s.question;
  $("task").hidden = !q;
  if (!q) { drawn = ""; return; }
  if (q.text !== drawn) {
    drawn = q.text;
    $("reply").value = "";
    $("qtext").textContent = q.text;
    $("choices").replaceChildren(...(q.options || []).map((o, i) => {
      const button = el("button", o, "wide");
      button.onclick = () => send("answer", { answer: i });
      return button;
    }));
  }
  for (const button of $("choices").children) button.disabled = s.busy || !!s.result;
  $("free").hidden = q.type === "mc" || !!s.result;
  $("send").disabled = s.busy;
  $("graded").textContent = s.result ?
    `Punkte: ${s.result.points} – ${s.result.feedback}\\n\\nLösung: ${s.solution}` : "";
}
async function refresh() {
  try { show(await call("/api/school/state")); $("lost").textContent = ""; }
  catch (e) { if (token) $("lost").textContent = "Keine Verbindung zum PC."; }
}
async function loop() {
  if (token && (!state || state.busy)) await refresh();
  setTimeout(loop, 1000);
}
if (!token) { $("login").hidden = false; $("app").hidden = true; }
loop();
"""

EXTRA = """
.hex.picked { --edge:#F59E0B; --fill:#4A3208 }
.hex small { margin-left:auto; color:#FBBF24; font-size:14px; font-weight:700 }
#people .card { margin:0; flex:1; text-align:center }
.pre { white-space:pre-wrap; overflow-wrap:anywhere }
#choices { flex-direction:column; align-items:stretch }
textarea { width:100%; font:inherit; color:inherit; background:#0D1630; border:1px solid #2C3D6E;
           border-radius:10px; padding:12px }
"""


def page(title, body, script):
    return ('<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">'
            f'<title>{title}</title><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{STYLE}{EXTRA}</style></head><body><main><h1>{title.upper()}</h1>'
            '<div id="lost" class="muted" role="alert"></div>'
            '<section id="login" class="card" hidden><form id="loginForm"><label for="pin">PIN vom PC</label>'
            '<input id="pin" inputmode="numeric" autocomplete="off" maxlength="6">'
            '<div class="row"><button class="primary">Verbinden</button></div></form></section>'
            f'<div id="app">{body}</div></main><script>{COMMON}{script}</script></body></html>')


DUEL_PAGE = page("Quiz-Duell", DUEL_BODY, DUEL_SCRIPT)
SCHOOL_PAGE = page("Schule", SCHOOL_BODY, SCHOOL_SCRIPT)
