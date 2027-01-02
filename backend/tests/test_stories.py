"""Picture stories, the sound of every answer, and the learner's voice."""

import re

import pytest
from fastapi.testclient import TestClient

from app.course import content, exercises, kana
from app.course.answers import ja_romaji
from app.languages import language_config
from app.main import KAI_LATER, app, settings
from app.providers.tts_piper import phoneme_ids, sentences
from app.tutor.ja_grammar import find_errors
from tests.test_course import COURSES, _es_words, _kanji_known_by, _KANJI_RE

STORIES = [s for lang, v in COURSES for s in content.stories(lang, v)]


def _sid(s):
    return f"{s.id}@{s.variant}" if s.variant else s.id


def _said(s):
    return [p.text for p in s.panels] + [t for t in (s.turn.text, exercises.own_words(s.turn.reply), s.turn.after) if t]


def test_both_courses_have_stories():
    assert {s.id for s in STORIES} == {*(f"es-s{n}" for n in range(1, 12)), *(f"ja-s{n}" for n in (*range(1, 11), *range(35, 42)))}


@pytest.mark.parametrize("s", [s for s in STORIES if s.lang == "es"], ids=_sid)
def test_spanish_stories_only_use_words_met_or_explained(s):
    known = {x for u in content.units("es", s.variant) if u.order <= s.after for w in u.words
             for t in (w.term, w.example) for x in _es_words(t)}
    known |= {x for p in s.panels for n in p.who for x in _es_words(n)}
    for p in s.panels:
        known |= {x for t, _ in p.glossed for x in _es_words(t)}
        assert _es_words(p.text) <= known, (s.id, p.text, _es_words(p.text) - known)
    for t in (s.turn.text, s.turn.reply, s.turn.after or ""):
        assert _es_words(t) <= known, (s.id, t, _es_words(t) - known)


@pytest.mark.parametrize("s", [s for s in STORIES if s.lang == "ja"], ids=_sid)
def test_japanese_stories_can_be_read(s):
    unit = content.story_unit(s)
    known = kana.known_before(unit.after_kana)
    texts = _said(s) + [t for q in s.questions for t in (q.text, *q.options)] + [s.title]
    for text in texts:
        assert not set(_KANJI_RE.findall(text)) - _kanji_known_by(unit), text
        chars = re.sub(r"[\s、。？！…「」\u3400-\u9fff]", "", text)
        assert kana.readable_with(chars, known), text
        assert not find_errors(text) and ja_romaji(text), text


@pytest.mark.parametrize("s", STORIES, ids=_sid)
def test_a_story_is_shown_heard_then_asked_about(s):
    items = exercises.story_items(s)
    kinds = [i["kind"] for i in items]
    assert kinds == ["info"] * len(s.panels) + ["choose"] * len(s.questions) + ["speak"]
    for q, item in zip(s.questions, items[len(s.panels):]):
        assert len(set(q.options)) == len(q.options)
        assert item["choices"][item["answer"]]["text"] == q.options[0]


def _played(item) -> list[str]:
    """What the player says aloud for an item, by itself or on a tap (see LessonPlayer)."""
    out = [(item.get(k) or {}).get("audio") for k in ("prompt", "cue")]
    out += [(item.get(k) or {}).get("text") for k in ("after", "full")]
    if item["kind"] == "choose":
        right = item["choices"][item["answer"]]
        if not item.get("full") and right["lang"] != "en":
            out.append(right["text"])
        elif not item.get("full") and item["prompt"]["lang"] != "en":
            out.append(item["prompt"].get("audio") or item["prompt"]["text"])
    if item["kind"] == "tiles":
        out += [t for t in item["tiles"] if (item["lang"], t) not in {("ja", "は"), ("ja", "へ")}]
    if item["kind"] == "type":
        out += item["accepted"][:1]
    # "〜じん" is said "じん", and a kanji alone isn't said: it has several readings.
    return [t.replace("〜", "") for t in out if t and not (len(t) == 1 and _KANJI_RE.match(t))]


