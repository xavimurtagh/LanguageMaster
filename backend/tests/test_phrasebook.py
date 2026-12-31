"""The phrasebook (app/course/phrasebook.py): hidden until it is in the course, then free, in the
learner's own Spanish, with a sound for every line."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.course import content, exercises, phrasebook
from app.main import app
from tests.conftest import stranger

LATAM, SPAIN = "es-419", "es-ES"
VERSIONS = [("es", LATAM), ("es", SPAIN), ("ja", None)]
PICS = Path(__file__).resolve().parents[2] / "frontend" / "public" / "pics"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "book.db"))
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


@pytest.fixture
def drafts():
    content.try_drafts()
    yield
    content.try_drafts(False)


def book(client, lang="es"):
    r = client.get(f"/api/phrasebook?lang={lang}")
    assert r.status_code == 200
    return r.json()


def lines(b):
    return [p for s in b["sections"] for p in s["phrases"]]


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_nobody_sees_it_before_it_is_in_the_course(client, lang):
    live = (content.CONTENT_DIR / lang / "phrasebook.toml").exists()
    b = book(client, lang)
    assert bool(b["sections"]) == bool(b["numbers"]) == live
    assert client.get(f"/api/learn/course?lang={lang}").json()["phrasebook"] is live


def test_only_courses_we_have(client):
    assert client.get("/api/phrasebook?lang=xx").status_code == 400


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_everyone_gets_all_of_it(client, drafts, monkeypatch, lang):
    """A guest on the first day too, with the paywall up: it is the free part of the app."""
    monkeypatch.setattr(main_module.settings, "paywall", True)
    b = book(client, lang)
    assert len(b["sections"]) >= 12 and len(lines(b)) > 140 and len(b["numbers"]) > 20
    assert client.get(f"/api/learn/course?lang={lang}").json()["phrasebook"] is True
    assert not any(p["kept"] for p in lines(b))


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_sections_have_an_address_and_two_drawings(drafts, lang, variant):
    sections = content.phrasebook(lang, variant)
    assert len({s.id for s in sections} - {"numbers", "yours"}) == len(sections)  # those two are the page's own
    for s in sections:
        assert len(set(s.pics)) == 2 and all((PICS / f"{p}.svg").is_file() for p in s.pics), s.id


def test_each_spanish_has_its_own_book(client, drafts):
    def said():
        return {p["line"]["text"] for p in lines(book(client))}

    here = said()
    client.put("/api/profile/variant", json={"lang": "es", "variant": SPAIN})
    there = said()
    assert here - there and there - here and book(client)["variant"] == SPAIN


def test_japanese_can_be_read_by_someone_who_cannot_read_it(client, drafts):
    b = book(client, "ja")
    assert all(s["title"]["roma"] for s in b["sections"]) and all(n["line"]["roma"] for n in b["numbers"])
    texts = [x["line"] for p in lines(b) for x in (p, *p["hear"])]
    texts += [w for p in lines(b) for w in p["note"] or () if "text" in w]
    assert len(texts) > 300
    for t in texts:
        assert re.search("[a-z]", t["roma"]), t
        assert not re.search("[一-鿿]", t["text"]) or any(s["furi"] for s in t["ruby"]), t


def test_notes_say_which_words_are_foreign():
    assert phrasebook.note("es", "Also *el menú*.") == [
        {"t": "Also "}, {"text": "el menú", "lang": "es", "roma": None}, {"t": "."}]
    pieces = phrasebook.note("ja", "On the door: 男 is men. Quick: *助けて!* Call **119**.")
    assert [x.get("t") or x["text"] for x in pieces] == [
        "On the door: ", "男", " is men. Quick: ", "助けて!", " Call 119."]
    assert phrasebook.note("es", "Show the box.") == [{"t": "Show the box."}]


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_no_note_shows_its_marks(drafts, lang, variant):
    for p in (p for s in phrasebook._book(lang, variant) for p in s["phrases"]):
        whole = "".join(x.get("t") or x["text"] for x in p["note"] or ())
        assert "*" not in whole and "  " not in whole, whole


def test_a_line_kept_in_the_cards_is_marked(client, drafts):
    first = lines(book(client))[3]
    r = client.post("/api/cards", json={"lang": "es", "term": first["line"]["text"], "meaning_en": first["en"]})
    assert r.json()["added"]
    kept = [p["line"]["text"] for p in lines(book(client)) if p["kept"]]
    assert kept == [first["line"]["text"]]
    assert first["line"]["text"] in {c["term"] for c in client.get("/api/review/due?lang=es").json()["cards"]}
    with stranger(client):
        assert not any(p["kept"] for p in lines(book(client)))


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_every_line_can_be_heard_for_free(client, drafts, lang, variant):
    ours = exercises.course_texts(lang)
    said = list(phrasebook.sounds(lang, variant))
    phrases = [p for s in content.phrasebook(lang, variant) for p in s.phrases]
    assert len(said) == 2 * (sum(1 + len(p.hear) for p in phrases) + len(content.book_numbers(lang)))
    assert all(text in ours and len(text) <= 200 for _cfg, text, _speed in said)
    p = next(p for p in lines(book(client, lang)) if p["hear"])
    for text, how in ((p["line"]["text"], {}), (p["line"]["text"], {"slow": True}), (p["hear"][0]["line"]["text"], {"fast": True})):
        r = client.get("/api/audio", params={"lang": lang, "text": text, "voice": "m", **how})
        assert r.status_code == 200 and "max-age" in r.headers["cache-control"]
