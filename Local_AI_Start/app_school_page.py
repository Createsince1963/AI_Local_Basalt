"""The school page of the phone app: same parts as the PC window. Model texts are only set with textContent."""
from app_pages import page

SCHOOL_BODY = """
<div class="seg" id="tabsSchool" role="tablist">
  <button type="button" data-tab="learn">💡 Lernen</button><button type="button" data-tab="practise">🎯 Üben</button>
  <button type="button" data-tab="test">🏆 Test</button><button type="button" data-tab="progress">📈 Fortschritt</button>
  <button type="button" data-tab="write">✍️ Schreiben</button>
</div>
<div class="hud hero" id="hero" hidden>
  <div class="ring" id="heroRing"><div><span id="heroLevel"></span></div></div>
  <div class="who"><div id="heroName" class="title"></div><div class="xp"><i id="heroBar"></i></div>
    <div id="heroXp" class="muted"></div></div>
  <div class="tiles">
    <div class="tile" style="--c:#F59E0B"><span>🔥 Tage in Folge</span><b id="heroDays"></b></div>
    <div class="tile"><span>🎯 Tagesziel</span><b id="heroGoal"></b></div>
    <div class="tile" style="--c:#8B5CF6"><span>⏰ Heute aktiv</span><b id="heroTime"></b></div></div>
</div>

<section class="card" id="chooser"><div class="grid">
  <div><label for="who">Wer lernt?</label><select id="who"></select></div>
  <div class="pick"><label for="subject">Fach</label><input id="subject" list="subjectList" maxlength="80"><datalist id="subjectList"></datalist></div>
  <div class="pick"><label for="area">Lernbereich</label><input id="area" list="areaList" maxlength="80"><datalist id="areaList"></datalist></div>
  <div class="pick"><label for="topic">Thema</label><input id="topic" list="topicList" maxlength="200" placeholder="frei wählbar"><datalist id="topicList"></datalist></div>
  <div class="pick"><label for="klasse">Klasse</label><select id="klasse"></select></div>
  <div><label for="level">Stufe</label><select id="level"></select></div>
  <div class="pick"><label for="source">Fragen aus</label><select id="source"></select></div>
</div></section>

<div id="work" class="row" hidden><span id="note" class="muted"></span><button type="button" id="stop">Abbrechen</button></div>
<p id="error" role="alert"></p>

<section data-panel="learn">
  <div class="chips" id="styles"></div>
  <div id="lesson" class="card md" hidden></div>
  <form id="followForm" class="line"><input id="follow" maxlength="2000" placeholder="Frag die AI …"><button>💬 Fragen</button></form>
</section>

<section data-panel="practise" hidden>
  <div class="line"><select id="kind"></select><button type="button" id="ask" class="primary">▶ Neue Frage</button></div>
  <div id="pq" hidden>
    <div id="question" class="hex"><span><i id="qtext"></i></span></div>
    <div id="answers"></div>
    <div id="free"><textarea id="reply" rows="4" maxlength="4000" placeholder="Deine Antwort"></textarea>
      <div class="row"><button type="button" id="check" class="primary">✔ Antwort prüfen</button></div></div>
    <div class="row"><button type="button" id="hint">💡 Hilfe</button><button type="button" id="why">🤖 Warum?</button>
      <button type="button" id="next" class="primary">Weiter ▶</button></div>
    <div id="graded" class="card" hidden></div>
    <div id="hintBox" class="card md" hidden></div>
  </div>
</section>

<section data-panel="test" hidden>
  <div id="testSetup" class="card"><div class="grid">
    <div><label for="count">Anzahl Fragen</label><input id="count" type="number" min="1" max="30" value="8"></div>
    <div><label for="minutes">Zeitlimit in Minuten (0 = ohne)</label><input id="minutes" type="number" min="0" max="180" value="0"></div>
  </div><div class="chips" id="types"></div>
  <div class="row"><button type="button" id="testStart" class="primary">▶ Test starten</button></div></div>
  <div id="testRun" hidden><div id="testHead" class="card"></div><div id="sheet"></div>
    <div class="row"><button type="button" id="testSubmit" class="primary">✔ Abgeben und bewerten</button>
      <button type="button" id="testClose">Neuer Test</button></div></div>
</section>

<section data-panel="progress" hidden>
  <div id="weak" class="card"></div>
  <div id="chart" class="card chart" hidden></div>
  <div id="history"></div>
</section>

<section data-panel="write" hidden>
  <div class="card"><div class="grid">
    <div><label for="wLang">Sprache</label><select id="wLang"></select></div>
    <div class="wide"><label for="wKind">Textsorte</label><select id="wKind"></select></div>
    <div class="pick"><label for="wTitle">Thema / Titel</label><input id="wTitle" maxlength="200" placeholder="z. B. Skiurlaub"></div>
    <div class="pick"><label for="wStored">Meine Texte</label><select id="wStored"></select></div>
  </div>
  <textarea id="editor" rows="10" placeholder="Schreib hier deinen Text. Markiere eine Stelle, wenn die Hilfe nur diese prüfen soll."></textarea>
  <div class="line"><span id="wInfo" class="muted"></span><button type="button" id="wNew">＋ Neuer Text</button></div></div>
  <div class="chips" id="actions"></div>
  <form id="wordForm" class="line"><input id="wanted" maxlength="200" placeholder="Wort umschreiben …"><button>🔎 Finden</button></form>
  <form id="askForm" class="line"><input id="wQuestion" maxlength="500" placeholder="Eigene Frage zum Text"><button>💬 Fragen</button></form>
  <div id="help" class="card md" hidden></div>
  <div class="row"><button type="button" id="insert" class="primary" hidden>⬅ In meinen Text übernehmen</button></div>
</section>
"""

