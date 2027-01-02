"""Numbers and times are learned from pictures (the owner's testers, 1 Jan 2027: unit 6 began at ten, twelve,
fifteen, and the numbers below were never taught)."""

import re

import pytest
from pydantic import ValidationError

from app.config import settings
from app.course import content
from app.course.exercises import LESSON_IDS, unit_lesson
from app.languages import variants
from tests.test_course import client  # noqa: F401

UNITS = [u for v in variants("es") for u in content.units("es", v.code) if u.sets] + [u for u in content.units("ja") if u.sets]
SAID = {"1": "uno", "2": "dos", "3": "tres", "4": "cuatro", "5": "cinco", "6": "seis", "7": "siete", "8": "ocho",
        "9": "nueve", "10": "diez", "11": "once", "12": "doce", "13": "trece", "14": "catorce", "15": "quince",
        "20": "veinte", "30": "treinta", "40": "cuarenta", "50": "cincuenta", "60": "sesenta", "70": "setenta",
        "80": "ochenta", "90": "noventa", "100": "cien"}
HOURS = {**{k: v for k, v in SAID.items() if int(k) <= 12}, "1": "una"}


KANA = dict(zip("一二三四五六七八九十", "いち に さん よん ご ろく なな はち きゅう じゅう".split()))
THINGS = dict(zip(range(1, 11), "一つ 二つ 三つ 四つ 五つ 六つ 七つ 八つ 九つ とお".split()))


def _kanji(n: int) -> str:
    """350 as 三百五十."""
    out = ""
    for size, sign in ((100, "百"), (10, "十")):
        if n >= size:
            out += ("" if n // size == 1 else "一二三四五六七八九"[n // size - 1]) + sign
            n %= size
    return out + ("一二三四五六七八九"[n - 1] if n else "")


def _says_ja(text: str, pic: str) -> bool:
    number, _, rest = pic.partition(":")
    if rest:
        minutes, _, part = rest.partition(" ")
        said = _kanji(int(number)) + "時" in text
        half = ("はん" in text) == (minutes == "30")
        return {"": said and half, "morning": "あさ" in text, "night": "よる" in text and said}[part]
    n = int(number)
    if n >= 1000:
        return {1000: "せん", 10000: "まん"}[n] in text
    return _kanji(n) in text or n <= 10 and (KANA[_kanji(n)] == text or THINGS[n] in text)


def _says(text: str, pic: str, lang: str = "es") -> bool:
    """Does the text say what the picture shows?"""
    if lang == "ja":
        return _says_ja(text, pic)
    words = re.findall(r"\w+", text.lower())
    number, _, rest = pic.partition(":")
    if not rest:
        tens, ones = str(int(number) // 10 * 10), str(int(number) % 10)
        whole = SAID.get(number)
        return whole in words if whole else [SAID[tens], "y", SAID[ones]] == words[words.index(SAID[tens]):][:3]
    minutes, _, part = rest.partition(" ")
    extra = {"00": "", "15": "y cuarto", "30": "y media"}[minutes]
    when = {"": "", "morning": "de la mañana", "afternoon": "de la tarde"}[part]
    return HOURS[number] in words and extra in text and when in text and ("cuarto" in words or "media" in words) == bool(extra)


def test_the_units_about_numbers_have_pictures():
    assert [u.id for u in UNITS] == ["es-06"] * len(variants("es")) + ["ja-04", "ja-05", "ja-08"]


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: f"{u.id}@{u.variant}")
def test_each_picture_shows_what_is_said(unit):
    for s in unit.sets:
        for r in s.rows:
            assert _says(r.text, r.pic, unit.lang), r
            assert not r.kanji or KANA[r.kanji] == r.text
    for w in unit.words:
        if w.pic not in ("", "?"):
            assert _says(w.example if ":" in w.pic else w.term, w.pic, unit.lang), w.term
    for p in [*unit.phrases, *unit.dialogue]:
        assert not p.pic or _says(p.text, p.pic, unit.lang), p.text
    for c in (c for g in unit.grammar for c in g.practice):
        assert not c.pic or _says(c.sentence.replace("___", c.options[c.answer]), c.pic, unit.lang), c.sentence


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: f"{u.id}@{u.variant}")
def test_numbers_start_at_one_and_none_is_asked_before_it_was_shown(unit):
    for seed in range(5):
        met: set[str] = set()
        for lesson in LESSON_IDS[:3]:
            for i in unit_lesson(unit, lesson, seed):
                info = i.get("info", {})
                if info.get("type") == "pictures":
                    met |= {r["text"] for r in info["rows"]}
                elif info.get("type") == "word":
                    met.add(info["term"])
                elif i["kind"] in ("choose", "type") and i.get("pic"):
                    answer = i["choices"][i["answer"]] if i["kind"] == "choose" else {"text": i["accepted"][0], "lang": unit.lang}
                    asked = answer["text"] if answer["lang"] == unit.lang else i["prompt"].get("text") or i["prompt"]["audio"]
                    assert asked in met or i["skill"] == "grammar", (lesson, asked)
            if lesson == "words1" and unit.id == "es-06":
                assert {SAID[str(n)] for n in range(1, 11)} <= met


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: f"{u.id}@{u.variant}")
def test_a_pictured_word_is_asked_with_pictures_of_its_own_sort(unit):
    def sort(pic):
        return ":" in pic

    for seed in range(5):
        for lesson in LESSON_IDS:
            for i in unit_lesson(unit, lesson, seed, guess=bool(seed % 2)):
                if i["kind"] != "choose":
                    continue
                pics = [c["pic"] for c in i["choices"] if c.get("pic")]
                assert len(pics) in (0, len(i["choices"])), i  # one picture alone would give it away
                assert len(set(pics)) == len(pics) and len({sort(p) for p in pics}) <= 1
                assert not pics or i["pic"] == i["choices"][i["answer"]]["pic"]
                if i.get("prompt", {}).get("pic"):
                    assert i["prompt"]["pic"] == i["pic"] and not pics


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: f"{u.id}@{u.variant}")
def test_the_picture_comes_back_with_every_answer(unit):
    pictured = {w.term: w.pic for w in unit.words if w.pic} | {p.text: p.pic for p in unit.phrases if p.pic}
    for lesson in LESSON_IDS:
        for i in unit_lesson(unit, lesson):
            about = i.get("term") or (i.get("accepted") or [None])[0] or (i.get("full") or {}).get("text")
            if i["kind"] in ("choose", "tiles", "type") and about in pictured:
                assert i["pic"] == pictured[about], i


