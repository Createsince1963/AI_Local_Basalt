"""The page the tablet shows. It is kept in Python so that a built EXE needs no extra data file.

Texts from the model are only ever set with textContent, never as HTML.
"""

STYLE = """
.wide { grid-column: 1 / -1 }
* { box-sizing:border-box; -webkit-tap-highlight-color:transparent }
body { margin:0; min-height:100vh; color:#E8EFFB; font:18px system-ui,"Segoe UI",sans-serif;
       background:linear-gradient(#04080F,#12214A) fixed }
main { max-width:1180px; margin:0 auto; padding:14px }
h1 { font-weight:300; letter-spacing:4px; margin:4px 0; font-size:28px }
.muted { color:#8A97BD; font-size:15px }
[hidden] { display:none !important }
.card { background:rgba(14,24,46,.85); border:1px solid #22305A; border-radius:14px; padding:16px; margin-top:12px }
label { display:block; color:#8A97BD; font-size:14px; margin-bottom:4px }
input, select, button { font:inherit; color:inherit; background:#0D1630; border:1px solid #2C3D6E;
                        border-radius:10px; padding:12px 14px; min-height:52px }
input, select { width:100% }
button { cursor:pointer; touch-action:manipulation }
button.primary { background:linear-gradient(90deg,#123A63,#3A2A7A); border-color:#35D0FF; font-weight:700 }
button:disabled { opacity:.45 }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px }
.row { display:flex; gap:12px; flex-wrap:wrap; align-items:center; margin-top:14px }
#play { display:grid; grid-template-columns:1fr; gap:14px; margin-top:12px }
#play.ladder { grid-template-columns:1fr 250px }
.hex { --edge:#3B5BA8; --fill:#0F1A3A; position:relative; margin:10px 0; min-height:70px; width:100%;
       border:0; background:none; padding:0; display:block }
.hex::before { content:""; position:absolute; left:0; right:0; top:50%; height:2px; background:var(--edge) }
.hex > span { position:relative; display:flex; align-items:center; gap:12px; min-height:70px; margin:0 14px;
              padding:2px; background:var(--edge);
              clip-path:polygon(0 50%,24px 0,calc(100% - 24px) 0,100% 50%,calc(100% - 24px) 100%,24px 100%) }
.hex > span > i { flex:1; align-self:stretch; display:flex; align-items:center; gap:12px; padding:8px 30px;
                  background:var(--fill); font-style:normal;
                  clip-path:polygon(0 50%,23px 0,calc(100% - 23px) 0,100% 50%,calc(100% - 23px) 100%,23px 100%) }
.hex b { color:#F59E0B }
#question { --edge:#22D3EE; font-weight:700; font-size:22px; text-align:center; overflow-wrap:anywhere }
#question i { justify-content:center }
#answers { display:grid; grid-template-columns:1fr 1fr }
#answers .hex { text-align:left; min-width:0; overflow-wrap:anywhere; opacity:1 }
.hex.right { --edge:#22C55E; --fill:#14532D }
.hex.wrong { --edge:#EF4444; --fill:#7F1D1D }
.hex.gone { --edge:#22305A }
.hex.gone i { visibility:visible; color:transparent } .hex.gone b { visibility:hidden }
#bar { height:10px; border-radius:5px; background:#22305A; overflow:hidden; flex:1 }
#bar div { height:100%; background:#22D3EE }
#jokers { display:flex; justify-content:space-around; gap:8px; margin-bottom:8px }
#jokers button { width:70px; height:56px; min-height:56px; border-radius:50%; padding:0; font-weight:700;
                 font-size:14px }
#jokers button.used { position:relative; color:#8A97BD; opacity:.8 }
#jokers button.used::after { content:"✕"; position:absolute; inset:0; display:flex; align-items:center;
                             justify-content:center; color:#EF4444; font-size:44px }
.step { display:flex; gap:8px; padding:3px 10px; border-radius:8px; color:#F59E0B; font-size:16px }
.step span { width:26px; text-align:right } .step em { width:20px; font-style:normal }
.step strong { flex:1; text-align:right; font-weight:600 }
.step.safe { color:#fff }
.step.now { color:#fff; background:linear-gradient(#FBBF24,#C2650A) }
.step.good { background:rgba(34,197,94,.18) } .step.bad { background:rgba(239,68,68,.22) }
.poll { display:flex; gap:18px; align-items:flex-end; height:140px }
.poll div { text-align:center; width:60px; font-size:14px }
.poll u { display:block; background:#22D3EE; border-radius:4px; text-decoration:none }
@media (max-width:820px) {
  #play.ladder { grid-template-columns:1fr }
  #side { order:-1 }
  #steps .step:not(.now) { display:none }
}
@media (max-width:560px) { #answers { grid-template-columns:1fr } }
/* phones, reference Samsung S22 (360 px wide): small headline, two columns, start button always in reach */
@media (max-width:560px) {
  body { font-size:16px }
  main { padding:8px }
  h1 { font-size:17px; letter-spacing:2px; margin:0 }
  .muted { font-size:12px }
  .card { padding:10px; margin-top:8px }
  .grid { grid-template-columns:1fr 1fr; gap:8px }
  label { font-size:12px; margin-bottom:2px }
  input, select, button { padding:8px 10px; min-height:44px }
  .row { gap:8px; margin-top:8px }
  #players { margin-top:0 }
  #total { margin:0; line-height:44px }
  .startrow { position:sticky; bottom:0; padding:8px 0; background:#0E182E; z-index:2 }
  .startrow button { width:100% }
  main:has(#play:not([hidden])) > h1, main:has(#play:not([hidden])) > #model { display:none }
}
"""

