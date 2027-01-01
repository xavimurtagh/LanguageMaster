"""The grammar page (app/course/grammar.py): only what the learner has met, only sentences the lessons teach,
and one right answer to every question."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.course import content, exercises
from app.course import grammar as g
from app.main import app

LATAM, SPAIN = "es-419", "es-ES"
VERSIONS = [("es", LATAM), ("es", SPAIN), ("ja", None)]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "grammar.db"))
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def page(client, lang="es"):
    r = client.get(f"/api/grammar?lang={lang}")
    assert r.status_code == 200
    return r.json()


def knows(client, lang, upto):
    ids = [u.id for u in content.units(lang) if u.order <= upto]
    assert client.put("/api/learn/known", json={"lang": lang, "known": ids}).status_code == 200


def lines_of(p):
    return [x for pair in p["pairs"] for s in pair["sides"] for x in s["lines"]] + [j for w in p["words"] for j in w["jobs"]]


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_every_note_has_one_place_and_every_line_is_taught(lang, variant):
    s, notes, taught = g.shelf(lang), g._notes(lang, variant), g.taught(lang, variant)
    placed = [ref for t in s.topics for ref, _ in t.notes]
    assert sorted(placed) == sorted(notes)
    used = [*(n for p in s.pairs for n in p.notes), *(j.note for w in s.words for j in w.jobs if j.note),
            *(r[3] for t in s.table.tabs for r in t.rows)]
    assert set(used) <= set(notes)
    lines = [x for p in s.pairs for side in p.sides for x in side.lines] + [j.line for w in s.words for j in w.jobs]
    assert [x for x in lines if g.plain(x) not in taught] == []
    for x in lines:
        options = g.CHOICE.search(x)[1].split("|")
        assert len(g.CHOICE.findall(x)) == 1 and len(set(options)) == len(options) > 1, x


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_a_pair_has_something_for_both_sides_as_soon_as_it_opens(lang, variant):
    order = {ref: n["unit"]["order"] for ref, n in g._notes(lang, variant).items()}
    for p in g._pairs(lang, variant):
        opens = max(order[n] for n in p["notes"])
        assert all(any(x["unit"] <= opens for x in s["lines"]) for s in p["sides"]), p["id"]


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_every_row_of_a_verb_has_a_form_and_a_sound(lang, variant):
    s, texts = g.shelf(lang), exercises.course_texts(lang)
    for v in s.table.verbs:
        for t in s.table.tabs:
            assert len(v.said_in(t.id)) in (0, len(t.rows)), (v.verb, t.id)
    table = g._table(lang, variant)
    for v in table["verbs"]:
        for cells in v["forms"].values():
            for c in cells:
                assert c["say"] in texts and "".join(p["text"] for p in c["pieces"]) == c["line"]["text"]
    people = [r["name"] for r in table["tabs"][0]["rows"]]
    assert ("vosotros" in people) == (variant == SPAIN)


@pytest.mark.parametrize("lang,variant", VERSIONS)
def test_the_verb_tables_say_what_the_lessons_say(lang, variant):
    """The endings a note names are the ones in the table."""
    said = " ".join("".join(p["t"] for p in n["body"]) for n in g._notes(lang, variant).values())
    words = set(g.re.findall(r"\w+", said))
    forms = [c["line"]["text"] for v in g._table(lang, variant)["verbs"] for cells in v["forms"].values() for c in cells]
    assert sum(f in words for f in forms) >= (70 if lang == "es" else 20)


def test_japanese_is_read_as_people_read_it():
    forms = {c["line"]["text"]: c["line"]["roma"] for v in g._table("ja", None)["verbs"] for c in v["forms"]["forms"]}
    assert [forms[x] for x in ("来ます", "来る", "来ない", "行った", "またない", "食べませんでした")] == [
        "kimasu", "kuru", "konai", "itta", "matanai", "tabemasen deshita"]
    times = {p["t"]: p["ruby"] for p in g.rich("ja", "**〜時** (o'clock), **〜分**, ask with 何")if p.get("ruby")}
    assert [r[0]["furi"] for r in times.values()] == ["じ", "ふん", "なに"]


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_a_beginner_has_nothing_yet(client, lang):
    p = page(client, lang)
    assert p["met"] == 0 and not p["pairs"] and not p["words"] and p["table"] is None and p["order"] is None
    assert not any("body" in n for t in p["topics"] for n in t["notes"])
    assert client.get(f"/api/learn/course?lang={lang}").json()["grammar"] == 0


def test_the_home_page_only_counts_the_notes(client, monkeypatch):
    """Reading all the Japanese for one number kept ten learners waiting 6 s after every restart."""
    knows(client, "ja", 3)
    monkeypatch.setattr(g, "_notes", lambda *_: pytest.fail("the notes were made"))
    assert client.get("/api/learn/course?lang=ja").json()["grammar"] == sum(len(u.grammar) for u in content.units("ja") if u.order <= 3)


def test_what_everyone_asks_for_is_made_once():
    made, start = [], threading.Barrier(5)

    @content.made_once
    def slow(x):
        made.append(x)
        time.sleep(0.05)
        return [x]

    def ask(_):
        start.wait()
        return slow("a")

    try:
        with ThreadPoolExecutor(5) as pool:
            got = list(pool.map(ask, range(5)))
        assert made == ["a"] and all(x is got[0] for x in got)
        slow.cache_clear()
        assert slow("a") == ["a"] and made == ["a", "a"]
    finally:
        content._made.remove(slow)


def test_a_note_opens_with_its_own_lesson(client):
    """In unit 1, which is told in scenes, as well as in unit 2, which isn't."""
    for unit in ("es-01", "es-02"):
        lesson = g._lesson(content.unit(unit))
        before = page(client)["met"]
        other = next(x for x in exercises.LESSON_IDS if x != lesson)
        client.post("/api/learn/complete", json={"item": f"{unit}/{other}", "correct": 1, "total": 1})
        assert page(client)["met"] == before
        client.post("/api/learn/complete", json={"item": f"{unit}/{lesson}", "correct": 1, "total": 1})
        assert page(client)["met"] == before + len(content.unit(unit).grammar)
    assert [w["word"]["text"] for w in page(client)["words"]] == ["de"]


