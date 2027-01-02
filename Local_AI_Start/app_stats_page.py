"""Overview page: winners list, table per person and per quiz, latest rounds."""
from app_pages import page

STATS_BODY = """
<section class="card"><h2>📈 Auswertung</h2><div id="sum"></div></section>
<section class="card"><h2>🏆 Gewinnerliste</h2><div id="winners"></div></section>
<section class="card"><h2>👥 Gesamttabelle je Person</h2><div id="totals" class="scroll"></div></section>
<section class="card"><h2>📚 Fragenstand</h2><div id="stock" class="scroll"></div></section>
<div id="quizzes"></div>
<section class="card"><h2>🕘 Letzte Runden</h2><div id="history" class="scroll"></div></section>
"""

STATS_SCRIPT = """
const n = v => v.toLocaleString("de-DE");
function table(heads, rows) {
  const t = el("table"), top = el("tr");
  top.append(...heads.map(h => el("th", h)));
  t.append(top, ...rows.map(cells => { const tr = el("tr"); tr.append(...cells.map(c => el("td", String(c)))); return tr; }));
  return t;
}
const medal = i => ["🥇", "🥈", "🥉"][i] || i + 1 + ".";
async function refresh() {
  $("login").hidden = true; $("app").hidden = false;
  let s;
  try { s = await call("/api/stats"); $("lost").textContent = ""; } catch (e) { $("lost").textContent = e.message; return; }
  const rounds = s.players.reduce((a, p) => a + p.rounds, 0), right = s.players.reduce((a, p) => a + p.right, 0),
        total = s.players.reduce((a, p) => a + p.total, 0);
  $("sum").replaceChildren(dashboard([["history", "Runden", rounds, "#22D3EE"], ["users", "Spieler", s.players.length, "#8B5CF6"],
    ["target", "Richtig", (total ? Math.round(100 * right / total) : 0) + " %", "#22C55E"], ["check", "Gewusst", right, "#F59E0B"]]));
  $("winners").replaceChildren(...(s.players.length ? s.players.map((p, i) => {
    const row = el("div", undefined, "winner");
    row.append(el("b", `${medal(i)} ${p.player}`), el("span", `${p.wins} × Platz 1 · ${p.share} % richtig`),
               el("small", p.won.join(", "), "muted"));
    const trend = dashboard([], p.trend, "Verlauf in % · letzte Runden");
    trend.querySelector(".nums").remove();
    trend.className = "wide";
    row.append(trend);
    return row;
  }) : [el("p", "Noch keine gespielte Runde.", "muted")]));
  $("totals").replaceChildren(table(["Person", "Runden", "Richtig", "Ø je Runde", "%", "Punkte", "Bester €", "Gesamt €", "Ø €"],
    s.players.map(p => [p.player, p.rounds, `${p.right}/${p.total}`, n(p.average), p.share, n(p.points), n(p.euros), n(p.euros_total), n(p.euros_average)])));
  if (s.usage) $("stock").replaceChildren(table(["Person", "Verbraucht", "Frei", "Fragen"],
    s.usage[2].map(([name, used]) => [name, n(used), n(s.usage[0] - used), n(s.usage[0])])));
  $("quizzes").replaceChildren(...s.quizzes.map(q => {
    const card = el("section", undefined, "card scroll");
    card.append(el("h2", q.quiz), table(["Platz", "Person", "Runden", "Ø richtig", "%", q.ladder ? "Bester €" : "Punkte", q.ladder ? "" : "Beste"],
      q.ranking.map((p, i) => [medal(i), p.player, p.rounds, n(p.average), p.share,
                               n(q.ladder ? p.euros : p.points), q.ladder ? "" : n(p.best)])));
    return card;
  }));
  $("history").replaceChildren(table(["Zeit", "Person", "Quiz", "Richtig", "Punkte"],
    s.history.map(h => [`${h.time.slice(8, 10)}.${h.time.slice(5, 7)}. ${h.time.slice(11, 16)}`, h.player, h.quiz,
                        `${h.right}/${h.total}`, n(h.points) + (h.ladder ? " €" : "")])));
}
if (!token) { $("login").hidden = false; $("app").hidden = true; } else refresh();
"""

STATS_STYLE = """
<style>
h2 { font-size:17px; margin:0 0 10px }
.scroll { overflow-x:auto }
table { width:100%; border-collapse:collapse; font-size:14px }
th { color:#8A97BD; font-weight:400; font-size:12px }
th, td { padding:6px 5px; text-align:right; border-bottom:1px solid #22305A }
th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) { text-align:left }
.winner { display:grid; grid-template-columns:1fr auto; gap:2px 10px; padding:8px 0; border-bottom:1px solid #22305A }
.winner small, .winner .wide { grid-column:1 / -1 }
.overviewLink { display:none }
@media (max-width:560px) { table { font-size:12px } th, td { padding:5px 2px } th { font-size:10px } }
</style>
"""

STATS_PAGE = page("Übersicht", STATS_BODY, STATS_SCRIPT, "/uebersicht").replace("</head>", STATS_STYLE + "</head>")
