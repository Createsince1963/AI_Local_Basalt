"""Token throughput test against a running OpenAI-compatible server (Basalt or Strata).

Streams fixed prompts and records time to first token and tokens per second. Server side `timings`
(llama.cpp field names, sent by Basalt) win over the wall clock where present. No Qt imports here.
"""
import json
import time
import urllib.error
import urllib.request
import uuid

FILLER = "The pipe class defines wall thickness, material and flange rating for every nominal diameter. "

# name, prompt, max_tokens
PROMPTS = [
    ("Kurz", "Explain in five sentences what a P&ID is.", 256),
    ("Code", "Write a Python function that parses a CSV bill of materials and sums quantities per part number.", 512),
    ("Langer Kontext", FILLER * 400 + "\nSummarise the text above in two sentences.", 200),
]

# Local requests must never go through a system proxy.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Stopped(Exception):
    pass


def run_prompt(port, model, prompt, max_tokens, stopped=lambda: False, timeout=600):
    """One streamed request. Returns ttft_s, tok_s, prompt_tok_s (may be None) and output_tokens."""
    # A unique first line keeps the prompt cache from answering the reading phase.
    content = f"Run {uuid.uuid4().hex}.\n{prompt}"
    body = {"model": model, "messages": [{"role": "user", "content": content}], "max_tokens": max_tokens,
            "temperature": 0, "stream": True, "stream_options": {"include_usage": True}}
    request = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": "Bearer local"})
    start = time.perf_counter()
    first = last = None
    chunks, usage, timings = 0, {}, {}
    try:
        with OPENER.open(request, timeout=timeout) as response:
            for raw in response:
                if stopped():
                    raise Stopped()
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                event = json.loads(data)
                if event.get("error"):
                    raise RuntimeError(str(event["error"]))
                usage = event.get("usage") or usage
                timings = event.get("timings") or timings
                for choice in event.get("choices") or []:
                    delta = choice.get("delta") or {}
                    if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                        last = time.perf_counter()
                        first = first or last
                        chunks += 1
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"HTTP {err.code}: {err.read().decode('utf-8', 'replace')[:200]}") from None
    if first is None:
        raise RuntimeError("the server sent no tokens")
    output = usage.get("completion_tokens") or timings.get("predicted_n") or chunks
    speed = timings.get("predicted_per_second")
    if not speed and last > first:
        speed = (output - 1) / (last - first)
    return {"ttft_s": first - start, "tok_s": speed, "prompt_tok_s": timings.get("prompt_per_second"),
            "output_tokens": output}
