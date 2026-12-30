"""Anki import: reading decks (tests/fixtures/*.apkg were exported by Anki 26.11 itself, in
its current and its older format), and letting their cards into review."""

import io
import json
import sqlite3
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app import anki, card_media, decks
from app.main import app
from app.store import FEED, WAITING, Store
from tests.conftest import stranger, uid

FIXTURES = Path(__file__).parent / "fixtures"
FILMS = ["film-ja.apkg", "film-ja-old.apkg"]
WORDS = ["words-es.apkg", "words-es-old.apkg"]


def read(name):
    with anki.open_deck(FIXTURES / name) as deck:
        return deck.kinds


@pytest.mark.parametrize("name", FILMS)
def test_reads_a_film_deck_with_its_pictures_and_sound(name):
    with anki.open_deck(FIXTURES / name) as deck:
        (kind,) = deck.kinds
        assert kind.fields == ["SequenceMarker", "Expression", "Reading", "Meaning", "Audio", "Snapshot"]
        assert len(kind.notes) == 3
        for note in kind.notes:
            sound = anki.files(note.fields[4])[1][0]  # "film_0 100%.wav"
            picture = anki.files(note.fields[5])[0][0]  # "映画 0.png"
            assert deck.media(sound).startswith(b"RIFF") and deck.media(picture).startswith(b"\x89PNG")
        assert deck.media("not there.png") is None
        assert decks.guess(kind, "ja") == {"term": 1, "reading": 2, "meaning": 3, "example": None}


@pytest.mark.parametrize("name", WORDS)
def test_reads_words_in_order_with_ankis_progress(name):
    (kind,) = read(name)
    assert [n.fields[0] for n in kind.notes][:4] == ["el lápiz", "la ventana", "correr", "el tenedor"]
    assert [n.progress and n.progress.interval for n in kind.notes] == [30, 100, 400, None, None, None, None]
    assert kind.notes[0].progress.due - kind.notes[1].progress.due == timedelta(days=77)
    assert decks.guess(kind, "es") == {"term": 0, "reading": None, "meaning": 1, "example": 2}


@pytest.mark.parametrize(
    "html, text, reading",
    [
        ("plain", "plain", ""),
        ("  a&nbsp;<b>b</b><br>c &amp; d ", "a b c & d", ""),
        ("<style>.x{}</style><script>alert(1)</script>hi", "hi", ""),
        ("[sound:a b.mp3]hola[sound:c.mp3]", "hola", ""),
        ("{{c1::La nube::hint}} es {{c2::blanca}}", "La nube es blanca", ""),
        (" 食[た]べる", "食べる", "たべる"),
        ("お 茶[ちゃ]を 飲[の]む", "お茶を飲む", "おちゃをのむ"),
        (" 10分[じゅっぷん]まつ", "10分まつ", "じゅっぷんまつ"),
        (" 会社[かいしゃ;h]", "会社", "かいしゃ"),
        ("hablar [formal]", "hablar [formal]", ""),
        ("&lt;img src=x onerror=alert(1)&gt;", "<img src=x onerror=alert(1)>", ""),  # text, shown as text
    ],
)
def test_fields_become_plain_text(html, text, reading):
    c = anki.clean(html)
    assert (c.text, c.reading) == (text, reading)


def kind(fields, *rows):
    return anki.Kind("1", "k", fields, [anki.Note("1", tuple(r), None) for r in rows])


@pytest.mark.parametrize(
    "lang, k, want",
    [
        # English on the front: what a field holds counts for more than what it's called.
        ("es", kind(["Front", "Back"], ("the dog", "el perro"), ("to eat", "comer")), (1, None, 0, None)),
        ("es", kind(["Spanish", "English"], ("sí", "yes"), ("no", "no")), (0, None, 1, None)),
        ("es", kind(["Rank", "Word", "Definition", "Sentence"], ("1", "de", "of", "El libro de Ana."),
                    ("2", "que", "that", "La casa que veo.")), (1, None, 2, 3)),
        ("ja", kind(["Meaning", "Kana", "Kanji"], ("water", "みず", "水"), ("fire", "ひ", "火")), (2, 1, 0, None)),
        ("ja", kind(["Front", "Back"], ("すし", "sushi"), ("ねこ", "cat")), (0, None, 1, None)),
        ("ja", kind(["Vocabulary-Kanji", "Vocabulary-Kana", "Vocabulary-English", "Expression", "Sentence-English"],
                    ("食べる", "たべる", "to eat", "魚を食べる。", "I eat fish.")), (0, 1, 2, 3)),
        # A sentence with kanji is a better example than the same one in kana.
        ("ja", kind(["Word", "English", "Sentence-Kana", "Line"], ("水", "water", "みずをのむ。", "水を飲む。")), (0, None, 1, 3)),
        ("ja", kind(["A", "B"], ("one", "two")), (None, None, 0, None)),
    ],
)
def test_guesses_what_each_field_is(lang, k, want):
    g = decks.guess(k, lang)
    assert (g["term"], g["reading"], g["meaning"], g["example"]) == want