SCRIPT = """
const $ = id => document.getElementById(id);
let token = "", state = null, built = false, deadline = 0, clockEnd = 0, shownKey = "";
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
  if (response.status === 401) { token = ""; show(null); }
  if (!response.ok) throw new Error(data.error);
  return data;
}

async function act(path, body) {
  try { show(await call(path, body || {})); } catch (e) { $("lost").textContent = e.message; }
}

async function poll() {
  if (token) {
    try { show(await call("/api/state")); $("lost").textContent = ""; }
    catch (e) { $("lost").textContent = token ? "Keine Verbindung zum PC." : ""; }
  }
  setTimeout(poll, state && state.thinking ? 700 : 1000);
}

$("loginForm").onsubmit = async event => {
  event.preventDefault();
  try {
    token = (await call("/api/login", { pin: $("pin").value.trim() })).token;
    try { sessionStorage.setItem("token", token); } catch (e) {}
    $("pin").value = "";
    $("lost").textContent = "";
    show(await call("/api/state"));
  } catch (e) { $("lost").textContent = e.message; }
};

function fill(select, values, own) {
  const old = select.value;
  select.replaceChildren(...values.map(v => new Option(v, v)));
  if (own) select.add(new Option(own, "*"));
  if (values.includes(old) || old === "*") select.value = old;
}

function modeChanged() {
  const ladder = $("mode").value === "Millionenleiter";
  for (const id of ["areaBox", "countBox"]) $(id).hidden = ladder;
  const timed = $("mode").value === "Quiz auf Zeit";
  $("minutesBox").hidden = !timed;
  if (timed && !Number($("limit").value)) $("limit").value = 0.5;
  showTotal();
  $("stages").hidden = !ladder;
  $("areaOwn").hidden = $("area").value !== "*";
  $("languageOwn").hidden = $("language").value !== "*";
}

function showTotal() {
  const count = Math.min(30, Math.max(3, Math.trunc(Number($("count").value)) || 10));
  const total = Math.round(count * Math.round(Number($("limit").value) * 60) * 105 / 100);
  $("total").textContent = `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")} min`;
}
for (const id of ["count", "limit"]) $(id).oninput = showTotal;

function buildSetup(setup) {
  fill($("mode"), setup.modes);
  buildPlayers(setup.players);
  fill($("level"), setup.levels);
  $("level").value = setup.levels[1];
  fill($("area"), setup.areas, "Eigener Bereich …");
  fill($("language"), setup.languages, "Andere Sprache …");
  $("stages").textContent = "Alle Bereiche gemischt, 15 Fragen in der gewählten Stufe.";
  modeChanged();
  built = true;
}

for (const id of ["mode", "area", "language"]) $(id).onchange = modeChanged;

let player = null;                   // chosen anew for every quiz; "*" is a new name

function buildPlayers(names) {
  player = null;
  $("playerOwn").hidden = true;
  const buttons = [...names, "*"].map(name => {
    const button = el("button", name === "*" ? "➕ Neuer Name" : "👤 " + name);
    button.type = "button";
    button.setAttribute("aria-pressed", "false");
    button.onclick = () => {
      player = name;
      for (const other of buttons) {
        other.classList.toggle("primary", other === button);
        other.setAttribute("aria-pressed", other === button);
      }
      $("playerOwn").hidden = name !== "*";
      $("setupNotice").textContent = "";
      if (name === "*") $("playerOwn").focus();
    };
    return button;
  });
  $("players").replaceChildren(...buttons);
}

$("startForm").onsubmit = event => {
  event.preventDefault();
  const pick = id => $(id).value === "*" ? $(id + "Own").value : $(id).value;
  const name = player === "*" ? $("playerOwn").value.trim() : player;
  if (!name) { $("setupNotice").textContent = "Bitte zuerst antippen, wer spielt."; return; }
  act("/api/start", { player: name, mode: $("mode").value, area: pick("area"), language: pick("language"),
                      level: $("level").value, count: $("count").value,
                      limit: $("limit").value });
};
$("next").onclick = () => act("/api/next", { number: state.number });
$("quit").onclick = () => act("/api/quit");
$("cancel").onclick = () => act("/api/quit");
$("again").onclick = () => { built = false; act("/api/quit"); };
for (const button of document.querySelectorAll("#jokers button"))
  button.onclick = () => act("/api/joker", { number: state.number, kind: button.dataset.kind });

const money = value => value.toLocaleString("de-DE");

function hexButton(index, text, cls) {
  const button = el("button", undefined, "hex " + cls);
  const outer = el("span"), inner = el("i");
  inner.append(el("b", "ABCD"[index]), document.createTextNode(text));
  outer.append(inner);
  button.append(outer);
  return button;
}

function drawGame(s) {
  const answered = s.phase !== "question", ladder = s.mode === "Millionenleiter";
  $("play").classList.toggle("ladder", ladder);
  $("side").hidden = !ladder;
  $("status").textContent = `${s.player} · Frage ${s.number} von ${s.total}` + (s.level ? ` · Stufe ${s.level}` : "") +
    (s.history ? ` · Diese Frage: ${s.history}` : "");
  $("score").textContent = `${money(s.points)} ${ladder ? "€" : "Punkte"} · richtig: ${s.right} · Serie: ${s.streak}`;
  $("question").querySelector("i").textContent = s.question;
  const key = JSON.stringify([s.question, s.options, s.phase, s.chosen, s.thinking]);
  if (key !== shownKey) {              // only rebuild on changes, so that a tap is never lost
    if (s.phase === "answered" && shownKey) melody(s.chosen === s.correct, ladder);
    shownKey = key;
    $("answers").replaceChildren(...s.options.map((text, i) => {
      const cls = text === null ? "gone" : !answered ? "" :
                  i === s.correct ? "right" : i === s.chosen ? "wrong" : "";
      const button = hexButton(i, text === null ? "–" : text, cls);
      button.disabled = answered || text === null || s.thinking;
      button.onclick = () => act("/api/answer", { number: s.number, choice: i });
      return button;
    }));
  }
  $("info").textContent = answered ? `${s.verdict}  💡 ${s.explanation}` :
                          s.thinking ? "Der Joker überlegt …" : s.hint || s.notice;
  $("next").hidden = !answered || s.phase === "done";
  $("next").textContent = s.over ? "Ergebnis ▶" : "Weiter ▶";
  $("quit").hidden = s.phase === "done";
  $("quit").disabled = s.thinking;
  $("done").hidden = s.phase !== "done";
  $("result").textContent = s.phase === "done" ? s.notice : "";
  $("poll").hidden = !s.poll;
  $("poll").replaceChildren(...(s.poll || []).map((share, i) => {
    const column = el("div", `${share} %`), bar = el("u");
    bar.style.height = Math.max(2, share) + "px";
    column.append(bar, el("div", "ABCD"[i]));
    return column;
  }));
  for (const button of document.querySelectorAll("#jokers button")) {
    const used = s.used.includes(button.dataset.kind);
    button.classList.toggle("used", used);
    button.disabled = used || answered || s.thinking;
  }
  $("steps").replaceChildren(...s.ladder.map((amount, i) => {
    const mark = s.marks[i], now = i === s.number - 1 && !answered;
    const row = el("div", undefined, "step" + (s.safe.includes(i + 1) || i === 14 ? " safe" : "") +
                   (now ? " now" : mark === true ? " good" : mark === false ? " bad" : ""));
    row.append(el("span", i + 1), el("em", mark === true ? "✔" : mark === false ? "✘" : now ? "◆" : ""),
               el("strong", money(amount) + " €"));
    return row;
  }).reverse());
  const running = s.phase === "question" && !s.thinking;
  deadline = s.limit ? (running ? performance.now() + s.remaining * 1000 : -s.remaining * 1000) : 0;
  clockEnd = s.clock ? (running ? performance.now() + s.clock * 1000 : -s.clock * 1000) : 0;
  $("timer").hidden = !s.limit && !s.clock;
  $("timer").dataset.limit = s.limit;
  tick();
}

let audio = null, lastBeat = 0;     // sounds need a tap first: the start button creates the audio context

function wake() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!audio && Context) audio = new Context();
  if (audio) audio.resume();
}
document.addEventListener("pointerdown", wake);

function note(frequency, start, length, volume, type) {
  if (!audio) return;
  const osc = audio.createOscillator(), gain = audio.createGain(), at = audio.currentTime + start;
  osc.type = type || "triangle";
  osc.frequency.value = frequency;
  gain.gain.setValueAtTime(volume, at);
  gain.gain.exponentialRampToValueAtTime(0.001, at + length);
  osc.connect(gain).connect(audio.destination);
  osc.start(at);
  osc.stop(at + length);
}

function melody(right, ladder) {
  const notes = !right ? [[233, 0, .3], [175, .28, .7]] :
    ladder ? [[392, 0, .2], [523, .14, .2], [659, .28, .2], [784, .42, .4], [587, .77, .2], [698, .91, .2],
              [523, 1.05, 1.3], [659, 1.05, 1.3], [784, 1.05, 1.3], [1047, 1.05, 1.3]] :
    [[523, 0, .15], [659, .11, .15], [784, .22, .15], [1047, .33, .5]];
  for (const [frequency, start, length] of notes) note(frequency, start, length, .18);
}

function tick() {
  if (!deadline && !clockEnd) return;
  const running = [deadline, clockEnd].filter(end => end > 0).map(end => (end - performance.now()) / 1000);
  const beat = running.length ? Math.ceil(Math.min(...running)) : 0;
  if (beat > 0 && beat <= 10 && beat !== lastBeat) note(beat % 2 ? 1500 : 2300, 0, .05, .3, "square");
  lastBeat = beat;
  const left = end => Math.max(0, end > 0 ? (end - performance.now()) / 1000 : -end / 1000);
  const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  const parts = [];
  if (deadline) parts.push(clock(left(deadline)));
  if (clockEnd) parts.push("gesamt " + clock(left(clockEnd)));
  $("time").textContent = parts.join(" · ");
  $("bar").hidden = !deadline;
  const share = deadline ? left(deadline) / Number($("timer").dataset.limit) : 0;
  $("bar").firstElementChild.style.width = Math.min(100, share * 100) + "%";
  $("bar").firstElementChild.style.background = share > 0.5 ? "#22D3EE" : share > 0.2 ? "#F59E0B" : "#EF4444";
}
setInterval(tick, 200);

function show(s) {
  state = s;
  $("login").hidden = !!token;
  const phase = s && token ? s.phase : "";
  $("setup").hidden = phase !== "setup";
  $("wait").hidden = phase !== "preparing";
  $("play").hidden = !["question", "answered", "done"].includes(phase);
  if (!s) { built = false; return; }
  $("model").textContent = s.model + (s.ready ? " · bereit" : " · Server am PC nicht bereit");
  if (phase === "setup") {
    if (!built) buildSetup(s.setup);
    $("setupNotice").textContent = s.notice;
    $("start").disabled = !s.ready;
  }
  if (phase === "preparing") $("progress").textContent = s.notice;
  if (!$("play").hidden) drawGame(s);
}

show(null);
poll();
"""

