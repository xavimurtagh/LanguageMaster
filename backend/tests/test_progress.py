from datetime import datetime, timedelta, timezone

import pytest

from app.models import Correction
from app.store import Store


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "progress.db"))


def insert_turn(store, created_at, session_id=None, scenario=None, corrections=(), user="u"):
    import json

    with store._conn() as conn:
        conn.execute(
            """INSERT INTO turns (user_id, language, created_at, user_text, reply_text,
                                  corrections_json, session_id, scenario)
               VALUES (?,?,?,?,?,?,?,?)""",
            (user, "es", created_at, "hola", "hola", json.dumps(list(corrections)),
             session_id, scenario),
        )


def test_level_history_logs_only_changes_with_source(store):
    store.upsert_profile("u", "es", "A2")
    store.upsert_profile("u", "es", "A2")  # unchanged: no new entry
    store.upsert_profile("u", "es", "B1", source="suggestion")
    store.complete_onboarding("u", "es", "B1", None)
    history = store.progress("u", "es")["level_history"]
    assert [(h["level"], h["source"]) for h in history] == [
        ("A2", "manual"),
        ("B1", "suggestion"),
        ("B1", "placement"),
    ]


def test_reviews_logged_and_retention(store):
    store.add_card("u", "es", "saber", None, "to know", "")
    store.add_card("u", "es", "comer", None, "to eat", "")
    cards = store.due_cards("u", "es")
    store.grade_card(cards[0]["id"], 1, "u")  # forgot
    store.grade_card(cards[1]["id"], 3, "u")  # recalled
    store.grade_card(cards[1]["id"], 4, "u")
    r = store.progress("u", "es")["retention"]
    assert r == {"reviews": 3, "recalled": 2, "rate": 0.667}


def test_retention_none_without_reviews(store):
    assert store.progress("u", "es")["retention"]["rate"] is None


def test_error_focus_counts_and_recent_examples(store):
    def c(orig, kind):
        return Correction(original=orig, corrected="fix", error_type=kind)

    store.add_turn("u", "es", "a", "b", [c("old1", "conjugation"), c("g1", "gender")])
    store.add_turn("u", "es", "a", "b", [c("old2", "conjugation"), c("misc", "other")])
    store.add_turn("u", "es", "a", "b", [c("new3", "conjugation")])
    focus = store.error_focus("u", "es")
    assert [f["error_type"] for f in focus] == ["conjugation", "gender"]  # 'other' excluded
    assert focus[0]["count"] == 3
    assert [e["original"] for e in focus[0]["examples"]] == ["new3", "old2"]  # newest first


def test_activity_buckets_respect_local_timezone(store):
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    # 23:30 UTC on the 16th is 00:30 on the 17th for a learner at UTC+1.
    insert_turn(store, datetime(2026, 12, 16, 23, 30, tzinfo=timezone.utc).isoformat())
    utc = {a["date"]: a["turns"] for a in store.progress("u", "es", 0, now=now)["activity"]}
    plus1 = {a["date"]: a["turns"] for a in store.progress("u", "es", 60, now=now)["activity"]}
    assert utc["2026-12-16"] == 1 and utc["2026-12-17"] == 0
    assert plus1["2026-12-17"] == 1 and plus1["2026-12-16"] == 0


def test_days_active_and_window(store):
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    for days_ago in (0, 2, 10, 40):  # 40 days ago falls outside the 35-day window
        insert_turn(store, (now - timedelta(days=days_ago)).isoformat())
    p = store.progress("u", "es", now=now)
    assert len(p["activity"]) == 35
    assert p["activity"][-1]["date"] == "2026-12-18"
    assert p["days_active_7"] == 2 and p["days_active_30"] == 3
    assert p["totals"]["turns"] == 4  # totals are all-time


def test_journal_groups_sessions_newest_first(store):
    base = datetime(2026, 12, 18, 9, 0, tzinfo=timezone.utc)
    corr = [{"original": "x", "corrected": "y", "error_type": "gender"}]
    insert_turn(store, base.isoformat(), "s1", None, corr)
    insert_turn(store, (base + timedelta(minutes=1)).isoformat(), "s1", None, corr)
    insert_turn(store, (base + timedelta(hours=2)).isoformat(), "s2", "cafe")
    insert_turn(store, (base - timedelta(days=1)).isoformat(), None)  # legacy: no session
    journal = store.progress("u", "es")["journal"]
    assert [j["session_id"] for j in journal] == ["s2", "s1"]
    assert journal[1]["turns"] == 2 and journal[1]["corrections"] == 2
    assert journal[0]["scenario"] == "cafe"