@pytest.mark.parametrize("lang, v", COURSES)
def test_everything_said_aloud_is_course_audio(lang, v):
    """So it is made once and free for learners, however often it plays."""
    texts = exercises.course_texts(lang)
    lessons = [exercises.unit_lesson(u, l) for u in content.units(lang, v) for l in exercises.LESSON_IDS]
    lessons += [exercises.story_items(s) for s in content.stories(lang, v)]
    if lang == "ja":
        lessons += [exercises.kana_lesson(k) for k in kana.SET_IDS]
    missing = {t for items in lessons for i in items for t in _played(i)} - texts
    assert not missing, sorted(missing)[:20]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "t.db"))
    monkeypatch.setattr(settings, "audio_cache_dir", str(tmp_path / "audio"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def test_reading_a_story(client):
    shelf = client.get("/api/learn/stories?lang=es").json()["stories"]
    assert [(s["id"], s["done"], s["locked"]) for s in shelf][0] == ("es-s1", False, False)
    story = client.get("/api/learn/story/es-s1").json()
    assert story["item"] == "story/es-s1" and story["items"][0]["info"]["picture"]["who"] == ["Ana", "Pedro"]
    done = client.post("/api/learn/complete", json={"item": story["item"], "correct": 3, "total": 3}).json()
    assert done["ok"] and done["place"]["total"] == 1
    assert client.get("/api/learn/stories?lang=es").json()["stories"][0]["done"]
    for bad in ("es-s99", "xx-s1", "nope"):
        assert client.get(f"/api/learn/story/{bad}").status_code == 404
        assert client.post("/api/learn/complete", json={"item": f"story/{bad}", "correct": 1, "total": 1}).status_code == 404


def test_a_story_after_a_locked_unit_is_locked(client, monkeypatch):
    monkeypatch.setattr("app.billing.FREE_UNITS", 2)
    shelf = client.get("/api/learn/stories?lang=es").json()["stories"]
    assert {s["id"] for s in shelf if not s["locked"]} == {"es-s1"}
    for s in shelf:
        assert client.get(f"/api/learn/story/{s['id']}").status_code == (402 if s["locked"] else 200)


def test_a_line_kept_from_a_story_comes_back_with_its_picture(client):
    line = "Buenas noches, Ana."
    client.post("/api/cards", json={"lang": "es", "term": line, "meaning_en": "Good night, Ana.", "example": ""})
    client.post("/api/cards", json={"lang": "es", "term": "gato", "meaning_en": "cat", "example": ""})
    cards = {c["term"]: c["picture"] for c in client.get("/api/review/due?lang=es").json()["cards"]}
    assert cards[line]["speaker"] == "Pedro" and cards[line]["voice"] == "m2" and cards["gato"] is None


def test_kai_comes_later_unless_switched_on(client, monkeypatch):
    monkeypatch.setattr(settings, "kai", False)
    assert client.get("/api/kai").json() == {"available": False, "later": True}
    r = client.post("/api/reading/story", json={"lang": "es", "level": "A1", "topic": "music"})
    assert (r.status_code, r.json()["detail"]) == (503, KAI_LATER)


# -- voices ------------------------------------------------------------------


def test_each_voice_is_kept_apart_and_spain_has_its_own(client):
    assert language_config("es", "es-419").tts_voice == "ef_dora"
    assert language_config("es", "es-ES").tts_voice == "piper:M"
    assert language_config("es", "es-ES", "f").tts_voice == "piper:F"
    assert language_config("ja", None, "m").tts_voice == "jm_kumo"
    from app.course.sound import cache_path

    paths = {cache_path(language_config("es", v, g), "hola", 0.8) for v in ("es-419", "es-ES") for g in ("f", "m")}
    assert len(paths) == 4
    assert client.get("/api/audio?lang=es&text=hola&voice=m").status_code == 200
    assert client.get("/api/audio?lang=es&text=hola&voice=x").status_code == 422


def _speakers():
    for lang in ("es", "ja"):
        for u in content.units(lang):
            yield [l.speaker for l in u.dialogue]
            for s in u.scenes:
                yield [l.speaker for l in s.lines]
                yield [t.speaker for t in s.exchange]
        for s in content.stories(lang):
            yield [p.speaker for p in s.panels] + [s.turn.speaker]


def test_everyone_has_a_voice_and_nobody_shares_it_in_a_conversation():
    for people in _speakers():
        who = {p: exercises.voice_of(p) for p in people}
        assert len(set(who.values())) == len(who), who


def test_a_line_is_always_read_by_the_one_who_says_it():
    """The learner's own voice reads what they should say, never Ana's lines."""
    for lang, variant in (("es", "es-ES"), ("es", "es-419"), ("ja", None)):
        for u in content.units(lang, variant):
            lines = {l.text: exercises.voice_of(l.speaker) for s in u.scenes for l in s.lines}
            lines |= {l.text: exercises.voice_of(l.speaker) for l in u.dialogue}
            for lesson in exercises.LESSON_IDS:
                for item in exercises.unit_lesson(u, lesson):
                    if item.get("cue"):
                        assert "voice" not in item["prompt"] and "by" not in item["prompt"]
                        continue
                    for t in (item.get("prompt"), item.get("full"), *item.get("choices", [])):
                        said = t and (t.get("audio") or (t["lang"] == lang and t["text"]))
                        if said in lines:
                            assert t["voice"] == lines[said], (item["id"], said)
                        elif said:
                            assert t["by"] in ("f", "f2", "f3", "m", "m2", "m3")


def test_both_a_woman_and_a_man_teach_the_words():
    by = {t["prompt"].get("by") for t in exercises.unit_lesson(content.units("es")[6], "words1") if t.get("prompt")}
    assert {"f", "m"} <= by


def test_the_wrong_voice_is_never_kept(client, monkeypatch, tmp_path):
    from app.config import settings

    monkeypatch.setattr(settings, "audio_cache_dir", str(tmp_path / "a"))
    tts = client.app.state.providers[2]
    monkeypatch.setattr(type(tts), "stands_in", lambda self, cfg: True, raising=False)
    r = client.get("/api/audio?lang=es&text=hola&voice=f")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store" and not (tmp_path / "a").exists()
    monkeypatch.setattr(type(tts), "stands_in", lambda self, cfg: False, raising=False)
    assert client.get("/api/audio?lang=es&text=hola&voice=f").status_code == 200 and (tmp_path / "a").exists()


def test_sentences_for_the_spain_voice():
    assert sentences("Me llamo Ana. ¿Cómo te llamas?") == ["Me llamo Ana.", "Cómo te llamas?"]
    assert sentences("—Gracias. —De nada.") == ["Gracias.", "De nada."]
    assert sentences("¿?") == [] and sentences("la cuenta") == ["la cuenta"]


def test_phonemes_are_read_as_the_model_was_taught():
    table = {"^": [1], "_": [0], "$": [2], "a": [14], "ɪ": [74], "aɪ": [161], "n": [26]}
    assert phoneme_ids("naɪ?", table) == [1, 0, 26, 0, 161, 0, 2]


def test_every_content_file_is_installed_with_the_app():
    import tomllib
    from pathlib import Path

    root = Path(content.__file__).parent
    pyproject = tomllib.loads((root.parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    globs = pyproject["tool"]["setuptools"]["package-data"]["app.course"]
    shipped = {p for g in globs for p in root.glob(g)}
    assert set((root / "content").rglob("*.toml")) == shipped
