"""Turns Strata's /metrics and /slots into the shape the dashboard already draws for Basalt.

Strata has no live expert map and no per-slot lookup counters, so those are not invented here.
"""

STATES = {"reading": "reading", "generating": "generating", "idle": "idle", "unloaded": "unloaded"}


def adapt(metrics, slots):
    """Returns the keys 'status', 'metrics' and 'slots' (None / empty while the server does not answer)."""
    if not metrics:
        return {"status": None, "metrics": None, "slots": None}
    engine, live = metrics.get("engine") or {}, metrics.get("live") or {}
    state = STATES.get(live.get("state"), "idle")
    status = {"busy": state in ("reading", "generating"), "unloaded": state == "unloaded",
              "phase": "reading the prompt" if state == "reading" else None,
              "generated": live.get("generated") or 0, "prompt_tokens": live.get("prompt_tokens") or 0}
    requests = []                                              # newest first, as Basalt reports them
    for r in metrics.get("requests") or []:
        requests.append({**r, "slot": 0, "ttft_s": r.get("first_engine_token_s"),
                         "prompt_tokens": r.get("prompt_total") or r.get("prompt_tokens")})
    cache = metrics.get("conversation_cache") or {}
    totals = metrics.get("totals") or {}
    cards = []
    for slot in slots or []:
        last = requests[0] if requests else {}
        hit = last.get("hit_rate")
        cards.append({
            "id": slot.get("id") or 0, "n_ctx": slot.get("n_ctx"), "ctx_used": slot.get("n_prompt_tokens") or 0,
            "is_processing": bool(slot.get("is_processing")), "state": state, "tok_s": live.get("tok_s"),
            "drafts_offered": last.get("drafts_offered"), "drafts_accepted": last.get("drafts_accepted"),
            "drafting_off": engine.get("drafting") == "off",
            "hit": {} if hit is None else {"vram": hit},
            "details": [["Geparkte Gespräche", f"{cache.get('parked', 0)} / {cache.get('slots', 0)}"],
                        ["Wiederhergestellt", str(cache.get("restores", 0))],
                        ["Experten-Plätze", f"{engine.get('expert_slots', 0)} / {engine.get('experts', 0)}"]],
        })
    shaped = {"requests": requests, "total_requests": totals.get("requests")}
    if engine.get("experts") and engine.get("expert_slots") is not None:
        shaped["capacity"] = {"slots": engine["expert_slots"], "experts": engine["experts"],
                              "mib": engine.get("expert_cache_mib")}
    return {"status": status, "metrics": shaped, "slots": cards}
