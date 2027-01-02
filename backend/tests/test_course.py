"""The Learn path: content checks (run on every content edit), the answer
checker, the lesson generator and the API."""

import random
import re
import unicodedata

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.course import answers, content, exercises, kana
from app.course.answers import check, ja_romaji
from app.languages import variants
from app.main import app
from app.tutor.ja_grammar import find_errors
from tests.conftest import stranger

LANGS = ["es", "ja"]
# Every course as a learner can get it: one per variant where a language has them.
COURSES = [(lang, v.code) for lang in LANGS for v in variants(lang)] + [
    (lang, None) for lang in LANGS if not variants(lang)
]
ALL_UNITS = [u for lang, v in COURSES for u in content.units(lang, v)]
SPANISH = [u for u in ALL_UNITS if u.lang == "es"]


def _uid(u):
    return f"{u.id}@{u.variant}" if u.variant else u.id

KATAKANA = re.compile(r"[\u30a0-\u30ff]")  # includes ー


def _texts(unit):
    yield from (w.term for w in unit.words)
    yield from (r.text + r.kanji for s in unit.sets for r in s.rows)
    yield from (w.example for w in unit.words)
    for g in unit.grammar:
        yield from (t for t, _ in g.examples)
        for c in g.practice:
            yield from (c.sentence.replace("___", o) for o in c.options[c.answer:c.answer + 1])
    yield from (p.text for p in unit.phrases)
    yield from (l.text for l in unit.dialogue)
    for s in unit.scenes:
        yield from (l.text for l in s.lines)
        for t in s.exchange:
            yield from (x for x in (t.text, exercises.own_words(t.reply), t.after) if x)
    if unit.less_help:
        yield from (m.text for m in unit.retell.moments)
        yield from (x for t in unit.mission.turns for x in (t.text, t.reply))
        yield from (unit.mission.again, unit.mission.ending.text)


# -- content -------------------------------------------------------------------


def test_every_unit_loads_with_unique_ids_and_orders():
    for lang, v in COURSES:
        units = content.units(lang, v)
        assert units, (lang, v)
        assert len({u.id for u in units}) == len(units)
        assert [u.order for u in units] == sorted({u.order for u in units})
        assert all(u.id.startswith(f"{lang}-") for u in units)


@pytest.mark.parametrize("unit", ALL_UNITS, ids=_uid)
def test_unit_is_complete(unit):
    assert len(unit.words) >= 8
    assert unit.grammar
    assert unit.scenes or (unit.phrases and len(unit.dialogue) >= 2)
    for w in unit.words:
        assert w.meaning.strip() and w.example.strip() and w.example_en.strip(), w.term
    for g in unit.grammar:
        assert g.practice, g.title
        for c in g.practice:
            assert c.sentence.count("___") == 1, c.sentence
            assert len(set(c.options)) == len(c.options), c.sentence
    for p in unit.phrases:
        tokens = content.phrase_tokens(p)
        assert len(tokens) >= 2, p.text
        if unit.lang == "ja":
            # Tiles must rebuild the sentence (ignoring spaces and punctuation).
            strip = lambda s: re.sub(r"[\s、。？！]", "", s)
            assert strip("".join(tokens)) == strip(p.text), p.text


@pytest.mark.parametrize("unit", content.units("ja"), ids=_uid)
def test_japanese_units_only_use_kana_already_taught(unit):
    assert unit.after_kana in kana.SET_IDS
    known = kana.known_before(unit.after_kana)
    for text in _texts(unit):
        chars = re.sub(r"[\s、。？！〜・「」（）()A-Za-z0-9\u3400-\u9fff々]", "", text)
        assert kana.readable_with(chars, known), (unit.id, text)


_KANJI_RE = re.compile(r"[\u3400-\u9fff々]")


def _kanji_known_by(unit) -> set[str]:
    return {k.char for u in content.units("ja") if u.order <= unit.order for k in u.kanji}


def test_each_kanji_is_introduced_once():
    chars = [k.char for u in content.units("ja") for k in u.kanji]
    assert len(chars) == len(set(chars)), [c for c in chars if chars.count(c) > 1]


@pytest.mark.parametrize("unit", content.units("ja"), ids=_uid)
def test_japanese_units_only_use_kanji_already_introduced(unit):
    known = _kanji_known_by(unit) | {"々"}
    texts = list(_texts(unit)) + [w for k in unit.kanji for w in k.words]
    for text in texts:
        unknown = set(_KANJI_RE.findall(text)) - known
        assert not unknown, (unit.id, text, unknown)


@pytest.mark.parametrize("unit", content.units("ja"), ids=_uid)
def test_new_kanji_are_used_in_the_unit(unit):
    used = "".join(_texts(unit))
    for k in unit.kanji:
        assert k.char in used, (unit.id, k.char)
        assert all(k.char in w for w in k.words), (unit.id, k.char, k.words)


def _engine_reading(text: str) -> str:
    """The furigana the learner sees, as one hiragana string."""
    from app.tutor.ruby import annotate, _to_hiragana

    out = []
    for seg in annotate(text, "ja") or []:
        out.append(seg["furi"] if seg["furi"] else _to_hiragana(seg["t"]))
    return re.sub(r"[\s、。？！]", "", "".join(out))


@pytest.mark.parametrize("unit", content.units("ja"), ids=_uid)
def test_kanji_words_have_readings_the_furigana_agrees_with(unit):
    for w in unit.words:
        if _KANJI_RE.search(w.term):
            assert w.reading, (unit.id, w.term, "needs reading =")
            assert _engine_reading(w.term.replace("〜", "")) == w.reading.replace("〜", ""), (
                unit.id, w.term, w.reading, _engine_reading(w.term))
    for k in unit.kanji:
        for entry in k.words:
            m = re.fullmatch(r"(.+?)\s*[（(](.+?)[）)]", entry)
            assert m, (unit.id, entry, 'write words as "日本 (にほん)"')
            word, reading = m.groups()
            assert _engine_reading(word) == reading, (unit.id, entry, _engine_reading(word))


