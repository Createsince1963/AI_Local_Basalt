"""The page the tablet shows. It is kept in Python so that a built EXE needs no extra data file.

Texts from the model are only ever set with textContent, never as HTML.
"""

import json

import app_icons
import quiz_data as data
import quiz_voice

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
input[type=checkbox] { width:auto; margin-right:8px }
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
#question i { justify-content:center; white-space:pre-line }
.picturebox { display:flex; justify-content:center; margin:10px 0; padding:8px; border:1px solid #22305A;
              border-radius:12px; background:#0F1A3A }
.picturebox[hidden] { display:none }
.picture { display:block; max-width:96px; max-height:60px }
#bcBox { display:flex; align-items:center; margin:0 }
#answers { display:grid; grid-template-columns:1fr 1fr }
#answers .hex { text-align:left; min-width:0; overflow-wrap:anywhere; opacity:1 }
.hex.right { --edge:#22C55E; --fill:#14532D }
.hex.wrong { --edge:#EF4444; --fill:#7F1D1D }
.hex.gone { --edge:#22305A }
.hex.gone i { visibility:visible; color:transparent } .hex.gone b { visibility:hidden }
#bar { height:10px; border-radius:5px; background:#22305A; overflow:hidden; flex:1 }
#bar div { height:100%; background:#22D3EE }
#jokers { display:flex; justify-content:space-around; gap:6px; margin-bottom:8px }
#jokers button { flex:0 1 70px; min-width:0; height:56px; min-height:56px; border-radius:50%; padding:0; font-weight:700;
                 font-size:14px }
#jokers button[hidden] { display:none }
.jokerBox { background:#0D1630; color:#E8EFFB; border:2px solid #22D3EE; border-radius:14px; padding:18px; width:min(92vw,420px); text-align:center }
.jokerBox::backdrop { background:rgba(4,8,15,.75) }
#marksBar { display:flex; gap:3px; margin:8px 0 }
#marksBar i { flex:1; min-width:0; height:7px; border-radius:4px; background:#22305A }
#marksBar i.good { background:#22C55E } #marksBar i.bad { background:#EF4444 }
#stageStats div { display:grid; grid-template-columns:8.2em 1fr 8.2em; gap:8px; align-items:center; margin:5px 0; font-size:14px }
#stageStats span:first-child { text-align:left } #stageStats span:last-child { text-align:right }
#stageStats i { display:block; height:6px; border-radius:3px; background:#22305A; overflow:hidden }
#stageStats b { display:block; height:100%; background:#22C55E }
#ranking { display:flex; align-items:flex-end; gap:4px; margin:12px 0 16px; border-bottom:2px solid #22305A }
.climb { flex:1; text-align:center; color:#E8EFFB; min-width:0; display:flex; flex-direction:column; align-items:stretch; animation:fadeStep .6s both }
.climb i { font-style:normal; height:24px; animation:bob 1.6s ease-in-out infinite }
.climb span { font-size:12px; color:#8A97BD; white-space:nowrap; overflow:hidden; text-overflow:ellipsis }
.climb strong { font-size:11px; white-space:nowrap }
.climb b { color:#F4F8FF; display:block; position:relative; overflow:hidden; border:1px solid var(--c); border-bottom:0; border-radius:8px 8px 0 0; padding-top:6px; font-size:18px; background:linear-gradient(var(--c), transparent 140%); transform-origin:bottom; animation:riseStep .8s cubic-bezier(.2,1.5,.4,1) both }
.place1 { --c:#F59E0B } .place2 { --c:#94A3B8 } .place3 { --c:#C2683C } .place4 { --c:#2563EB } .place5 { --c:#7C3AED }
.place1 strong { color:#F59E0B }
.place1 b::after { content:""; position:absolute; left:0; right:0; height:22px; background:linear-gradient(transparent, #ffffff55, transparent); animation:sweep 2.6s linear infinite }
.climb.me span { color:#22D3EE; font-weight:700 }
.climb.me b { box-shadow:0 0 0 2px #22D3EE; animation:riseStep .8s cubic-bezier(.2,1.5,.4,1) both, glow 1.6s 1.5s ease-in-out infinite }
@keyframes riseStep { from { transform:scaleY(0) } }
@keyframes fadeStep { from { opacity:0 } }
@keyframes bob { 50% { transform:translateY(-5px) } }
@keyframes sweep { 0% { top:110% } 45%, 100% { top:-30% } }
@keyframes glow { 50% { box-shadow:0 0 14px 3px #22D3EE } }
@media (prefers-reduced-motion:reduce) { .climb, .climb i, .climb b, .climb.me b, .place1 b::after { animation:none } }
#jokerChoice button { display:block; width:100%; margin-bottom:8px }
.jokerBox .special { display:block; margin-bottom:12px }
.safeRow { display:flex; flex-wrap:wrap; gap:8px; justify-content:center; align-items:center }
.safeRow label { width:100% }
.safeRow select { width:auto; min-width:130px }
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

STYLE += r"""
/* ---- Family Quiz: same look as the Local AI Start windows (theme.py) ---- */
main { max-width:1180px; padding:0 14px calc(18px + env(safe-area-inset-bottom)) }
.brand { display:flex; align-items:center; gap:14px; padding:14px 0 10px }
.brand svg { width:78px; height:54px; flex:none }
.brand h1 { margin:0; font-size:27px; font-weight:300; letter-spacing:5px; color:#F4F8FF; white-space:nowrap }
.brand .sub { color:#8696B3; font-size:14px; letter-spacing:.5px }
.brand > div { min-width:0; flex:1 }
.version { align-self:flex-start; color:#8A97BD; border:1px solid #22305A; border-radius:8px; padding:3px 9px;
           font-size:12px; white-space:nowrap }
.tabs { display:flex; gap:8px; overflow-x:auto; padding:2px 0 12px; border-bottom:1px solid #22305A;
        scrollbar-width:none }
.tabs a { flex:1 0 auto; text-align:center; color:#E8EFFB; text-decoration:none; font-size:15px; padding:10px 16px;
          border:1px solid #22305A; border-radius:8px }
.tabs a[aria-current] { background:#1F3159; border-color:#22D3EE; font-weight:700 }
.card { background:rgba(14,24,46,.8); border-radius:12px }
label { font-size:13px }
button { background:#101A38; border-color:#22305A; border-radius:8px }
button.primary { background:linear-gradient(90deg,#123A63,#3A2A7A); border-color:#35D0FF }
input, select { border-radius:8px }
input:focus, select:focus, button:focus-visible { outline:none; border-color:#22D3EE }
.stepper { display:flex; gap:6px }
.stepper input { text-align:center; -moz-appearance:textfield }
.stepper input::-webkit-inner-spin-button, .stepper input::-webkit-outer-spin-button { -webkit-appearance:none }
.stepper button { flex:none; width:52px; padding:0; font-size:22px; font-weight:700 }
#players button { border-radius:8px; padding:8px 18px }
#players button.primary { background:#1F3159; border-color:#22D3EE }
.startrow button { min-width:240px }
/* head of a running round: ring, player, tiles */
.hud { display:flex; flex-wrap:wrap; align-items:center; gap:14px; background:linear-gradient(#0F1931,#131F42);
       border:1px solid #22305A; border-radius:12px; padding:12px 14px }
.ring { --share:0; width:78px; height:78px; flex:none; border-radius:50%; display:grid; place-items:center;
        background:conic-gradient(#22D3EE calc(var(--share)*1%), #1D2D52 0) }
.ring > div { width:62px; height:62px; border-radius:50%; background:#101A36; display:grid; place-content:center;
              text-align:center; font-size:19px; font-weight:700; line-height:1.1 }
.ring small { font-size:10px; font-weight:400; color:#8A97BD }
.who { flex:1; min-width:150px }
#status, #hudTitle { font-weight:700 }
.past { margin:8px 2px 0 }
.past:empty { display:none }
.overviewLink { display:block; margin:16px auto 0; width:max-content; max-width:100%; padding:12px 26px; color:#E8EFFB;
                text-decoration:none; font-weight:700; border:1px solid #F59E0B; border-radius:999px;
                background:linear-gradient(135deg, rgba(245,158,11,.28), rgba(245,158,11,.08)) }
.tiles { display:flex; gap:10px }
.tile { min-width:92px; text-align:center; background:#111C36; border:1px solid #22305A; border-radius:10px;
        border-top:3px solid var(--c,#22D3EE); padding:5px 10px }
.tile span { display:block; color:#8A97BD; font-size:12px }
.tile b { font-size:21px }
#timer { margin-top:12px; flex-wrap:nowrap }
#bar { height:12px; border-radius:6px; background:#1A2547 }
#bar div { border-radius:6px; transition:width .2s linear }
#question { margin-top:18px }
#question > span, #question > span > i { min-height:110px }
#question i { font-size:clamp(19px,2.6vw,27px); line-height:1.35 }
#answers { column-gap:0 }
#answers .hex > span, #answers .hex > span > i { min-height:84px }
#answers .hex > span > i { font-size:19px }
button.hex { background:none }
.hex:not(:disabled):active > span { --edge:#22D3EE }
#answers .hex:disabled { opacity:1 }
#info { background:#111C36; border:1px solid #22305A; border-radius:10px; padding:12px 14px }
#info:empty { display:none }
.pre:empty { display:none }
#question.pre, div#question:not(.hex) { text-align:center; padding:16px 6px }
#done { text-align:center }
.card > label { margin-top:12px }
#answerForm .row { flex-wrap:nowrap }
@media (min-width:561px) { .tabs { flex-wrap:wrap; overflow:visible } }
/* idle decoration like the desktop window */
.marks { position:fixed; inset:0; z-index:-1; pointer-events:none; overflow:hidden }
.marks i { position:absolute; font-style:normal; font-weight:700; color:#22D3EE; opacity:.09;
           animation:drift 9s ease-in-out infinite alternate }
.marks i:nth-child(2n) { color:#F59E0B; animation-duration:13s }
@keyframes drift { to { transform:translateY(-34px) } }
.usage { margin-left:auto; align-self:flex-start; text-align:right; white-space:pre-line; color:#8A97BD; font-size:12px; line-height:1.5 }
.usage + .version { margin-left:8px }
@media (prefers-reduced-motion:reduce) { .marks i { animation:none } }
@media (max-width:560px) {
  main { padding:0 8px calc(12px + env(safe-area-inset-bottom)) }
  .brand { gap:10px; padding:8px 0 6px }
  .brand svg { width:52px; height:36px }
  .brand h1 { font-size:18px; letter-spacing:3px }
  .brand .sub { font-size:12px }
  .tabs a { padding:8px 12px; font-size:13px }
  .hud { gap:8px; padding:8px }
  .ring { width:62px; height:62px } .ring > div { width:50px; height:50px; font-size:15px }
  .tiles { width:100% } .tile { flex:1; min-width:0 } .tile b { font-size:17px }
  #question > span, #question > span > i { min-height:90px }
  #question > span > i { padding:8px 20px }
  #answers .hex { margin:3px 0 }
  #answers .hex > span, #answers .hex > span > i { min-height:62px }
  .stepper button { width:40px }
  .startrow button { min-width:0 }
  main:has(#play:not([hidden]) #answers) .tabs { display:none }
  body:has(#play:not([hidden]) #answers) { padding-bottom:0 }
}
"""

STYLE += r"""
/* bottom navigation: a floating bar with line icons */
body { padding-bottom:calc(94px + env(safe-area-inset-bottom)) }
.tabs { position:fixed; left:50%; bottom:calc(10px + env(safe-area-inset-bottom)); transform:translateX(-50%); z-index:20;
        display:flex; flex-wrap:nowrap; gap:2px; width:min(660px, calc(100% - 16px)); box-sizing:border-box;
        margin:0; padding:6px; overflow:visible; border:1px solid rgba(120,150,220,.22); border-radius:24px;
        background:rgba(13,22,48,.88); backdrop-filter:blur(16px); box-shadow:0 12px 34px rgba(0,0,0,.5) }
.tabs a, .tabs a[aria-current] { flex:1 1 0; min-width:0; display:flex; flex-direction:column; align-items:center;
        gap:3px; padding:8px 0 6px; border:0; border-radius:18px; background:none; color:#8D9BC0;
        font-size:12px; font-weight:500; letter-spacing:.2px; transition:background .18s, color .18s }
.tabs a svg { width:24px; height:24px; fill:none; stroke:currentColor; stroke-width:1.7; stroke-linecap:round; stroke-linejoin:round }
.tabs a[aria-current] { color:#fff; font-weight:700; background:linear-gradient(135deg, rgba(34,211,238,.28), rgba(139,92,246,.30));
        box-shadow:inset 0 0 0 1px rgba(34,211,238,.45) }
.tabs a:active { background:rgba(120,150,220,.16) }
@media (max-width:420px) { .tabs { padding:5px 3px } .tabs a, .tabs a[aria-current] { font-size:10px; letter-spacing:-.2px } }
/* sayings: original wording, shown by the joker and with the solution */
.original { display:flex; align-items:center; gap:16px; margin:12px 0; padding:14px 18px; border-radius:18px;
        border:1px solid rgba(34,211,238,.35); background:linear-gradient(135deg, rgba(34,211,238,.10), rgba(139,92,246,.12)) }
.original[hidden], .joker-original[hidden], .original .flag[hidden] { display:none }
.original .flag { font-size:52px; line-height:1 }
.original > div { flex:1; min-width:0 }
.original small { display:block; color:#8D9BC0; font-size:12px; letter-spacing:.5px }
.original p { margin:4px 0 0; font-size:27px; line-height:1.4; overflow-wrap:anywhere }
.original p.none { font-size:15px; color:#8D9BC0 }
.joker-original { display:block; margin:12px auto 4px; padding:12px 22px; border-radius:999px; color:#fff; font-weight:700;
        border:1px solid #F59E0B; background:linear-gradient(135deg, rgba(245,158,11,.28), rgba(245,158,11,.08)) }
.joker-original:disabled { opacity:.4 }
"""

STYLE += r"""
/* phone grid: 8 px gutter, small type scale (11/13/15/16), two columns for answers, no overlaps */
@media (max-width:560px) {
  body { font-size:15px; padding-bottom:calc(72px + env(safe-area-inset-bottom)) }
  main { padding:0 8px calc(8px + env(safe-area-inset-bottom)) }
  .brand { gap:8px; padding:6px 0 4px }
  .brand svg { width:40px; height:28px }
  .brand h1 { font-size:15px; letter-spacing:2px; overflow:hidden; text-overflow:ellipsis }
  .brand .sub { font-size:11px; letter-spacing:0; line-height:1.35 }
  .version { font-size:10px; padding:2px 6px; flex:none }
  .card { padding:10px; margin-top:8px }
  label { font-size:11px }
  input, select, button { font-size:14px; padding:6px 8px; min-height:40px }
  input, select { min-width:0 }
  .grid { grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px }
  .grid > div:has(#area) { grid-column:1 / -1 }
  #players { display:flex; flex-wrap:wrap; gap:6px }
  #players button { flex:1 0 auto; padding:6px 10px }
  .stepper button { width:36px; font-size:18px }
  .row { gap:8px; margin-top:8px }
  .hud { gap:8px; padding:6px 8px }
  .ring { width:46px; height:46px } .ring > div { width:38px; height:38px; font-size:13px } .ring small { display:none }
  .who { min-width:0 } #status { font-size:14px }
  .tile { padding:2px 6px; border-top-width:2px; display:flex; justify-content:center; align-items:baseline; gap:6px }
  .tile span { font-size:11px } .tile b { font-size:15px }
  #play { gap:8px; margin-top:8px }
  #timer { margin-top:8px }
  #question { margin:8px 0 4px; font-size:16px }
  #question > span, #question > span > i { min-height:64px }
  #question > span { margin:0 6px }
  #question i { font-size:16px; line-height:1.3 }
  #question > span > i { padding:6px 18px }
  #answers { grid-template-columns:repeat(2,minmax(0,1fr)); gap:6px }
  #answers .hex { margin:0 }
  #answers .hex::before { display:none }
  #answers .hex > span, #answers .hex > span > i { min-height:54px;
      clip-path:polygon(0 50%,12px 0,calc(100% - 12px) 0,100% 50%,calc(100% - 12px) 100%,12px 100%) }
  #answers .hex > span { margin:0; height:100% }
  #answers .hex > span > i { font-size:14px; line-height:1.25; padding:4px 8px 4px 14px; gap:6px; hyphens:auto }
  .original { gap:10px; margin:8px 0; padding:8px 12px; border-radius:12px }
  .original .flag { font-size:34px }
  .original p { font-size:18px; margin-top:2px; line-height:1.3 }
  .joker-original { display:block; margin:8px auto 0 }
  #info { padding:8px 10px; font-size:13px; margin:8px 0 }
  .tabs { padding:4px 2px; border-radius:18px; bottom:calc(6px + env(safe-area-inset-bottom)); width:calc(100% - 8px); gap:0 }
  .tabs a, .tabs a[aria-current] { font-size:10px; padding:5px 0 4px; gap:2px; border-radius:12px; overflow:hidden }
  .tabs a span { max-width:100%; overflow:hidden; white-space:nowrap; text-overflow:ellipsis }
  .tabs a svg { width:20px; height:20px }
}
"""

STYLE += r"""
/* tablet held sideways: a running round fits the screen, the navigation bar makes room */
@media (min-width:900px) and (max-height:820px) and (orientation:landscape) {
  main:has(#play:not([hidden]) #answers) .tabs { display:none }
  body:has(#play:not([hidden]) #answers) { padding-bottom:0 }
  main:has(#play:not([hidden]) #answers) .brand, main:has(#play:not([hidden]) #answers) ~ .overviewLink,
  main:has(#play:not([hidden]) #answers) .overviewLink { display:none }
  .jarvis { margin:6px 0; padding:6px 12px }
  .hud { padding:8px 12px }
  #question { margin:6px 0 }
  #question > span, #question > span > i { min-height:84px }
  #answers .hex { margin:4px 0 }
  #answers .hex > span, #answers .hex > span > i { min-height:66px }
}
"""
STYLE += app_icons.STYLE
STYLE += quiz_voice.STYLE

# bottom navigation: path, short label, line icon (24 x 24 paths)
ICONS = {
    "/": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.8 10.6c.8.7 1.3 1.5 1.3 2.4h5c0-.9.5-1.7 1.3-2.4A6 6 0 0 0 12 3z"/>',
    "/schaetzen": '<path d="M4 19h16M4 19a8 8 0 0 1 16 0M12 19l4-6"/>',
    "/urlaub": '<path d="M21 12a8 8 0 0 1-8 8H4l2-3a8 8 0 1 1 15-5zM9 12h.01M13 12h.01M17 12h.01"/>',
    "/entfernung": '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "/duell": '<path d="M13 2 4 14h6l-1 8 9-12h-6z"/>',
    "/schule": '<path d="M2 9l10-5 10 5-10 5zM6 11v5c3 2.5 9 2.5 12 0v-5M22 9v6"/>',
}
TABS = (("/", "Quiz"), ("/schaetzen", "Schätzen"), ("/urlaub", "Urlaub"),
        ("/entfernung", "Distanz"), ("/duell", "Duell"), ("/schule", "Schule"))


def icon(paths):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{paths}</svg>'


LOGO = '<svg viewBox="-2 0 104 72" aria-hidden="true"><defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#22D3EE"/><stop offset=".55" stop-color="#3B82F6"/><stop offset="1" stop-color="#8B5CF6"/></linearGradient></defs><path fill="url(#g)" d="M10 68H24L38 33L52 68H66L45 2H31Z"/><rect fill="url(#g)" x="72" y="2" width="12" height="66" rx="3"/><ellipse cx="48" cy="40" rx="50" ry="17" transform="rotate(-18 48 40)" fill="none" stroke="url(#g)" stroke-width="1.6"/><circle cx="92" cy="6" r="3.2" fill="#22D3EE"/></svg>'

# the version comes from the app itself (user agent "FamilyQuiz/x.y"), so it always shows the installed one
BRAND_SCRIPT = """
(function () {
  const found = navigator.userAgent.match(/FamilyQuiz\\/([\\d.]+)/), tag = document.getElementById("version");
  if (found) tag.textContent = "Version " + found[1]; else tag.hidden = true;
  const tabs = document.querySelector(".tabs");
  if (found) {{
    const home = document.createElement("a");
    home.href = "hub://home";
    home.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10"/></svg><span>Start</span>';
    tabs.prepend(home);
  }}
})();
"""


def header(active):
    """Logo, name, status line and tabs, the same on every page."""
    current = ' aria-current="page"'
    links = "".join(f'<a href="{path}"{current if path == active else ""}>{icon(ICONS[path])}<span>{text}</span></a>'
                    for path, text in TABS)
    marks = "".join(f'<i style="left:{x}%;top:{y}%;font-size:{s}px;animation-delay:-{d}s">?</i>'
                    for x, y, s, d in ((8, 72, 54, 1), (22, 88, 34, 4), (43, 64, 30, 7), (61, 80, 46, 2),
                                       (78, 68, 28, 5), (91, 90, 40, 8)))
    return (f'<div class="marks" aria-hidden="true">{marks}</div><header class="brand">{LOGO}<div>'
            f'<h1>FAMILY QUIZ</h1><div id="model" class="sub"></div></div><span id="usage" class="usage" hidden></span><span id="version" class="version"></span>'
            f'</header><nav class="tabs">{links}</nav><script>{app_icons.SCRIPT}{BRAND_SCRIPT}</script>')

# head of a running round, the same on every quiz page
HUD = ('<div class="hud" id="hud"><div class="ring" id="hudRing"><div><span id="hudRingText"></span><small>Frage</small></div></div>'
       '<div class="who"><div id="hudTitle"></div><div id="hudSub" class="muted"></div></div>'
       '<div class="tiles"><div class="tile"><span>Punkte</span><b id="hudPoints"></b></div>'
       '<div class="tile" style="--c:#22C55E"><span>Richtig</span><b id="hudRight"></b></div>'
       '<div class="tile" style="--c:#F59E0B"><span>Serie</span><b id="hudStreak"></b></div></div></div>')

STYLE += r"""
/* player names in one row: swipe sideways when they do not all fit */
#players { display:flex; flex-wrap:nowrap; overflow-x:auto; min-width:0; max-width:100%; padding-bottom:4px;
           overscroll-behavior-x:contain; -webkit-overflow-scrolling:touch; touch-action:pan-x pan-y;
           scrollbar-width:none }
#players button { flex:0 0 auto; white-space:nowrap }
.grid > div:has(> #players) { min-width:0 }
@media (pointer:fine) { #players { scrollbar-width:thin } }
"""

# score history of one player; needs $ and call of the page
PAST_SCRIPT = app_icons.DASH_SCRIPT + """
// PC with a mouse: the wheel moves the row of player names sideways
document.addEventListener("wheel", e => {
  const row = e.target.closest && e.target.closest("#players");
  if (!row || row.scrollWidth <= row.clientWidth || Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
  row.scrollLeft += e.deltaY;
  e.preventDefault();
}, { passive: false });
const pastCache = {};
async function loadPast(name, fresh) {
  const node = $("past");
  if (!node) return;
  node.dataset.player = name || "";
  if (!name || name === "*") { node.textContent = ""; return; }
  try {
    if (fresh || !pastCache.stats) pastCache.stats = call("/api/stats");
    const found = (await pastCache.stats).players.find(p => p.player === name);
    if (node.dataset.player !== name) return;
    if (!found) node.textContent = `${name}: noch keine Runde gespielt.`;
    else node.replaceChildren(playerDashboard(found));
  } catch (e) { pastCache.stats = null; }
}
"""

SCRIPT = PAST_SCRIPT + """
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
  const ladder = $("mode").value === "Wer wird Millionär";
  for (const id of ["areaBox", "countBox"]) $(id).hidden = ladder;
  const timed = $("mode").value === "Quiz auf Zeit";
  $("minutesBox").hidden = !timed;
  if (timed) $("timed").value = "1";                      // the timed quiz always has a limit
  $("timed").disabled = timed;
  $("secondsBox").hidden = !$("timed").value;
  $("levelBox").hidden = !ladder && unleveled.includes($("area").value);
  showTotal();
  $("stages").hidden = !ladder;
  $("soundBox").hidden = !ladder;
  $("areaOwn").hidden = $("area").value !== "*";
  $("languageOwn").hidden = $("language").value !== "*";
}

function showTotal() {
  const count = Math.min(30, Math.max(3, Math.trunc(Number($("count").value)) || 10));
  const total = Math.round(count * seconds() * 105 / 100);
  $("total").textContent = `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")} min`;
}
function seconds() { return Math.min(600, Math.max(5, Math.round(Number($("seconds").value)) || 30)); }
for (const id of ["count", "seconds"]) $(id).oninput = showTotal;
for (const button of document.querySelectorAll(".stepper button"))
  button.onclick = () => {
    const input = button.parentNode.querySelector("input");
    if (Number(button.dataset.step) > 0) input.stepUp(); else input.stepDown();
    showTotal();
  };

let unleveled = [];                  // areas without difficulty ratings
$("sound").checked = saved().sound !== false;      // also right for a round resumed after a reload
$("sound").onchange = () => {
  try { localStorage.setItem("quizDefaults", JSON.stringify({ ...saved(), sound: $("sound").checked })); } catch (e) {}
};
const REMEMBERED = ["mode", "language", "area", "level", "count", "timed", "seconds", "languageOwn", "areaOwn"];
function saved() {
  try { return JSON.parse(localStorage.getItem("quizDefaults")) || {}; } catch (e) { return {}; }
}
function remember(name) {
  const values = { player: name, typed: $("typed").checked, sound: $("sound").checked };
  for (const id of REMEMBERED) values[id] = $(id).value;
  try { localStorage.setItem("quizDefaults", JSON.stringify(values)); } catch (e) {}
}
function restore(values) {
  for (const id of REMEMBERED) {
    const field = $(id), value = values[id];
    if (value === undefined) continue;
    if (field.tagName !== "SELECT" || [...field.options].some(o => o.value === value)) field.value = value;
  }
  $("typed").checked = !!values.typed;
  $("sound").checked = values.sound !== false;
}

function buildSetup(setup) {
  unleveled = setup.unleveled || [];
  fill($("mode"), setup.modes);
  buildPlayers(setup.players);
  fill($("level"), setup.levels);
  $("level").value = setup.levels[1];
  fill($("area"), setup.areas, "Eigener Bereich …");
  fill($("language"), setup.languages, "Andere Sprache …");
  $("stages").textContent = "Alle Bereiche gemischt, 15 Fragen (Spezialedition 21), von leicht nach schwer. Die Stufe macht die ganze Leiter leichter oder schwerer.";
  const defaults = saved();
  restore(defaults);
  const chosen = [...$("players").children].find(b => b.dataset.name === defaults.player);
  if (chosen) chosen.click();
  topics = setup.topics || [];
  const topicAreas = new Set(topics.flatMap(t => t.sections.flatMap(s => s.entries.map(e => e.area))));
  for (const option of $("area").options)                       // those have their own tabs
    option.hidden = topicAreas.has(option.value) && option.value !== "Sprachen erraten";
  view = ""; knowledge = null;
  let last = "";
  try { last = localStorage.getItem("quizView") || ""; } catch (e) {}
  setView(last);
  modeChanged();
  built = true;
}

for (const id of ["mode", "area", "language", "timed"]) $(id).onchange = modeChanged;

let player = null;                   // chosen anew for every quiz; "*" is a new name

function buildPlayers(names) {
  player = null;
  $("playerOwn").hidden = true;
  const buttons = ["*", ...names].map(name => {
    const button = el("button", name === "*" ? "➕ Neuer Name" : "👤 " + name);
    button.type = "button";
    button.dataset.name = name;
    button.setAttribute("aria-pressed", "false");
    button.onclick = () => {
      player = name;
      button.scrollIntoView({ block: "nearest", inline: "nearest" });
      loadPast(name, true);
      chosenUsage();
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

// topic tabs: big buttons instead of the drop-downs; they only set the fields below, the start stays the same
const TOPIC_KINDS = ["Punkte-Quiz", "Quiz auf Zeit"], TOPIC_COUNTS = [5, 10, 15, 20, 30];
let topics = [], view = "", knowledge = null;
const openSections = new Set();    // sections are closed by default to keep the form short
const picks = new Map();           // area -> button text, for a quiz put together from several areas
let multi = false;
const mixArea = () => picks.size === 1 ? [...picks.keys()][0] : "Auswahl: " + [...picks.keys()].join(" | ");

function setView(key) {
  const topic = topics.find(t => t.key === key);
  if (topic && !view) knowledge = { mode: $("mode").value, area: $("area").value, language: $("language").value,
                                    level: $("level").value, count: $("count").value };
  view = topic ? key : "";
  if (!topic && knowledge) { for (const id in knowledge) $(id).value = knowledge[id]; knowledge = null; }
  $("startForm").classList.toggle("topicView", !!topic);
  $("topics").hidden = !topic;
  if (topic) {
    const areas = topic.sections.flatMap(s => s.entries.map(e => e.area));
    if (!areas.includes($("area").value)) $("area").value = areas[0];
    if (!TOPIC_KINDS.includes($("mode").value)) $("mode").value = TOPIC_KINDS[0];
    if (!topic.levels.includes($("level").value)) $("level").value = topic.levels[1];
    $("language").value = "Deutsch";
  }
  try { localStorage.setItem("quizView", view); } catch (e) {}
  drawTopics();
  modeChanged();
  startable();
}

function choice(text, cls, pressed, pick) {
  const button = el("button", text, cls);
  button.type = "button";
  button.setAttribute("aria-pressed", pressed);
  button.onclick = pick;
  return button;
}

function drawTopics() {
  $("views").replaceChildren(...[{ key: "", title: "Wissensquiz" }, ...topics].map(t =>
    choice(t.title, "view", t.key === view, () => setView(t.key))));
  $("views").hidden = !topics.length;
  const topic = topics.find(t => t.key === view);
  if (!topic) { $("topics").replaceChildren(); return; }
  const set = (id, value) => () => { $(id).value = value; drawTopics(); modeChanged(); startable(); };
  const again = () => { drawTopics(); startable(); };
  const tools = el("div", undefined, "chips picker");
  tools.append(choice(`${multi ? "☑" : "☐"} Mehrere auswählen`, "chip", multi, () => {
    multi = !multi;
    const now = topic.sections.flatMap(s => s.entries).find(e => e.area === $("area").value);
    if (multi && !picks.size && now && now.area !== "Sprachen erraten" && !now.area.endsWith(" Alle")) picks.set(now.area, now.text);
    if (multi) topic.sections.forEach(s => openSections.add(`${topic.key}/${s.heading}`));
    else openSections.clear();
    again();
  }));
  if (multi) tools.append(choice(`Leeren (${picks.size})`, "chip", false, () => { picks.clear(); again(); }));
  const parts = [tools];
  if (multi) parts.push(el("p", picks.size ? `Dein Quiz: ${[...picks.values()].join(", ")}`
                                            : "Bitte mindestens einen Bereich antippen.", "mine"));
  for (const section of topic.sections) {
    const key = `${topic.key}/${section.heading}`, open = openSections.has(key);
    const picked = section.entries.find(e => e.area === $("area").value);
    const head = el("button", undefined, "section");
    head.type = "button";
    head.setAttribute("aria-expanded", open);
    head.append(el("b", `${open ? "▾" : "▸"} ${section.heading}`),
                el("small", multi ? `${section.entries.filter(e => picks.has(e.area)).length} gewählt`
                                  : picked ? `${picked.icon} ${picked.text}` : ""));
    head.onclick = () => { open ? openSections.delete(key) : openSections.add(key); drawTopics(); };
    parts.push(head);
    if (!open) continue;
    const grid = el("div", undefined, "tgrid");
    for (const entry of section.entries) {
      const tile = choice(undefined, "ttile", multi ? picks.has(entry.area) : $("area").value === entry.area,
                          () => {
        if (!multi) { openSections.delete(key); set("area", entry.area)(); return; }
        picks.has(entry.area) ? picks.delete(entry.area) : picks.set(entry.area, entry.text);
        again();
      });
      tile.disabled = multi && entry.area === "Sprachen erraten";
      tile.append(el("b", `${entry.icon} ${entry.text}`), el("small", entry.count.toLocaleString("de-DE")));
      grid.append(tile);
    }
    parts.push(grid);
  }
  for (const [caption, id, values] of [["Stufe", "level", topic.levels], ["Anzahl Fragen", "count", TOPIC_COUNTS],
                                       ["Spielart", "mode", TOPIC_KINDS]]) {
    const row = el("div", undefined, "chips");
    row.append(...values.map(v => choice(String(v), "chip", $(id).value === String(v), set(id, String(v)))));
    parts.push(el("h3", caption), row);
  }
  $("topics").replaceChildren(...parts);
}

$("startForm").onsubmit = event => {
  event.preventDefault();
  const pick = id => $(id).value === "*" ? $(id + "Own").value : $(id).value;
  const name = player === "*" ? $("playerOwn").value.trim() : player;
  if (!name) { $("setupNotice").textContent = "Bitte zuerst antippen, wer spielt."; return; }
  remember(name);
  const start = rules => act("/api/start", { ...rules, player: name, mode: $("mode").value, area: view && multi ? mixArea() : pick("area"), language: pick("language"),
                      level: $("level").value, count: $("count").value,
                      limit: $("timed").value ? seconds() / 60 : 0, typed: $("typed").checked });
  if ($("mode").value === "Wer wird Millionär") pickJokers(start);
  else start({ jokers: [] });
};
function pickJokers(done) {
  const picked = [];
  const names = [["half", "✂ 50:50"], ["audience", "👥 Publikum"], ["swap", "⇄ Frage tauschen"],
                 ["hint", "💡 Hinweis"], ["estimate", "≈ Schätzfrage"]];
  const special = $("special"), first = $("safe1"), second = $("safe2");
  const needed = () => special.checked ? 4 : 3;
  const chosen = () => [Number(first.value), Number(second.value)];
  const refresh = () => {
    const different = first.value !== second.value;
    $("jokerTitle").textContent = `Wähle ${needed()} Joker`;
    $("jokerCount").textContent = different ? `${picked.length} / ${needed()}`
                                            : "Bitte zwei verschiedene Sicherheitsstufen wählen.";
    for (const button of $("jokerChoice").children)
      button.classList.toggle("primary", picked.includes(button.dataset.choice));
    $("jokerStart").disabled = picked.length !== needed() || !different;
  };
  const fill = amounts => {
    const amountsNow = LADDERS[special.checked ? 1 : 0].slice(0, -1);
    for (const [select, value] of [[first, amounts[0]], [second, amounts[1]]]) {
      select.replaceChildren(...amountsNow.map(amount => new Option(money(amount) + " €", amount)));
      select.value = amountsNow.includes(value) ? value : 500;
    }
  };
  $("jokerChoice").replaceChildren(...names.map(([kind, text]) => {
    const button = el("button", text);
    button.type = "button";
    button.dataset.choice = kind;
    button.onclick = () => {
      const at = picked.indexOf(kind);
      if (at >= 0) picked.splice(at, 1); else if (picked.length < needed()) picked.push(kind);
      refresh();
    };
    return button;
  }));
  special.checked = false;
  fill([500, 16000]);
  special.onchange = () => { picked.splice(needed()); fill(chosen()); refresh(); };
  first.onchange = second.onchange = refresh;
  $("jokerStart").onclick = () => {
    $("jokerBox").close();
    done({ jokers: picked, safe: chosen(), special: special.checked });
  };
  $("jokerCancel").onclick = () => { silence(); $("jokerBox").close(); };
  refresh();
  $("jokerBox").showModal();
  quiet = !$("sound").checked;
  wake();
  load("intro").then(() => { if ($("jokerBox").open) start("intro"); });
}
$("estimate").onsubmit = event => {
  event.preventDefault();
  act("/api/answer", { number: state.number, estimate: $("guess").value, bc: $("bc").checked });
};
$("next").onclick = () => act("/api/next", { number: state.number });
$("quit").onclick = () => act("/api/quit");
$("cancel").onclick = () => act("/api/quit");
$("again").onclick = () => { built = false; act("/api/quit"); };
$("originalJoker").onclick = () => act("/api/joker", { number: state.number, kind: "original" });
for (const button of document.querySelectorAll("#jokers button"))
  button.onclick = () => act("/api/joker", { number: state.number, kind: button.dataset.kind });

const money = value => value.toLocaleString("de-DE");
const LADDERS = __LADDERS__;

let usage = null;                    // [German questions, all languages, [[player, used], ...]] while choosing
function showUsage(total, name, used) {
  const box = $("usage"), number = n => n.toLocaleString("de-DE");
  box.hidden = !total;
  if (!total) return;
  box.textContent = number(total) + " Fragen" + (name ? `\n👤 ${name}: ${number(used)} verbraucht · ${number(total - used)} frei` : "");
}
function chosenUsage() {
  if (!usage) return;
  const name = player && player !== "*" ? player : "", found = usage[2].find(p => p[0] === name);
  showUsage(usage[0], name, found ? found[1] : 0);
}

let offline = [];                    // picture quizzes are stored and need no model
function startable() {
  const stored = $("mode").value !== "Wer wird Millionär" && (view || offline.includes($("area").value));
  $("start").disabled = !state || (!state.ready && !stored) || (!!view && multi && !picks.size);
}
$("startForm").addEventListener("change", startable);

function hexButton(index, text, cls) {
  const button = el("button", undefined, "hex " + cls);
  const outer = el("span"), inner = el("i");
  inner.append(el("b", "ABCD"[index]), document.createTextNode(text));
  outer.append(inner);
  button.append(outer);
  return button;
}

function drawGame(s) {
  const answered = s.phase !== "question", ladder = s.mode === "Wer wird Millionär";
  quiet = ladder && !$("sound").checked;
  if (quiet) silence();
  $("play").classList.toggle("ladder", ladder);
  $("side").hidden = !ladder;
  $("status").textContent = `${s.player} · ${s.mode}` + (s.duel ? ` · Duell ${s.right}:${s.ai_right}` : "");
  showPast(s.player, s.phase === "done", ladder);
  $("marksBar").replaceChildren(...s.marks.map(mark => el("i", undefined, mark === true ? "good" : mark === false ? "bad" : "")));
  if (s.phase === "done") drawStages(s);
  $("level2").textContent = (s.level ? `Stufe ${s.level}` : "") + (s.history ? ` · Diese Frage: ${s.history}` : "");
  $("ringText").textContent = `${s.number}/${s.total}`;
  $("ring").style.setProperty("--share", 100 * s.number / s.total);
  $("pointsName").textContent = ladder ? "Gewinn" : "Punkte";
  $("points").textContent = money(s.points) + (ladder ? " €" : "");
  $("rights").textContent = s.right;
  $("streak").textContent = s.streak;
  $("question").querySelector("i").textContent = s.question;
  const picture = (s.image || "").startsWith("data:image/") ? s.image : "";
  if ($("picture").getAttribute("src") !== picture) $("picture").setAttribute("src", picture);
  $("pictureBox").hidden = !picture;
  const typing = !!s.estimate && !answered;
  if (typing && $("estimate").hidden) { $("guess").value = ""; $("bc").checked = false; }
  $("estimate").hidden = !typing;
  $("bcBox").hidden = !(s.estimate && s.estimate.year);
  $("unit").textContent = s.estimate ? s.estimate.unit : "";
  $("answers").hidden = typing;
  const key = JSON.stringify([s.question, s.options, s.phase, s.chosen, s.thinking]);
  if (key !== shownKey) {              // only rebuild on changes, so that a tap is never lost
    if (s.phase === "answered" && shownKey) melody(s.chosen === s.correct, ladder, s.number, s.safe || []);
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
  const aiLine = answered && s.duel ?
      `  🤖 Die KI: ${s.ai_choice >= 0 ? "ABCD"[s.ai_choice] : "–"} ${s.ai_choice === s.correct ? "✔" : "✘"}` : "";
  $("info").textContent = answered ? `${s.verdict}${aiLine}  💡 ${s.explanation}` :
                          s.thinking ? "Der Joker überlegt …" : s.hint || s.notice;
  $("next").hidden = !answered || s.phase === "done";
  $("next").textContent = s.over ? "Ergebnis ▶" : "Weiter ▶";
  $("quit").hidden = s.phase === "done";
  $("quit").disabled = s.thinking;
  $("done").hidden = s.phase !== "done";
  $("result").textContent = s.phase === "done" ? s.notice : "";
  drawOriginal(s, answered);
  $("poll").hidden = !s.poll;
  $("poll").replaceChildren(...(s.poll || []).map((share, i) => {
    const column = el("div", `${share} %`), bar = el("u");
    bar.style.height = Math.max(2, share) + "px";
    column.append(bar, el("div", "ABCD"[i]));
    return column;
  }));
  for (const button of document.querySelectorAll("#jokers button")) {
    const used = s.used.includes(button.dataset.kind);
    button.hidden = !(s.jokers || []).includes(button.dataset.kind);
    button.classList.toggle("used", used);
    button.disabled = used || answered || s.thinking || s.locked;
  }
  $("steps").replaceChildren(...s.ladder.map((amount, i) => {
    const mark = s.marks[i], now = i === s.number - 1 && !answered;
    const row = el("div", undefined, "step" + (s.safe.includes(i + 1) || i === s.ladder.length - 1 ? " safe" : "") +
                   (now ? " now" : mark === true ? " good" : mark === false ? " bad" : ""));
    row.append(el("span", i + 1), el("em", mark === true ? "✔" : mark === false ? "✘" : now ? "◆" : ""),
               el("strong", money(amount) + " €"));
    return row;
  }).reverse());
  const running = s.phase === "question" && !s.thinking && !s.held;
  deadline = s.limit ? (running ? performance.now() + s.remaining * 1000 : -s.remaining * 1000) : 0;
  clockEnd = s.clock ? (running ? performance.now() + s.clock * 1000 : -s.clock * 1000) : 0;
  $("timer").hidden = !s.limit && !s.clock;
  $("timer").dataset.limit = s.limit;
  tick();
}

let pastKey = "";
const LADDER_MODE = "Wer wird Millionär";
async function showPast(name, finished, ladder) {
  const key = name + finished + ladder;
  if (key === pastKey) return;
  pastKey = key;
  try {
    if (finished) await new Promise(done => setTimeout(done, 800));      // the PC saves the round first
    const stats = await call("/api/stats");
    const table = ladder && stats.quizzes.find(q => q.quiz === LADDER_MODE);
    const rows = table ? table.ranking : stats.players;
    const found = rows.find(p => p.player === name);
    const nums = found && ladder ? dashboard([["history", "Runden", found.rounds, "#22D3EE"],
      ["target", "Richtig", found.share + " %", "#22C55E"], ["trophy", "Bestwert", money(found.euros) + " €", "#F59E0B"],
      ["chart", "Gesamt", money(found.euros_total) + " €", "#22D3EE"]], found.trend)
      : found && playerDashboard(found);
    $("past2").replaceChildren(...(nums ? [nums] : []));
    if (finished) showRanking(rows, found, ladder);
  } catch (e) { pastKey = ""; }
}

// the score card of a finished round: totals and the best values of all profiles
function showRanking(rows, found, ladder) {
  const best = p => ladder ? p.euros : p.best, unit = ladder ? " €" : "";
  $("facts").textContent = found ?
    `Bisher: ${found.rounds} Runden, ${found.right} von ${found.total} richtig · Bestwert: ${money(best(found))}${unit}` : "";
  showStairs(rows, best, unit, found && found.player);
}

// the leaderboard as a staircase: fifth place on the left, the winner on the right
function showStairs(rows, best, unit, current) {
  const top = [...rows].sort((a, b) => best(b) - best(a)).slice(0, 5);
  const values = [...new Set(top.map(best))];                       // equal values share a step height
  const short = v => v >= 1e6 ? (v / 1e6).toLocaleString("de-DE") + " Mio" : money(v);
  $("ranking").replaceChildren(...top.map((p, i) => [p, i]).reverse().map(([p, i], slot) => {
    const rank = values.indexOf(best(p)) + 1, step = el("div", undefined, "climb place" + Math.min(rank, 5));
    if (p.player === current) step.classList.add("me");
    const block = el("b", `${rank}.`);
    block.style.height = (150 - (rank - 1) * 108 / Math.max(1, values.length - 1)) + "px";
    block.style.animationDelay = step.style.animationDelay = slot * 0.22 + "s";
    step.append(el("i", rank === 1 ? "👑" : ""), el("span", p.player), el("strong", short(best(p)) + unit), block);
    return step;
  }));
}

function drawStages(s) {
  $("stageStats").replaceChildren(...(s.stages || []).map(stage => {
    const row = el("div"), bar = el("i"), fill = el("b");
    fill.style.width = stage.share + "%";
    bar.append(fill);
    const share = stage.answered ? stage.share + " %" : "–";
    row.append(el("span", `${stage.stage} · ${stage.level}`), bar, el("span", `${stage.right} / ${stage.answered} · ${share}`));
    return row;
  }));
}

function drawOriginal(s, answered) {
  const o = s.saying ? s.original : null;
  $("original").hidden = !o;
  $("originalJoker").hidden = !s.saying || answered || !!o;
  $("originalJoker").disabled = !s.original_left || s.thinking;
  $("originalJoker").textContent = `🔤 Original-Joker · noch ${s.original_left || 0}`;
  if (!o) return;
  $("originalFlag").textContent = o.flag || "";
  $("originalFlag").hidden = !o.flag;
  $("originalLabel").textContent = answered ? "So sagt man es dort" : "Originalsprache und Schrift";
  $("originalText").textContent = o.text || "Kein gesichertes Original hinterlegt.";
  $("originalText").lang = o.text ? o.code : "de";
  $("originalText").classList.toggle("none", !o.text);
}

let quiet = false;                    // sound switched off for the running million quiz
let audio = null, lastBeat = 0;     // sounds need a tap first: the start button creates the audio context

function wake() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!audio && Context) audio = new Context();
  if (audio) audio.resume();
  loadSounds();
}

// recorded sounds of "Wer wird Millionär"; without them the page keeps its own melodies
const recorded = {}, loading = {};
let playing = null, wanted = null, cueing = null, heard = null;
const stageOf = number => number <= 5 ? 1 : number <= 10 ? 2 : number <= 14 ? 3 : 4;

function load(name) {
  if (!audio) return Promise.resolve();
  if (name.startsWith("question_"))          // long tracks: keep only one of them in memory
    for (const old of Object.keys(loading))
      if (old.startsWith("question_") && old !== name) { delete loading[old]; delete recorded[old]; }
  if (!loading[name]) loading[name] = fetch(`/sounds/wwm/${name}.mp3`)
    .then(r => r.ok ? r.arrayBuffer() : Promise.reject())
    .then(data => new Promise((done, failed) => audio.decodeAudioData(data, done, failed)))
    .then(buffer => { if (loading[name]) recorded[name] = buffer; })
    .catch(() => {});
  return loading[name];
}

function loadSounds() {
  for (const name of ["intro", "half", "audience", "phone", "safe_1", "safe_2", "win",
                      "right_1", "right_2", "right_3", "right_4", "wrong_1", "wrong_2", "wrong_3", "wrong_4"]) load(name);
}

function silence() {
  const old = playing;
  playing = cueing = null;
  if (old) old.source.stop();
}

function voice(name) {
  const source = audio.createBufferSource(), gain = audio.createGain();
  source.buffer = recorded[name];
  gain.gain.value = 0.5;
  source.connect(gain).connect(audio.destination);
  return source;
}

function start(name, then) {
  silence();
  if (quiet || !audio || !recorded[name]) return false;
  const source = voice(name), mine = {name, source};
  source.loop = name.startsWith("question_");
  source.onended = () => { if (playing === mine) { playing = null; if (then) then(); } };
  source.start();
  playing = mine;
  return true;
}

function resumeMusic() {
  cueing = null;
  if (wanted && !(playing && playing.name === wanted)) start(wanted);
}

// a joker sound replaces the question music, which comes back afterwards
function cue(name) {
  if (start(name, resumeMusic)) cueing = name;
}

function questionMusic(on, number) {
  const name = on ? `question_${stageOf(number)}` : null;
  wanted = name;
  if (!name) {
    if (playing && (playing.name.startsWith("question_") || playing.name === cueing)) silence();
    return;
  }
  if (cueing || (playing && playing.name === name)) return;
  if (recorded[name]) start(name);
  else load(name).then(() => { if (wanted === name && !cueing && !(playing && playing.name === name)) start(name); });
}

// jokers and the end of the round, worked out from what changed since the last state
function jokerSounds(s) {
  const before = heard;
  const ladder = !!s && s.mode === "Wer wird Millionär";
  const used = (ladder && s.used) || [];
  heard = ladder ? {phase: s.phase, question: s.question, used, thinking: s.thinking} : null;
  if (!before || !heard) return;
  if (s.phase === "done" && before.phase === "question") { if (s.points > 0) start("win"); return; }
  if (s.phase !== "question") return;
  if (before.phase !== "question" || before.question !== s.question) {
    if (cueing) silence();
    return;
  }
  const added = used.filter(kind => !before.used.includes(kind));
  if (!before.thinking && (s.thinking || added.includes("hint"))) cue("phone");     // our telephone joker
  if (added.includes("audience")) cue("audience");
  if (added.includes("half") && !quiet && recorded.half) voice("half").start();     // short: over the music
}
document.addEventListener("pointerdown", wake);

function note(frequency, start, length, volume, type) {
  if (!audio || quiet) return;
  const osc = audio.createOscillator(), gain = audio.createGain(), at = audio.currentTime + start;
  osc.type = type || "triangle";
  osc.frequency.value = frequency;
  gain.gain.setValueAtTime(volume, at);
  gain.gain.exponentialRampToValueAtTime(0.001, at + length);
  osc.connect(gain).connect(audio.destination);
  osc.start(at);
  osc.stop(at + length);
}

function melody(right, ladder, number, safeSteps) {
  const safe = right ? safeSteps.indexOf(number) + 1 : 0;
  if (ladder && start(safe ? `safe_${safe}` : `${right ? "right" : "wrong"}_${stageOf(number)}`)) return;
  silence();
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
  if (beat > 0 && beat <= 10 && beat !== lastBeat && !playing) note(beat % 2 ? 1500 : 2300, 0, .05, .3, "square");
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

//JARVIS
function jarvisQuiz(s) {
  if (!s || !["question", "answered", "done"].includes(s.phase)) { jarvisReset(); return; }
  const what = { question: "question", answered: "result", done: "final" }[s.phase];
  // the solution waits until the fanfare of the page is over
  const delay = s.phase !== "answered" ? 0 : s.mode === "Wer wird Millionär" && s.chosen === s.correct ? 2500 : 900;
  jarvisSay("quiz", what, `${s.number}|${s.question}`, delay);
}
function show(s) {
  state = s;
  $("login").hidden = !!token;
  const phase = s && token ? s.phase : "";
  $("setup").hidden = phase !== "setup";
  $("wait").hidden = phase !== "preparing";
  $("play").hidden = !["question", "answered", "done"].includes(phase);
  jarvisQuiz(token ? s : null);
  if (!s) { built = false; return; }
  $("model").textContent = s.model + (s.ready ? " · bereit" : " · Server am PC nicht bereit");
  if (phase === "setup") {
    if (!built) buildSetup(s.setup);
    $("setupNotice").textContent = s.notice;
    offline = s.setup.offline || [];
    usage = s.setup.usage;
    chosenUsage();
    startable();
  }
  if (phase === "preparing") $("progress").textContent = s.notice;
  if (s.usage) showUsage(s.usage[0], s.player, s.usage[1]);
  if (!$("play").hidden) drawGame(s);
  jokerSounds(token ? s : null);
  questionMusic(phase === "question" && s.mode === "Wer wird Millionär", s.number);
}

show(null);
poll();
"""

BODY = """
<main>
__HEADER__
<div id="lost" class="muted" role="alert"></div>

<section id="login" class="card">
  <form id="loginForm">
    <label for="pin">PIN vom PC</label>
    <input id="pin" inputmode="numeric" autocomplete="off" maxlength="8">
    <div class="row"><button class="primary">Verbinden</button></div>
  </form>
</section>

<section id="setup" class="card" hidden>
  <form id="startForm">
    <div id="views" role="group" aria-label="Quizart"></div>
    <div id="topics" hidden></div>
    <div class="grid">
      <div class="wide"><label>Wer spielt?</label><div id="players" class="row" role="group"></div>
        <input id="playerOwn" maxlength="40" placeholder="Name" hidden><div id="past" class="muted past"></div></div>
      <div><label for="mode">Spielart</label><select id="mode"></select></div>
      <div><label for="language">Sprache</label><select id="language"></select>
        <input id="languageOwn" maxlength="80" placeholder="z. B. Polnisch" hidden></div>
      <div id="areaBox"><label for="area">Bereich</label><select id="area"></select>
        <input id="areaOwn" maxlength="80" placeholder="z. B. Vulkane" hidden></div>
      <div id="levelBox"><label for="level">Stufe</label><select id="level"></select></div>
      <div id="countBox"><label for="count">Anzahl Fragen</label>
        <div class="stepper"><button type="button" data-step="-1">−</button><input id="count" type="number" min="3" max="30" value="10"><button type="button" data-step="1">+</button></div></div>
      <div id="minutesBox"><label>Gesamtzeit (+5 %)</label><p id="total"></p></div>
      <div><label for="timed">Zeitvorgabe</label><select id="timed">
        <option value="">ohne Zeit</option><option value="1">mit Zeit</option></select></div>
      <div id="secondsBox"><label for="seconds">Sekunden je Antwort</label>
        <div class="stepper"><button type="button" data-step="-1">−</button><input id="seconds" type="number" min="5" max="600" step="5" value="30"><button type="button" data-step="1">+</button></div></div>
    </div>
    <label><input id="typed" type="checkbox"> Schätzen und Jahreszahlen: Zahl selbst eingeben</label>
    <label id="soundBox" hidden><input id="sound" type="checkbox" checked> 🔊 Ton bei Wer wird Millionär</label>
    <p id="stages" class="muted"></p>
    <div class="row startrow"><button id="start" class="primary">▶ Quiz starten</button></div>
    <p id="setupNotice" role="status"></p>
    <dialog id="jokerBox" class="jokerBox">
      <label class="special"><input id="special" type="checkbox"> Spezialedition bis 1.500.000 € (4 Joker)</label>
      <div class="safeRow"><label for="safe1">Sicherheitsstufen</label><select id="safe1"></select>
        <select id="safe2" aria-label="Zweite Sicherheitsstufe"></select></div>
      <h2 id="jokerTitle">Wähle 3 Joker</h2><p id="jokerCount">0 / 3</p><div id="jokerChoice"></div>
      <div class="safeRow"><button type="button" id="jokerCancel">Abbrechen</button>
        <button type="button" id="jokerStart" class="primary">Spiel starten</button></div></dialog>
  </form>
</section>

<section id="wait" class="card" hidden>
  <p id="progress" role="status"></p>
  <button id="cancel">Abbrechen</button>
</section>

<section id="play" hidden>
  <div>
    <div class="hud"><div class="ring" id="ring"><div><span id="ringText"></span><small>Frage</small></div></div>
      <div class="who"><div id="status"></div><div id="level2" class="muted"></div></div>
      <div class="tiles"><div class="tile"><span id="pointsName">Punkte</span><b id="points"></b></div>
        <div class="tile" style="--c:#22C55E"><span>Richtig</span><b id="rights"></b></div>
        <div class="tile" style="--c:#F59E0B"><span>Serie</span><b id="streak"></b></div></div></div>
    <div id="marksBar" aria-hidden="true"></div>
    <div id="past2" class="muted past"></div>
    JARVISBAR
    <div id="timer" class="row" hidden><div id="bar"><div></div></div><b id="time"></b></div>
    <div id="question" class="hex"><span><i></i></span></div>
    <form id="estimate" class="row" hidden>
      <input id="guess" inputmode="decimal" maxlength="30" autocomplete="off" placeholder="Deine Schätzung als Zahl">
      <span id="unit" class="muted"></span>
      <label id="bcBox"><input id="bc" type="checkbox"> v. Chr.</label>
      <button class="primary">Schätzen ✔</button>
    </form>
    <div id="answers"></div>
    <div id="pictureBox" class="picturebox" hidden><img id="picture" class="picture" alt="Bild zur Frage"></div>
    <div id="original" class="original" hidden><span id="originalFlag" class="flag"></span>
      <div><small id="originalLabel"></small><p id="originalText" dir="auto"></p></div></div>
    <button type="button" id="originalJoker" class="joker-original" hidden></button>
    <p id="info" role="status"></p>
    <div class="row"><button id="quit">Aufhören</button><button id="next" class="primary" hidden></button></div>
    <div id="done" class="card" hidden><h2 id="result"></h2>
      <p id="facts" class="muted"></p>
      <h3>Richtig je Stufe (alle Runden)</h3><div id="stageStats"></div>
      <h3>🏆 Bestenliste</h3><div id="ranking"></div>
      <button id="again" class="primary">Neues Quiz</button></div>
    <div id="poll" class="poll" hidden></div>
  </div>
  <aside id="side" class="card">
    <div id="jokers">
      <button data-kind="half">50:50</button><button data-kind="audience" aria-label="Publikum">👥</button><button data-kind="swap" aria-label="Frage tauschen">⇄</button><button data-kind="hint" aria-label="Hinweis">💡</button><button data-kind="estimate" aria-label="Schätzfrage">≈?</button>
    </div>
    <div id="steps"></div>
  </aside>
</section>
<a class="overviewLink" href="/uebersicht">🏆 Übersicht · Bestenliste</a>
</main>
"""

BODY = BODY.replace("__HEADER__", header("/")).replace("JARVISBAR", quiz_voice.BAR)
SCRIPT = SCRIPT.replace("//JARVIS", quiz_voice.SCRIPT)

SCRIPT = SCRIPT.replace("__LADDERS__", json.dumps([data.LADDER, data.SPECIAL_LADDER]))

STYLE += r"""
/* topic tabs: tiles and chips; phones (S20/S22, 360-412 px) two columns, tablets three to four */
#views { display:flex; gap:8px; margin-bottom:12px }
#views[hidden] { display:none }
#views button { flex:1 1 0; min-width:0; overflow-wrap:anywhere }
button[aria-pressed="true"].view, button[aria-pressed="true"].ttile, button[aria-pressed="true"].chip {
  border-color:#22D3EE; background:linear-gradient(135deg, rgba(34,211,238,.28), rgba(139,92,246,.30)); font-weight:700 }
.section { display:flex; width:100%; justify-content:space-between; align-items:center; gap:8px; margin:0 0 8px;
           min-height:44px; padding:6px 10px; text-align:left }
.section small { color:#22D3EE; font-size:12px; text-align:right }
#topics h3 { font-size:12px; font-weight:400; color:#8D9BC0; margin:12px 0 6px }
.tgrid { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px }
.ttile { display:flex; flex:1 1 210px; flex-direction:row; align-items:center; justify-content:space-between; gap:8px;
        min-width:0; min-height:40px; padding:4px 10px; text-align:left }
.ttile b { font-weight:inherit; font-size:14px; overflow-wrap:anywhere }
.ttile small { color:#8D9BC0; font-size:12px }
.chips { display:flex; gap:6px }
.picker { margin-bottom:8px }
.mine { margin:0 0 8px; font-size:12px; color:#22D3EE }
.chip { flex:1 1 auto; min-width:0; min-height:40px; padding:4px 6px; white-space:nowrap }
.topicView .grid > div:not(:first-child), .topicView > label, .topicView #stages { display:none !important }
@media (max-width:560px) {
  .ttile { flex:1 1 calc(50% - 6px); min-width:max-content; padding:4px 8px; gap:6px }
  .ttile b { font-size:13px; white-space:nowrap } .ttile small { font-size:11px }
  .chips { gap:4px }
  .chip { font-size:clamp(10px,2.9vw,13px); padding:4px 2px }
  #views button { font-size:12px; padding:6px 4px }
}
"""

PAGE = ('<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Family Quiz</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{STYLE}</style></head><body>{BODY}<script>{SCRIPT}</script></body></html>")
