"""Sounds of "Quiz Laura": clock ticking and short melodies of its own, generated as WAV files. No Qt imports."""
import array
import math
import random
import wave
from pathlib import Path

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


def path(name):
    """The WAV file of a sound; written when it is first needed."""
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


def play(name):
    """Play without waiting; a new sound replaces the running one. A missing sound never stops the quiz."""
    if not winsound:
        return
    try:
        winsound.PlaySound(str(path(name)), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except (OSError, RuntimeError):
        pass
