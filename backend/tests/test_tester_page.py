"""The page that starts and times testers (docs/METHOD_TEST.md)."""

import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import auth, main as main_module
from app.course import api as learn, content, exercises
from app.store import Store

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import tester_page  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = FastAPI()
    app.state.store = Store(str(tmp_path / "t.db"))
    app.include_router(learn.router)
    tester_page.add_to(app)
    with TestClient(app, follow_redirects=False) as c:
        yield c


def _start(client, person, part):
    r = client.post(f"/test/start/{person}/{part}?variant=es-ES")
    assert r.status_code == 303 and r.headers["clear-site-data"] == '"storage"'
    return r.headers["location"]


def _finish(client, unit, lessons=exercises.LESSON_IDS):
    for lesson in lessons:
        r = client.post("/api/learn/complete", json={"item": f"{unit}/{lesson}", "correct": 1, "total": 1})
        assert r.status_code == 200


def test_the_real_app_never_has_it():
    assert not [r for r in main_module.app.router.routes if getattr(r, "path", "").startswith("/test")]


@pytest.mark.parametrize("part", ["5", "6"])
def test_a_tester_stays_in_their_unit(client, part):
    assert _start(client, "A", part) == f"/es/learn/?unit=es-0{part}&lesson=words1"
    unit = f"es-0{part}"
    for done, lesson in enumerate(exercises.LESSON_IDS):
        course = client.get("/api/learn/course?lang=es").json()
        assert (course["recommended"]["id"], course["recommended"]["lesson"]) == (unit, lesson)
        assert course["recommended"]["locked"] is False and course["variant"] == "es-ES"
        assert client.get(f"/api/learn/lesson/{unit}/{lesson}").status_code == 200
        _finish(client, unit, [lesson])
        assert f"{done + 1} of 5 lessons" in client.get("/test/?variant=es-ES").text


def test_people_dont_share_an_account_but_a_second_click_carries_on(client):
    _start(client, "A", "5")
    first = client.cookies[auth.COOKIE]
    _finish(client, "es-05", ["words1"])
    _start(client, "B", "5")
    assert client.cookies[auth.COOKIE] != first
    assert client.get("/api/learn/course?lang=es").json()["path"][4]["done"] == 0
    assert _start(client, "A", "5").endswith("lesson=words2")
    assert client.get("/api/learn/course?lang=es").json()["path"][4]["done"] == 1


def test_rehearsing_starts_anew_each_time(client):
    _start(client, tester_page.TRY_OUT, "5")
    _finish(client, "es-05", ["words1"])
    assert _start(client, tester_page.TRY_OUT, "5").endswith("lesson=words1")


def test_then_and_now_opens_without_a_made_up_number(client):
    assert _start(client, "C", "then") == "/es/learn/?then=es-01"
    assert client.get("/api/learn/then/es-01").json()["then"]["helped"] is None
    client.post("/api/learn/complete", json={"item": "then/es-01", "correct": 3, "total": 3, "helped": 4})
    assert "4 lines explained" in client.get("/test/?variant=es-ES").text


def test_the_order_is_split(client):
    assert sorted(tester_page.FIRST.values()) == ["5", "5", "5", "6", "6"]
    page = client.get("/test/").text
    assert client.get("/test").text == page
    assert "Which Spanish?" in page and "Spain" in page
    assert client.post("/test/start/Z/5?variant=es-ES").status_code == 404
    assert client.post("/test/start/A/5?variant=xx").status_code == 404
    assert {"es-05", "es-06"} <= {u.id for u in content.units("es")}
