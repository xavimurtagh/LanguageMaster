"""Listen: what a learner has met, as one sound without its text."""

import io
import json
import math
import wave
from array import array

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.course import content, exercises, sound, talks
from app.languages import language_config, variants
from app.main import app
from app.providers.mock import MockTTS, make_beep_wav
from tests.conftest import stranger, uid

LESSONS = ["words1", "words2", "grammar", "phrases", "dialogue"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "listen.db"))
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    monkeypatch.setattr(sound, "_mp3_there", lambda: False)  # the same with and without the voices installed
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


@pytest.fixture
def drafts():
    content.try_drafts()
    yield
    content.try_drafts(False)


def do(client, *items):
    for item in items:
        assert client.post("/api/learn/complete", json={"item": item, "correct": 1, "total": 1}).status_code == 200


def finish(client, unit):
    do(client, *(f"{unit}/{l}" for l in LESSONS))


def a_round(client, lang="es"):
    r = client.get("/api/listen", params={"lang": lang})
    assert r.status_code == 200, r.text
    return r.json()


def ids(client, lang="es"):
    return [t["id"] for t in a_round(client, lang)["talks"]]


def make(client, talk, lang="es"):
    r = client.get("/api/listen/track", params={"lang": lang, "talk": talk})
    assert r.status_code == 200, r.text
    return r.json()


def whole(client, talks_, lang="es", **headers):
    return client.get("/api/listen/sound", params={"lang": lang, "of": ",".join(talks_)}, headers=headers)


def home(client):
    return client.get("/api/learn/course?lang=es").json()


# -- what can be heard -----------------------------------------------------------------


def test_only_what_they_have_met(client):
    assert ids(client) == [] and home(client)["listen"] is None
    do(client, "es-01/words1")
    assert ids(client) == ["es-01/words1"] and home(client)["listen"] is None  # eight seconds: not worth a card
    finish(client, "es-01")
    assert ids(client) == [f"es-01/{l}" for l in LESSONS] and home(client)["listen"] == 1
    do(client, "es-02/words1")
    assert "es-02/dialogue" not in ids(client)  # its conversation comes in the last lesson
    do(client, "es-02/dialogue", "story/es-s1")
    assert ids(client)[-2:] == ["story/es-s1", "es-02/dialogue"]
    with stranger(client):
        assert ids(client) == []


def test_units_known_before_coming_count_but_their_stories_are_still_new(client):
    client.put("/api/learn/known", json={"lang": "es", "known": ["es-01", "es-02"]})
    assert ids(client) == [f"es-01/{l}" for l in LESSONS] + ["es-02/dialogue"]


