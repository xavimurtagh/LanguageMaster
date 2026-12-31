"""Phrase cards (docs/PHRASES.md): the content, how a few arrive each day, and how they come back."""

import re

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.course import content, deck, exercises, phrases
from app.main import app
from app.store import term_key
from tests.conftest import uid

LATAM, SPAIN = "es-419", "es-ES"
VERSIONS = [("es", LATAM), ("es", SPAIN), ("ja", None)]


def _cards(lang, variant):
    return list(content.phrase_cards(lang, variant).values())


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "phrases.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def _learn(client, unit="es-01"):
    client.post("/api/learn/complete", json={"item": f"{unit}/words1", "correct": 1, "total": 1}).raise_for_status()


def _new(client, **more):
    return client.get("/api/phrases/new", params={"lang": "es", **more}).json()


def _due(client, lang="es"):
    return client.get(f"/api/review/due?lang={lang}&limit=100").json()["cards"]


# -- the content -----------------------------------------------------------------------


@pytest.mark.parametrize(("lang", "variant"), VERSIONS)
def test_there_are_phrases_for_every_unit(lang, variant):
    assert {s.after for s in content.phrase_sets(lang, variant)} == {u.order for u in content.units(lang)}
    assert len(_cards(lang, variant)) >= 190


@pytest.mark.parametrize(("lang", "variant"), VERSIONS)
def test_every_phrase_is_whole_and_unlike_the_others(lang, variant):
    cards = _cards(lang, variant)
    assert len({c.id for c in cards}) == len(cards)
    assert len({term_key(c.text, lang) for c in cards}) == len(cards)  # two would share one card in the deck
    for c in cards:
        assert c.text[-1] in ("。", "？", "！", "…") if lang == "ja" else c.text[-1] in ".?!", c.text
        assert c.en and c.cue.rstrip("\"").endswith((".", "?", "!", "…")), c.id
        assert c.text not in c.cue and all(e for _, e in c.words) and all(t and e for t, e in c.swaps), c.id
        if lang == "es":
            for text in (c.text, *(t for t, _ in c.swaps)):
                assert text.count("¿") == text.count("?") and text.count("¡") == text.count("!"), text


def test_the_two_spanishes_keep_the_same_cards():
    here, there = content.phrase_cards("es", LATAM), content.phrase_cards("es", SPAIN)
    assert list(here) == list(there)
    texts: dict[str, str] = {}
    for cards in (here, there):  # someone who changes country never finds two phrases in one card
        for c in cards.values():
            assert texts.setdefault(term_key(c.text, "es"), c.id) == c.id


def test_japanese_phrases_use_only_kanji_taught_by_then():
    for s in content.phrase_sets("ja"):
        known = {k.char for u in content.units("ja") if u.order <= s.after for k in u.kanji}
        for p in s.phrases:
            for text in (p.text, *(t for t, _ in p.swaps), *re.findall(r"\*([^*]+)\*", p.note)):
                assert not set(re.findall(r"[一-鿿]", text)) - known, (p.id, text)


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_every_picture_can_be_drawn(lang):
    pics = content.CONTENT_DIR.parents[3] / "frontend" / "public" / "pics"
    for c in _cards(lang, None):
        assert exercises.voice_of(c.picture.who[0])
        for name in c.picture.shows:
            assert (pics / f"{name}.svg").is_file(), f"{c.id}: no drawing called {name} (scripts/phrase_pics.py)"


def test_phrase_audio_is_made_once():
    texts = exercises.course_texts("es")
    assert {"Hola, ¿qué tal?", "¿Qué tal el viaje?", "¡Que aproveche!"} <= texts


# -- a few a day -----------------------------------------------------------------------


def test_phrases_open_with_the_first_lesson_of_their_unit(client):
    assert _new(client) == {"phrases": [], "waiting": 0}
    _learn(client)
    new = _new(client)
    assert [p["id"] for p in new["phrases"]] == [f"es-f01-0{n}" for n in range(1, 6)] and new["waiting"] == 5
    first = new["phrases"][0]
    assert first["line"]["text"] == "Hola, ¿qué tal?" and first["picture"]["speaker"] == "Ana" and first["voice"] == "f"
    assert [w["en"] for w in first["words"]] == ["hello", "what", "such"]


