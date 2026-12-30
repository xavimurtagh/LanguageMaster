"""Goals: everyone takes the same units; the goal picks the side trips around them."""

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app import billing
from app.course import content, goals
from app.main import app
from app.tutor import onboarding

WITH_UNITS = [g for g in goals.GOALS if g != "fun"]


@pytest.mark.parametrize("lang", ["es", "ja"])
@pytest.mark.parametrize("goal", WITH_UNITS)
def test_every_goal_has_something_behind_it(lang, goal):
    ids = goals.unit_ids(lang, goal)
    assert 4 <= len(ids) <= 5 and ids == sorted(set(ids))
    assert set(ids) <= {u.id for u in content.units(lang)}
    assert set(ids) & billing.free_unit_ids(lang), "something to start with before Plus"
    trips = [s for s in content.stories(lang) if s.goal == goal]
    assert trips and any(s.after <= billing.FREE_UNITS for s in trips), "a side trip in the free units"
    assert any(s.after > billing.FREE_UNITS for s in trips), "and one further on"


def test_kai_can_name_every_goal():
    assert set(onboarding.GOALS) == set(goals.GOALS)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "goals.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def course(client, lang="es"):
    return client.get(f"/api/learn/course?lang={lang}").json()


def test_choosing_a_goal(client):
    before = course(client)
    assert before["goal"] is None
    chosen = client.put("/api/learn/goal", json={"lang": "es", "goal": "travel"}).json()
    after = course(client)
    assert after["goal"] == chosen and chosen["id"] == "travel"
    assert [s["id"] for s in chosen["stories"]] == ["es-s4", "es-s8"] and "es-05" in chosen["units"]
    assert [s["locked"] for s in chosen["stories"]] == [False, True]
    assert after["path"] == before["path"] and after["recommended"] == before["recommended"]
    assert course(client, "ja")["goal"] is None
    shelf = client.get("/api/learn/stories?lang=es").json()
    assert shelf["goal"] == "travel" and {s["goal"] for s in shelf["stories"]} == {None, *WITH_UNITS}

    # It can change, and other settings stay.
    client.put("/api/profile/variant", json={"lang": "es", "variant": "es-ES"})
    client.put("/api/learn/goal", json={"lang": "es", "goal": "fun"})
    after = course(client)
    assert after["goal"] == {"id": "fun", "units": [], "stories": []} and after["variant"] == "es-ES"


def test_only_real_goals(client):
    assert client.put("/api/learn/goal", json={"lang": "es", "goal": "exam"}).status_code == 422
    assert client.put("/api/learn/goal", json={"lang": "xx", "goal": "work"}).status_code == 400
