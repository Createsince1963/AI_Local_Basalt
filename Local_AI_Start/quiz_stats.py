"""Score history, ranking per quiz and winners list, built from the rounds in results.db. No Qt imports here."""

OWN_MODES = ("Wer wird Millionär", "Duell", "Schätzfragen", "Urlaubssätze", "Entfernungen")
PHONE_KINDS = ("Schätzfragen", "Urlaubssätze", "Entfernungen")      # rounds that are scored inside the page
LADDER = "Wer wird Millionär"                                          # its points are euros, never added up
RECENT = 30
OLD_NAMES = {"Millionenleiter": LADDER}                             # rounds saved before the renaming


def quiz_name(row):
    return row["mode"] if row.get("mode") in OWN_MODES else row.get("area") or row.get("mode") or "Quiz"


def valid_result(request):
    """A finished round sent by a page, or None if anything is out of range."""
    kind, player = request.get("kind"), " ".join(str(request.get("player") or "").split())[:40]
    right, total, points = (request.get(k) for k in ("right", "total", "points"))
    if kind not in PHONE_KINDS or not player or any(type(v) is not int for v in (right, total, points)):
        return None
    if not (1 <= total <= 30 and 0 <= right <= total and 0 <= points <= 100 * total):
        return None
    return {"mode": kind, "area": str(request.get("area") or "")[:80], "right": right, "total": total,
            "points": points, "player": player}


def _sum(rows):
    won = [r.get("points") or 0 for r in rows if r.get("mode") == LADDER]     # million quiz only, in euros
    right = sum(r.get("correct") or 0 for r in rows)
    total = sum(r.get("total") or 0 for r in rows)
    return {"rounds": len(rows), "right": right, "total": total,
            "average": round(right / len(rows), 1) if rows else 0,
            "share": round(100 * right / total) if total else 0,
            "points": round(sum(r.get("points") or 0 for r in rows if r.get("mode") != LADDER)),
            "best": round(max((r.get("points") or 0 for r in rows if r.get("mode") != LADDER), default=0)),
            "trend": [round(100 * (r.get("correct") or 0) / r["total"]) for r in rows[-14:]],
            "euros": round(max(won, default=0)), "euros_rounds": len(won), "euros_total": round(sum(won)),
            "euros_average": round(sum(won) / len(won)) if won else 0}


def overview(rows):
    """rows: quiz sessions, oldest first."""
    rows = [dict(r, mode=OLD_NAMES.get(r.get("mode"), r.get("mode"))) for r in rows
            if r.get("profile") and r.get("total")]
    people, quizzes = {}, {}
    for r in rows:
        people.setdefault(r["profile"], []).append(r)
        quizzes.setdefault(quiz_name(r), {}).setdefault(r["profile"], []).append(r)
    tables = []
    for name, players in quizzes.items():
        ranking = [{"player": p, **_sum(found)} for p, found in players.items()]
        ranking.sort(key=lambda x: (-x["share"], -x["right"], x["player"]))
        tables.append({"quiz": name, "ladder": name == LADDER, "ranking": ranking,
                       "rounds": sum(x["rounds"] for x in ranking)})
    tables.sort(key=lambda t: (-t["rounds"], t["quiz"]))
    totals = []
    for player, found in people.items():
        won = [t["quiz"] for t in tables if t["ranking"][0]["player"] == player]
        totals.append({"player": player, **_sum(found), "wins": len(won), "won": won})
    totals.sort(key=lambda x: (-x["wins"], -x["share"], -x["right"], x["player"]))
    history = [{"time": r["time"], "player": r["profile"], "quiz": quiz_name(r), "right": r.get("correct") or 0,
                "total": r["total"], "points": round(r.get("points") or 0), "ladder": r.get("mode") == LADDER}
               for r in reversed(rows[-RECENT:])]
    return {"players": totals, "quizzes": tables, "history": history}