# -- files that aren't what they say -----------------------------------------------------


def zipped(**parts):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name.replace("__", "."), data)
    return buf.getvalue()


def old_collection(tmp_path, notes):
    path = tmp_path / "c.db"
    db = sqlite3.connect(path)
    db.executescript(
        "CREATE TABLE col (crt INT, models TEXT); CREATE TABLE notes (id INT, mid INT, flds TEXT);"
        "CREATE TABLE cards (nid INT, ord INT, type INT, queue INT, due INT, ivl INT, factor INT, odue INT, odid INT, data TEXT);"
    )
    models = {"7": {"name": "Basic", "flds": [{"name": "Front", "ord": 0}, {"name": "Back", "ord": 1}]}}
    db.execute("INSERT INTO col VALUES (1700000000, ?)", (json.dumps(models),))
    for i, flds in enumerate(notes):
        db.execute("INSERT INTO notes VALUES (?, 7, ?)", (i, flds))
        db.execute("INSERT INTO cards VALUES (?, 0, 0, 0, ?, 0, 0, 0, 0, '')", (i, i))
    db.commit()
    db.close()
    data = path.read_bytes()
    path.unlink()
    return data


@pytest.mark.parametrize(
    "data",
    [
        b"", b"hello", zipped(a__txt="x"), zipped(collection__anki2="not sqlite"), zipped(collection__anki21b="not zstd"),
        (FIXTURES / "film-ja.apkg").read_bytes()[:30000],
    ],
)
def test_other_files_are_refused_kindly(tmp_path, data):
    path = tmp_path / "x.apkg"
    path.write_bytes(data)
    with pytest.raises(anki.NotADeck), anki.open_deck(path):
        pass


def test_damaged_decks_never_crash(tmp_path):
    whole = bytearray((FIXTURES / "words-es.apkg").read_bytes())
    path = tmp_path / "x.apkg"
    for at in range(0, len(whole), 997):
        broken = bytearray(whole)
        broken[at : at + 40] = b"\xff" * min(40, len(whole) - at)
        path.write_bytes(broken)
        try:
            with anki.open_deck(path) as deck:
                [decks.guess(k, "es") for k in deck.kinds]
        except anki.NotADeck:
            pass


def test_a_deck_that_unpacks_to_too_much_is_stopped(tmp_path, monkeypatch):
    monkeypatch.setattr(anki, "MAX_COLLECTION", 1_000_000)
    path = tmp_path / "x.apkg"
    path.write_bytes(zipped(collection__anki2=b"\0" * 5_000_000))
    with pytest.raises(anki.NotADeck, match="too big"), anki.open_deck(path):
        pass


def test_a_listing_too_long_to_hold_is_stopped(tmp_path, monkeypatch):
    monkeypatch.setattr(anki, "MAX_LISTING", 100)
    with pytest.raises(anki.NotADeck, match="too many files"), anki.open_deck(FIXTURES / "film-ja.apkg"):
        pass


@pytest.mark.parametrize(
    "due, ivl, data, stability",
    [
        (10, 30, '{"s":12.5,"d":4}', 12.5),
        (10, 30, '{"s":NaN,"d":Infinity}', None),
        (10, 30, "[1]", None), (10, 30, '{"s":"x"}', "none"), (10**9, 30, "", "none"), (-730000, 36500, "", "none"),
    ],
)
def test_odd_progress_starts_the_card_again(due, ivl, data, stability):
    p = anki.Deck._progress((2, 2, due, ivl, 2500, 0, 0, data), datetime(2024, 1, 1, tzinfo=timezone.utc))
    if stability == "none":
        assert p is None
    else:
        assert p.stability == stability
        assert decks._state(p, datetime.now(timezone.utc))["stability"] == (stability or 30)


