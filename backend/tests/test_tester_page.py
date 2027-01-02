"""The page that starts and times testers (docs/PHONE_TEST.md, docs/METHOD_TEST.md)."""

import re
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import auth, main as main_module
from app.course import api as learn, content, exercises, review
from app.store import Store

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import tester_page  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = FastAPI()
    app.state.store = Store(str(tmp_path / "t.db"))
    app.include_router(learn.router)
    app.include_router(review.router)
    tester_page.add_to(app)
    with TestClient(app, base_url="http://localhost", follow_redirects=False) as c:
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
    assert not [r for r in main_module.app.router.routes if getattr(r, "path", "").startswith(("/test", "/go"))]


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


def test_a_tester_is_taught_like_a_beginner(client):
    """They are put past the first units without knowing them: guessing was a waste of their time."""
    for person, part in (("A", "5"), ("B", "6")):
        _start(client, person, part)
        items = client.get(f"/api/learn/lesson/es-0{part}/words1").json()["items"]
        assert items and not any(i.get("guess") for i in items)


def test_rehearsing_starts_anew_each_time(client):
    _start(client, tester_page.TRY_OUT, "5")
    _finish(client, "es-05", ["words1"])
    assert _start(client, tester_page.TRY_OUT, "5").endswith("lesson=words1")


def test_nobody_is_sent_from_their_unit_to_the_cards(client):
    for person, part in ((tester_page.TRY_OUT, "5"), ("B", "6")):
        _start(client, person, part)
        _finish(client, f"es-0{part}", ["words1"])
        assert client.get("/api/review/today?lang=es").json() == {"due": 0, "new": 0, "peek": None}
    _start(client, "C", "then")  # anyone else still gets theirs
    assert client.get("/api/review/today?lang=es").json()["new"] > 0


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


PUBLIC = "https://some-words.trycloudflare.com"


@pytest.mark.parametrize("asks", [
    {"host": "some-words.trycloudflare.com"},
    {"host": "localhost", "cf-connecting-ip": "203.0.113.5"},
    {"host": "127.0.0.1:8000", "x-forwarded-for": "203.0.113.5"},
    {"host": "192.168.1.20:8000"},
])
def test_only_this_laptop_sees_the_page(client, asks):
    assert client.get("/test/?variant=es-ES", headers=asks).status_code == 404
    assert client.get("/test", headers=asks).status_code == 404
    assert client.post("/test/start/A/5?variant=es-ES", headers=asks).status_code == 404
    assert client.get("/test/?variant=es-ES", headers={"host": "127.0.0.1:8000"}).status_code == 200


def _links(client):
    page = client.get("/test/?variant=es-ES").text
    return re.findall(r'aria-label="Link for ([\w-]+), Unit (\d)" value="([^"]+)"', page)


def test_a_link_opens_one_part_for_one_person(client):
    assert _links(client) == []  # nothing to send while phones can't reach the app
    client.app.state.public_url = PUBLIC
    links = _links(client)
    assert [(p, u) for p, u, _ in links] == [(p, u) for p in tester_page.PEOPLE for u in "56"]
    assert len({link for *_, link in links}) == 12 and _links(client) == links  # sent once, good for later
    phone = {"host": "some-words.trycloudflare.com", "cf-connecting-ip": "203.0.113.5"}
    path = links[3][2].removeprefix(PUBLIC)  # A, unit 6
    for _ in range(3):  # a chat app fetches it for its preview: nobody's clock starts
        assert "Start" in client.get(path, headers=phone).text
    assert "of 5 lessons" not in client.get("/test/?variant=es-ES").text
    r = client.post(path, headers=phone)
    assert r.status_code == 303 and r.headers["location"] == "/es/learn/?unit=es-06&lesson=words1"
    _finish(client, "es-06", ["words1"])
    assert client.post(path, headers=phone).headers["location"].endswith("lesson=words2")  # opened again: carries on
    assert client.get("/test/?variant=es-ES").text.count("1 of 5 lessons") == 1
    assert client.get("/go/guess", headers=phone).status_code == client.post("/go/guess", headers=phone).status_code == 404
