"""The model line of the Family Quiz pages. No Qt imports here.

"AI Model local: <name> · <parameters> · Ø <tokens per second>"
"""
import json
import re
import threading
import time
import urllib.request

# Models whose name does not carry the size (size as in the name of the model file).
SIZES = {"glimmer": 30}
RECENT = 10        # requests that enter the average
KEEP = 5.0         # seconds a measured value is reused


def parameters(title, alias=""):
    """Parameter count in billions, read from the model name; None if it is not known."""
    for text in (title, alias):
        found = re.search(r"(?<![\d.])(\d+(?:\.\d+)?)\s?B(?![a-z])", text, re.IGNORECASE)
        if found:
            return float(found.group(1))
    return next((size for name, size in SIZES.items() if name in alias.lower()), None)


def average_speed(metrics):
    """Mean tokens per second of the newest requests in /metrics (Basalt and Strata); None without one."""
    requests = (metrics or {}).get("requests") or []        # newest first
    speeds = [r["decode_tok_s"] for r in requests[:RECENT] if r.get("decode_tok_s")]
    return sum(speeds) / len(speeds) if speeds else None


class Speeds:
    """Asks the model server for its figures, at most every few seconds."""

    def __init__(self):
        self.lock = threading.Lock()
        self.cached = (0, 0.0, None)        # port, time of the measurement, tokens per second

    def get(self, port):
        with self.lock:
            cached_port, at, value = self.cached
            if port == cached_port and time.monotonic() - at < KEEP:
                return value
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=1) as answer:
                    value = average_speed(json.load(answer))
            except (OSError, ValueError, TypeError, AttributeError):        # busy, stopped or no figures
                value = value if port == cached_port else None
            self.cached = (port, time.monotonic(), value)
            return value


def line(target, speeds):
    parts = [f"AI Model local: {target['title']}"]
    size = parameters(target["title"], target.get("alias", ""))
    if size:
        parts.append(f"{size:g} Mrd. Parameter")
    if target.get("ready"):
        speed = speeds.get(target.get("port"))
        parts.append(f"Ø {speed:.0f} Token/s" if speed else "Token/s: noch keine Anfrage")
    return " · ".join(parts)