@pytest.mark.parametrize("unit", content.units("ja"), ids=_uid)
def test_japanese_units_pass_the_grammar_rules(unit):
    for text in _texts(unit):
        assert not find_errors(text), (unit.id, text)


@pytest.mark.parametrize("unit", content.units("ja"), ids=_uid)
def test_japanese_units_can_be_read_aloud_and_checked(unit):
    """Every sentence has romaji - needed for typed answers and the reading aid."""
    for text in _texts(unit):
        assert ja_romaji(text.replace("〜", "")), (unit.id, text)


# Spanish words that are misspelled without their accent.
_NEEDS_ACCENT = {
    "esta": "está", "estas": "estás", "como": "cómo", "donde": "dónde", "que": "qué",
    "tambien": "también", "adios": "adiós", "cafe": "café", "si": "sí", "tu": "tú",
    "papa": "papá", "mama": "mamá", "senor": "señor", "senora": "señora", "nino": "niño",
    "manana": "mañana", "anos": "años", "espanol": "español", "cuanto": "cuánto",
    "cuantos": "cuántos", "aqui": "aquí", "mas": "más", "el": "él",
}
_ALWAYS_ACCENTED = {"tambien", "adios", "cafe", "senor", "senora", "nino", "manana", "anos",
                    "espanol", "aqui"}


@pytest.mark.parametrize("unit", SPANISH, ids=_uid)
def test_spanish_never_drops_accents_that_are_always_needed(unit):
    for text in _texts(unit):
        for word in re.findall(r"[a-záéíóúñü]+", text.lower()):
            assert word not in _ALWAYS_ACCENTED, (unit.id, text, _NEEDS_ACCENT[word])


@pytest.mark.parametrize("unit", SPANISH, ids=_uid)
def test_spanish_questions_and_exclamations_open_properly(unit):
    for text in _texts(unit):
        for sentence in re.findall(r"[^.?!]*[?!]", text):
            mark = "¿" if sentence.endswith("?") else "¡"
            assert mark in sentence, (unit.id, text)


def test_kana_sets_have_words_readable_with_what_was_taught():
    mnemonics, sets = content.kana_content()
    assert set(sets) == set(kana.SET_IDS)
    for set_id in kana.SET_IDS:
        known = kana.known_before(set_id)
        meta = sets[set_id]
        assert meta.intro and len(meta.words) >= 3, set_id
        for w in meta.words:
            assert kana.readable_with(w.word, known), (set_id, w.word)
            assert ja_romaji(w.word), w.word
    for _sid, _t, _s, chars in kana.SETS[:9] + kana.SETS[11:15]:  # the basic rows
        for k, _r in chars:
            if k != "ー":
                assert mnemonics.get(k), k


# -- answer checking -------------------------------------------------------------


@pytest.mark.parametrize("answer,accepted,verdict", [
    ("Estoy bien", ["Estoy bien."], "correct"),
    ("¿cómo estás?", ["¿Cómo estás?"], "correct"),
    ("como estas", ["¿Cómo estás?"], "almost"),
    ("el nino", ["el niño"], "almost"),
    ("encantdo", ["Encantado"], "almost"),
    ("hola", ["Adiós"], "wrong"),
    ("cafe", ["el café", "café"], "almost"),
    ("", ["Hola"], "wrong"),
])
def test_spanish_answers(answer, accepted, verdict):
    assert check("es", answer, accepted)["verdict"] == verdict


def test_spanish_accent_note_names_the_word():
    result = check("es", "esta bien", ["Está bien."])
    assert result["verdict"] == "almost" and "está" in result["note"]


@pytest.mark.parametrize("answer,accepted,verdict", [
    ("watashi wa gakusei desu", ["わたしは がくせいです"], "correct"),
    ("watashiwagakuseidesu", ["わたしは がくせいです"], "correct"),
    ("わたしは がくせいです。", ["わたしは がくせいです"], "correct"),
    ("watashi ha gakusei desu", ["わたしは がくせいです"], "almost"),
    ("gakkō", ["がっこう"], "correct"),
    ("gakkoo", ["がっこう"], "correct"),
    ("gakko", ["がっこう"], "almost"),
    ("sinbun", ["しんぶん"], "correct"),
    ("shimbun", ["しんぶん"], "correct"),
    ("koohii o kudasai", ["コーヒーを ください"], "correct"),
    ("koohii wo kudasai", ["コーヒーを ください"], "almost"),
    ("konnichiha", ["こんにちは"], "almost"),
    ("tanaka", ["やまだ"], "wrong"),
    # One letter away, but another word
    ("un", ["ううん"], "wrong"),
    ("ううん、行く", ["うん、行く。"], "wrong"),
    ("sore wa nan desu ka", ["これは なんですか。"], "wrong"),
    ("watashi ga gakusei desu", ["わたしは がくせいです。"], "wrong"),
    ("mou ichido nonde kudasai", ["もういちど 読んで ください。"], "wrong"),
    ("yomimashita", ["飲みました"], "wrong"),
    # Still only a slip
    ("ie, supeinjin desu", ["いいえ、スペインじんです。"], "almost"),
    ("gakuse desu", ["がくせいです。"], "almost"),
    ("kohi o kudasai", ["コーヒーを ください"], "almost"),
])
def test_japanese_answers(answer, accepted, verdict):
    assert check("ja", answer, accepted)["verdict"] == verdict


def test_japanese_result_shows_readable_romaji():
    result = check("ja", "x", ["わたしは がくせいです。"])
    assert result["romaji"] == "watashi wa gakusei desu."


def test_check_needs_something_to_compare_with():
    with pytest.raises(ValueError):
        check("es", "hola", [" "])


# -- lessons -----------------------------------------------------------------------


def _validate(item):
    assert item["kind"] in {"info", "choose", "tiles", "type", "speak", "mission"}
    if item["kind"] == "choose":
        texts = [c["text"] for c in item["choices"]]
        assert len(texts) == len(set(texts)) >= 2, item
        assert 0 <= item["answer"] < len(texts)
    if item["kind"] == "tiles":
        remaining = list(item["tiles"])
        for t in item["answer"]:
            remaining.remove(t)  # every answer tile is on offer
    if item["kind"] == "type":
        assert item["accepted"]
        # The expected answer must pass its own check.
        assert check(item["answer_lang"], item["accepted"][0], item["accepted"])["verdict"] == "correct"