def test_not_what_they_can_no_longer_open(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paywall", False)
    finish(client, "es-05")
    finish(client, "es-06")
    assert "es-06/dialogue" in ids(client)
    monkeypatch.setattr(main_module.settings, "paywall", True)
    assert ids(client) == ["es-05/words1", "es-05/words2", "es-05/grammar"]
    assert client.get("/api/listen/track?lang=es&talk=es-06/dialogue").status_code == 404
    assert whole(client, ["es-06/dialogue"]).status_code == 404


def test_a_packs_talk_comes_once_all_its_words_were_reviewed(client, drafts):
    pack = next(p for p in content.packs("es") if p.listen)
    for u in content.units("es"):
        if u.order <= pack.after:
            finish(client, u.id)
    name, store = f"pack/{pack.id}", app.state.store
    assert name not in [t.id for t in mine(client)]
    for w in pack.words:
        store.add_card(uid(client), "es", w.term, None, w.meaning, w.example)
    assert name not in [t.id for t in mine(client)]  # there, but not yet seen
    for card in store.due_cards(uid(client), "es", limit=1000):
        if card["term"] in {w.term for w in pack.words}:
            client.post("/api/review/grade", json={"card_id": card["id"], "rating": 3})
    assert name in [t.id for t in mine(client)]
    assert all(l.text in exercises.course_texts("es") for l in pack.listen)


def mine(client, lang="es"):
    from app.billing import Access

    return talks.open_to(app.state.store, uid(client), lang, variants(lang)[0].code if variants(lang) else None, Access())


@pytest.mark.parametrize("with_drafts", [False, True])
def test_every_talk_of_the_course_can_be_played(with_drafts):
    content.try_drafts(with_drafts)
    try:
        for lang in ("es", "ja"):
            texts = exercises.course_texts(lang)
            for v in [v.code for v in variants(lang)] or [None]:
                every = talks.all_talks(lang, v)
                assert len({t.id for t in every}) == len(every) > 10
                for t in every:
                    assert t.voices and len(t.pictures) == len(t.lines), t.id
                    for line, picture in zip(t.lines, t.pictures):
                        assert line.text in texts, f"{t.id}: {line.text}"  # kept, so it is made once
                        assert picture["speaker"] == line.speaker in picture["who"], t.id
                        assert 1 <= len(picture["who"]) <= 2, t.id
    finally:
        content.try_drafts(False)


def test_two_people_keep_their_side_of_the_picture():
    for t in talks.all_talks("es", "es-419"):
        if t.kind != "story":
            pairs = [p["who"] for p in t.pictures]
            assert not any(a == b[::-1] and a != b for a in pairs for b in pairs), t.id


# -- the round -------------------------------------------------------------------------


def test_a_round_is_a_few_minutes_and_an_episode_stays_whole():
    every = list(talks.all_talks("es", "es-419"))
    heard: dict = {}
    for n in range(8):
        now = talks.next_round(every, heard)
        assert 0.75 * talks.ROUND <= sum(t.seconds for t in now) <= 1.2 * talks.ROUND
        assert now == sorted(now, key=every.index)
        for unit in {t.unit.id for t in now if t.kind == "scene"}:
            assert [t for t in now if t.kind == "scene" and t.unit.id == unit] == \
                   [t for t in every if t.kind == "scene" and t.unit.id == unit]
        heard |= {t.id: {"last": f"2026-01-{n + 1:02}"} for t in now}
    assert set(heard) == {t.id for t in every}  # nothing is left out for good


def test_first_what_was_never_heard_here_then_what_is_longest_ago():
    every = list(talks.all_talks("es", "es-419"))
    first = talks.next_round(every, {})
    assert every[-1] in first  # the newest
    heard = {t.id: {"last": "2026-01-01"} for t in first}
    second = talks.next_round(every, heard)
    assert not any(t in first for t in second)
    heard |= {t.id: {"last": "2026-01-02"} for t in every if t not in first}
    assert talks.next_round(every, heard) == first


def test_natural_speed_first_from_unit_five(client):
    finish(client, "es-01")
    assert a_round(client)["natural"] is False
    do(client, "es-05/words1")
    assert a_round(client)["natural"] is True


def test_japanese_too(client):
    do(client, "ja-01/dialogue")
    [talk] = a_round(client, "ja")["talks"]
    assert talk["kind"] == "talk" and all(l["en"] and l["roma"] for l in talk["lines"])
    assert whole(client, [talk["id"]], "ja").status_code == 409
    make(client, talk["id"], "ja")
    assert whole(client, [talk["id"]], "ja").status_code == 200


# -- the sound -------------------------------------------------------------------------


def seconds_of(data, mp3=False):
    if mp3:
        import av

        with av.open(io.BytesIO(data)) as f:
            return sum(frame.samples / frame.sample_rate for frame in f.decode(audio=0))
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes() / w.getframerate()


@pytest.mark.parametrize("mp3", [False, True])
def test_the_talks_become_one_file(client, monkeypatch, mp3):
    if mp3:
        pytest.importorskip("av")
        monkeypatch.setattr(sound, "_mp3_there", lambda: True)
    finish(client, "es-01")
    names = ids(client)
    assert all(t["sound"] is None for t in a_round(client)["talks"])
    assert whole(client, names).status_code == 409  # not made yet
    tracks = [make(client, n) for n in names]
    now = a_round(client)["talks"]
    assert [t["sound"] for t in now] == tracks
    assert all(len(t["sound"]["starts"]) == len(t["lines"]) for t in now)
    r = whole(client, names)
    assert r.status_code == 200 and r.headers["content-type"] == ("audio/mpeg" if mp3 else "audio/wav")
    assert seconds_of(r.content, mp3) == pytest.approx(sum(t["seconds"] for t in tracks), abs=0.05)


def test_made_once_for_everyone(client, monkeypatch):
    said = []
    speak = MockTTS.synthesize

    async def counted(self, text, lang, speed):
        said.append((text, speed))
        return await speak(self, text, lang, speed)

    monkeypatch.setattr(MockTTS, "synthesize", counted)
    do(client, "es-02/dialogue")
    track = make(client, "es-02/dialogue")
    lines = [l.text for l in content.unit("es-02").dialogue]
    assert said == [(t, 1.0) for t in lines]
    assert make(client, "es-02/dialogue") == track
    with stranger(client):
        do(client, "es-02/dialogue")
        assert a_round(client)["talks"][0]["sound"] == track
    assert len(said) == len(lines)


def test_spain_hears_spain(client):
    do(client, "es-02/dialogue")
    here = make(client, "es-02/dialogue")
    client.put("/api/profile/variant", json={"lang": "es", "variant": "es-ES"})
    assert a_round(client)["talks"][0]["sound"] is None
    assert make(client, "es-02/dialogue")["key"] != here["key"]


def test_a_stand_in_voice_is_replaced_when_the_right_one_arrives(tmp_path, monkeypatch):
    import asyncio

    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path))
    lines = [(language_config("es", "es-ES", "f"), "Hola."), (language_config("es", "es-ES", "m"), "Buenas.")]
    tts = MockTTS()
    tts.stands_in = lambda _cfg: True
    wrong = asyncio.run(sound.track(tts, lines))
    assert sound.made(tts, lines) == wrong
    del tts.stands_in
    assert sound.made(tts, lines) is None


