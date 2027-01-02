"""One set of line icons (24 x 24) for the phone pages, the Android start screen and the PC score board."""
import json

# name -> (colour, svg elements)
ICONS = {
    "swords": ("#F59E0B", '<path d="M4 4l10 10M4 4v4M4 4h4M20 4L10 14M20 4v4M20 4h-4M6 16l2 2M18 16l-2 2M4 20l4-4M20 20l-4-4"/>'),
    "bulb": ("#22D3EE", '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.800 10.600c.800.700 1.300 1.500 1.300 2.400h5c0-.900.500-1.700 1.300-2.400A6 6 0 0 0 12 3z"/>'),
    "target": ("#22D3EE", '<path d="M12 3a9 9 0 1 0 9 9M12 7a5 5 0 1 0 5 5M12 12l8-8M17 4h3v3"/>'),
    "trophy": ("#F59E0B", '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4v1a4 4 0 0 0 4 4M16 6h4v1a4 4 0 0 1-4 4M12 13v4M8 20h8M9 17h6v3H9z"/>'),
    "chart": ("#8B5CF6", '<path d="M4 4v16h16M8 16v-4M12 16V8M16 16v-6"/>'),
    "trend": ("#22C55E", '<path d="M4 17l6-6 4 4 6-8M15 7h5v5"/>'),
    "pen": ("#22C55E", '<path d="M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3"/>'),
    "flame": ("#F59E0B", '<path d="M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-2 1-4 2-5 0 2 1 3 2 3 0-4 0-6 2-9z"/>'),
    "clock": ("#8B5CF6", '<path d="M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4l3 2"/>'),
    "play": ("#E8EFFB", '<path d="M8 5l11 7-11 7z"/>'),
    "back": ("#E8EFFB", '<path d="M16 5L5 12l11 7z"/>'),
    "check": ("#22C55E", '<path d="M4 12l5 5L20 6"/>'),
    "cross": ("#EF4444", '<path d="M6 6l12 12M18 6L6 18"/>'),
    "ai": ("#8B5CF6", '<path d="M6 8h12v11H6zM12 4v4M9 12h.01M15 12h.01M9 16h6M3 12v3M21 12v3"/>'),
    "chat": ("#22D3EE", '<path d="M4 5h16v11H9l-5 4zM8 9h8M8 12h5"/>'),
    "search": ("#22D3EE", '<path d="M10 4a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM15 15l5 5"/>'),
    "plus": ("#22D3EE", '<path d="M12 5v14M5 12h14"/>'),
    "take": ("#E8EFFB", '<path d="M19 12H5M11 6l-6 6 6 6"/>'),
    "pin": ("#F59E0B", '<path d="M12 21s7-6.200 7-11.500a7 7 0 0 0-14 0C5 14.800 12 21 12 21zM12 7a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5z"/>'),
    "user": ("#22D3EE", '<path d="M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4 20c1-4 4-6 8-6s7 2 8 6"/>'),
    "userplus": ("#22C55E", '<path d="M10 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM3 20c1-4 3-6 7-6 2 0 3 .500 4 1M18 13v6M15 16h6"/>'),
    "users": ("#22D3EE", '<path d="M9 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM3 19c.500-4 3-5 6-5s5.500 1 6 5M16 6a3 3 0 0 1 0 5M17 14c3 0 4 2 4 5"/>'),
    "history": ("#8B5CF6", '<path d="M4 12a8 8 0 1 0 3-6.200M4 4v4h4M12 8v5l3 2"/>'),
    "spark": ("#F59E0B", '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 16v5M16.500 18.500h5"/>'),
    "smile": ("#22C55E", '<path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9 10h.01M15 10h.01M8 14c2 3 6 3 8 0"/>'),
    "gamepad": ("#8B5CF6", '<path d="M7 8h10a4 4 0 0 1 4 4v2a3 3 0 0 1-5.500 1.700L14 15h-4l-1.500.700A3 3 0 0 1 3 14v-2a4 4 0 0 1 4-4zM7 11v3M5.500 12.500h3M16 11h.01M18 13h.01"/>'),
    "ball": ("#22C55E", '<path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8l4 3-1.500 4.500h-5L8 11zM12 8V3M16 11l5-1M14.500 15.500L17 20M9.500 15.500L7 20M8 11l-5-1"/>'),
    "bolt": ("#F59E0B", '<path d="M13 2L4 14h6l-1 8 9-12h-6z"/>'),
    "font": ("#22D3EE", '<path d="M4 19l6-14 6 14M6.500 14h7M17 10h4M19 8v9"/>'),
    "wait": ("#F59E0B", '<path d="M7 3h10M7 21h10M8 3c0 5 4 6 4 9s-4 4-4 9M16 3c0 5-4 6-4 9s4 4 4 9"/>'),
    "gauge": ("#22D3EE", '<path d="M4 19h16M4 19a8 8 0 0 1 16 0M12 19l4-6"/>'),
    "globe": ("#22C55E", '<path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>'),
    "cap": ("#8B5CF6", '<path d="M2 9l10-5 10 5-10 5zM6 11v5c3 2.500 9 2.500 12 0v-5M22 9v6"/>'),
}