@pytest.mark.parametrize("unit", ALL_UNITS, ids=_uid)
def test_every_unit_lesson_generates_valid_exercises(unit):
    for lesson in exercises.LESSON_IDS:
        items = exercises.unit_lesson(unit, lesson)
        assert 5 <= len(items) <= 40 or items[0]["kind"] == "mission", (unit.id, lesson, len(items))
        assert len({i["id"] for i in items}) == len(items)
        for item in items:
            _validate(item)


@pytest.mark.parametrize("set_id", kana.SET_IDS)
def test_every_kana_lesson_generates_valid_exercises(set_id):
    items = exercises.kana_lesson(set_id)
    assert items[0]["info"]["type"] == "kana-set"
    for item in items:
        _validate(item)


def test_lessons_are_deterministic_per_seed():
    unit = content.unit("es-01")
    assert exercises.unit_lesson(unit, "words1", 3) == exercises.unit_lesson(unit, "words1", 3)
    assert exercises.unit_lesson(unit, "words1", 3) != exercises.unit_lesson(unit, "words1", 4)


def test_words_lessons_split_the_unit_words():
    unit = content.unit("es-02")
    first = {i["term"] for i in exercises.unit_lesson(unit, "words1") if i["kind"] == "info"}
    second = {i["term"] for i in exercises.unit_lesson(unit, "words2") if i["kind"] == "info"}
    assert first and second and not first & second
    assert first | second == {w.term for w in unit.words}


# -- scenes: lessons told as a story ----------------------------------------------

SCENE_UNITS = [u for u in ALL_UNITS if u.scenes]


def _es_words(text: str) -> set[str]:
    return set(re.findall(r"[a-záéíóúñü]+", text.lower()))


def test_some_unit_is_told_in_scenes():
    assert {u.id for u in SCENE_UNITS} >= {"es-01"}


@pytest.mark.parametrize("unit", SCENE_UNITS, ids=_uid)
def test_scenes_cover_every_lesson_and_teach_each_word_once(unit):
    assert [s.lesson for s in unit.scenes] == (content.EPISODE_LESSONS if unit.less_help else exercises.LESSON_IDS)
    taught = [w for s in unit.scenes for w in s.words]
    assert sorted(taught) == sorted(w.term for w in unit.words)
    in_deck = [w.term for l in exercises.LESSON_IDS for w in exercises.lesson_terms(unit, l)]
    assert sorted(in_deck) == sorted(taught)
    assert sum(s.grammar for s in unit.scenes) == 1  # the grammar is taught, once


@pytest.mark.parametrize("unit", [u for u in SCENE_UNITS if u.lang == "es"], ids=_uid)
def test_scenes_only_use_words_the_learner_has_met(unit):
    """What makes a scene comprehensible: nothing in it is unexplained."""
    earlier = [u for u in content.units("es", unit.variant) if u.order < unit.order]
    known = {x for u in earlier for w in u.words for x in _es_words(w.term)}
    people = {p for s in unit.scenes for p in [l.speaker for l in s.lines] + [t.speaker for t in s.exchange]}
    known |= {x for p in people for x in _es_words(p)}
    for s in unit.scenes:
        known |= {x for w in s.words for x in _es_words(w)}
        extra = {x for t, _en in s.glossed for x in _es_words(t)}
        said = [l.text for l in s.lines] + [x for t in s.exchange for x in (t.text, t.reply, t.after) if x]
        for text in said:
            assert _es_words(text) <= known | extra, (unit.id, s.lesson, text)
        for w in s.words:  # and each new word is heard in the scene before it is taught
            assert exercises._in_scene(s, w), (s.lesson, w)


@pytest.mark.parametrize("unit", SCENE_UNITS, ids=_uid)
def test_scene_lessons_listen_first_speak_early_and_end_in_conversation(unit):
    if unit.less_help:
        pytest.skip("an episode: see below")
    for scene in unit.scenes:
        items = exercises.unit_lesson(unit, scene.lesson)
        assert items[0]["info"]["type"] == "scene"
        assert items[1]["instruction"] == "What happened?"
        turns = items[-len(scene.exchange):]
        assert all(i["kind"] == "speak" and i["cue"]["text"] for i in turns)
        if scene.words:
            first = next(n for n, i in enumerate(items) if i["kind"] == "speak")
            assert first < 6, scene.lesson


EPISODES = [u for u in ALL_UNITS if u.less_help]


def _each_word_is_taught_before_it_is_asked(items, terms, guess):
    for term in terms:
        mine = [i for i in items if i.get("term") == term]
        card = next(i for i in mine if i["kind"] == "info")
        assert mine.index(card) == (1 if guess else 0), term
        after = items[items.index(card) + 1]
        assert guess or (after["term"] == term and after["kind"] == "choose"), term  # asked at once, one by one


@pytest.mark.parametrize("unit", EPISODES, ids=_uid)
@pytest.mark.parametrize("guess", [True, False])
def test_an_episode_is_heard_then_read_then_its_words_come(unit, guess):
    for scene in unit.scenes:
        items = exercises.unit_lesson(unit, scene.lesson, guess=guess)
        assert items[0]["info"]["listen"]
        reading = next(n for n, i in enumerate(items) if i.get("info", {}).get("read"))
        checks = items[1:reading]
        assert len(checks) == len(scene.checks) and all(c["prompt"]["lang"] == unit.lang for c in checks)
        lines = items[reading]["info"]["lines"]
        assert all("".join(p["t"] for p in l["parts"]) == l["text"] for l in lines)
        tappable = {p.get("term") for l in lines for p in l["parts"]} - {None}
        assert tappable == set(scene.words)  # each new word can be asked about
        for t, _en in scene.glossed:  # and so can every word that isn't taught
            assert any(p["t"].lower() == t.lower() for l in lines for p in l["parts"]) or t in ("quieres", "quién"), t
        guesses = [i for i in items if i.get("guess")]
        assert {g["term"] for g in guesses} == (set(scene.words) if guess else set())
        assert all(g["enough"] for g in guesses)
        _each_word_is_taught_before_it_is_asked(items, set(scene.words), guess)
        assert [i["kind"] for i in items[-len(scene.exchange):]] == ["speak"] * len(scene.exchange)
        in_language = [i for i in items if i["kind"] == "speak" and "cue" in i]
        assert len(in_language) >= 2


