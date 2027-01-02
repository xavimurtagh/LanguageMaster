"""Lessons kept on a phone: what they hold, their sounds, who may keep them, and finishing one later."""

import json
import struct
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.course import answers, content, exercises, offline
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "offline.db"))
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    monkeypatch.setattr(main_module.settings, "paywall", False)
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def fetch(client, lang, sounds, **more):
    keep = [{k: s[k] for k in ("text", "voice", "fast")} for s in sounds]
    return client.post("/api/offline/sounds", json={"lang": lang, "sounds": keep, **more})


def unpack(data: bytes) -> list[tuple[dict, bytes]]:
    n = struct.unpack("<I", data[:4])[0]
    out, at = [], 4 + n
    for about in json.loads(data[4:at]):
        out.append((about, data[at:at + about["size"]]))
        at += about["size"]
    assert at == len(data)
    return out


def test_a_unit_comes_whole_and_as_it_is_online(client):
    pack = client.get("/api/offline/unit/es-05").json()
    assert pack["lang"] == "es" and pack["variant"] == "es-419"
    for lesson in pack["lessons"]:
        unit, name = lesson["item"].split("/")
        assert lesson == client.get(f"/api/learn/lesson/{unit}/{name}?seed=0").json()
    assert [l["item"] for l in pack["lessons"]] == [f"es-05/{l}" for l in exercises.LESSON_IDS]


def test_its_sounds_come_a_few_at_a_time(client):
    pack = client.get("/api/offline/unit/es-01?voice=m").json()
    some = pack["sounds"][: pack["at_once"]]
    got = unpack(fetch(client, "es", some, variant=pack["variant"], unit="es-01").content)
    assert len(got) == len(some) and all(len(data) > 100 and about["type"].startswith("audio/") for about, data in got)
    assert [about["speed"] for about, _ in got] == [s["speed"] for s in some]
    assert {s["voice"] for s in pack["sounds"]} <= {"m", "f", "f2", "f3", "m2", "m3"}
    assert fetch(client, "es", pack["sounds"][: pack["at_once"] + 1]).status_code == 422
    assert fetch(client, "es", [{"text": "Algo que no está en el curso", "voice": None, "fast": False}]).status_code == 400


def test_a_sound_is_named_by_all_that_changes_it(client):
    def keys(unit="es-01"):
        return {(s["text"], s["voice"]): s["key"] for s in client.get(f"/api/offline/unit/{unit}").json()["sounds"]}

    first = keys()
    assert first == keys()
    client.post("/api/learn/complete", json={"item": "es-05/words1", "correct": 1, "total": 1})
    later = keys()  # now said at natural speed
    assert later.keys() == first.keys() and not set(later.values()) & set(first.values())


def test_a_unit_is_said_at_its_own_pace(client):
    assert {s["speed"] for s in client.get("/api/offline/unit/es-01").json()["sounds"] if not s["fast"]} == {0.8}
    assert {s["speed"] for s in client.get("/api/offline/unit/es-05").json()["sounds"] if not s["fast"]} == {1.0}


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_every_unit_has_its_sounds(lang):
    for unit in content.units(lang):
        for lesson in exercises.LESSON_IDS:
            items = exercises.unit_lesson(unit, lesson)
            said = {s.text for s in offline.sounds(items, lang, None)}
            # Whatever the app plays by itself when a step begins must be among them.
            for i in items:
                p = i.get("prompt") or {}
                if p.get("audio"):
                    assert p["audio"].replace("〜", "") in said, (unit.id, lesson, p["audio"])
                for l in i.get("info", {}).get("lines", []):
                    assert l["text"] in said


def test_kana_can_be_kept_too(client):
    pack = client.get("/api/offline/kana/h1").json()
    assert pack["lessons"][0]["item"] == "kana/h1" and "あ" in {s["text"] for s in pack["sounds"]}
    typed = [i for i in pack["lessons"][0]["items"] if i["kind"] == "type"]
    assert all(i["check"] for i in typed)
    assert client.get("/api/offline/kana/h99").status_code == 404
    assert client.get("/api/offline/unit/es-99").status_code == 404


def test_japanese_answers_travel_with_what_looks_like_them():
    (target,) = answers.ja_targets(["これは ほんです"])
    assert target["spoken"] == "korewahondesu" and target["spelled"] == "korehahondesu"
    for given, said in target["other"].items():
        r = answers.check_ja(given, ["これは ほんです"])
        assert r["verdict"] == "wrong" and f'"{said}"' in r["note"]
    assert "sorewahondesu" in target["other"]