# emoji in a text -> icon name
EMOJI = {"💡": "bulb", "🎯": "target", "🏆": "trophy", "📈": "chart", "✍": "pen", "🔥": "flame", "⏰": "clock",
         "▶": "play", "◀": "back", "✔": "check", "✘": "cross", "🤖": "ai", "💬": "chat", "🔎": "search",
         "➕": "plus", "＋": "plus", "⬅": "take", "📍": "pin", "👤": "user", "👥": "users", "🕘": "history",
         "✨": "spark", "🧒": "smile", "🎮": "gamepad", "⚽": "ball", "⚡": "bolt", "🔤": "font", "⏳": "wait",
         "👉": "play", "🔒": "check", "⚔": "swords"}


def svg(name, colour=None):
    """A complete SVG picture of one icon."""
    own, body = ICONS[name]
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
            f'stroke="{colour or own}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


# replaces emoji in headings, buttons and tiles by the drawn icons, also for texts that are written later
SCRIPT = r"""
(function () {
  const map = __EMOJI__, art = __ART__;
  const pattern = new RegExp("(" + Object.keys(map).join("|") + "|🥇|🥈|🥉)\uFE0F?", "u");
  const places = "button:not(.hex), h2, .tile span, a.overviewLink, .winner b, td, #note, #people .card";
  function drawn(sign) {
    const mark = document.createElement("span");
    const rank = ["🥇", "🥈", "🥉"].indexOf(sign);
    if (rank >= 0) { mark.className = "rank r" + (rank + 1); mark.textContent = rank + 1; return mark; }
    const [colour, body] = art[map[sign]];
    mark.className = "ico ico-" + map[sign];
    mark.style.setProperty("--ic", colour);
    mark.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + body + "</svg>";
    return mark;
  }
  function clean(root) {
    if (!root || root.nodeType !== 1) return;
    const found = [...root.querySelectorAll(places)];
    const own = root.closest(places);
    if (own) found.push(own);
    for (const node of found)
      for (const text of [...node.childNodes]) {
        let rest = text, hit;
        while (rest && rest.nodeType === 3 && (hit = rest.nodeValue.match(pattern))) {
          const after = rest.splitText(hit.index);
          const next = after.splitText(hit[0].length);
          after.replaceWith(drawn(hit[1]));
          rest = next;
        }
      }
  }
  new MutationObserver(changes => {
    for (const change of changes) clean(change.target.nodeType === 3 ? change.target.parentElement : change.target);
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  document.addEventListener("DOMContentLoaded", () => clean(document.body));
})();
""".replace("__EMOJI__", json.dumps(EMOJI, ensure_ascii=False)).replace(
    "__ART__", json.dumps({name: ICONS[name] for name in set(EMOJI.values())}))