def test_a_scene_as_people_really_say_it_is_a_trial_at_the_end_of_its_lesson(monkeypatch):
    unit = content.unit("es-05", "es-419")
    plain = exercises.unit_lesson(unit, "grammar")
    assert not any(i.get("info", {}).get("natural") for i in plain)  # hidden until the owner has tried it
    monkeypatch.setattr(exercises.settings, "natural", True)
    items = exercises.unit_lesson(unit, "grammar")
    assert items[:-2] == plain
    heard, read = (i["info"] for i in items[-2:])
    assert heard["listen"] and heard["natural"] and read["read"] and read["natural"]
    told = unit.scenes[2].natural
    assert all(l["fast"] for l in heard["lines"] + read["lines"])
    assert ["".join(p["t"] for p in l["parts"]) for l in read["lines"]] == [l.text for l in told.lines]
    tapped = {p["t"].lower() for l in read["lines"] for p in l["parts"] if p.get("en")}
    assert tapped == {t.lower() for t, _ in told.small}
    assert {l.text for l in told.lines} <= exercises.course_texts("es")  # so that they are said once and kept
    spain = exercises.unit_lesson(content.unit("es-05", "es-ES"), "grammar")
    assert not any(i.get("info", {}).get("natural") for i in spain)  # written and recorded for Latin America only


@pytest.mark.parametrize("unit", EPISODES, ids=_uid)
def test_an_episode_is_told_back_and_used(unit):
    items = exercises.unit_lesson(unit, "phrases")
    assert len(items[0]["info"]["lines"]) == sum(len(s.lines) for s in unit.scenes)
    told = [i for i in items if i["kind"] == "speak"]
    assert len(told) == len(unit.retell.moments) + 1 and all(i["recall"] for i in told)
    assert len(told[-1]["prompt"]["text"]) <= 200  # what the coach can listen to
    [mission] = exercises.unit_lesson(unit, "dialogue")
    assert mission["kind"] == "mission" and mission["unit"] == unit.id
    # Only words met by now, or explained.
    known = {x for u in content.units(unit.lang, unit.variant) if u.order <= unit.order for w in u.words
             for x in _es_words(w.term)}
    known |= {x for s in unit.scenes for t, _en in s.glossed for x in _es_words(t)}
    known |= {x for s in unit.scenes for l in s.lines for x in _es_words(l.speaker)} | {"quiere", "carlos"}
    known |= {x for t, _en in unit.mission.glossed for x in _es_words(t)}
    for text in _texts_of_mission(unit) + [m.text for m in unit.retell.moments]:
        assert _es_words(text) <= known, text


def _texts_of_mission(unit):
    m = unit.mission
    return [x for t in m.turns for x in (t.text, t.reply)] + [m.again, m.ending.text]


@pytest.mark.parametrize("unit", EPISODES, ids=_uid)
def test_a_mission_can_always_be_finished(unit):
    turns = {t.id: t for t in unit.mission.turns}
    for t in turns.values():
        assert exercises.fits(t, t.reply), t.id  # the way shown works
        assert exercises.fits(t, "xyz") is None
        seen, at = set(), t.id
        while at != "end":  # and following it always gets to the end
            assert at not in seen
            seen.add(at)
            at = exercises.fits(turns[at], turns[at].reply)
    reached, todo = set(), [unit.mission.turns[0].id]
    while todo:
        at = todo.pop()
        if at not in reached and at != "end":
            reached.add(at)
            todo += [a.go for a in turns[at].answers]
    assert reached == set(turns)


@pytest.mark.parametrize("said, turn, go", [
    ("quiero un cafe con leche", "start", "no-milk"),
    ("Un café sin leche, por favor.", "start", "more"),
    ("Un café, por favor.", "start", "milk"),
    ("Agua.", "start", "more"),
    ("Hola.", "start", None),
    ("No, sin leche.", "milk", "more"),
    ("Sí.", "milk", "no-milk"),
    ("Un té con leche.", "no-milk", "no-milk"),  # still no milk
    ("Te, por favor.", "no-milk", "more"),  # how speech recognition may write it
    ("No, nada más.", "more", "done"),
    ("Sí, quiero pan con queso.", "more", "done"),
    ("¿Cuánto cuesta?", "done", "paid"),
    ("Panadero.", "more", None),  # whole words only
    ("¿Cómo te llamas?", "start", None),  # not a tea
    ("Quiero un te", "start", "milk"),  # but typed without its accent it is one
    ("TÉ", "start", "milk"),
    # As real recognisers wrote it, with the spaces in the wrong place.
    ("¡Unte!", "start", "milk"),
    ("Un tesín leche.", "start", "more"),
    ("un tés sin leche", "no-milk", "more"),
    ("Luncafé", "start", "milk"),
    ("La cuentapor favor", "done", "paid"),
    ("Me llamo Antes", "start", None),
    ("¡Así!", "milk", "no-milk"),  # what a short "sí" is often taken for
])
def test_what_the_learner_says_decides_the_cafe_mission(said, turn, go):
    unit = content.unit("es-05")
    assert exercises.fits(next(t for t in unit.mission.turns if t.id == turn), said) == go


def test_a_space_in_the_wrong_place_is_almost_right():
    from app.course.answers import check_es
    assert check_es("unte", ["un té"])["verdict"] == check_es("denada", ["de nada"])["verdict"] == "almost"
    assert check_es("un pan", ["un té"])["verdict"] == "wrong"


