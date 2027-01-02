"""Jarvis as quizmaster: reads questions and solutions aloud with the local Piper voice. No Qt imports here.

The text is always composed on the PC from the running game, never taken from the request, so a device can
neither make the PC say something else nor hear a solution early. Piper program and voice are the ones set
in Jarvis (jarvis_data/einstellungen.json). Nothing leaves the PC.
"""
import hashlib
import io
import json
import os
import subprocess
import threading
import time
import uuid
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETTINGS = HERE / "jarvis_data" / "einstellungen.json"
CACHE = HERE / "app_data" / "voice_cache"
CACHE_MAX, TEXT_MAX, SECONDS = 300, 1200, 30
LOCK = threading.Lock()                 # one synthesis at a time, the language model needs the CPU too


class VoiceError(Exception):
    pass


def voice_files():
    """Path of piper and of the voice file as set in Jarvis."""
    try:
        settings = json.loads(SETTINGS.read_text(encoding="utf-8-sig"))
        program, voice = str(settings.get("piper_pfad") or ""), str(settings.get("piper_stimme") or "")
    except (OSError, ValueError, AttributeError):
        program = voice = ""
    if os.path.basename(program.replace("\\", "/")).lower() not in ("piper", "piper.exe") or not os.path.isfile(program):
        raise VoiceError("Piper nicht gefunden. In Jarvis unter Einstellungen → Stimme den Pfad eintragen.")
    if not voice.lower().endswith(".onnx") or not os.path.isfile(voice) or not os.path.isfile(voice + ".json"):
        raise VoiceError("Piper-Stimme nicht gefunden. In Jarvis unter Einstellungen → Stimme prüfen.")
    return program, voice


def length_scale():
    """The speaking speed set in Jarvis as Piper's length scale (0.75 x speed = 1.33)."""
    try:
        tempo = float(json.loads(SETTINGS.read_text(encoding="utf-8-sig")).get("tempo") or 1.0)
    except (OSError, ValueError, TypeError, AttributeError):
        tempo = 1.0
    return f"{1.0 / max(0.5, min(2.0, tempo)):.2f}"