BODY = """
<main>
<h1>QUIZ LAURA</h1><div id="model" class="muted"></div><div id="lost" class="muted" role="alert"></div>

<section id="login" class="card">
  <form id="loginForm">
    <label for="pin">PIN vom PC</label>
    <input id="pin" inputmode="numeric" autocomplete="off" maxlength="6">
    <div class="row"><button class="primary">Verbinden</button></div>
  </form>
</section>

<section id="setup" class="card" hidden>
  <form id="startForm">
    <div class="grid">
      <div class="wide"><label>Wer spielt?</label><div id="players" class="row" role="group"></div>
        <input id="playerOwn" maxlength="40" placeholder="Name" hidden></div>
      <div><label for="mode">Spielart</label><select id="mode"></select></div>
      <div><label for="language">Sprache</label><select id="language"></select>
        <input id="languageOwn" maxlength="80" placeholder="z. B. Polnisch" hidden></div>
      <div id="areaBox"><label for="area">Bereich</label><select id="area"></select>
        <input id="areaOwn" maxlength="80" placeholder="z. B. Vulkane" hidden></div>
      <div id="levelBox"><label for="level">Stufe</label><select id="level"></select></div>
      <div id="countBox"><label for="count">Anzahl Fragen</label>
        <input id="count" type="number" min="3" max="30" value="10"></div>
      <div id="minutesBox"><label>Gesamtzeit (+5 %)</label><p id="total"></p></div>
      <div><label for="limit">Min. je Antwort (0 = ohne)</label>
        <input id="limit" type="number" min="0" max="60" step="0.25" value="0"></div>
    </div>
    <p id="stages" class="muted"></p>
    <div class="row startrow"><button id="start" class="primary">▶ Quiz starten</button></div>
    <p id="setupNotice" role="status"></p>
  </form>
</section>

<section id="wait" class="card" hidden>
  <p id="progress" role="status"></p>
  <button id="cancel">Abbrechen</button>
</section>

<section id="play" hidden>
  <div>
    <div id="status"></div><div id="score" class="muted"></div>
    <div id="timer" class="row" hidden><div id="bar"><div></div></div><b id="time"></b></div>
    <div id="question" class="hex"><span><i></i></span></div>
    <div id="answers"></div>
    <p id="info" role="status"></p>
    <div class="row"><button id="quit">Aufhören</button><button id="next" class="primary" hidden></button></div>
    <div id="done" class="card" hidden><h2 id="result"></h2>
      <button id="again" class="primary">Neues Quiz</button></div>
    <div id="poll" class="poll" hidden></div>
  </div>
  <aside id="side" class="card">
    <div id="jokers">
      <button data-kind="half">50:50</button><button data-kind="ai">AI</button>
      <button data-kind="audience" aria-label="Publikum">👥</button>
    </div>
    <div id="steps"></div>
  </aside>
</section>
</main>
"""

PAGE = ('<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Quiz Laura</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{STYLE}</style></head><body>{BODY}<script>{SCRIPT}</script></body></html>")
