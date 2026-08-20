"""Thin wrapper around py-fsrs so the rest of the app only sees plain dicts + ISO dates."""

from datetime import datetime, timezone

from fsrs import Card, Rating, Scheduler

_scheduler = Scheduler()


def new_card_state() -> dict:
    return Card().to_dict()


def review(state: dict, rating: int, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    card = Card.from_dict(state)
    card, _log = _scheduler.review_card(card, Rating(rating), now)
    return card.to_dict()


def due_iso(state: dict) -> str:
    return state["due"]


def is_due(state: dict, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    return datetime.fromisoformat(state["due"]) <= now