def test_the_recogniser_is_told_what_may_be_said():
    start = content.unit("es-05").mission.turns[0]
    hint = exercises.may_be_said(start)
    assert hint.startswith(start.reply) and "té" in hint and "agua" in hint and "=" not in hint and "|" not in hint


def test_a_name_is_left_for_the_learner():
    turn = exercises.unit_lesson(content.unit("es-01"), "words1")[-2]
    assert turn["prompt"]["text"] == "Hola, me llamo …" and turn["prompt"]["audio"] == "Hola, me llamo"


def test_a_scene_with_a_wrong_pointer_is_refused():
    good = content.unit("es-01").scenes[0].model_dump()
    content.Scene.model_validate(good)
    for bad in ({"line": 99}, {"answer": 9}):
        with pytest.raises(ValueError):
            content.Scene.model_validate({**good, "checks": [{**good["checks"][0], **bad}]})


def test_course_audio_covers_what_lessons_play():
    for lang, v in COURSES:
        texts = exercises.course_texts(lang)
        for unit in content.units(lang, v):
            for lesson in exercises.LESSON_IDS:
                for item in exercises.unit_lesson(unit, lesson):
                    heard = [(item.get(k) or {}).get("audio") for k in ("prompt", "cue")]
                    heard.append((item.get("after") or {}).get("text"))
                    if item["kind"] == "mission":
                        heard += [x["text"] for t in item["turns"] for x in (t, t["reply"])]
                        heard += [item["again"], item["ending"]["text"]]
                    if item["kind"] == "info" and item["info"]["type"] == "scene":
                        heard += [l["text"] for l in item["info"]["lines"]]
                    for audio in filter(None, heard):
                        assert audio in texts, (unit.id, lesson, audio)
    for set_id in kana.SET_IDS:
        for item in exercises.kana_lesson(set_id):
            audio = (item.get("prompt") or {}).get("audio")
            if audio:
                assert audio in exercises.course_texts("ja"), audio


# -- API ---------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "learn.db"))
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def test_spanish_course_map_recommends_the_first_lesson(client):
    data = client.get("/api/learn/course?lang=es").json()
    assert [n["id"] for n in data["path"]][:2] == ["es-01", "es-02"]
    assert data["recommended"] == {
        "type": "unit", "id": "es-01", "title": data["path"][0]["title"],
        "lesson": "words1", "lesson_title": "Say your name", "locked": False,
    }


def test_a_finished_unit_is_stamped_once(client):
    def first_unit():
        return client.get("/api/learn/course?lang=es").json()["path"][0]

    lessons = [l["id"] for l in first_unit()["lessons"]]
    for lesson in lessons[:-1]:
        client.post("/api/learn/complete", json={"item": f"es-01/{lesson}", "correct": 5, "total": 5})
    assert first_unit()["stamped_at"] is None
    client.post("/api/learn/complete", json={"item": f"es-01/{lessons[-1]}", "correct": 5, "total": 5})
    stamped = first_unit()["stamped_at"]
    assert stamped is not None
    # Practising again later doesn't move the stamp.
    client.post("/api/learn/complete", json={"item": f"es-01/{lessons[0]}", "correct": 5, "total": 5})
    assert first_unit()["stamped_at"] == stamped


def test_completing_says_where_the_learner_stands(client):
    lessons = [l["id"] for l in client.get("/api/learn/course?lang=es").json()["path"][0]["lessons"]]

    def finish(lesson):
        return client.post("/api/learn/complete", json={"item": f"es-01/{lesson}", "correct": 4, "total": 5}).json()["place"]

    first = finish(lessons[0])
    assert first["done"] == 1 and first["total"] == len(lessons) and first["can_do"]
    assert first["stamped_now"] is False and first["stamped_at"] is None
    for lesson in lessons[1:-1]:
        assert finish(lesson)["stamped_now"] is False
    last = finish(lessons[-1])
    assert last["stamped_now"] is True and last["stamped_at"] and last["done"] == last["total"]
    again = finish(lessons[0])  # practising again: the stamp is not new
    assert again["stamped_now"] is False and again["stamped_at"] == last["stamped_at"]
    kana_first = client.post("/api/learn/complete", json={"item": "kana/h1", "correct": 5, "total": 5}).json()["place"]
    kana_again = client.post("/api/learn/complete", json={"item": "kana/h1", "correct": 5, "total": 5}).json()["place"]
    assert kana_first["stamped_now"] is True and kana_again["stamped_now"] is False
    assert kana_first["can_do"] is None


def _finish(client, unit, helped=(None,) * 5):
    for (lesson, _), n in zip(exercises.LESSONS, helped):
        r = client.post("/api/learn/complete", json={"item": f"{unit}/{lesson}", "correct": 1, "total": 1, "helped": n})
        assert r.status_code == 200


def test_then_and_now_opens_after_both_units(client):
    def offered():
        return client.get("/api/learn/course?lang=es").json()["then"]

    _finish(client, "es-05")
    assert offered() is None  # placed past unit 1: there is no "then"
    assert client.get("/api/learn/then/es-01").status_code == 403
    assert client.post("/api/learn/complete", json={"item": "then/es-01", "correct": 1, "total": 1}).status_code == 403
    assert client.get("/api/learn/then/es-02").status_code == 404
    _finish(client, "es-01")
    assert offered() == {"unit": "es-01", "after": "es-05", "done": False}
    r = client.post("/api/learn/complete", json={"item": "then/es-01", "correct": 3, "total": 3, "helped": 1}).json()
    assert r["cards_added"] == 0 and r["place"]["stamped_now"]
    assert offered()["done"] is True
    assert client.get("/api/learn/course?lang=ja").json()["then"] is None


def test_then_is_what_was_counted_the_first_time(client):
    _finish(client, "es-05")
    _finish(client, "es-01", (3, 2, 0, 1, 99))
    _finish(client, "es-01", (0, 0, 0, 0, 0))  # done again later: "then" doesn't get better
    then = client.get("/api/learn/then/es-01").json()["then"]
    assert then["lines"] == 33 and then["helped"] == 3 + 2 + 0 + 1 + 10  # never more than the scene has
    assert then["at"]


