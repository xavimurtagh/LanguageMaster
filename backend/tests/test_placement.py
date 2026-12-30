"""The placement test: fair questions, a sensible starting point, and a result that
moves the learner in the course without pretending they finished anything."""

import random
import re

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app import billing
from app.course import answers, content, exercises, kana, placement
from app.main import app

COURSES = [("es", "es-ES"), ("es", "es-419"), ("ja", None)]
KATAKANA = re.compile(r"[ァ-ヺ]")


def take(lang, variant, seed, background, answer):
    """Runs a whole test; `answer(item)` says whether the learner gets it right."""
    given, items = [], []
    while True:
        s = placement.step(lang, variant, seed, background, given)
        assert s.asked == len(given)
        if s.item is None:
            return s, items
        assert s.asked < s.most
        items.append(s.item)
        given.append(answer(s.item))


def units_known(step):
    return [k for k in step.known if "-" in k]


@pytest.mark.parametrize("lang,variant", COURSES)
def test_knowing_everything_or_nothing(lang, variant):
    every_unit = [u.id for u in content.units(lang, variant)]
    for seed in range(5):
        best, items = take(lang, variant, seed, "chat", lambda i: True)
        assert units_known(best) == every_unit
        assert len(items) <= (12 if lang == "es" else 17)
        for background in placement.BACKGROUNDS:
            worst, items = take(lang, variant, seed, background, lambda i: False)
            assert worst.known == []
            assert len(items) <= 12


@pytest.mark.parametrize("lang,variant", COURSES)
def test_every_question_is_fair(lang, variant):
    speakable = exercises.course_texts(lang)
    for seed in range(40):
        rng = random.Random(seed)
        _, items = take(lang, variant, seed, rng.choice(placement.BACKGROUNDS), lambda i: rng.random() < 0.6)
        asked = [str((i["prompt"], i.get("choices") and sorted(str(c) for c in i["choices"]))) for i in items]
        assert len(set(asked)) == len(asked), "the same question twice"
        assert len({i["id"] for i in items}) == len(items)
        for i in items:
            if i["kind"] == "choose":
                texts = [c["text"] for c in i["choices"]]
                assert len(set(texts)) == len(texts) >= 2 and 0 <= i["answer"] < len(texts)
            elif i["kind"] == "tiles":
                assert not set(i["answer"]) - set(i["tiles"])
            else:
                assert not any(a.lower() in i["prompt"]["text"].lower() for a in i["accepted"]) or i["skill"] == "reading"
                assert answers.check(lang, i["accepted"][0], i["accepted"], None, None, None)["verdict"] == "correct"
            for t in (i["prompt"].get("audio"), (i.get("full") or {}).get("text")):
                assert t is None or t in speakable


def test_the_same_answers_lead_to_the_same_question():
    given = [True, False, True]
    a = placement.step("es", "es-ES", 7, "some", given)
    assert a == placement.step("es", "es-ES", 7, "some", given)
    assert a.item != placement.step("es", "es-ES", 8, "some", given).item


@pytest.mark.parametrize("lang,variant", COURSES)
def test_it_finds_where_a_learner_stands(lang, variant, monkeypatch):
    """Learners who know the first `t` units, but slip and guess like people do."""
    at = {}
    build = placement._question

    def spy(ctx, unit, kind, source):
        at.update(unit=unit.order - 1, odds=placement._odds(kind, source))
        return build(ctx, unit, kind, source)

    monkeypatch.setattr(placement, "_question", spy)
    count = len(content.units(lang, variant))
    for t, background in ((0, "some"), (3, "some"), (8, "chat"), (count - 2, "chat")):
        rng = random.Random(t)

        def answer(item, t=t, rng=rng):
            if item["skill"] == "reading":
                return True
            guess, slip = at["odds"]
            return rng.random() < (1 - slip if at["unit"] < t else guess)

        off = [len(units_known(take(lang, variant, seed, background, answer)[0])) - t for seed in range(40)]
        assert sum(abs(d) <= 2 for d in off) >= 34, (t, off)
        assert sum(d > 2 for d in off) <= 4, (t, off)  # too far on is the worse mistake