@pytest.mark.parametrize("asked,status,first,last", [
    ("bytes=0-1", 206, 0, 1), ("bytes=100-", 206, 100, None), ("bytes=-10", 206, -10, None),
    ("bytes=5-999999999", 206, 5, None), ("bytes=999999999-", 416, 0, 0), ("bytes=9-3", 416, 0, 0),
    ("bytes=-", 200, 0, None), ("bytes=0-1,5-6", 200, 0, None), ("lines=1-2", 200, 0, None),
])
def test_sound_comes_in_parts_for_phones(client, asked, status, first, last):
    """iPhones ask for the first two bytes and then for the rest, of every sound."""
    do(client, "es-02/dialogue")
    make(client, "es-02/dialogue")
    for url in ("/api/listen/sound?lang=es&of=es-02/dialogue", "/api/audio?lang=es&text=hola", "/api/audio?lang=es&text=xyz"):
        all_of_it = client.get(url)
        assert all_of_it.status_code == 200 and all_of_it.headers["accept-ranges"] == "bytes"
        size = len(all_of_it.content)
        r = client.get(url, headers={"Range": asked})
        assert r.status_code == status, url
        if status == 416:
            assert r.headers["content-range"] == f"bytes */{size}"
            continue
        want = all_of_it.content[first:None if last is None else last + 1]
        assert r.content == want and int(r.headers["content-length"]) == len(want)
        if status == 206:
            start = first if first >= 0 else size + first
            assert r.headers["content-range"] == f"bytes {start}-{start + len(want) - 1}/{size}"


def tone(seconds, loud, rate=24000):
    return sound._wav(array("h", (int(32767 * loud * math.sin(i * 0.1)) for i in range(int(seconds * rate)))), rate)