SCHOOL_SCRIPT = r"""
let state = null, setup = null, tab = "learn", drawnQ = "", drawnTest = "", answers = [], marked = "";
let draftName = "", draftChanged = false, saveTimer = 0, testEnd = 0;

// small safe markdown: headings, lists, rules, bold; everything else stays text
function md(node, text) {
  if (node.dataset.md === text) return;
  node.dataset.md = text;
  node.replaceChildren();
  let list = null;
  const rich = (target, line) => line.split("**").forEach((part, i) =>
    part && target.append(i % 2 ? el("strong", part) : document.createTextNode(part)));
  for (const line of text.split("\n")) {
    const head = line.match(/^(#{1,6})\s+(.*)/), item = line.match(/^\s*(?:[-*•]|(\d+)\.)\s+(.*)/);
    if (item) {
      const kind = item[1] ? "OL" : "UL";
      if (!list || list.nodeName !== kind) { list = el(kind.toLowerCase()); node.append(list); }
      const li = el("li"); rich(li, item[2]); list.append(li);
      continue;
    }
    list = null;
    if (!line.trim()) continue;
    if (/^\s*(---+|\*\*\*+)\s*$/.test(line)) { node.append(el("hr")); continue; }
    const block = el(head ? "h3" : "p"); rich(block, head ? head[2] : line); node.append(block);
  }
}

const where = () => ({ subject: $("subject").value, area: $("area").value, topic: $("topic").value,
                       level: $("level").value, klasse: $("klasse").value, source: $("source").value });

async function school(action, body) {
  return call("/api/school/" + action, body || {});
}
async function send(action, body) {
  try { show(await school(action, body)); $("lost").textContent = ""; } catch (e) { $("lost").textContent = e.message; }
}

function options(select, pairs) {
  select.replaceChildren(...pairs.map(([text, value]) => new Option(text, value)));
}
function lists() {
  const subjects = setup.subjects, areas = subjects[$("subject").value] || {};
  options($("subjectList"), Object.keys(subjects).map(s => [s, s]));
  options($("areaList"), Object.keys(areas).map(a => [a, a]));
  options($("topicList"), (areas[$("area").value] || []).map(t => [t, t]));
}
function apply(s) {
  setup = s;
  options($("who"), [...s.profiles.map(p => [p, p]), ["+ Neuer Name", "*"]]);
  $("who").value = s.profile;
  options($("level"), s.levels.map(v => [v, v]));
  options($("klasse"), s.grades.map(v => [v, v]));
  options($("source"), s.sources.map((v, i) => [v, i]));
  options($("kind"), Object.entries(s.types).map(([k, v]) => [v, k]));
  options($("wLang"), s.languages.map(v => [v, v]));
  options($("wKind"), s.kinds.map(v => [v, v]));
  const last = s.last || {}, first = Object.keys(s.subjects)[0];
  $("subject").value = last.subject || first;
  $("area").value = last.area || Object.keys(s.subjects[$("subject").value] || {})[0] || "";
  $("topic").value = last.topic || "";
  $("level").value = last.level || "Normal";
  $("klasse").value = last.klasse || s.grades[0];
  lists();
  $("styles").replaceChildren(...s.styles.map((name, i) => {
    const button = el("button", name, i ? "" : "primary");
    button.type = "button";
    button.onclick = () => send("explain", { ...where(), how: i });
    return button;
  }));
  $("types").replaceChildren(...Object.entries(s.types).map(([key, name]) => {
    const button = el("button", name, key === "essay" ? "" : "primary");
    button.type = "button";
    button.dataset.key = key;
    button.onclick = () => button.classList.toggle("primary");
    return button;
  }));
  $("actions").replaceChildren(...s.actions.map(([key, name]) => {
    const button = el("button", name);
    button.type = "button";
    button.onclick = () => help({ action: key });
    return button;
  }));
}
for (const id of ["subject", "area"]) $(id).oninput = () => {
  if (id === "subject") $("area").value = "";
  $("topic").value = "";
  lists();
};
// a tap shows the whole list again, not only entries that match the text in the field
for (const id of ["subject", "area", "topic"]) {
  $(id).onfocus = () => { $(id).dataset.old = $(id).value; $(id).value = ""; };
  $(id).onblur = () => { if (!$(id).value) $(id).value = $(id).dataset.old || ""; };
  $(id).onchange = lists;
}

$("who").onchange = async () => {
  await saveDraft();
  let name = $("who").value;
  if (name === "*") name = (prompt("Name") || "").trim();
  try {
    if (name) apply(await school("profile", { name }));
    else $("who").value = setup.profile;
    draftName = ""; drawnQ = drawnTest = "";
    await send("open", {});
    openTab(tab);
  } catch (e) { $("lost").textContent = e.message; }
};

function openTab(name) {
  tab = name;
  for (const b of $("tabsSchool").children) b.classList.toggle("primary", b.dataset.tab === name);
  for (const panel of document.querySelectorAll("[data-panel]")) panel.hidden = panel.dataset.panel !== name;
  $("chooser").hidden = name === "progress";
  for (const node of document.querySelectorAll("#chooser .pick")) node.hidden = name === "write";
  try { sessionStorage.setItem("schoolTab", name); } catch (e) {}
  if (name === "progress") loadHistory();
  if (name === "write" && !draftName && !$("editor").value) drafts({ do: "list" }, true);
}
for (const b of $("tabsSchool").children) b.onclick = () => openTab(b.dataset.tab);

// ---------------- learn and practise
$("followForm").onsubmit = event => {
  event.preventDefault();
  send("follow", { text: $("follow").value });
  $("follow").value = "";
};
const ask = () => send("ask", { ...where(), kind: $("kind").value });
$("ask").onclick = $("next").onclick = ask;
$("hint").onclick = () => send("hint");
$("why").onclick = () => { openTab("learn"); send("why"); };
$("stop").onclick = () => send("stop");
$("check").onclick = () => send("answer", { number: state.practice.number, answer: $("reply").value });

function graded(box, result, most, solution, given) {
  box.className = "card " + (result.points === most ? "good" : result.points ? "part" : "bad");
  box.replaceChildren(el("b", `${fmt(result.points)} von ${most} Punkten (${result.checked} bewertet)`));
  if (given !== undefined) box.append(el("p", "Deine Antwort: " + (given || "keine")));
  box.append(el("p", result.feedback));
  if (solution) box.append(el("p", "Musterlösung der KI: " + solution, "muted"));
}
function drawPractice(s) {
  const p = s.practice;
  $("pq").hidden = !p;
  $("ask").textContent = p ? "▶ Neue Frage" : "▶ Los geht's";
  if (!p) { drawnQ = ""; return; }
  const key = JSON.stringify([p.number, p.text, p.result]);
  if (key !== drawnQ) {
    const fresh = !drawnQ || JSON.parse(drawnQ)[1] !== p.text;
    drawnQ = key;
    if (fresh) $("reply").value = "";
    $("qtext").textContent = p.text;
    $("answers").replaceChildren(...(p.options || []).map((o, i) => {
      const cls = !p.result ? "" : i === p.correct ? "right" : i === p.answer ? "wrong" : "";
      const button = hexButton(i, o, cls);
      button.disabled = !!p.result;
      button.onclick = () => send("answer", { number: p.number, answer: i });
      return button;
    }));
    $("graded").hidden = !p.result;
    if (p.result) graded($("graded"), p.result, p.most, p.solution);
  }
  $("free").hidden = p.type === "mc" || !!p.result;
  $("hint").hidden = !!p.result;
  $("why").hidden = $("next").hidden = !p.result;
  $("hintBox").hidden = !s.out || !!p.result || tab !== "practise";
  if (s.out) md($("hintBox"), s.out);
}

// ---------------- test
$("testStart").onclick = () => send("test_start", { ...where(), count: $("count").value, minutes: $("minutes").value,
  kinds: [...$("types").children].filter(b => b.classList.contains("primary")).map(b => b.dataset.key) });
const submit = () => send("test_submit", { number: state.test.number, answers });
$("testSubmit").onclick = () => {
  const open = answers.filter(a => a === "" || a === -1).length;
  if (!open || confirm(`${open} Fragen sind noch offen. Trotzdem abgeben?`)) submit();
};
$("testClose").onclick = () => {
  if (state.test.results || confirm("Der laufende Test wird verworfen. Fortfahren?")) send("test_close");
};
function drawTest(s) {
  const t = s.test;
  $("testSetup").hidden = !!t;
  $("testRun").hidden = !t;
  if (!t) { drawnTest = ""; testEnd = 0; return; }
  const key = JSON.stringify([t.number, !!t.results]);
  testEnd = t.left === null ? 0 : performance.now() + t.left * 1000;
  $("testSubmit").hidden = !!t.results;
  $("testSubmit").disabled = s.busy;
  if (key === drawnTest) return;
  drawnTest = key;
  if (!t.results) answers = t.questions.map(q => q.type === "mc" ? -1 : "");
  $("testHead").textContent = t.results ? t.summary +
    " – Die Note ist eine lineare Schätzung, KI-Bewertungen bitte nachprüfen." : `${t.questions.length} Fragen · Viel Erfolg!`;
  $("sheet").replaceChildren(...t.questions.map((q, n) => {
    const card = el("div", undefined, "card");
    card.append(el("b", `${n + 1}. ${q.text}`), el("div", `${q.points} ${q.points === 1 ? "Punkt" : "Punkte"}`, "muted"));
    if (t.results) {
      const r = t.results[n], box = el("div");
      graded(box, r.result, r.most, r.solution, r.answer);
      card.append(box);
    } else if (q.type === "mc") {
      const row = el("div", undefined, "choices");
      row.append(...q.options.map((o, i) => {
        const button = el("button", `${"ABCD"[i]}  ${o}`);
        button.type = "button";
        button.onclick = () => {
          answers[n] = i;
          for (const other of row.children) other.classList.toggle("primary", other === button);
        };
        return button;
      }));
      card.append(row);
    } else {
      const area = el("textarea");
      area.rows = q.type === "essay" ? 8 : 3;
      area.maxLength = 4000;
      area.oninput = () => { answers[n] = area.value; };
      card.append(area);
    }
    return card;
  }));
}
setInterval(() => {
  if (!testEnd || !state || !state.test || state.test.results) return;
  const left = Math.max(0, Math.round((testEnd - performance.now()) / 1000));
  $("testHead").textContent = `Restzeit ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
  if (!left && !state.busy) { testEnd = 0; for (const node of $("sheet").querySelectorAll("button,textarea")) node.disabled = true; submit(); }
}, 500);

// ---------------- progress
async function loadHistory() {
  let h;
  try { h = await school("history"); } catch (e) { $("lost").textContent = e.message; return; }
  $("weak").textContent = h.weak.length ? "Noch üben: " + h.weak.join(", ")
    : h.total ? `${h.total} Einträge. Hier stehen Tests und geprüfte Übungsfragen.` : "Noch keine Ergebnisse.";
  const or = (value, unit) => value === null ? "–" : fmt(value) + (unit || "");
  $("chart").hidden = false;
  $("chart").replaceChildren(dashboard([["check", "Einträge", h.total, "#22D3EE"], ["trophy", "Tests", h.tests, "#F59E0B"],
    ["target", "Punkte", or(h.share, " %"), "#22C55E"], ["spark", "Beste Note", or(h.best), "#8B5CF6"]],
    h.trend, "Testergebnisse in %"));
  if (h.subjects.length) {
    $("chart").append(el("div", "Nach Fach", "muted"));
    $("chart").append(...h.subjects.map(([name, share]) => {
      const row = el("div", undefined, "subject"), track = el("div", undefined, "xp"), fill = el("i");
      fill.style.width = share + "%";
      track.append(fill);
      row.append(el("span", name), track, el("b", share + " %"));
      return row;
    }));
  }
  $("history").replaceChildren(...h.rows.map(r => {
    const card = el("div", undefined, "card entry");
    card.append(el("b", `${r.subject} – ${r.area}`), el("span", `${fmt(r.points)} / ${r.max}` + (r.grade ? ` · Note ${fmt(r.grade)}` : "")),
                el("small", `${r.time} · ${r.mode}${r.level ? " · " + r.level : ""}`, "muted"));
    return card;
  }));
}

// ---------------- writing
function words() {
  const text = $("editor").value.trim();
  $("wInfo").textContent = `${text ? text.split(/\s+/).length : 0} Wörter · ${$("editor").value.length} Zeichen`;
}
const draft = () => ({ name: draftName, title: $("wTitle").value, language: $("wLang").value, kind: $("wKind").value, text: $("editor").value });
function showDraft(name, d) {
  draftName = name;
  if (d.language) $("wLang").value = d.language;
  if (d.kind) $("wKind").value = d.kind;
  $("wTitle").value = d.title || "";
  $("editor").value = d.text || "";
  draftChanged = false;
  words();
}
async function drafts(body, newest) {
  let r;
  try { r = await school("drafts", body); } catch (e) { $("lost").textContent = e.message; return; }
  if (r.error) { $("error").textContent = r.error; return; }
  options($("wStored"), [["– wählen –", ""], ...r.drafts.map(([name, label]) => [label, name])]);
  if (r.draft) showDraft(r.name, r.draft);
  else if (body.do === "save") draftName = r.name;
  $("wStored").value = draftName;
  if (newest && r.drafts.length) drafts({ do: "open", name: r.drafts[0][0] });
}
async function saveDraft() {
  clearTimeout(saveTimer);
  if (!draftChanged) return;
  draftChanged = false;
  await drafts({ do: "save", ...draft() });
}
function touched() { draftChanged = true; words(); clearTimeout(saveTimer); saveTimer = setTimeout(saveDraft, 1200); }
for (const id of ["editor", "wTitle"]) $(id).oninput = touched;
for (const id of ["wLang", "wKind"]) $(id).onchange = touched;
document.addEventListener("selectionchange", () => {
  const e = $("editor");
  if (document.activeElement === e) marked = e.value.slice(e.selectionStart, e.selectionEnd);
});
$("wStored").onchange = async () => {
  const name = $("wStored").value;
  await saveDraft();
  if (name) drafts({ do: "open", name });
};
$("wNew").onclick = async () => { await saveDraft(); showDraft("", {}); $("wStored").value = ""; $("editor").focus(); };
function help(body) {
  saveDraft();
  send("help", { ...draft(), level: $("level").value, marked, ...body });
}
$("wordForm").onsubmit = event => { event.preventDefault(); help({ action: "word", wanted: $("wanted").value }); };
$("askForm").onsubmit = event => { event.preventDefault(); help({ action: "question", question: $("wQuestion").value }); };
$("insert").onclick = () => {
  const e = $("editor");
  e.value = e.value.trimEnd() + " " + state.proposal;
  $("insert").hidden = true;
  touched();
};

// ---------------- common
function drawHero(h) {
  $("hero").hidden = !h;
  if (!h) return;
  $("heroLevel").textContent = h.level;
  $("heroRing").style.setProperty("--share", 100 * h.share);
  $("heroName").textContent = `${state.profile} · ${h.rank}`;
  $("heroBar").style.width = Math.min(100, 100 * h.share) + "%";
  $("heroXp").textContent = `${fmt(h.xp)} XP` + (h.next ? ` · noch ${fmt(h.next - h.xp)} XP bis zum nächsten Rang` : "") +
    (state.session[1] ? ` · heute hier ${state.session[0]}/${state.session[1]} richtig, Serie ${state.streak}` : "");
  $("heroDays").textContent = h.streak;
  $("heroGoal").textContent = `${h.today}/${h.goal}`;
  $("heroTime").textContent = `${h.minutes} min`;
}
function show(s) {
  state = s;
  $("login").hidden = true; $("app").hidden = false;
  $("model").textContent = (s.model || "kein Modell") + (s.ready ? " · bereit" : " · Server am PC nicht bereit");
  drawHero(s.hero);
  $("work").hidden = !s.busy;
  $("note").textContent = "⏳ " + s.note;
  $("error").textContent = s.error;
  for (const node of document.querySelectorAll("#styles button, #actions button, #ask, #testStart, #next, #why, #hint, #check"))
    node.disabled = s.busy;
  $("lesson").hidden = !s.lesson;
  if (s.lesson) md($("lesson"), s.lesson);
  drawPractice(s);
  drawTest(s);
  $("help").hidden = !s.out || tab !== "write";
  if (s.out) md($("help"), s.out);
  $("insert").hidden = !s.proposal || s.busy;
}
async function refresh() {
  try {
    apply(await school("setup"));
    await send("open", {});
    let saved = "learn";
    try { saved = sessionStorage.getItem("schoolTab") || "learn"; } catch (e) {}
    openTab(saved);
  } catch (e) { if (token) $("lost").textContent = e.message; }
}
async function loop() {
  if (token && state && state.busy) await send("open", {});
  setTimeout(loop, 700);
}
if (!token) { $("login").hidden = false; $("app").hidden = true; } else refresh();
loop();
"""