def test_then_is_not_guessed(client):
    _finish(client, "es-05")
    _finish(client, "es-01", (3, 2, None, 1, 0))  # one scene skipped, or done before we counted
    _finish(client, "es-01", (0, 0, 0, 0, 0))
    assert client.get("/api/learn/then/es-01").json()["then"]["helped"] is None


@pytest.mark.parametrize("variant", ["es-ES", "es-419"])
def test_then_and_now_plays_the_whole_unit(variant):
    for unit_id, after in exercises.REPLAYS.items():
        unit = content.unit(unit_id, variant)
        assert unit.scenes and content.unit(after, variant).order > unit.order
        for seed in range(8):
            replay, *questions = exercises.replay_items(unit, seed)
            lines = [l for s in replay["scenes"] for l in s["lines"]]
            assert [l["text"] for l in lines] == [l.text for s in unit.scenes for l in s.lines]
            assert len(questions) == 3
            for q in questions:
                right = q["choices"][q["answer"]]["text"]
                assert lines[q["line"]]["text"] == q["prompt"]["audio"] and lines[q["line"]]["en"] == right
                assert q["prompt"]["fast"] and q["prompt"]["text"] is None
                assert len({c["text"] for c in q["choices"]}) == 4


def test_kana_sets_are_stamped_when_done(client):
    client.post("/api/learn/complete", json={"item": "kana/h1", "correct": 5, "total": 5})
    path = client.get("/api/learn/course?lang=ja").json()["path"]
    assert path[0]["stamped_at"] is not None and path[1]["stamped_at"] is None


def test_course_shows_the_days_practised_this_week(client):
    data = client.get("/api/learn/course?lang=es&tz=60").json()
    assert data["practised"] == [] and len(data["today"]) == 10
    client.post("/api/learn/complete", json={"item": "es-01/words1", "correct": 5, "total": 5})
    data = client.get("/api/learn/course?lang=es&tz=60").json()
    assert data["practised"] == [data["today"]]
    assert client.get("/api/learn/course?lang=es&tz=9999").status_code == 400


def test_japanese_course_starts_with_kana_and_places_units_after_their_kana(client):
    path = client.get("/api/learn/course?lang=ja").json()["path"]
    ids = [n["id"] for n in path]
    assert ids[0] == "h1"
    assert ids.index("ja-01") == ids.index("h11") + 1
    assert ids.index("ja-02") > ids.index("k6")


def test_unknown_language_and_unit(client):
    assert client.get("/api/learn/course?lang=xx").status_code == 400
    assert client.get("/api/learn/unit/es-99").status_code == 404
    assert client.get("/api/learn/lesson/es-01/nope").status_code == 404
    assert client.get("/api/learn/kana/h99").status_code == 404


def test_lesson_and_completion_flow(client):
    lesson = client.get("/api/learn/lesson/es-01/words1").json()
    assert lesson["item"] == "es-01/words1" and lesson["items"]
    r = client.post("/api/learn/complete", json={"item": "es-01/words1", "correct": 18, "total": 20})
    assert {k: v for k, v in r.json().items() if k != "place"} == {"ok": True, "cards_added": 3, "score": 0.9}
    # Again: no duplicate cards, but the attempt counts.
    r = client.post("/api/learn/complete", json={"item": "es-01/words1", "correct": 20, "total": 20})
    assert r.json()["cards_added"] == 0
    unit = client.get("/api/learn/unit/es-01").json()
    assert unit["lessons"][0] == {"id": "words1", "title": "Say your name", "done": True, "best": 1.0, "skipped": False}
    assert unit["done"] == 1
    course = client.get("/api/learn/course?lang=es").json()
    assert course["recommended"]["lesson"] == "words2"
    assert len(client.get("/api/review/due?lang=es").json()["cards"]) == 3
    progress = client.get("/api/progress?lang=es").json()
    assert progress["totals"]["lessons"] == 1
    assert sum(d["lessons"] for d in progress["activity"]) == 2


def test_kana_completion_adds_words_and_moves_on(client):
    r = client.post("/api/learn/complete", json={"item": "kana/h1", "correct": 9, "total": 10})
    assert r.json()["cards_added"] >= 3
    rec = client.get("/api/learn/course?lang=ja").json()["recommended"]
    assert rec == {"type": "kana", "id": "h2", "title": kana.set_by_id("h2")[1]}


def test_completion_rejects_unknown_items_and_caps_the_score(client):
    assert client.post("/api/learn/complete", json={"item": "es-01/x", "correct": 1, "total": 1}).status_code == 404
    assert client.post("/api/learn/complete", json={"item": "kana/zz", "correct": 1, "total": 1}).status_code == 404
    r = client.post("/api/learn/complete", json={"item": "es-02/words1", "correct": 50, "total": 10})
    assert r.json()["score"] == 1.0


def test_progress_is_per_learner(client):
    client.post("/api/learn/complete", json={"item": "es-01/words1", "correct": 1, "total": 1})
    with stranger(client):
        assert client.get("/api/learn/unit/es-01").json()["done"] == 0


def test_check_endpoint(client):
    r = client.post("/api/learn/check", json={"lang": "ja", "answer": "gakko", "accepted": ["がっこう"]})
    assert r.json()["verdict"] == "almost"
    r = client.post("/api/learn/check", json={"lang": "es", "answer": "x", "accepted": []})
    assert r.status_code == 422


def test_course_audio_is_cached_on_disk(client, tmp_path):
    word = content.units("es")[0].words[0].term
    r = client.get("/api/audio", params={"lang": "es", "text": word})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    files = list((tmp_path / "audio").rglob("*.wav"))
    assert len(files) == 1
    again = client.get("/api/audio", params={"lang": "es", "text": word})
    assert again.content == r.content
    client.get("/api/audio", params={"lang": "es", "text": word, "slow": True})
    client.get("/api/audio", params={"lang": "es", "text": word, "fast": True})
    assert len(list((tmp_path / "audio").rglob("*.wav"))) == 3