def test_japanese_reads_kana_before_anything_else():
    reading = lambda i: i["skill"] == "reading"  # noqa: E731
    none, items = take("ja", None, 1, "chat", lambda i: False)
    assert none.known == [] and len(items) == 2 and all(map(reading, items))
    assert all(i["kind"] == "type" and i["prompt"]["roma"] is None for i in items)

    # The plain rows, but neither voiced sounds nor small letters: start at those.
    plain = {k for s in placement.KANA_STAGES[0].sets for k, _ in kana.set_by_id(s)[3]}
    some, items = take("ja", None, 1, "chat", lambda i: set(i["prompt"]["text"]) <= plain)
    assert some.known == [f"h{n}" for n in range(1, 10)] and all(map(reading, items))


def test_japanese_without_katakana_is_not_asked_any():
    for seed in range(10):
        s, items = take("ja", None, seed, "chat", lambda i: not (i["skill"] == "reading" and KATAKANA.search(i["prompt"]["text"])))
        units = [i for i in items if i["skill"] != "reading"]
        assert units and "ja-01" in s.known and "h11" in s.known and "k1" not in s.known
        for i in units:
            shown = [i["prompt"].get("text"), i["prompt"].get("audio"), (i.get("full") or {}).get("text")]
            shown += i["answer"] if i["kind"] == "tiles" else i.get("accepted", [])
            shown += [c["text"] for c in i.get("choices", []) if c["lang"] == "ja"]
            assert not KATAKANA.search(" ".join(filter(None, shown))), i


def test_level_is_that_of_the_first_unit_not_known():
    es = [u.id for u in content.units("es")]
    assert placement.level_of("es", []) == "A1"
    assert placement.level_of("es", es[:10]) == "A2"
    assert placement.level_of("es", es) == "B1"


# -- in the app --------------------------------------------------------------


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "place.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def course(client, lang="es"):
    return client.get(f"/api/learn/course?lang={lang}").json()


def test_the_test_changes_nothing_until_accepted(client):
    body = {"lang": "es", "seed": 3, "background": "chat", "answers": []}
    while True:
        r = client.post("/api/learn/placement", json=body).json()
        if r["item"] is None:
            break
        assert r["known"] is None
        body["answers"].append(True)
    assert len(r["known"]) == len(content.units("es"))
    assert course(client)["recommended"]["id"] == "es-01"
    assert client.post("/api/learn/placement", json={**body, "background": "expert"}).status_code == 422
    assert client.post("/api/learn/placement", json={**body, "lang": "xx"}).status_code == 400


def test_known_units_are_passed_over_not_finished(client):
    client.put("/api/learn/known", json={"lang": "es", "known": ["es-01", "es-02"]})
    c = course(client)
    first = c["path"][0]
    assert c["recommended"]["id"] == "es-03"
    assert first["known"] and first["done"] == 0 and first["stamped_at"] is None and not first["locked"]
    assert c["practised"] == []  # being tested isn't a day of practice
    assert client.get("/api/learn/lesson/es-01/words1").status_code == 200
    ready = {s["unit"]["id"]: s["unit"]["finished"] for s in client.get("/api/learn/stories?lang=es").json()["stories"]}
    assert all(done == (unit in ("es-01", "es-02")) for unit, done in ready.items())

    # The last placement counts; the other course is untouched.
    client.put("/api/learn/known", json={"lang": "es", "known": []})
    assert course(client)["recommended"]["id"] == "es-01"
    client.put("/api/learn/known", json={"lang": "ja", "known": ["h1"]})
    assert course(client, "ja")["recommended"]["id"] == "h2"
    assert course(client)["recommended"]["id"] == "es-01"


def test_only_real_places_can_be_known(client):
    assert client.put("/api/learn/known", json={"lang": "es", "known": ["ja-01"]}).status_code == 400
    assert client.put("/api/learn/known", json={"lang": "es", "known": ["es-99"]}).status_code == 400


