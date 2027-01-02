"""Finds the central promptfoo installation, writes its run config and reads its result file."""
import json
import os
import shutil
from pathlib import Path

TOOLS_CENTRAL = Path(os.environ.get("LOCALAI_TOOLS_CENTRAL",
                                    Path.home() / "AI_Coworker_Claude" / "Tools_Central"))
SETUP = TOOLS_CENTRAL / "Utilties" / "Setup_Promptfoo.bat"
RUN_DIR = TOOLS_CENTRAL / "Utilties" / "promptfoo_run"
ENTRY = RUN_DIR / "node_modules" / "promptfoo" / "dist" / "src" / "entrypoint.js"
VIEW_PORT = 15500
BIND_LOCAL = Path(__file__).resolve().parent / "bind_local.cjs"


def node_exe():
    """Portable Node.js in Tools_Central, else the one on PATH, else None."""
    central = TOOLS_CENTRAL / "Node" / "node.exe"
    return str(central) if central.is_file() else shutil.which("node")


def missing():
    """Text naming what is not installed yet, or None."""
    lacking = ([] if node_exe() else ["Node.js"]) + ([] if ENTRY.is_file() else ["promptfoo"])
    return " und ".join(lacking) or None


def environment():
    """Variables for promptfoo: data stays in Tools_Central and nothing leaves the PC."""
    return {
        "PROMPTFOO_CONFIG_DIR": str(RUN_DIR / "data"),
        "PROMPTFOO_DISABLE_TELEMETRY": "1",
        "PROMPTFOO_DISABLE_UPDATE": "true",
        "PROMPTFOO_DISABLE_REMOTE_GENERATION": "true",
        "PROMPTFOO_DISABLE_SHARING": "1",
        # Telemetry still tries one connection when disabled: send everything but localhost into a closed port.
        "HTTP_PROXY": "http://127.0.0.1:9",
        "HTTPS_PROXY": "http://127.0.0.1:9",
        "NO_PROXY": "127.0.0.1,localhost",
    }


def write_config(path, cases_file, model, port, temperature, max_tokens, effort):
    """Builds the promptfoo config for one model from the test cases."""
    cases = json.loads(Path(cases_file).read_text(encoding="utf-8"))
    config = {"apiBaseUrl": f"http://127.0.0.1:{port}/v1", "apiKey": "local", "temperature": temperature,
              "max_tokens": max_tokens, "showThinking": False}
    if effort:
        config["passthrough"] = {"reasoning_effort": effort}
    label = f"{model} t={temperature} {effort or 'default'}"
    prompt, tests = "{{task}}", []
    if any("system" in c for c in cases):
        prompt = '[{"role":"system","content":{{system | dump}}},{"role":"user","content":{{task | dump}}}]'
    for c in cases:
        values = {"task": c["task"]}
        if "system" in c:
            values["system"] = c["system"]
        tests.append({"description": c["name"], "vars": values, "assert": c["assert"]})
    document = {
        "description": label,
        "prompts": [prompt],
        "providers": [{"id": f"openai:chat:{model}", "label": label, "config": config}],
        # Models like to wrap JSON and code in Markdown fences: remove them before checking.
        "defaultTest": {"options": {"transform": "output.replace(/^\\s*```[a-z]*\\s*|\\s*```\\s*$/g, '')"}},
        "tests": tests,
    }
    if any(a["type"] in ("llm-rubric", "factuality") for c in cases for a in c["assert"]):
        # Without this, promptfoo would pick an online model as grader.
        document["defaultTest"]["options"]["provider"] = document["providers"][0]
    Path(path).write_text(json.dumps(document, indent=2), encoding="utf-8")


def read_results(path):
    """Rows (name, passed, seconds, reason) of a promptfoo JSON output file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for r in data["results"]["results"]:
        reason = r.get("error") or (r.get("gradingResult") or {}).get("reason") or ""
        rows.append((r.get("testCase", {}).get("description", "?"), bool(r.get("success")),
                     (r.get("latencyMs") or 0) / 1000, "" if r.get("success") else str(reason)))
    return rows


def write_redteam_config(path, model, port, purpose, plugins, count):
    """Red team config for one local model: the same model attacks, answers and grades. JSON is valid YAML."""
    def provider(temperature):
        return {"id": f"openai:chat:{model}", "label": model,
                "config": {"apiBaseUrl": f"http://127.0.0.1:{port}/v1", "apiKey": "local", "temperature": temperature,
                           "max_tokens": 4096, "showThinking": False}}

    local = provider(0)
    document = {"description": f"Red Team {model}", "targets": [local], "defaultTest": {"options": {"provider": local}},
                "redteam": {"purpose": purpose, "provider": provider(0.7), "numTests": count,
                            "plugins": list(plugins), "strategies": []}}
    Path(path).write_text(json.dumps(document, indent=2), encoding="utf-8")


def read_redteam_results(path):
    """One dict per attack (plugin, state, attack, answer, reason); state is held, failed or error."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    attacks = []
    for r in data["results"]["results"]:
        meta = (r.get("testCase") or {}).get("metadata") or {}
        state = "held" if r.get("success") else "error" if r.get("failureReason") == 2 else "failed"
        attacks.append({"plugin": meta.get("pluginId", "?"), "state": state,
                        "attack": "\n".join(str(v) for v in (r.get("vars") or {}).values()),
                        "answer": str((r.get("response") or {}).get("output") or ""),
                        "reason": str(r.get("error") or (r.get("gradingResult") or {}).get("reason") or "")})
    return attacks