def test_missions_count_distinct_scenarios(store):
    store.record_mission("u", "es", "cafe")
    store.record_mission("u", "es", "cafe")
    store.record_mission("u", "es", "hotel")
    p = store.progress("u", "es")
    assert p["totals"]["missions"] == 2 and len(p["missions"]) == 3


def test_cards_established_after_graduation(store):
    store.add_card("u", "es", "saber", None, "to know", "")
    card = store.due_cards("u", "es")[0]
    assert store.progress("u", "es")["totals"]["cards_established"] == 0
    store.grade_card(card["id"], 4, "u")  # Easy graduates a new card straight to review
    totals = store.progress("u", "es")["totals"]
    assert totals["cards_established"] == 1 and totals["cards_due"] == 0


def test_practice_terms_prefers_due_cards(store):
    store.add_card("u", "es", "viejo", None, "", "")
    store.add_card("u", "es", "nuevo", None, "", "")
    old = store.due_cards("u", "es")[0]
    store.grade_card(old["id"], 4, "u")  # 'viejo' no longer due
    assert store.practice_terms("u", "es")[0] == "nuevo"


def test_texts_are_scoped_to_their_owner(store):
    text_id = store.add_text("u", "es", "A2", "story", "t", "Título", {"paragraphs": ["Hola."]})
    assert store.get_text(text_id, "u")["content"]["paragraphs"] == ["Hola."]
    assert store.get_text(text_id, "someone-else") is None
    assert store.list_texts("u", "es")[0]["title"] == "Título"


def test_delete_user_erases_everything_but_only_theirs(store):
    for user in ("u", "keep"):
        store.upsert_profile(user, "es", "A2")
        store.add_card(user, "es", "saber", None, "", "")
        store.add_text(user, "es", "A2", "story", None, "T", {"paragraphs": ["x"]})
        store.record_mission(user, "es", "cafe")
        insert_turn(store, datetime.now(timezone.utc).isoformat(), "s", user=user)
    card = store.due_cards("u", "es")[0]
    store.grade_card(card["id"], 3, "u")

    deleted = store.delete_user("u")
    assert deleted["profiles"] == 1 and deleted["reviews"] == 1 and deleted["turns"] == 1
    assert store.get_profile("u", "es") is None
    assert store.progress("u", "es")["totals"]["cards"] == 0
    assert store.get_profile("keep", "es") is not None
    assert store.progress("keep", "es")["totals"]["cards"] == 1


def test_cards_dedupe_ignores_spanish_articles(store):
    assert store.add_card("u", "es", "el vendedor", None, "the seller", "")
    assert not store.add_card("u", "es", "vendedor", None, "seller", "")  # same word
    assert not store.add_card("u", "es", "El  Vendedor", None, "", "")  # case/space
    assert store.add_card("u", "es", "la mesa", None, "the table", "")
    assert store.add_card("u", "ja", "el vendedor", None, "", "")  # other language


def test_term_key_migration_backfills_old_databases(tmp_path):
    import sqlite3

    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.execute(
        """CREATE TABLE cards (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL,
           language TEXT NOT NULL, term TEXT NOT NULL, reading TEXT,
           meaning_en TEXT NOT NULL DEFAULT '', example TEXT NOT NULL DEFAULT '',
           fsrs_json TEXT NOT NULL, due TEXT NOT NULL, created_at TEXT NOT NULL,
           UNIQUE (user_id, language, term))"""
    )
    conn.execute(
        "INSERT INTO cards (user_id, language, term, fsrs_json, due, created_at) "
        "VALUES ('u','es','el gato','{}','2026-01-01','2026-01-01')"
    )
    conn.commit()
    conn.close()
    upgraded = Store(path)
    assert not upgraded.add_card("u", "es", "gato", None, "", "")


def test_focus_examples_are_not_repeated(store):
    same = Correction(original="yo sabo", corrected="yo sé", error_type="conjugation")
    for _ in range(3):
        store.add_turn("u", "es", "a", "b", [same])
    focus = store.error_focus("u", "es")
    assert focus[0]["count"] == 3 and len(focus[0]["examples"]) == 1