def test_lines_are_equally_loud_and_begin_where_it_says():
    samples, rate, starts = sound.lay_out([tone(1, 0.05), tone(0.5, 0.9)])

    def loud(a, b):
        part = samples[int(a * rate):int(b * rate)]
        return math.sqrt(sum(s * s for s in part) / len(part)) / 32767

    assert starts == pytest.approx([sound.CUE + sound.BEFORE, sound.CUE + sound.BEFORE + 1 + sound.BETWEEN])
    for at, length in zip(starts, (1, 0.5)):
        assert loud(at, at + length) == pytest.approx(sound._LOUD, rel=0.05)
        assert loud(at - 0.3, at) == 0
    assert len(samples) / rate == pytest.approx(starts[-1] + 0.5 + sound.AFTER)
    assert max(samples) < 32767 and 0 < loud(0, 0.3) < sound._LOUD / 2  # the notes are softer than the voices


def test_silence_and_different_rates():
    samples, rate, starts = sound.lay_out([sound._wav(array("h", bytes(2000)), 16000), make_beep_wav()])
    assert rate == 16000 and len(starts) == 2
    with pytest.raises(ValueError):
        sound.lay_out([tone(0.1, 0.5), make_beep_wav()])


def test_as_mp3_the_parts_still_fit(tmp_path, monkeypatch):
    """With the real voices the sound is MP3: a round has the length of its parts, and any player finds a line."""
    av = pytest.importorskip("av")
    parts = []
    for hz in (0.1, 0.2):
        samples = array("h", (int(9000 * math.sin(i * hz)) for i in range(24000 * 3)))
        parts.append(sound._mp3(samples, 24000))
    with av.open(io.BytesIO(b"".join(parts))) as f:
        heard = sum(frame.samples for frame in f.decode(audio=0)) / 24000
    assert heard == pytest.approx(sum(len(p) for p in parts) * 8 / sound._BITS, abs=0.05)
    assert heard == pytest.approx(6, abs=0.25)


# -- what was heard --------------------------------------------------------------------


def test_heard_talks_are_remembered_and_count_as_practice(client):
    do(client, "es-05/words1", "es-05/words2", "es-05/grammar")
    [first, *_] = ids(client)
    track = make(client, first)
    with app.state.store._conn() as conn:
        conn.execute("DELETE FROM lessons WHERE item<>?", (first,))
    r = client.post("/api/listen/heard", json={"lang": "es", "talk": first, "helped": 2})
    assert r.status_code == 200 and r.json() == {"minutes": round(track["seconds"] / 60)}
    store = app.state.store
    assert store.listened(uid(client), "es")[first]["times"] == 1
    with store._conn() as conn:
        conn.execute("DELETE FROM lessons")
        assert conn.execute("SELECT helped, seconds FROM listens").fetchone()[:2] == (2, track["seconds"])
    assert len(store.practised_days(uid(client), "es")) == 1  # listening alone makes it a day of practice
    p = client.get("/api/progress?lang=es").json()
    assert p["totals"]["listened"] == round(track["seconds"]) and p["totals"]["lessons"] == 0
    assert p["activity"][-1]["listens"] == 1 and p["days_active_7"] == 1


def test_no_more_lines_explained_than_there_are_and_nothing_they_havent_met(client):
    do(client, "es-02/dialogue")
    client.post("/api/listen/heard", json={"lang": "es", "talk": "es-02/dialogue", "helped": 99})
    with app.state.store._conn() as conn:
        assert conn.execute("SELECT helped FROM listens").fetchone()[0] == len(content.unit("es-02").dialogue)
    assert client.post("/api/listen/heard", json={"lang": "es", "talk": "es-03/dialogue", "helped": 0}).status_code == 404
    assert client.post("/api/listen/heard", json={"lang": "xx", "talk": "es-02/dialogue", "helped": 0}).status_code == 400


def test_deleting_everything_deletes_this_too(client):
    do(client, "es-02/dialogue")
    client.post("/api/listen/heard", json={"lang": "es", "talk": "es-02/dialogue", "helped": 0})
    client.delete("/api/account")
    with app.state.store._conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM listens").fetchone()[0] == 0
