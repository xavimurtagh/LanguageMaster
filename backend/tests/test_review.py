"""Review as part of the course: new cards every day from the units a learner has done, each asked
with less help as it is known better."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.course import content, deck, exercises
from app.main import app
from app.store import ENOUGH, FSRS_STATE_REVIEW
from tests.conftest import stranger, uid

AGAIN, HARD, GOOD = 1, 2, 3
UNITS = ("es-02", "es-03")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "review.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


@pytest.fixture
def drafts():
    content.try_drafts()
    yield
    content.try_drafts(False)


def finish(client, unit_id):
    """Every lesson of a unit, without the words its lessons bring: only what Review gives is left."""
    for lesson, _ in exercises.lessons(content.unit(unit_id)):
        r = client.post("/api/learn/complete", json={"item": f"{unit_id}/{lesson}", "correct": 5, "total": 5})
        assert r.status_code == 200, r.text


def due(client, lang="es", limit=100):
    return client.get("/api/review/due", params={"lang": lang, "limit": limit}).json()


def grade(client, card, rating=GOOD):
    assert client.post("/api/review/grade", json={"card_id": card["id"], "rating": rating}).json()["ok"]


def clear(client, lang="es"):
    for card in due(client, lang)["cards"]:
        grade(client, card)


def start(client):
    """Two units done and their words reviewed; now comes the first day that is all Review's."""
    for unit_id in UNITS:
        finish(client, unit_id)
    clear(client)
    a_day_passes(client)


def sql(client, what, *args):
    with app.state.store._conn() as conn:
        return conn.execute(what, args).fetchall()


def a_day_passes(client):
    sql(client, "UPDATE cards SET given_at=? WHERE user_id=? AND given_at IS NOT NULL",
        (datetime.now(timezone.utc) - timedelta(hours=20)).isoformat(), uid(client))


def of(*unit_ids):
    """The sentences these units taught."""
    units = [content.unit(u) for u in unit_ids]
    return {p.text for u in units for p in u.phrases} | {t for u in units for g in u.grammar for t, _ in g.examples}


# -- what the course gives -----------------------------------------------------------


def test_nothing_to_review_before_a_unit_is_done(client):
    assert due(client) == {"cards": [], "again": [], "total": 0}
    first = exercises.lessons(content.unit("es-01"))[0][0]
    client.post("/api/learn/complete", json={"item": f"es-01/{first}", "correct": 5, "total": 5})
    words = {w.term for w in content.unit("es-01").words}
    assert {c["term"] for c in due(client)["cards"]} <= words  # its words, and no sentences yet


def test_a_finished_unit_comes_back_as_sentences_a_few_a_day(client):
    for unit_id in UNITS:
        finish(client, unit_id)
    words = {w.term for u in UNITS for w in content.unit(u).words}
    assert {c["term"] for c in due(client)["cards"]} <= words  # new cards too: enough for today
    clear(client)
    today = due(client)["cards"]
    assert len(today) == deck.PACES[deck.PACE] and {c["term"] for c in today} <= of(*UNITS)
    assert all(c["stage"] == deck.READ and c["about"]["kind"] == "sentence" for c in today)
    assert not any(c["first"] for c in today)  # a lesson taught them
    clear(client)
    assert due(client)["cards"] == []  # not another lot the same day
    a_day_passes(client)
    tomorrow = {c["term"] for c in due(client)["cards"]}
    assert tomorrow and not tomorrow & {c["term"] for c in today}


def test_cards_left_unseen_make_room_for_fewer_new_ones(client):
    start(client)
    today = due(client)["cards"]
    for card in today[:3]:
        grade(client, card)
    a_day_passes(client)
    left = {c["term"] for c in today[3:]}
    tomorrow = {c["term"] for c in due(client)["cards"]}
    assert left < tomorrow and len(tomorrow) == len(today)  # 3 more, not 8


def test_no_new_cards_while_many_old_ones_wait(client):
    start(client)
    store, user = app.state.store, uid(client)
    for n in range(ENOUGH):
        store.add_card(user, "es", f"palabra {n}", None, "a word", "")
    assert not [c for c in due(client)["cards"] if c["about"]]


def test_a_unit_known_before_goes_straight_to_saying_it(client):
    app.state.store.set_known_items(uid(client), "es", {"es-01", "es-02"})
    cards = due(client)["cards"]
    assert {c["stage"] for c in cards} == {deck.SAY}
    assert {c["term"] for c in cards} <= of("es-02")  # the latest first
    grade(client, cards[0], AGAIN)
    clear(client)
    back = next(c for c in due(client)["again"] if c["id"] == cards[0]["id"])
    assert back["stage"] == deck.HEAR


