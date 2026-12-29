"""Why someone is learning and what they like to talk about, so their first conversation
with Kai is already personal. Their level comes from the placement test (course/placement.py)."""

GOALS = {
    "travel": "Travel",
    "work": "Work or career",
    "family": "Talk with family or a partner",
    "exam": "Pass an exam (DELE / JLPT)",
    "media": "Enjoy shows, music, games, or books",
    "fun": "Just for fun",
}

MAX_INTERESTS_CHARS = 200


def seed_summary(goal: str | None, interests: str) -> str | None:
    parts = []
    if goal in GOALS:
        parts.append(f"Main goal: {GOALS[goal].lower()}.")
    interests = interests.strip()[:MAX_INTERESTS_CHARS]
    if interests:
        parts.append(f"Interests: {interests}.")
    return " ".join(parts) or None