def test_speech_gets_quicker_along_the_course(client, monkeypatch):
    asked = []

    async def line(_tts, _cfg, _text, speed):
        asked.append(speed)
        return b"RIFF"

    monkeypatch.setattr("app.course.sound.line", line)

    def speeds(lang: str) -> list[float]:
        asked.clear()
        for how in ({}, {"fast": True}, {"slow": True}):
            word = content.units(lang)[0].words[0].term
            assert client.get("/api/audio", params={"lang": lang, "text": word, **how}).status_code == 200
        return list(asked)

    assert speeds("es") == [0.8, 1.0, 0.7]
    client.post("/api/learn/complete", json={"item": "es-03/words1", "correct": 1, "total": 1}).raise_for_status()
    assert speeds("es") == [0.9, 1.0, 0.7]
    client.put("/api/learn/known", json={"lang": "es", "known": ["es-01", "es-02", "es-05"]}).raise_for_status()
    assert speeds("es") == [1.0, 1.0, 0.7]
    client.put("/api/learn/known", json={"lang": "es", "known": ["es-10"]}).raise_for_status()
    assert speeds("es") == [1.1, 1.1, 0.7]  # never slower than natural, and "slowly" stays slow
    assert speeds("ja") == [0.8, 1.0, 0.7]


def test_other_audio_is_not_kept(client, tmp_path):
    r = client.get("/api/audio", params={"lang": "es", "text": "Una frase cualquiera"})
    assert r.status_code == 200
    assert not list((tmp_path / "audio").rglob("*.wav"))


@pytest.mark.parametrize("answer,expected", [
    ("よろしくお願いします", "よろしくおねがいします。"),  # typed with an IME: kanji + okurigana
    ("私は学生です", "わたしは がくせいです。"),
    ("お茶をください", "おちゃを ください。"),
])
def test_japanese_answers_typed_in_kanji(answer, expected):
    assert check("ja", answer, [expected])["verdict"] == "correct"


@pytest.mark.parametrize("text,roma", [
    ("ありがとうございます。", "arigatou gozaimasu."),
    ("よろしくおねがいします。", "yoroshiku onegai shimasu."),
    ("スペインから きました。", "supein kara kimashita."),
    ("にほんじんですか。", "nihonjin desu ka."),
    ("ちょっと まって ください", "chotto matte kudasai"),
    ("きってを ください", "kitte o kudasai"),
    ("これは ほんじゃ ありません", "kore wa hon ja arimasen"),
])
def test_romaji_is_spaced_like_a_textbook(text, roma):
    assert ja_romaji(text) == roma


@pytest.mark.parametrize("text,roma", [
    ("どうも ありがとうございます。", "doumo arigatou gozaimasu."),
    ("おはようございます。", "ohayou gozaimasu."),
    ("かさ", "kasa"),
    ("うみで およいだ ことが ありますか。", "umi de oyoida koto ga arimasu ka."),
    ("どうしましたか。", "dou shimashita ka."),
    ("いま 何を していますか。", "ima nani o shite imasu ka."),
    ("何を 食べ___か。", "nani o tabe___ ka."),
    ("___ かさを ください。", "___ kasa o kudasai."),
    ("アメリカじんです___。", "amerikajin desu___."),
    ("いいえ、___。", "iie, ___."),
    ("しゃしんを とっても いいですか。", "shashin o totte mo ii desu ka."),
    ("とっても おいしいです。", "tottemo oishii desu."),
])
def test_romaji_spacing_of_short_words_and_set_phrases(text, roma):
    assert ja_romaji(text) == roma


@pytest.mark.parametrize("text,roma", [
    ("パーティー", "paatii"), ("ファイル", "fairu"), ("ウィスキー", "wisukii"), ("スパゲッティ", "supagetti"),
    ("チェック", "chekku"), ("ディナー", "dinaa"), ("パーティーに 来る？", "paatii ni kuru?"),
])
def test_romaji_of_sounds_from_other_languages(text, roma):
    assert ja_romaji(text) == roma
    assert check("ja", roma, [text])["verdict"] == "correct"


@pytest.mark.parametrize("set_id", kana.SET_IDS)
def test_kana_choices_never_sound_the_same(set_id):
    sound = {k: r for s in kana.SETS for k, r in s[3]}
    for seed in range(40):
        for i in exercises.kana_lesson(set_id, seed):
            if i["kind"] == "choose":
                texts = [c["text"] for c in i["choices"]]
                heard = [sound.get(t, t) for t in texts]
                assert len(texts) >= 3 and len(set(heard)) == len(heard), i


def _said(piece: dict) -> str:
    text = "".join(s["furi"] or s["t"] for s in piece["ruby"]) if piece.get("ruby") else piece["text"]
    return re.sub(r"[\s、。？！「」]", "", text)


def test_furigana_of_a_piece_is_the_one_it_has_in_the_sentence():
    """何, 中, 上 and 十分 are read differently on their own."""
    from app.course.content import Cloze, Phrase
    from app.course.exercises import Ctx, build_sentence, gap

    def ctx():
        return Ctx("ja", random.Random(0))

    item = gap(ctx(), Cloze(sentence="本は かばんの 中___ あります。", options=["に", "を"], answer=0, en="x", explain="x"))
    assert _said(item["prompt"]) == "ほんはかばんのなか___あります"
    assert "naka" in item["prompt"]["roma"]
    item = gap(ctx(), Cloze(sentence="___が いちばん はやいですか。", options=["だれ", "何"], answer=0, en="x", explain="x"))
    assert {_said(c) for c in item["choices"]} == {"だれ", "なに"}
    assert "nani" in {c["roma"] for c in item["choices"]}
    phrase = Phrase(text="何を 食べますか。", en="x", tokens=["何", "を", "食べます", "か"])
    item = build_sentence(ctx(), phrase, [phrase])
    assert item["tile_ruby"]["何"][0]["furi"] == "なに"

    for unit in content.units("ja"):
        for g in unit.grammar:
            for c in g.practice:
                item = gap(ctx(), c)
                right = item["choices"][item["answer"]]
                assert _said(item["prompt"]).replace("___", _said(right)) == _said(item["full"]), c.sentence


