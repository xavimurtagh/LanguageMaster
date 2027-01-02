"""The Sounds page (app/course/sounds.py): hidden until it is in the course, and a sound for all it asks to hear."""

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.course import content, exercises
from app.main import app
from app.pronunciation.es_g2p import word_phones, words

VARIANTS = ["es-419", "es-ES"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "sounds.db"))
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


@pytest.fixture
def only_sounds(monkeypatch):
    """As LM_SOUNDS=true starts the app."""
    content.try_drafts(False)
    monkeypatch.setattr(content.settings, "sounds", True)
    yield
    monkeypatch.undo()
    content.try_drafts(False)


def cards(client, lang="es"):
    r = client.get(f"/api/sounds?lang={lang}")
    assert r.status_code == 200
    return r.json()["sounds"]


def test_nobody_sees_it_before_it_is_switched_on(client):
    assert cards(client) == [] == cards(client, "ja")
    assert client.get("/api/sounds?lang=xx").status_code == 400


def test_switched_on_it_shows_rr_and_no_other_draft(client, only_sounds):
    assert [c["id"] for c in cards(client)] == ["es-n-rr"] and cards(client, "ja") == []
    assert not content.packs("es") and max(u.order for u in content.units("es")) == 22
    for lang in ("es", "ja"):  # there once it is published, and not before
        assert bool(content.phrasebook(lang)) == (content.CONTENT_DIR / lang / "phrasebook.toml").exists()


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_word_can_be_heard_for_free(client, only_sounds, variant):
    client.put("/api/profile/variant", json={"lang": "es", "variant": variant})
    card = cards(client)[0]
    either = [w["text"] for p in card["pairs"] for w in p]
    asked = {card["line"], *either, *(f.replace("{}", w) for f in card["frames"] for w in either),
             *(w["text"] for s in card["steps"] for w in s["words"])}
    assert len(asked) > 25 and asked <= exercises.course_texts("es")
    r = client.get("/api/audio", params={"lang": "es", "text": card["line"], "variant": card["accent"], "fast": True})
    assert r.status_code == 200 and "max-age" in r.headers["cache-control"]


@pytest.mark.parametrize("variant", VARIANTS)
def test_the_steps_hold_the_sound_they_are_for(only_sounds, variant):
    card = next(c for c in content.sounds("es", variant) if c.steps)
    assert all(f.count("{}") == 1 for f in card.frames)
    assert all("rr" in p.a and "rr" not in p.b for p in card.pairs)  # the page plays the sound itself as the first of a pair
    for n, step in enumerate(card.steps):
        for text, _ in step.words:
            sounds = [p for w in words(text) for p in word_phones(w)]
            assert ("r" in sounds) == (n >= 3) and ("ɾ" in sounds or n >= 3), (step.title, text)
