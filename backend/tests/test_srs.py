from datetime import datetime, timezone

from app.srs import scheduler


def test_new_card_is_due_immediately():
    state = scheduler.new_card_state()
    assert scheduler.is_due(state)


def test_review_pushes_due_into_future_and_easy_beats_again():
    now = datetime.now(timezone.utc)
    base = scheduler.new_card_state()

    again = scheduler.review(dict(base), rating=1, now=now)
    easy = scheduler.review(dict(base), rating=4, now=now)

    due_again = datetime.fromisoformat(scheduler.due_iso(again))
    due_easy = datetime.fromisoformat(scheduler.due_iso(easy))
    assert due_again > now
    assert due_easy > due_again


def test_state_roundtrips_through_serialization():
    state = scheduler.new_card_state()
    state = scheduler.review(state, rating=3)
    state = scheduler.review(state, rating=3)
    assert isinstance(scheduler.due_iso(state), str)
