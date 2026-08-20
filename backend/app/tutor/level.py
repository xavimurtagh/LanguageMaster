from app.languages import LEVELS


def suggest_level(current: str, estimates: list[str], min_samples: int = 5) -> str | None:
    """Suggest moving one CEFR band toward the median of recent per-turn estimates.

    One band at a time, and only with enough signal: level changes reshape every
    prompt, so they should feel earned and gradual, and stay the learner's call.
    """
    if current not in LEVELS:
        return None
    indices = sorted(LEVELS.index(e) for e in estimates if e in LEVELS)
    if len(indices) < min_samples:
        return None
    median = indices[len(indices) // 2]
    cur = LEVELS.index(current)
    if median > cur:
        return LEVELS[cur + 1]
    if median < cur:
        return LEVELS[cur - 1]
    return None