def test_a_day_has_only_so_many_unless_asked(client):
    _learn(client)
    for p in _new(client)["phrases"][:2]:
        assert client.post("/api/phrases/keep", json={"lang": "es", "id": p["id"]}).json() == {"ok": True}
    assert len(_new(client)["phrases"]) == 3  # a set left halfway goes on where it was
    for p in _new(client)["phrases"]:
        client.post("/api/phrases/keep", json={"lang": "es", "id": p["id"]})
    assert _new(client) == {"phrases": [], "waiting": 5}
    assert client.get("/api/review/today?lang=es").json()["new"] == 0
    assert [p["id"] for p in _new(client, more="true")["phrases"]] == [f"es-f01-{n:02}" for n in range(6, 11)]
    with app.state.store._conn() as conn:  # the next morning
        conn.execute("UPDATE cards SET phrase_at='2020-01-01T10:00:00+00:00' WHERE user_id=?", (uid(client),))
    assert len(_new(client)["phrases"]) == phrases.NEW_A_DAY


def test_only_open_phrases_can_be_kept(client):
    _learn(client)
    for body in ({"lang": "es", "id": "es-f02-01"}, {"lang": "es", "id": "nope"}, {"lang": "ja", "id": "es-f01-01"}):
        assert client.post("/api/phrases/keep", json=body).status_code == 404
    assert client.get("/api/phrases/new?lang=xx").status_code == 400


def test_a_learner_who_knew_the_unit_gets_its_phrases_too(client):
    client.put("/api/learn/known", json={"lang": "es", "known": ["es-01", "es-02"]}).raise_for_status()
    assert _new(client)["waiting"] == 15


def test_locked_units_keep_their_phrases(client, monkeypatch):
    _learn(client)
    monkeypatch.setattr("app.billing.Access.locked", lambda self, unit_id, lang: True)
    assert _new(client)["phrases"] == []


# -- and back again --------------------------------------------------------------------


def test_a_kept_phrase_is_read_then_heard_then_said(client):
    _learn(client)
    client.post("/api/phrases/keep", json={"lang": "es", "id": "es-f01-01"})
    ways = []
    for _ in range(6):
        with app.state.store._conn() as conn:
            conn.execute("UPDATE cards SET due='2020-01-01T10:00:00+00:00' WHERE user_id=?", (uid(client),))
        card = next(c for c in _due(client) if c["phrase"])
        ways.append(card["stage"])
        client.post("/api/review/grade", json={"card_id": card["id"], "rating": 3})
    assert ways == [deck.READ, deck.HEAR, deck.SAY, deck.SAY, deck.SAY, deck.SAY]


def test_words_come_back_as_before(client):
    _learn(client)
    cards = _due(client)
    assert cards and all(c["phrase"] is None and c["stage"] == deck.READ for c in cards)


def test_a_line_already_in_the_deck_becomes_the_phrase(client):
    _learn(client)
    client.post("/api/cards", json={"lang": "es", "term": "Hola, ¿qué tal?", "meaning_en": "Hi"}).raise_for_status()
    before = len(_due(client))
    client.post("/api/phrases/keep", json={"lang": "es", "id": "es-f01-01"})
    cards = _due(client)
    assert len(cards) == before and sum(c["phrase"] is not None for c in cards) == 1
    assert "es-f01-01" not in [p["id"] for p in _new(client)["phrases"]]


def test_a_phrase_follows_the_country_and_outlives_the_course(client, monkeypatch):
    monkeypatch.setattr("app.billing.Access.locked", lambda self, unit_id, lang: False)
    client.put("/api/learn/known", json={"lang": "es", "known": [f"es-{n:02}" for n in range(1, 14)]}).raise_for_status()
    client.post("/api/phrases/keep", json={"lang": "es", "id": "es-f13-01"}).raise_for_status()
    said = lambda: next(c["phrase"]["line"]["text"] for c in _due(client) if c["phrase"])
    assert said() == "¿Qué pasó?"
    app.state.store.set_variant(uid(client), "es", SPAIN)
    assert said() == "¿Qué ha pasado?"
    monkeypatch.setattr(content, "phrase_cards", lambda lang, variant=None: {})
    assert [c["phrase"] for c in _due(client) if c["term"] == "¿Qué pasó?"] == [None]


def test_the_home_page_knows_what_the_cards_hold(client):
    assert client.get("/api/review/today?lang=es").json() == {"due": 0, "new": 0, "peek": None}
    _learn(client)
    today = client.get("/api/review/today?lang=es").json()
    assert today["due"] == len(_due(client)) > 0 and today["new"] == 5 and today["peek"]["shows"]