def test_everything_known_leaves_nothing_to_recommend(client):
    known = [n["id"] for n in course(client)["path"]]
    assert client.put("/api/learn/known", json={"lang": "es", "known": known}).json()["level"] == "B1"
    assert course(client)["recommended"] is None


def test_known_units_past_the_free_ones_stay_in_plus(client, monkeypatch):
    monkeypatch.setattr(billing, "plan", lambda *a: "free")
    client.put("/api/learn/known", json={"lang": "es", "known": [f"es-{n:02}" for n in range(1, 9)]})
    path = {n["id"]: n for n in course(client)["path"]}
    assert not path["es-05"]["locked"] and path["es-08"]["locked"] and path["es-10"]["locked"]


# -- one unit free for those placed past the free ones --------------------------


@pytest.fixture
def free(client, monkeypatch):
    monkeypatch.setattr(billing, "plan", lambda *a: "free")
    return client


def place(client, first, lang="es"):
    """Placed at unit number `first`."""
    ids = [n["id"] for n in course(client, lang)["path"]]
    client.put("/api/learn/known", json={"lang": lang, "known": ids[: ids.index(f"{lang}-{first:02}")]})


def finish(client, item):
    return client.post("/api/learn/complete", json={"item": item, "correct": 1, "total": 1}).status_code


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_the_unit_you_are_placed_at_is_free(free, lang):
    place(free, 8, lang)
    c = course(free, lang)
    assert c["recommended"]["id"] == f"{lang}-08" and not c["recommended"]["locked"]
    assert c["gift"] == {"unit": f"{lang}-08", "used": False}
    assert free.get(f"/api/learn/lesson/{lang}-08/words1").status_code == 200
    assert free.get(f"/api/learn/lesson/{lang}-09/words1").status_code == 402
    assert free.get(f"/api/learn/lesson/{lang}-07/words1").status_code == 402
    assert free.get("/api/billing/offer", params={"lang": lang}).json()["gift_unit"] == 8
    assert course(free, "ja" if lang == "es" else "es")["gift"] is None


def test_the_free_unit_moves_until_it_is_used(free):
    place(free, 8)
    place(free, 7)  # "start one unit earlier"
    assert course(free)["gift"] == {"unit": "es-07", "used": False}
    assert finish(free, "es-08/words1") == 402
    assert finish(free, "es-07/words1") == 200
    place(free, 12)
    c = course(free)
    assert c["gift"] == {"unit": "es-07", "used": True}
    assert [n["id"] for n in c["path"] if not n["locked"]] == [f"es-{n:02}" for n in (1, 2, 3, 4, 5, 7)]
    assert finish(free, "es-12/words1") == 402
    # Choosing the Spanish of Spain keeps it, and it keeps the choice.
    free.put("/api/profile/variant", json={"lang": "es", "variant": "es-ES"})
    assert course(free)["gift"]["used"] and course(free)["variant"] == "es-ES"


def test_after_the_free_unit_comes_plus(free):
    place(free, 8)
    for lesson in exercises.LESSON_IDS:
        assert finish(free, f"es-08/{lesson}") == 200
    rec = course(free)["recommended"]
    assert rec["id"] == "es-09" and rec["locked"]


def test_no_gift_without_a_placement_past_the_free_units(free):
    for n in range(1, 6):
        for lesson in exercises.LESSON_IDS:
            finish(free, f"es-{n:02}/{lesson}")
    assert course(free)["gift"] is None and course(free)["recommended"]["locked"]
    place(free, 5)
    assert course(free)["gift"] is None
    free.put("/api/learn/known", json={"lang": "es", "known": [n["id"] for n in course(free)["path"]]})
    assert course(free)["gift"] is None


def test_plus_does_not_use_up_the_gift(client, monkeypatch):
    monkeypatch.setattr(billing, "plan", lambda *a: "plus")
    place(client, 8)
    assert course(client)["gift"] is None  # everything is open: nothing to give
    finish(client, "es-08/words1")
    monkeypatch.setattr(billing, "plan", lambda *a: "free")  # it ran out
    assert course(client)["gift"] == {"unit": "es-08", "used": False}