def test_units_of_plus_give_no_cards_without_it(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paywall", True)
    app.state.store.set_known_items(uid(client), "es", {f"es-{n:02}" for n in range(1, 9)})
    free = of(*(f"es-{n:02}" for n in range(1, 6)))
    for _ in range(3):
        cards = due(client)["cards"]
        assert cards and {c["term"] for c in cards} <= free
        clear(client)
        a_day_passes(client)


# -- one card, asked with less and less help --------------------------------------------


def test_the_help_goes_away():
    assert [deck.stage(n, GOOD) for n in range(4)] == [deck.READ, deck.HEAR, deck.SAY, deck.SAY]
    assert deck.stage(0, None) == deck.READ == deck.stage(0, AGAIN)
    assert deck.stage(3, AGAIN) == deck.HEAR and deck.stage(1, AGAIN) == deck.READ
    assert deck.stage(1, HARD) == deck.HEAR


def test_the_day_ends_with_the_new_ones_once_more_by_ear(client):
    start(client)
    first = due(client)["cards"]
    clear(client)
    state = due(client)
    assert state["cards"] == [] and state["total"] == 0
    again = state["again"]
    assert {c["term"] for c in first} <= {c["term"] for c in again} and {c["stage"] for c in again} == {deck.HEAR}
    for card in again:
        grade(client, card)
    assert due(client) == {"cards": [], "again": [], "total": 0}  # learned for today: days from now on


def test_the_same_card_twice_is_still_one_schedule(client):
    """However a card is asked, it has one date (FSRS)."""
    start(client)
    card = due(client)["cards"][0]
    grade(client, card)
    grade(client, card)
    row = sql(client, "SELECT count(*) AS n, max(json_extract(fsrs_json, '$.state')) AS state FROM cards WHERE term=?",
              card["term"])[0]
    assert row["n"] == 1 and row["state"] == FSRS_STATE_REVIEW


def test_own_anki_cards_are_asked_as_they_were_made(client):
    store, user = app.state.store, uid(client)
    card = {"term": "Me llamo Ana.", "reading": None, "meaning_en": "I'm called Ana.", "example": "", "state": None,
            "image": None, "sound": None}
    store.add_deck(user, "es", "Mine", [card])
    mine = due(client)["cards"][0]
    grade(client, mine)
    assert mine["stage"] == deck.READ and mine["about"] is None
    assert due(client)["again"] == []  # Anki's cards keep to their own time
    finish(client, "es-01")
    given = {r["term"] for r in sql(client, "SELECT term FROM cards WHERE given_at IS NOT NULL")}
    assert "Me llamo Ana." not in given  # and the course doesn't give it twice


# -- the answer shows how the sentence is built ------------------------------------------


def test_an_answer_shows_its_pattern_with_sentences_they_know(client, drafts):
    for n in (1, 2, 3):
        finish(client, f"es-{n:02}")
    seen = []
    for _ in range(12):
        for card in due(client, limit=1)["cards"] * 20:  # one at a time: each answer knows the last
            card = next(iter(due(client, limit=1)["cards"]), None)
            if card:
                seen.append(card)
                grade(client, card)
        a_day_passes(client)
    met = []
    for card in seen:
        about, family = card["about"], deck.details("es")[card["term"]].family
        if about["pattern"]:
            same = [t for t in reversed(met) if t != card["term"] and deck.details("es")[t].family == family]
            assert [a["t"] for a in about["pattern"]["alike"]] == same[:3]
        if about["kind"] == "sentence":
            assert "".join(p["t"] for p in about["pieces"]) == card["term"]
        met.append(card["term"])
    assert any(c["about"]["pattern"]["alike"] for c in seen if c["about"]["pattern"])  # so the check above says something
    framed = [c for c in seen if any(p.get("mark") for p in c["about"]["pieces"])]
    assert framed and any(c["about"]["new"] for c in seen) and any(c["first"] for c in seen)


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_every_card_of_the_course_can_be_heard_for_free(lang):
    texts = exercises.course_texts(lang)
    items = deck.items(lang)
    assert len(items) > 100
    assert not [i.term for i in items if i.term not in texts or not i.meaning]


@pytest.mark.parametrize("variant", ["es-419", "es-ES"])
def test_the_whole_deck(variant, drafts):
    items = deck.items("es", variant)
    assert len({i.term for i in items}) == len(items) > 2400
    assert [i.after for i in items] == sorted(i.after for i in items)
    assert not {i.term for i in items} - set(deck.details("es"))
    # Words and sentences take turns: never a day of words alone.
    words = [i.kind == "word" for i in items if i.after <= 30]
    assert max(sum(words[n:n + 8]) for n in range(len(words))) < 8


# -- the learner decides how much ----------------------------------------------------------


def test_pace_and_a_few_more(client):
    start(client)
    standing = client.get("/api/review/standing?lang=es").json()
    assert standing["pace"] == "steady" and standing["paces"] == {"calm": 5, "steady": 8, "fast": 12}
    assert client.put("/api/review/pace", json={"lang": "es", "pace": "calm"}).json() == {"pace": "calm"}
    assert client.put("/api/review/pace", json={"lang": "es", "pace": "all"}).status_code == 422
    assert len(due(client)["cards"]) == 5
    clear(client)
    left = client.get("/api/review/standing?lang=es").json()
    assert left["pace"] == "calm" and left["waiting"] == standing["waiting"] - 5
    assert client.post("/api/review/more", json={"lang": "es"}).json() == {"added": min(5, left["waiting"])}
    assert len(due(client)["cards"]) == min(5, left["waiting"])
    with stranger(client):
        assert client.post("/api/review/more", json={"lang": "es"}).json() == {"added": 0}
        assert client.get("/api/review/standing?lang=es").json()["pace"] == "steady"


def test_standing_counts_what_they_can_do(client):
    start(client)
    new = len(due(client)["cards"])
    before = client.get("/api/review/standing?lang=es").json()
    assert before["understand"] == before["say"] == 0  # read once is not known yet
    clear(client)
    for card in due(client)["again"]:
        grade(client, card)
    by_ear = client.get("/api/review/standing?lang=es").json()
    assert by_ear["understand"] >= new and by_ear["say"] == 0
    sql(client, "UPDATE cards SET due=?", datetime.now(timezone.utc).isoformat())
    cards = due(client)["cards"]
    assert {c["stage"] for c in cards if not c["first"]} == {deck.SAY}
    grade(client, cards[0])
    grade(client, cards[1], AGAIN)
    said = client.get("/api/review/standing?lang=es").json()
    assert said["say"] == 1 and said["understand"] == by_ear["understand"] - 1


def test_whole_sentences_are_not_words_to_write_a_story_with(client):
    start(client)
    due(client)
    terms = app.state.store.practice_terms(uid(client), "es", limit=50)
    assert terms and not set(terms) & of(*UNITS)
