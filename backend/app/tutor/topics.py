"""Daily conversation topics: a gentle, guilt-free reason to come back each day.
Topics are everyday and personal (relevance drives motivation) and work at any
level - Kai scales the language, not the topic."""

import hashlib
from datetime import date

TOPICS = [
    "your morning routine",
    "a meal you love and how to make it",
    "the best trip you have taken",
    "your neighborhood",
    "a show, film, or book you enjoyed recently",
    "your plans for the weekend",
    "a hobby you have or want to start",
    "your favorite season and why",
    "a friend or family member you admire",
    "what you did yesterday",
    "a place you would love to visit",
    "music you listen to",
    "your job, studies, or a typical day",
    "a funny thing that happened to you",
    "what you would do with a free day",
    "a childhood memory",
    "sports or exercise you like (or avoid)",
    "your home and your favorite room",
    "a skill you are proud of",
    "the weather today and how it changes your mood",
    "a goal you have this year",
    "an app or gadget you use every day",
    "a celebration or holiday you enjoy",
    "a food from another country you like",
    "your ideal weekend",
]


def daily_topic(user_id: str, day: date) -> str:
    """Stable for a learner within a day, different between learners and days.
    hashlib, not hash(): Python's hash() is randomized per process."""
    digest = hashlib.sha256(f"{user_id}:{day.isoformat()}".encode()).digest()
    return TOPICS[int.from_bytes(digest[:4], "big") % len(TOPICS)]


def topic_suggestions(user_id: str, day: date, n: int = 4) -> list[str]:
    start = TOPICS.index(daily_topic(user_id, day))
    return [TOPICS[(start + i * 7) % len(TOPICS)] for i in range(n)]
