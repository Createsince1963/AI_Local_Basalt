"""Sounds of "Quiz Laura": clock ticking and short melodies of its own, generated as WAV files. No Qt imports."""
import array
import math
import random
import wave
from pathlib import Path

import quiz_data as data

try:
    import winsound                     # Windows only; elsewhere the quiz stays silent
except ImportError:
    winsound = None

FOLDER = Path(__file__).parent / "quiz_data" / "sounds"
RATE = 22050


def _tone(frequency, seconds, volume=0.45, decay=4.0):
    """A bell-like note with two overtones that fades out."""
    samples = []
    for i in range(int(RATE * seconds)):
        x = i / RATE
        wave_ = sum(math.sin(2 * math.pi * frequency * n * x) / n ** 1.6 for n in (1, 2, 3))
        samples.append(volume * min(1.0, i / 110) * math.exp(-decay * x) * wave_ / 1.4)
    return samples


def _click(frequency, volume):
    """One beat of a mechanical clock: a very short, damped knock."""
    noise = random.Random(int(frequency))
    return [volume * math.exp(-i / (RATE * 0.006)) *
            (0.7 * math.sin(2 * math.pi * frequency * i / RATE) + 0.3 * noise.uniform(-1, 1))
            for i in range(int(RATE * 0.07))]


def _chord(frequencies, seconds):
    notes = [_tone(f, seconds, 0.45, 2.2) for f in frequencies]
    return [sum(values) / len(notes) * 1.6 for values in zip(*notes)]


SOUNDS = {
    "tick": lambda: _click(2300, 0.8),
    "tock": lambda: _click(1500, 0.8),
    "right": lambda: _tone(523, 0.11) + _tone(659, 0.11) + _tone(784, 0.11) + _tone(1047, 0.5),
    "million": lambda: (_tone(392, 0.14) + _tone(523, 0.14) + _tone(659, 0.14) + _chord((392, 523, 659), 0.35)
                        + _tone(587, 0.14) + _tone(698, 0.14) + _chord((523, 659, 784, 1047), 1.3)),
    "wrong": lambda: _tone(233, 0.28, 0.5, 2.0) + _tone(175, 0.7, 0.5, 2.0),
}


# recorded sounds of "Wer wird Millionär" (not generated, not part of git):
# WAV files for the Windows window, MP3 files of the same name for the web page
RECORDED = FOLDER / "wwm"
TIER_ENDS = (5, 10, 14, 15)                     # last question of each money stage
NAMES = tuple(f"{kind}_{number}" for kind in ("question", "right", "wrong") for number in (1, 2, 3, 4)) + (
    "half", "audience", "phone", "intro", "safe_1", "safe_2", "win")
FALLBACK = {name: "wrong" if name.startswith("wrong") else "million"
            for name in NAMES if name.startswith(("right", "wrong", "safe"))}


def stage(index):
    """Money stage 1-4 of the question at this index (0-14)."""
    return next((number for number, end in enumerate(TIER_ENDS, 1) if index < end), len(TIER_ENDS))


def result_name(index, right, safe=data.SAFE_STEPS):
    """Sound after the answer to the question at this index."""
    if right and index + 1 in safe:
        return f"safe_{safe.index(index + 1) + 1}"
    return f"{'right' if right else 'wrong'}_{stage(index)}"


def has(name):
    """True if the recorded sound is there and can be played on this system."""
    return bool(winsound) and (RECORDED / f"{name}.wav").is_file()


def seconds(name):
    """Length of a recorded sound."""
    with wave.open(str(RECORDED / f"{name}.wav"), "rb") as file:
        return file.getnframes() / file.getframerate()


def path(name):
    """The WAV file of a sound; generated sounds are written when first needed."""
    if name in NAMES:
        if (RECORDED / f"{name}.wav").is_file() or name not in FALLBACK:
            return RECORDED / f"{name}.wav"
        name = FALLBACK[name]
    target = FOLDER / f"{name}.wav"
    if not target.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        data = array.array("h", (int(max(-1.0, min(1.0, v)) * 32000) for v in SOUNDS[name]()))
        with wave.open(str(target), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(data.tobytes())
    return target


def stop():
    """End the running sound."""
    if winsound:
        try:
            winsound.PlaySound(None, 0)
        except (OSError, RuntimeError):
            pass


def play(name, loop=False):
    """Play without waiting; a new sound replaces the running one. A missing sound never stops the quiz."""
    if not winsound:
        return
    try:
        flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        winsound.PlaySound(str(path(name)), flags | (winsound.SND_LOOP if loop else 0))
    except (OSError, RuntimeError):
        pass