def test_media_is_told_by_content_not_name(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "media_dir", str(tmp_path))
    assert card_media.save("u", b"<svg onload=alert(1)>", "image") is None
    assert card_media.save("u", b"\x89PNG\r\n\x1a\n...", "audio") is None
    name = card_media.save("u", b"\x89PNG\r\n\x1a\n...", "image")
    assert card_media.find("u", name)[1] == "image/png"
    assert card_media.find("v", name) is None
    for bad in ("../u/" + name, "..", "", name + "x"):
        assert card_media.find("u", bad) is None
    with pytest.raises(ValueError):
        card_media.folder("../x")


# -- letting cards in --------------------------------------------------------------------


def card(i, state=None):
    return {"term": f"w{i}", "reading": None, "meaning_en": "m", "example": "", "state": state, "image": None, "sound": None}


def state(due, days=30):
    return decks._state(anki.Progress(days, due, 2500), datetime.now(timezone.utc))


def test_a_big_deck_comes_a_few_a_day(tmp_path):
    s = Store(str(tmp_path / "a.db"))
    now = datetime.now(timezone.utc)
    late = state(now - timedelta(days=200))
    soon = state(now + timedelta(days=4))
    batch = [card(i) for i in range(100)] + [card(i, late) for i in range(100, 200)] + [card(300, soon)]
    _id, added = s.add_deck("u", "es", "Big", batch)
    assert added == 201
    assert s.due_cards("u", "es", limit=500) == []
    per_day = sum(FEED.values())
    assert s.let_in("u", "es", now=now) == per_day
    assert s.let_in("u", "es", now=now + timedelta(hours=1)) == 0, "once a day"
    due = s.due_cards("u", "es", now=now, limit=500)
    assert [c["term"] for c in due][:2] == ["w0", "w1"], "in the deck's own order"
    assert s.let_in("u", "es", now=now + timedelta(days=9)) == 0, "a week away piles nothing up"
    for c in due[:4]:
        s.grade_card(c["id"], 3, "u")
    assert s.let_in("u", "es", now=now + timedelta(days=9)) == 4
    assert s.let_in("u", "es", more=True) == per_day
    assert s.decks("u", "es")[0]["waiting"] == 200 - 2 * per_day - 4
    # The card Anki had planned for next week keeps its day.
    assert s.due_cards("u", "es", now=now + timedelta(days=5), limit=500)[-1]["term"] == "w300"
    # Cards nobody has met yet aren't "your words", nor used in stories.
    assert "w99" not in s.practice_terms("u", "es", limit=500)
    assert all(c["due"] < WAITING for c in s.recent_cards("u", "es", limit=500))


def test_a_waiting_word_kept_in_a_lesson_comes_now(tmp_path):
    s = Store(str(tmp_path / "a.db"))
    s.add_deck("u", "es", "d", [card(i) for i in range(50)])
    assert s.add_card("u", "es", "w40", None, "m", "") is True
    assert [c["term"] for c in s.due_cards("u", "es")] == ["w40"]
    assert s.add_card("u", "es", "w40", None, "m", "") is False


def test_ankis_progress_carries_on(tmp_path):
    s = Store(str(tmp_path / "a.db"))
    now = datetime.now(timezone.utc)
    s.add_deck("u", "es", "d", [card(1, state(now, days=60)), card(2)])
    s.let_in("u", "es")
    due = {c["term"]: s.grade_card(c["id"], 3, "u") for c in s.due_cards("u", "es")}
    assert datetime.fromisoformat(due["w1"]) > now + timedelta(days=60)
    assert datetime.fromisoformat(due["w2"]) < now + timedelta(days=5)


