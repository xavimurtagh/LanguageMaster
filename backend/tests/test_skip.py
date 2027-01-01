"""Skipping a lesson or a unit, and where "next" goes from there."""

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "goals.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def course(client, lang="es"):
    return client.get(f"/api/learn/course?lang={lang}").json()


def skip(client, id, lesson=None, on=True, lang="es"):
    return client.put("/api/learn/skip", json={"lang": lang, "id": id, "lesson": lesson, "on": on})


def do(client, item):
    assert client.post("/api/learn/complete", json={"item": item, "correct": 1, "total": 1}).status_code == 200


def nxt(client, lang="es"):
    rec = course(client, lang)["recommended"]
    return f"{rec['id']}/{rec['lesson']}" if rec["type"] == "unit" else rec["id"]


def test_a_lesson_is_passed_over_and_can_be_brought_back(client):
    assert nxt(client) == "es-01/words1"
    assert skip(client, "es-01", "words1").status_code == 200
    assert nxt(client) == "es-01/words2"
    unit = course(client)["path"][0]
    assert unit["lessons"][0]["skipped"] and not unit["skipped"] and unit["done"] == 0 and unit["stamped_at"] is None
    skip(client, "es-01", "words1", on=False)
    assert nxt(client) == "es-01/words1" and not course(client)["path"][0]["lessons"][0]["skipped"]


def test_a_house_is_passed_over_without_being_finished(client):
    do(client, "es-01/words1")
    skip(client, "es-01")
    unit = course(client)["path"][0]
    assert unit["skipped"] and unit["done"] == 1 and not unit["lessons"][0]["skipped"] and unit["stamped_at"] is None
    assert nxt(client).startswith("es-02/")
    skip(client, "es-01", on=False)
    assert nxt(client) == "es-01/words2"


def test_doing_a_skipped_lesson_counts(client):
    skip(client, "es-01")
    do(client, "es-01/words1")
    assert course(client)["path"][0]["lessons"][0] == {
        "id": "words1", "title": "Say your name", "done": True, "best": 1.0, "skipped": False}


def test_a_kana_set_can_be_skipped(client):
    assert nxt(client, "ja") == "h1"
    skip(client, "h1", lang="ja")
    assert nxt(client, "ja") == "h2" and course(client, "ja")["path"][0]["skipped"]


@pytest.mark.parametrize("id, lesson", [("es-99", None), ("es-01", "nothing"), ("ja-01", None)])
def test_only_what_is_there_can_be_skipped(client, id, lesson):
    assert skip(client, id, lesson).status_code == 400


def test_who_jumped_ahead_goes_on_from_there_and_not_from_the_start(client):
    do(client, "es-03/words1")
    assert nxt(client) == "es-03/words2"


def test_what_was_left_behind_comes_before_the_paywall(client):
    last = course(client)["path"][4]["lessons"][-1]["id"]
    do(client, f"es-05/{last}")
    rec = course(client)["recommended"]
    assert rec["id"] == "es-01" and not rec["locked"]


def test_choosing_where_to_start_again_counts_more_than_the_last_lesson(client):
    do(client, "es-03/words1")
    skip(client, "es-01")
    client.put("/api/learn/known", json={"lang": "es", "known": []})
    assert nxt(client) == "es-01/words1"