def test_only_plus_keeps_lessons(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paywall", True)
    assert client.get("/api/offline/unit/es-01").status_code == 402  # free to learn, but not to keep
    assert client.get("/api/offline/kana/h1").status_code == 402
    assert client.get("/api/offline/cards?lang=es").status_code == 402
    assert fetch(client, "es", [{"text": "Hola", "voice": None, "fast": False}]).status_code == 402


# -- finished without a connection, sent later -------------------------------------


def finish(client, item="es-01/words1", **more):
    return client.post("/api/learn/complete", json={"item": item, "correct": 3, "total": 4, **more})


def lessons(client):
    return client.get("/api/learn/course?lang=es").json()


def test_a_lesson_sent_later_counts_for_the_day_it_was_done(client):
    assert finish(client, ago=2 * 86400).json()["cards_added"] > 0
    day = (datetime.now(timezone.utc) - timedelta(days=2)).date().isoformat()
    assert lessons(client)["practised"] == [day]


def test_sent_twice_it_counts_once(client):
    for late in (600, 601, 630):
        assert finish(client, ago=late).status_code == 200
    store = app.state.store
    from tests.conftest import uid

    assert store.lesson_progress(uid(client), "es")["es-01/words1"]["times"] == 1
    finish(client, ago=5)  # done again since
    assert store.lesson_progress(uid(client), "es")["es-01/words1"]["times"] == 2


def test_a_lesson_cannot_come_from_the_future(client):
    assert finish(client, ago=-5).status_code == 422
    assert finish(client, ago=400 * 86400).status_code == 422


def test_each_account_has_its_own_name_in_the_browser(client):
    from tests.conftest import stranger, uid

    mine = client.get("/api/auth/me").json()["key"]
    assert mine == client.get("/api/auth/me").json()["key"] and uid(client) not in mine
    with stranger(client):
        assert client.get("/api/auth/me").json()["key"] != mine


# -- the cards ----------------------------------------------------------------------


def _finish(client, unit, lang="es"):
    for lesson in exercises.LESSON_IDS:
        assert client.post("/api/learn/complete", json={"item": f"{unit}/{lesson}", "correct": 1, "total": 1}).json()["ok"]


@pytest.mark.parametrize("lang, unit", [("es", "es-01"), ("ja", "ja-01")])
def test_the_cards_of_the_next_days_come_as_they_are_online(client, lang, unit):
    _finish(client, unit)
    for p in client.get(f"/api/phrases/new?lang={lang}").json()["phrases"]:
        client.post("/api/phrases/keep", json={"lang": lang, "id": p["id"]})
    online = client.get(f"/api/review/due?lang={lang}&limit=100").json()["cards"]
    pack = client.get(f"/api/offline/cards?lang={lang}").json()
    assert pack["cards"][: len(online)] == online and any(c["phrase"] for c in online)
    texts = {s["text"] for s in pack["sounds"]}
    for c in pack["cards"]:  # nothing stays silent
        front = c["phrase"]["line"]["text"] if c["phrase"] else c["term"]
        assert front.replace("〜", "").strip() in texts
        assert not c["example"] or c["phrase"] or c["example"] in texts
    some = pack["sounds"][: pack["at_once"]]
    assert len(unpack(fetch(client, lang, some, variant=pack["variant"]).content)) == len(some)


def test_a_card_due_tomorrow_comes_along_and_one_of_their_own_deck_does_not(client):
    _finish(client, "es-01")
    first = client.get("/api/review/due?lang=es").json()["cards"][0]
    client.post("/api/review/grade", json={"card_id": first["id"], "rating": 4})  # not due for days
    with app.state.store._conn() as conn:
        soon = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        conn.execute("UPDATE cards SET due=? WHERE id=?", (soon, first["id"]))
        owner = conn.execute("SELECT user_id FROM cards WHERE id=?", (first["id"],)).fetchone()[0]
    app.state.store.add_deck(owner, "es", "Mine", [{"term": "el ornitorrinco", "reading": None, "meaning_en": "platypus", "example": "",
                                            "state": None, "due": None, "image": None, "sound": None}])
    assert "el ornitorrinco" in {c["term"] for c in client.get("/api/review/due?lang=es&limit=100").json()["cards"]}
    cards = client.get("/api/offline/cards?lang=es").json()["cards"]
    assert first["id"] in {c["id"] for c in cards} and "el ornitorrinco" not in {c["term"] for c in cards}
    assert first["id"] not in {c["id"] for c in client.get("/api/review/due?lang=es").json()["cards"]}


def test_cards_answered_later_count_from_when_they_were_answered_and_once(client):
    _finish(client, "es-01")
    a, b = client.get("/api/review/due?lang=es").json()["cards"][:2]
    late = {"grades": [{"card_id": a["id"], "rating": 1, "ago": 7200}, {"card_id": a["id"], "rating": 3, "ago": 7100},
                       {"card_id": b["id"], "rating": 4, "ago": 3600}, {"card_id": 999999, "rating": 3, "ago": 5}]}
    for _ in range(2):  # the first answer never arrived
        assert client.post("/api/review/late", json=late).status_code == 200
    with app.state.store._conn() as conn:
        rows = conn.execute("SELECT card_id, rating, reviewed_at FROM reviews ORDER BY id").fetchall()
        due = conn.execute("SELECT due FROM cards WHERE id=?", (b["id"],)).fetchone()[0]
    assert [(r["card_id"], r["rating"]) for r in rows] == [(a["id"], 1), (a["id"], 3), (b["id"], 4)]
    ago = datetime.now(timezone.utc) - datetime.fromisoformat(rows[2]["reviewed_at"])
    assert timedelta(minutes=59) < ago < timedelta(minutes=61)
    # Counted from then: whole days after the moment it was answered.
    assert abs((datetime.fromisoformat(due) - datetime.fromisoformat(rows[2]["reviewed_at"])) % timedelta(days=1)) < timedelta(seconds=2)


def test_an_older_answer_does_not_undo_a_newer_one(client):
    _finish(client, "es-01")
    card = client.get("/api/review/due?lang=es").json()["cards"][0]["id"]
    due = client.post("/api/review/grade", json={"card_id": card, "rating": 4}).json()["due"]
    client.post("/api/review/late", json={"grades": [{"card_id": card, "rating": 1, "ago": 600}]})
    with app.state.store._conn() as conn:
        assert conn.execute("SELECT due FROM cards WHERE id=?", (card,)).fetchone()[0] == due


def test_someone_elses_card_is_not_answered(client):
    _finish(client, "es-01")
    card = client.get("/api/review/due?lang=es").json()["cards"][0]["id"]
    with TestClient(app) as other:
        other.get("/api/auth/me")
        other.post("/api/review/late", json={"grades": [{"card_id": card, "rating": 1, "ago": 5}]})
    with app.state.store._conn() as conn:
        assert conn.execute("SELECT count(*) FROM reviews").fetchone()[0] == 0