def test_a_gap_doesnt_show_its_answer_first():
    [unit] = [u for u in UNITS if u.variant == "es-ES"]
    gaps = [i for i in unit_lesson(unit, "grammar") if i["skill"] == "grammar"]
    assert len(gaps) == 6 and all(i["pic"] and "pic" not in i["prompt"] for i in gaps)


def test_the_picture_comes_back_in_the_cards(client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(settings, "paywall", False)
    for lesson in ("words1", "words2"):
        assert client.post("/api/learn/complete", json={"item": f"es-06/{lesson}", "correct": 1, "total": 1}).status_code == 200
    r = client.get("/api/review/due?lang=es").json()
    figures = {c["term"]: c["figure"] for c in r["cards"]}
    assert figures["doce"] == "12" and figures["y media"] == "2:30" and figures["¿a qué hora?"] is None


def test_a_kanji_shown_in_a_set_has_no_card_of_its_own():
    cards = [i["info"] for i in unit_lesson(content.unit("ja-04"), "words1") if i["kind"] == "info"]
    assert [c["type"] for c in cards[:2]] == ["pictures", "pictures"]  # seen and heard before anything is written down
    assert [r["kanji"] for c in cards[:2] for r in c["rows"]] == list("一二三四五六七八九十")
    assert [c["kanji"] for c in cards if c["type"] == "kanji"] == ["百", "円"]


@pytest.mark.parametrize("pic", ["13:00", "2:3", "101", "2:30 noon", "x"])
def test_a_picture_that_cant_be_drawn_is_refused(pic):
    with pytest.raises(ValidationError):
        content.Row(text="x", en="x", pic=pic)


def test_every_word_says_its_lesson_or_none_does():
    data = content.unit("es-06").model_dump()
    data["words"][0]["lesson"] = None
    with pytest.raises(ValidationError, match="of every word, or of none"):
        content.Unit.model_validate(data)