# -- the whole way -----------------------------------------------------------------------


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "anki.db"))
    monkeypatch.setattr(main_module.settings, "media_dir", str(tmp_path / "media"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def send(client, name, lang):
    return client.post(f"/api/anki?lang={lang}", content=(FIXTURES / name).read_bytes())


def bring(client, name, lang):
    r = send(client, name, lang).json()
    kinds = [{"id": k["id"], **k["guess"]} for k in r["kinds"]]
    return client.post("/api/anki/import", json={"lang": lang, "upload": r["upload"], "name": name, "kinds": kinds})


@pytest.mark.parametrize("name", FILMS)
def test_film_cards_end_to_end(client, tmp_path, name):
    seen = send(client, name, "ja").json()["kinds"][0]
    assert seen["count"] == 3 and seen["pictures"] and seen["sounds"]
    assert seen["fields"][1]["samples"][0]["text"] == "お母さん、お茶をどうぞ。"
    assert seen["fields"][2]["samples"][0]["reading"] == "おかあさん、おちゃをどうぞ。"
    r = bring(client, name, "ja").json()
    assert (r["added"], r["no_room"]) == (3, 0)
    assert not list((tmp_path / "media" / "uploads").iterdir()), "the deck file isn't kept"
    cards = client.get("/api/review/due?lang=ja").json()["cards"]
    assert [c["term"] for c in cards] == ["お母さん、お茶をどうぞ。", "猫がいない！どこ？", "ねこは いえです"]
    assert cards[0]["reading"] == "おかあさん、おちゃをどうぞ。" and cards[1]["meaning_en"] == "The cat isn't here! Where is it?"
    picture = client.get(f"/api/anki/media/{cards[0]['image']}")
    assert picture.status_code == 200 and picture.headers["content-type"] == "image/png"
    assert client.get(f"/api/anki/media/{cards[0]['sound']}").headers["content-type"] == "audio/wav"

    with stranger(client):
        assert client.get(f"/api/anki/media/{cards[0]['image']}").status_code == 404
        assert client.delete(f"/api/anki/{r['deck_id']}").status_code == 404
        assert client.get("/api/anki?lang=ja").json()["decks"] == []

    again = bring(client, name, "ja").json()
    assert again["added"] == 0 and again["skipped"]["had"] == 3 and again["deck_id"] is None
    assert len(client.get("/api/anki?lang=ja").json()["decks"]) == 1

    folder = tmp_path / "media" / uid(client)
    assert len(list(folder.iterdir())) == 6
    assert client.delete(f"/api/anki/{r['deck_id']}").json() == {"ok": True}
    assert client.get("/api/review/due?lang=ja").json()["cards"] == [] and not list(folder.iterdir())


def test_words_you_have_stay_yours(client):
    client.post("/api/cards", json={"lang": "es", "term": "ventana", "meaning_en": "window"})
    r = bring(client, "words-es.apkg", "es").json()
    assert r["added"] == 6 and r["skipped"]["had"] == 1  # "la ventana" is the same word
    due = [c["term"] for c in client.get("/api/review/due?lang=es").json()["cards"]]
    assert due == ["ventana", "el tenedor", "la cuchara", "hola", "la nube"]  # the rest have a later day from Anki
    assert client.get("/api/progress?lang=es").json()["totals"]["cards"] == 7


def test_deleting_the_account_deletes_the_files(client, tmp_path):
    bring(client, "film-ja.apkg", "ja")
    folder = tmp_path / "media" / uid(client)
    assert folder.is_dir()
    client.delete("/api/account")
    assert not folder.exists()


def test_a_full_shelf_still_takes_the_words(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "anki_media_mb", 0)
    r = bring(client, "film-ja.apkg", "ja").json()
    assert r["added"] == 3 and r["no_room"] == 6
    assert client.get("/api/review/due?lang=ja").json()["cards"][0]["image"] is None


def test_wrong_requests_are_refused(client, monkeypatch):
    assert client.post("/api/anki?lang=xx", content=b"x").status_code == 400
    bad = client.post("/api/anki?lang=es", content=b"x")
    assert bad.status_code == 400 and "Anki" in bad.json()["detail"]
    r = send(client, "words-es.apkg", "es").json()
    k = r["kinds"][0]["id"]

    def add(kinds, upload=r["upload"]):
        return client.post("/api/anki/import", json={"lang": "es", "upload": upload, "kinds": kinds}).status_code

    assert add([{"id": k, "term": 0, "meaning": 0}]) == 400
    assert add([{"id": k, "term": 0, "meaning": 9}]) == 400
    assert add([{"id": k, "term": -1, "meaning": 1}]) == 400
    assert add([{"id": "nope", "term": 0, "meaning": 1}]) == 400
    assert add([{"id": k, "term": 0, "meaning": 1}] * 2) == 400
    assert add([]) == 422
    assert add([{"id": k, "term": 0, "meaning": 1}], "../../etc/passwd") == 404
    with stranger(client):
        assert add([{"id": k, "term": 0, "meaning": 1}]) == 404
    monkeypatch.setattr(main_module.settings, "anki_upload_mb", 0)
    assert send(client, "words-es.apkg", "es").status_code == 413


def test_uploads_have_a_daily_limit(client):
    codes = [client.post("/api/anki?lang=es", content=b"x").status_code for _ in range(11)]
    assert codes == [400] * 10 + [429]
