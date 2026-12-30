"""Why someone learns, and what the course does about it.

Everyone takes the units in the same order: each one is built from the words and grammar
of those before it. The goal picks what goes around them: a side trip (a picture story
with `goal` set), and which units will help them most.
"""

from typing import Literal, get_args

Goal = Literal["travel", "family", "work", "media", "fun"]
GOALS: tuple[Goal, ...] = get_args(Goal)

# By unit number, in course order. "fun" has no units of its own.
UNITS: dict[str, dict[str, tuple[int, ...]]] = {
    "es": {
        "travel": (5, 6, 8, 10, 17),  # the café, numbers, directions, shops, the trip itself
        "family": (3, 4, 9, 14, 15),  # how are you, family, tastes, last weekend, childhood
        "work": (2, 6, 7, 11, 18),  # introductions, the time, daily work, plans, calls and messages
        "media": (3, 9, 13, 14, 15),  # how people feel, opinions, and the pasts that stories are told in
    },
    "ja": {
        "travel": (4, 6, 8, 10, 13),  # prices, places, shopping, asking people, places to go
        "family": (5, 7, 9, 12),  # daily life, tastes, weekends, casual speech
        "work": (1, 5, 10, 11),  # introductions, times, requests, asking permission
        "media": (3, 7, 9, 12, 13),  # who and what is that, opinions, invitations, casual speech, experiences
    },
}


def unit_ids(lang: str, goal: str) -> list[str]:
    return [f"{lang}-{n:02}" for n in UNITS.get(lang, {}).get(goal, ())]
