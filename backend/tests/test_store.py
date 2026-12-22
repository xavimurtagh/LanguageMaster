from datetime import datetime, timedelta, timezone

import pytest

from app.models import Correction
from app.store import Store


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "test.db"))


def test_profile_roundtrip(store):
    assert store.get_profile("u1", "es") is None
    store.upsert_profile("u1", "es", "A2", "wants to travel to Peru")
    profile = store.get_profile("u1", "es")
    assert profile["level"] == "A2" and "Peru" in profile["summary"]
    store.upsert_profile("u1", "es", "B1")
    profile = store.get_profile("u1", "es")
    assert profile["level"] == "B1" and "Peru" in profile["summary"]


def test_turns_history_and_recent_corrections(store):
    corr = [Correction(original="yo sabo", corrected="yo sé")]
    store.add_turn("u1", "es", "yo sabo", "¡Claro que sé!", corr)
    store.add_turn("u1", "es", "gracias", "De nada.", [])
    turns = store.recent_turns("u1", "es")
    assert [t["user_text"] for t in turns] == ["yo sabo", "gracias"]
    recents = store.recent_corrections("u1", "es")
    assert recents[0].original == "yo sabo"


def test_cards_dedupe_due_and_grading(store):
    assert store.add_card("u1", "es", "saber", None, "to know", "Yo sé.")
    assert not store.add_card("u1", "es", "saber", None, "dup", "dup")

    due = store.due_cards("u1", "es")
    assert len(due) == 1 and due[0]["term"] == "saber"

    new_due = store.grade_card(due[0]["id"], rating=3, user_id="u1")
    assert new_due is not None
    later = datetime.now(timezone.utc) + timedelta(seconds=1)
    assert datetime.fromisoformat(new_due) > later - timedelta(seconds=2)

    assert store.grade_card(99999, rating=3, user_id="u1") is None


def test_cards_scoped_by_user_and_language(store):
    store.add_card("u1", "es", "saber", None, "to know", "")
    store.add_card("u1", "ja", "知る", "しる", "to know", "")
    assert len(store.due_cards("u1", "es")) == 1
    assert len(store.due_cards("u2", "es")) == 0
    assert store.due_cards("u1", "ja")[0]["reading"] == "しる"


def test_a_card_can_only_be_graded_by_its_owner(store):
    store.add_card("u1", "es", "saber", None, "to know", "Yo sé.")
    card_id = store.due_cards("u1", "es")[0]["id"]
    assert store.grade_card(card_id, rating=3, user_id="intruder") is None
    assert store.due_cards("u1", "es")[0]["id"] == card_id  # untouched


def test_practised_days_are_the_learners_local_days(store):
    def lesson(user, lang, at):
        with store._conn() as conn:
            conn.execute(
                "INSERT INTO lessons (user_id, language, item, correct, total, completed_at) VALUES (?,?,?,?,?,?)",
                (user, lang, "es-01/words1", 1, 1, at),
            )

    now = datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc)
    lesson("u1", "es", "2026-12-20T23:30:00+00:00")  # late evening in London, next day in Madrid
    lesson("u1", "es", "2026-12-20T08:00:00+00:00")  # same day twice counts once
    lesson("u1", "es", "2026-12-10T08:00:00+00:00")  # older than a week
    lesson("u1", "ja", "2026-12-19T08:00:00+00:00")  # another course
    lesson("u2", "es", "2026-12-18T08:00:00+00:00")  # another learner
    assert store.practised_days("u1", "es", 0, now=now) == ["2026-12-20"]
    assert store.practised_days("u1", "es", 60, now=now) == ["2026-12-20", "2026-12-21"]
    assert store.practised_days("u3", "es", 0, now=now) == []