@pytest.mark.parametrize("lang,upto", [("es", 3), ("es", 9), ("es", 15), ("ja", 6), ("ja", 10)])
def test_nothing_on_it_is_from_later(client, lang, upto):
    knows(client, lang, upto)
    p = page(client, lang)
    assert p["pairs"] and p["words"] and all(x["unit"] <= upto for x in lines_of(p))
    open_notes = {n["id"] for t in p["topics"] for n in t["notes"] if n["met"]}
    assert len(open_notes) == p["met"] and all(j["note"] in open_notes | {None} for w in p["words"] for j in w["jobs"])
    if p["table"]:
        assert all(r["note"] in open_notes for t in p["table"]["tabs"] for r in t["rows"])
        for v in p["table"]["verbs"]:
            assert v["forms"] and all(len(v["forms"][t["id"]]) == len(t["rows"]) for t in p["table"]["tabs"] if t["id"] in v["forms"])


def test_the_notes_of_a_locked_unit_stay_shut(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paywall", True)
    knows(client, "es", 22)
    notes = [n for t in page(client)["topics"] for n in t["notes"]]
    shut = [n for n in notes if not n["met"]]
    assert shut and all(n["locked"] and "body" not in n for n in shut)


def test_cards_know_their_note():
    from app.course import deck
    assert deck.patterns("es")["es-02/0"]["ref"] == "es-02/0"


def test_only_courses_we_have(client):
    assert client.get("/api/grammar?lang=xx").status_code == 400
