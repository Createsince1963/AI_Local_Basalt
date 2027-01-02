"""XP, rank, day streak and daily goal from the saved results. No Qt imports here."""
from datetime import date, timedelta

DAILY_GOAL = 10                       # questions per day
XP_PER_POINT = 10
RANKS = ((0, "Starter"), (100, "Entdecker"), (300, "Checker"), (700, "Profi"), (1500, "Mastermind"),
         (3000, "AI-Legende"))


def stats(sessions, today=None):
    """XP, level, rank, progress to the next rank, day streak and today's questions of one profile."""
    today = today or date.today()
    xp = round(XP_PER_POINT * sum(r["points"] or 0 for r in sessions))
    level = max(i for i, (need, _) in enumerate(RANKS) if xp >= need)
    low, rank = RANKS[level]
    high = RANKS[level + 1][0] if level + 1 < len(RANKS) else None
    days = {r["time"][:10] for r in sessions}
    day = today if today.isoformat() in days else today - timedelta(days=1)      # today is not over yet
    streak = 0
    while day.isoformat() in days:
        streak, day = streak + 1, day - timedelta(days=1)
    done = sum(r["total"] or 0 for r in sessions if r["time"][:10] == today.isoformat())
    return {"xp": xp, "level": level + 1, "rank": rank, "next": high,
            "share": 1.0 if high is None else (xp - low) / (high - low), "streak": streak, "today": done}