@pytest.mark.parametrize("lang,variant", COURSES)
def test_no_word_is_taught_twice(lang, variant):
    from app.store import term_key

    keys = [term_key(w.term, lang) for u in content.units(lang, variant) for w in u.words]
    assert len(keys) == len(set(keys)), sorted({k for k in keys if keys.count(k) > 1})


@pytest.mark.parametrize("term,said", [
    ("¿cómo te llamas?", "¿Cuál es tu nombre?"), ("mucho gusto", "encantada"), ("¿cuánto cuesta?", "¿Cuánto es?"),
    ("volver", "regresar"), ("el médico", "doctor"), ("rojo", "roja"),
])
def test_another_right_word_is_accepted(term, said):
    word = next(w for u in content.units("es") for w in u.words if w.term == term)
    assert check("es", said, exercises.accepted_words("es", word))["verdict"] == "correct"


@pytest.mark.parametrize("lang,variant", COURSES)
def test_a_right_word_is_never_a_wrong_choice(lang, variant):
    for unit in content.units(lang, variant):
        words = {w.meaning: w for w in unit.words if w.accept}
        for seed in range(4):
            for lesson in exercises.LESSON_IDS:
                for i in exercises.unit_lesson(unit, lesson, seed):
                    if i["kind"] == "choose" and i["prompt"]["text"] in words:
                        assert not set(words[i["prompt"]["text"]].accept) & {c["text"] for c in i["choices"]}, i


@pytest.mark.parametrize("lang,variant", COURSES)
def test_meanings_are_distinct_so_choices_are_fair(lang, variant):
    meanings = [w.meaning.lower() for u in content.units(lang, variant) for w in u.words]
    assert len(meanings) == len(set(meanings)), sorted({m for m in meanings if meanings.count(m) > 1})


@pytest.mark.parametrize("text,roma", [
    ("かいしゃを 休みます。", "kaisha o yasumimasu."),        # not "ka isha" (doctor)
    ("しゅうまつに 何を しましたか。", "shuumatsu ni nani o shimashita ka."),
    ("よろしくおねがいします。", "yoroshiku onegai shimasu."),
    ("あしたは 雨だと 思います。", "ashita wa ame da to omoimasu."),
    ("学生だった。", "gakusei datta."),
])
def test_romaji_keeps_course_words_whole(text, roma):
    assert ja_romaji(text) == roma


@pytest.mark.parametrize("answer,accepted,verdict", [
    ("Tengo 20 años", ["Tengo veinte años."], "correct"),
    ("Son 35 pesos", ["Son treinta y cinco pesos."], "correct"),
    ("Vuelvo a casa a las 6", ["Vuelvo a casa a las seis."], "correct"),
    ("Tengo 21 años", ["Tengo veinte años."], "wrong"),
])
def test_spanish_numbers_may_be_typed_as_digits(answer, accepted, verdict):
    assert check("es", answer, accepted)["verdict"] == verdict


def test_mount_fuji_typed_in_kanji():
    assert check("ja", "富士山に のぼりたいです", ["ふじさんに のぼりたいです。"])["verdict"] == "correct"


def test_who_started_from_nothing_never_guesses():
    """They would only be picking at random (the owner's testers, 1 Jan 2027)."""
    for u in ALL_UNITS:
        for lesson in exercises.LESSON_IDS:
            items = exercises.unit_lesson(u, lesson)
            assert not any(i.get("guess") for i in items), (u.id, lesson)
            if not u.scenes:
                _each_word_is_taught_before_it_is_asked(items, {w.term for w in exercises.lesson_terms(u, lesson)}, False)


def test_only_who_was_placed_past_the_first_units_guesses(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paywall", False)

    def guesses(unit="es-08"):
        return sum(bool(i.get("guess")) for i in client.get(f"/api/learn/lesson/{unit}/words1").json()["items"])

    def placed(n):
        known = [f"es-0{i}" for i in range(1, n + 1)]
        assert client.put("/api/learn/known", json={"lang": "es", "known": known}).status_code == 200

    assert guesses() == 0
    placed(3)
    assert guesses() == 0  # a few words of hello don't make a guess worth it
    placed(4)
    assert guesses() > 3 and guesses("es-05") > 3


def test_later_words_are_guessed_before_they_are_taught():
    for lang in ("es", "ja"):
        for u in content.units(lang):
            for part in ("words1", "words2"):
                items = exercises.unit_lesson(u, part, guess=True)
                guesses = [i for i in items if i.get("guess")]
                if u.less_help:
                    continue  # an episode: tested above
                if u.scenes or u.order < exercises.GUESS_FROM:
                    assert not guesses
                    continue
                assert {g["term"] for g in guesses} == {w.term for w in exercises.lesson_terms(u, part)}
                for g in guesses:
                    card = items[items.index(g) + 1]  # a wrong guess goes straight to it
                    assert card["info"]["type"] == "word" and card["term"] == g["term"]
                    # Two kinds of question must be left, or a word could never be done with.
                    assert any(i.get("term") == g["term"] and i["skill"] not in ("meaning", "intro") for i in items)


def test_a_mission_turn_is_heard_or_read(client, monkeypatch):
    url = "/api/learn/mission/es-05/start"
    assert client.post(url, params={"text": "Un café con leche"}).json() == {"heard": "Un café con leche", "go": "no-milk"}
    assert client.post(url, params={"text": "banana"}).json()["go"] is None

    async def says(audio, lang, hint=''):
        assert (audio, lang) == (b"wav", "es")
        return " Quiero agua. "

    monkeypatch.setattr(app.state.providers[0], "transcribe", says)
    assert client.post(url, content=b"wav").json() == {"heard": "Quiero agua.", "go": "more"}
    assert client.post(url).status_code == 400
    assert client.post("/api/learn/mission/es-05/nope", content=b"wav").status_code == 404
    assert client.post("/api/learn/mission/es-04/start", content=b"wav").status_code == 404
    assert client.post("/api/learn/mission/es-99/start", content=b"wav").status_code == 404
