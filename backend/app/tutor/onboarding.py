"""Why someone is learning and what they like to talk about, so their first conversation
with Kai is already personal. Their level comes from the placement test (course/placement.py)
and their goal from the course (course/goals.py)."""

GOALS = {
    "travel": "travel",
    "family": "talk with family or a partner",
    "work": "work",
    "media": "enjoy shows, music, games, or books",
    "fun": "just for fun",
}

MAX_INTERESTS_CHARS = 200


def seed_summary(goal: str | None, interests: str) -> str | None:
    parts = []
    if goal in GOALS:
        parts.append(f"Main goal: {GOALS[goal]}.")
    interests = interests.strip()[:MAX_INTERESTS_CHARS]
    if interests:
        parts.append(f"Interests: {interests}.")
    return " ".join(parts) or None