SCHOOL_STYLE = """
<style>
.seg { display:grid; grid-template-columns:repeat(5,1fr); gap:6px; margin:10px 0 }
.seg button { padding:6px 2px; font-size:13px; min-height:46px; min-width:0; overflow:hidden }
.seg button.primary { background:#1F3159; border-color:#22D3EE }
.hero { margin-bottom:2px } .hero .who { min-width:180px } .hero .title { font-weight:700 }
.xp { height:8px; border-radius:4px; background:#1D2D52; margin:6px 0; overflow:hidden }
.xp i { display:block; height:100%; background:#8B5CF6 }
.chips { display:flex; flex-wrap:wrap; gap:8px; margin-top:10px } .chips button { flex:1 1 140px }
.line { display:flex; gap:8px; margin-top:10px; align-items:center }
.line > input, .line > select, .line > span { flex:1; min-width:0 } .line > button { flex:none }
#editor { margin-top:12px }
#error { color:#FCA5A5 } #error:empty { display:none }
.md h3 { margin:14px 0 6px; font-size:1.05em; color:#7DD3FC } .md p, .md li { line-height:1.5; margin:6px 0 }
.md ul, .md ol { padding-left:22px; margin:6px 0 } .md hr { border:0; border-top:1px solid #2C3D6E }
.card.good, .card .good { border-color:#22C55E } .card.part, .card .part { border-color:#F59E0B }
.card.bad, .card .bad { border-color:#EF4444 }
#sheet .card .card { background:#111C36 }
.choices { display:flex; flex-direction:column; gap:8px; margin-top:10px } .choices button { text-align:left }
.choices button.primary { border-color:#F59E0B; background:#4A3208 }
.subject { display:grid; grid-template-columns:minmax(70px,1fr) 2fr auto; gap:8px; align-items:center; margin-top:6px }
#chooser .grid > div { min-width:0 } #chooser select, #chooser input { width:100%; text-overflow:ellipsis }
.entry { display:grid; grid-template-columns:1fr auto; gap:2px 10px } .entry small { grid-column:1 / -1 }
@media (max-width:560px) {
  .seg button { font-size:10px; padding:4px 1px }
  .hero .tiles .tile { flex-direction:column; gap:0 } .hero .tiles span { font-size:10px; white-space:nowrap }
  .chips button { flex:1 1 45% }
  [data-panel=write] .grid > div.wide, [data-panel=write] .grid > div.pick { grid-column:1 / -1 }
  #chooser .grid > div:has(#area), #chooser .grid > div:has(#topic), #chooser .grid > div:has(#source) { grid-column:1 / -1 }
}
</style>
"""

SCHOOL_PAGE = page("Schule", SCHOOL_BODY, SCHOOL_SCRIPT, "/schule").replace("</head>", SCHOOL_STYLE + "</head>")