def synthesize(text):
    """WAV data of the text, cached by voice and text."""
    program, voice = voice_files()
    text = " ".join(text.split())[:TEXT_MAX]
    scale = length_scale()
    target = CACHE / (hashlib.sha256(f"{voice}|{scale}|{text}".encode()).hexdigest()[:40] + ".wav")
    with LOCK:
        if target.is_file():
            return target.read_bytes()
        CACHE.mkdir(parents=True, exist_ok=True)
        part = CACHE / f"part-{uuid.uuid4().hex}.tmp"
        try:
            result = subprocess.run([program, "--model", voice, "--output_file", str(part),
                                     "--length_scale", scale],
                                    input=text.encode("utf-8"), capture_output=True, timeout=SECONDS,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode or not part.is_file():
                raise VoiceError(f"Piper konnte nicht sprechen (Rückgabe {result.returncode}).")
            part.replace(target)
        except subprocess.TimeoutExpired:
            raise VoiceError("Piper hat zu lange gebraucht.") from None
        except OSError as err:
            raise VoiceError(f"Piper ließ sich nicht starten: {err}") from None
        finally:
            part.unlink(missing_ok=True)
        for old in sorted(CACHE.glob("*.wav"), key=os.path.getmtime)[:-CACHE_MAX]:
            old.unlink(missing_ok=True)
        return target.read_bytes()


def wav_seconds(data):
    """Playing time of WAV data, 0 if it cannot be read."""
    try:
        with wave.open(io.BytesIO(data)) as sound:
            return sound.getnframes() / sound.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0


def speak(text, view, what, hold=None):
    """WAV data of the text. For a question the clock of the game is stopped for the time this takes."""
    began = time.monotonic()
    data = synthesize(text)
    if hold and what == "question":
        hold(view.get("number"), wav_seconds(data) + time.monotonic() - began)
    return data


# ------------------------------------------------------------ what Jarvis says
def sentence(text):
    text = str(text or "").strip()
    return text if not text or text[-1] in ".!?…:" else text + "."


def choices(options):
    return " ".join(sentence(f"{'ABCD'[i]}: {o}") for i, o in enumerate(options) if o is not None)


def solution(s):
    return sentence(f"Richtig ist {'ABCD'[s['correct']]}: {s['options'][s['correct']]}")


def together(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " und " + names[-1]


def quiz_text(s, what):
    """The words for a view of a solo game (TabletGame.view), None if it does not fit the moment."""
    phase = s.get("phase")
    if what == "question" and phase == "question":
        start = f"Frage {s['number']} von {s['total']}."
        if s.get("mode") == "Wer wird Millionär":
            start = f"Frage {s['number']}, für {s['ladder'][s['number'] - 1]} Euro."
        end = "Gib deine Schätzung ein." if s.get("estimate") else choices(s["options"])
        return f"{start} {sentence(s['question'])} {end}"
    if what == "result" and phase == "answered":
        right = s.get("chosen") == s.get("correct")
        head = (f"Richtig, {s['player']}!" if right else
                f"Die Zeit ist abgelaufen. {solution(s)}" if s.get("chosen") == -1 else f"Leider nein. {solution(s)}")
        return f"{head} {sentence(s.get('explanation'))}"
    if what == "final" and phase == "done":
        unit = "Euro" if s.get("mode") == "Wer wird Millionär" else "Punkte"
        asked = sum(mark is not None for mark in s.get("marks", [])) or s.get("total")
        return f"Fertig, {s['player']}! {s['right']} von {asked} richtig, {s['points']} {unit}."
    return None


def duel_text(s, what):
    """The words for a view of the duel (Duel.view), only for a joined player."""
    phase = s.get("phase")
    if not s.get("joined") or "question" not in s:
        return None
    if what == "question" and phase == "question":
        return f"Frage {s['number']} von {s['total']}. {sentence(s['question'])} {choices(s['options'])}"
    if what == "result" and phase == "reveal":
        right = [p["name"] for p in s["players"] if p["choice"] == s["correct"]]
        who = f"Richtig liegt {together(right)}." if len(right) == 1 else \
              f"Richtig liegen {together(right)}." if right else "Diesmal liegt niemand richtig."
        return f"{solution(s)} {who} {sentence(s.get('explanation'))}"
    if what == "final" and phase == "done":
        best = max(p["score"] for p in s["players"])
        winners = [p["name"] for p in s["players"] if p["score"] == best]
        head = f"Gewonnen hat {winners[0]}" if len(winners) == 1 else f"Unentschieden zwischen {together(winners)}"
        return f"Das Duell ist zu Ende. {solution(s)} {head} mit {best} von {s['total']} richtigen Antworten."
    return None


def answer(request, view, language, duel=False, hold=None):
    """(status, body, content type) for POST /api/voice."""
    if language != "Deutsch":
        return 409, {"error": "Jarvis liest nur deutsche Runden vor."}, None
    text = (duel_text if duel else quiz_text)(view, request.get("what"))
    if not text:
        return 204, b"", "audio/wav"
    try:
        return 200, speak(text, view, request.get("what"), hold), "audio/wav"
    except VoiceError as err:
        return 503, {"error": str(err)}, None
    except OSError:
        return 503, {"error": "Sprachausgabe nicht möglich."}, None


# ------------------------------------------------------------ the part of the page
BAR = """<div id="jarvisBar" class="jarvis">
  <svg viewBox="0 0 64 32" aria-hidden="true"><circle cx="10" cy="16" r="7"/><path d="M24 12v8M31 7v18M38 2v28M45 8v16M52 11v10M59 14v4"/></svg>
  <div><small>JARVIS · QUIZMASTER</small><span id="jarvisState" role="status"></span></div>
  <button type="button" id="jarvisAgain">↻ Nochmal</button>
  <button type="button" id="jarvisToggle" aria-pressed="false"></button>
</div>"""

STYLE = """
.jarvis { display:flex; align-items:center; gap:12px; margin:10px 0; padding:10px 14px; border-radius:14px;
          background:#171A4A; border:1px solid #7C6CF0 }
.jarvis svg { width:64px; height:32px; flex:none; fill:#A78BFA; stroke:#22D3EE; stroke-width:3; stroke-linecap:round }
.jarvis circle { stroke:none }
.jarvis > div { flex:1; min-width:0 }
.jarvis small { display:block; color:#C4B5FD; font-size:12px; letter-spacing:1px }
.jarvis span { font-size:14px }
.jarvis button { flex:none }
.jarvis.talking path { animation:jarvisWave .7s ease-in-out infinite alternate; transform-origin:center }
@keyframes jarvisWave { from { transform:scaleY(.4) } to { transform:scaleY(1) } }
@media (max-width:560px) { .jarvis { gap:6px; padding:6px 8px } .jarvis svg { width:34px; height:20px }
  .jarvis button { padding:4px 8px; min-height:36px; font-size:13px } .jarvis span { font-size:12px } }
@media (prefers-reduced-motion:reduce) { .jarvis.talking path { animation:none } }
"""

# needs $ and token of the page; jarvisSay(game, what, key, delay) is called on every redraw
SCRIPT = """
let jarvisOn = false, jarvisCtx = null, jarvisSource = null, jarvisRun = 0, jarvisKey = "", jarvisLast = null;
try { jarvisOn = localStorage.getItem("jarvisVoice") === "1"; } catch (e) {}
function jarvisWake() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!jarvisCtx && Context) jarvisCtx = new Context();
  if (jarvisCtx) jarvisCtx.resume();
}
document.addEventListener("pointerdown", jarvisWake);
function jarvisShow(text) {
  $("jarvisToggle").textContent = jarvisOn ? "🔊 An" : "🔇 Aus";
  $("jarvisToggle").setAttribute("aria-pressed", jarvisOn);
  $("jarvisAgain").disabled = !jarvisOn;
  $("jarvisState").textContent = text !== undefined ? text : jarvisOn ? "Ich lese vor." : "Tippe auf 🔇, dann lese ich vor.";
}
function jarvisStop() {
  jarvisRun += 1;
  if (jarvisSource) { try { jarvisSource.stop(); } catch (e) {} jarvisSource = null; }
  $("jarvisBar").classList.remove("talking");
}
async function jarvisPlay(delay) {
  jarvisStop();
  const run = jarvisRun, job = jarvisLast;
  if (!jarvisOn || !job || !jarvisCtx) return;
  await new Promise(done => setTimeout(done, delay || 0));
  if (run !== jarvisRun) return;
  try {
    const response = await fetch("/api/voice", { method: "POST",
      headers: { "X-Token": token, "Content-Type": "application/json" }, body: JSON.stringify(job) });
    if (run !== jarvisRun || response.status === 204) return;
    if (!response.ok) { jarvisShow((await response.json()).error); return; }
    const sound = await jarvisCtx.decodeAudioData(await response.arrayBuffer());
    if (run !== jarvisRun) return;
    jarvisSource = jarvisCtx.createBufferSource();
    jarvisSource.buffer = sound;
    jarvisSource.connect(jarvisCtx.destination);
    jarvisSource.onended = () => { if (run === jarvisRun) $("jarvisBar").classList.remove("talking"); };
    $("jarvisBar").classList.add("talking");
    jarvisShow();
    jarvisSource.start();
  } catch (e) { if (run === jarvisRun) jarvisShow("Ich bin gerade nicht zu hören."); }
}
function jarvisSay(game, what, key, delay) {
  const full = `${game}|${what}|${key}`;
  if (full === jarvisKey) return;
  jarvisKey = full;
  jarvisLast = { game, what };
  jarvisPlay(delay);
}
function jarvisReset() {
  if (jarvisKey) jarvisStop();
  jarvisKey = ""; jarvisLast = null;
}
$("jarvisToggle").onclick = () => {
  jarvisOn = !jarvisOn;
  try { localStorage.setItem("jarvisVoice", jarvisOn ? "1" : "0"); } catch (e) {}
  jarvisShow();
  if (jarvisOn) { jarvisWake(); jarvisPlay(0); } else jarvisStop();
};
$("jarvisAgain").onclick = () => { jarvisWake(); jarvisPlay(0); };
jarvisShow();
"""