STYLE = """
.ico { display:inline-flex; vertical-align:-.22em; width:1.25em; height:1.25em; color:var(--ic, currentColor) }
.ico svg { width:100%; height:100%; fill:none; stroke:currentColor; stroke-width:1.9; stroke-linecap:round; stroke-linejoin:round }
.ico-play svg, .ico-back svg { fill:currentColor }
button.primary .ico { color:#fff }
.tile .ico { margin-right:2px }
h2 .ico { width:1.4em; height:1.4em; margin-right:4px }
.rank { display:inline-grid; place-items:center; width:1.5em; height:1.5em; border-radius:50%; font-size:.85em; font-weight:700; color:#0B1330 }
.rank.r1 { background:linear-gradient(135deg,#FDE68A,#F59E0B) } .rank.r2 { background:linear-gradient(135deg,#F1F5F9,#94A3B8) }
.rank.r3 { background:linear-gradient(135deg,#FDBA74,#B45309) }
.seg button .ico { display:flex; margin:0 auto 3px; width:38px; height:38px; padding:8px; border-radius:12px;
  background:linear-gradient(135deg,#123A63,#2B2466); border:1px solid #3B4A8C }
.seg button.primary .ico { color:var(--ic); box-shadow:0 0 14px #22D3EE66; border-color:#22D3EE }
.chips button .ico { width:1.5em; height:1.5em; margin-right:4px }
.dash { margin:10px 0 2px }
.dash .nums { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:6px }
.dash .num { background:#111C36; border:1px solid #22305A; border-top:3px solid var(--c,#22D3EE); border-radius:10px; padding:5px 4px; text-align:center; min-width:0 }
.dash .num .ico { --ic:var(--c); display:flex; margin:0 auto; width:18px; height:18px }
.dash .num span.label { display:block; font-size:11px; color:#8A97BD; white-space:nowrap; overflow:hidden; text-overflow:ellipsis }
.dash .num b { font-size:17px; color:#E8EFFB }
.bars { display:flex; gap:4px; align-items:flex-end; height:84px; margin-top:8px }
.bars > div { flex:1; max-width:30px; text-align:center; min-width:0 }
.bars i { display:block; border-radius:4px 4px 0 0; background:linear-gradient(180deg,#22D3EE,#3B82F6) }
.bars small { font-size:10px; color:#8A97BD }
"""

# tiles and percent bars, used for the history of a player and the evaluations
DASH_SCRIPT = r"""
function icon(name, colour) {
  const mark = document.createElement("span");
  mark.className = "ico";
  mark.style.setProperty("--ic", colour);
  mark.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICON_ART[name] + "</svg>";
  return mark;
}
function part(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function dashboard(nums, trend, title) {
  const box = part("div", undefined, "dash"), row = part("div", undefined, "nums");
  row.append(...nums.map(([name, label, value, colour]) => {
    const cell = part("div", undefined, "num");
    cell.style.setProperty("--c", colour);
    cell.append(icon(name, colour), part("span", label, "label"), part("b", String(value)));
    return cell;
  }));
  box.append(row);
  if (trend && trend.length) {
    const bars = part("div", undefined, "bars");
    bars.append(...trend.map(value => {
      const column = part("div"), bar = part("i");
      bar.style.height = Math.max(3, value * 0.64) + "px";
      column.append(part("small", value), bar);
      return column;
    }));
    box.append(part("div", title || "Verlauf in %", "muted"), bars);
  }
  return box;
}
function playerDashboard(found) {
  return dashboard([["history", "Runden", found.rounds, "#22D3EE"], ["target", "Richtig", found.share + " %", "#22C55E"],
                    ["trophy", "Bestwert", found.best.toLocaleString("de-DE"), "#F59E0B"],
                    ["chart", "Punkte", found.points.toLocaleString("de-DE"), "#8B5CF6"]], found.trend);
}
""".replace("function icon", "const ICON_ART = " + json.dumps({k: v[1] for k, v in ICONS.items()}) + ";\nfunction icon", 1)
