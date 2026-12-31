"""Spanish of Spain and of Latin America: one course, resolved per variant. The
shared content checks in test_course run for both; these check what differs."""

import re

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.course import content, exercises
from app.course.answers import check
from app.languages import default_variant, find_variant, language_config, variants
from app.main import app

SPAIN, LATAM = "es-ES", "es-419"

# Words each side uses where the other says something else. A resolved course
# may still accept the other side's word (other_forms), but never teaches it.
LATAM_ONLY = {"celular", "carro", "computadora", "boleto", "mesero", "jugo", "papas", "manejar"}
SPAIN_ONLY = {"móvil", "coche", "ordenador", "billete", "camarero", "zumo", "patatas", "conducir",
              "vosotros", "habéis", "tenéis", "sois", "estáis",
              "vuestro", "vuestra", "vuestros", "vuestras", "hicisteis", "comisteis", "fuisteis",
              "os", "levantáis", "acostáis", "ayudáis", "quedamos",
              "venid", "esperad", "abrid", "tuerce"}


def _taught(unit):
    """Every Spanish text the unit shows or plays, not counting other_forms."""
    for w in unit.words:
        yield w.term
        yield w.example
    for g in unit.grammar:
        yield from (t for t, _ in g.examples)
        for c in g.practice:
            yield c.sentence
            yield from c.options
    for p in unit.phrases:
        yield p.text
        yield from p.accept
    for line in unit.dialogue:
        yield line.speaker
        yield line.text


def _words(unit):
    return {w for text in _taught(unit) for w in re.findall(r"[a-záéíóúñü]+", text.lower())}


def test_spanish_defaults_to_latin_america_and_japanese_has_no_variants():
    assert default_variant("es") == LATAM
    assert find_variant("es", None).code == LATAM
    assert find_variant("es", "xx").code == LATAM
    assert find_variant("es", SPAIN).code == SPAIN
    assert variants("ja") == () and find_variant("ja", SPAIN) is None


def test_each_variant_speaks_with_its_own_accent():
    # espeak's "es" is Castilian (θ in "gracias"); "es-419" says it with s.
    assert language_config("es").tts_lang == "es-419"
    assert language_config("es", SPAIN).tts_lang == "es"
    assert language_config("es", SPAIN).variant == SPAIN
    assert "vosotros" in language_config("es", SPAIN).prompt_addendum
    assert language_config("ja").variant is None


@pytest.mark.parametrize("variant,foreign", [(SPAIN, LATAM_ONLY), (LATAM, SPAIN_ONLY)])
def test_a_variant_never_teaches_the_other_ones_words(variant, foreign):
    for unit in content.units("es", variant):
        assert unit.variant == variant
        clash = _words(unit) & foreign
        assert not clash, (unit.id, variant, clash)


def test_overrides_change_what_spain_learns():
    latam = {u.id: u for u in content.units("es", LATAM)}
    spain = {u.id: u for u in content.units("es", SPAIN)}
    assert latam.keys() == spain.keys()
    changed = [i for i in latam if latam[i].model_dump() != spain[i].model_dump()]
    assert {"es-16", "es-17", "es-18"} <= set(changed)
    terms = {w.term for u in spain.values() for w in u.words}
    assert {"el billete", "el móvil"} <= terms
    assert not {"el boleto", "el celular"} & terms


def test_the_other_variants_words_are_kept_as_other_forms():
    spain = next(w for u in content.units("es", SPAIN) for w in u.words if w.term == "el móvil")
    latam = next(w for u in content.units("es", LATAM) for w in u.words if w.term == "el celular")
    assert spain.other_forms == ["el celular"]
    assert latam.other_forms == ["el móvil"]
    # Items that read the same on both sides carry none.
    same = content.units("es", SPAIN)[0].words[0]
    assert same.other_forms == []


def test_override_tables_are_not_part_of_the_resolved_course():
    for variant in (SPAIN, LATAM):
        for unit in content.units("es", variant):
            dumped = unit.model_dump()
            assert "es_ES" not in str(dumped.keys())
            for w in unit.words:
                assert "es_ES" not in w.model_dump() and "other_forms" not in w.model_dump()


def test_a_bad_override_field_is_refused():
    with pytest.raises(ValueError):
        content.Word.model_validate({
            "term": "el carro", "meaning": "the car", "example": "Mi carro.", "example_en": "My car.",
            "es_ES": {"trem": "el coche"},
        })
    with pytest.raises(ValueError):
        content.Word.model_validate({
            "term": "el carro", "meaning": "the car", "example": "Mi carro.", "example_en": "My car.",
            "es_ES": {},
        })


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_typed_items_carry_the_other_variants_words(variant):
    seen = 0
    for unit in content.units("es", variant):
        others = {w.term: w.other_forms for w in unit.words if w.other_forms}
        others |= {p.text: p.other_forms for p in unit.phrases if p.other_forms}
        all_other = {f for forms in others.values() for f in forms}
        for seed in range(12):
            for lesson in exercises.LESSON_IDS:
                for i in exercises.unit_lesson(unit, lesson, seed):
                    if i["kind"] == "type" and i["skill"] != "listening" and i["accepted"][0] in others:
                        assert set(others[i["accepted"][0]]) <= set(i["also"]), i
                        seen += 1
                    if i["kind"] == "choose":  # never offered as a wrong answer
                        assert not all_other & {c["text"] for c in i["choices"]}, i
    assert seen, "some differing word or phrase is practised by typing"


def test_the_other_variants_word_counts_with_a_note():
    r = check("es", "el celular", ["el móvil"], ["el celular"], "Spain", "Latin America")
    assert r["verdict"] == "correct" and r["expected"] == "el móvil"
    assert "Latin America" in r["note"] and "Spain" in r["note"]
    r = check("es", "celular", ["el móvil"], ["el celular", "celular"], "Spain", "Latin America")
    assert r["verdict"] == "correct"
    # The learner's own form needs no note, and a wrong answer stays wrong.
    assert check("es", "el móvil", ["el móvil"], ["el celular"], "Spain", "Latin America")["note"] == ""
    assert check("es", "el coche", ["el móvil"], ["el celular"], "Spain", "Latin America")["verdict"] == "wrong"


def test_every_variants_lesson_audio_is_course_audio():
    texts = exercises.course_texts("es")
    for variant in (SPAIN, LATAM):
        for unit in content.units("es", variant):
            for w in unit.words:
                assert w.term in texts and w.example in texts, (variant, w.term)


# -- API ---------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "variants.db"))
    monkeypatch.setattr(main_module.settings, "paywall", False)  # later units are Plus
    monkeypatch.setattr(main_module.settings, "audio_cache_dir", str(tmp_path / "audio"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def test_profile_shows_the_choice_and_saves_it(client):
    p = client.get("/api/profile", params={"lang": "es"}).json()
    assert p["variant"] == LATAM and p["variant_chosen"] is False
    assert [v["code"] for v in p["variants"]] == [LATAM, SPAIN]
    r = client.put("/api/profile/variant", json={"lang": "es", "variant": SPAIN})
    assert r.status_code == 200 and r.json()["variant"] == SPAIN
    p = client.get("/api/profile", params={"lang": "es"}).json()
    assert p["variant"] == SPAIN and p["variant_chosen"] is True
    ja = client.get("/api/profile", params={"lang": "ja"}).json()
    assert ja["variant"] is None and ja["variants"] == []


@pytest.mark.parametrize("body", [
    {"lang": "es", "variant": "es-MX"},
    {"lang": "ja", "variant": SPAIN},
    {"lang": "fr", "variant": SPAIN},
])
def test_an_unknown_variant_is_refused(client, body):
    assert client.put("/api/profile/variant", json=body).status_code == 400


def test_lessons_follow_the_chosen_variant_and_progress_is_shared(client):
    def terms():
        lesson = client.get("/api/learn/lesson/es-18/words2").json()
        return lesson["variant"], {i.get("term") for i in lesson["items"] if i["kind"] == "info"}

    variant, before = terms()
    assert variant == LATAM
    done = client.post("/api/learn/complete", json={"item": "es-01/words1", "correct": 9, "total": 10})
    assert done.status_code == 200
    client.put("/api/profile/variant", json={"lang": "es", "variant": SPAIN})
    variant, after = terms()
    assert variant == SPAIN
    assert ("el celular" in before) == ("el móvil" in after)
    assert "el celular" not in after
    course = client.get("/api/learn/course", params={"lang": "es"}).json()
    assert course["variant"] == SPAIN and course["variant_chosen"] is True
    assert [v["region"] for v in course["variants"]] == ["Latin America", "Spain"]
    first = next(n for n in course["path"] if n["id"] == "es-01")
    assert first["done"] >= 1


def test_check_uses_the_learners_region(client):
    body = {"lang": "es", "answer": "el móvil", "accepted": ["el celular"], "also": ["el móvil"]}
    r = client.post("/api/learn/check", json=body).json()
    assert r["verdict"] == "correct" and "Spain" in r["note"]
    client.put("/api/profile/variant", json={"lang": "es", "variant": SPAIN})
    body = {"lang": "es", "answer": "el celular", "accepted": ["el móvil"], "also": ["el celular"]}
    r = client.post("/api/learn/check", json=body).json()
    assert r["verdict"] == "correct" and "Latin America" in r["note"]


def test_each_accent_is_cached_apart(client, tmp_path):
    word = content.units("es")[0].words[0].term
    a = client.get("/api/audio", params={"lang": "es", "text": word})
    b = client.get("/api/audio", params={"lang": "es", "text": word, "variant": SPAIN})
    c = client.get("/api/audio", params={"lang": "es", "text": word, "variant": LATAM})
    assert a.status_code == b.status_code == c.status_code == 200
    assert len(list((tmp_path / "audio").rglob("*.wav"))) == 2  # default is LatAm
    assert client.get("/api/audio", params={"lang": "es", "text": word, "variant": "xx"}).status_code == 400
    assert client.get("/api/audio", params={"lang": "ja", "text": "ねこ", "variant": SPAIN}).status_code == 400
    # Without a variant in the address, the learner's own accent is used.
    client.put("/api/profile/variant", json={"lang": "es", "variant": SPAIN})
    assert client.get("/api/audio", params={"lang": "es", "text": word}).content == b.content
    assert len(list((tmp_path / "audio").rglob("*.wav"))) == 2


def test_deleting_the_account_forgets_the_choice(client):
    client.put("/api/profile/variant", json={"lang": "es", "variant": SPAIN})
    store = main_module.app.state.store
    with store._conn() as conn:
        user = conn.execute("SELECT user_id FROM course_settings").fetchone()[0]
    assert store.get_variant(user, "es") == SPAIN
    assert store.delete_user(user)["course_settings"] == 1
    assert store.get_variant(user, "es") is None


def test_a_word_card_says_how_other_regions_say_it():
    def notes(variant, uid, lesson):
        items = exercises.unit_lesson(content.unit(uid, variant), lesson)
        return {i["info"]["term"]: i["info"]["note"] for i in items if (i.get("info") or {}).get("type") == "word"}

    latam, spain = ({**notes(v, "es-17", "words1"), **notes(v, "es-17", "words2")} for v in (LATAM, SPAIN))
    assert "pasaje" in latam["el boleto"]
    assert spain["el billete"] is None  # Latin America's note isn't shown in Spain
    assert latam["el autobús"] != spain["el autobús"]


def test_talking_to_several_people_differs():
    latam, spain = (" ".join(_taught(content.unit("es-19", v))) for v in (LATAM, SPAIN))
    assert "ustedes" in latam and "¿Qué hiciste hoy?" in latam
    assert "ustedes" not in spain.lower() and "¿Qué has hecho hoy?" in spain
    for form in ("vosotros", "sois", "tenéis", "habéis"):
        assert form in spain and form not in latam
    # and the other side's way is right too, with a note
    asked = next(p for p in content.unit("es-19", SPAIN).phrases if p.text == "¿De dónde sois?")
    assert "¿De dónde son ustedes?" in asked.other_forms


def test_what_several_people_did_differs():
    latam, spain = (_words(content.unit("es-20", v)) for v in (LATAM, SPAIN))
    assert {"comimos", "comieron", "nuestro"} <= latam & spain
    assert {"comisteis", "hicisteis", "fuisteis", "vuestras"} <= spain - latam
    assert "ustedes" in latam - spain


def test_us_and_them_differ_only_where_spain_says_os():
    latam, spain = (_words(content.unit("es-21", v)) for v in (LATAM, SPAIN))
    assert {"nos", "les", "le", "levantamos"} <= latam & spain
    assert {"os", "levantáis", "ayudáis"} <= spain - latam
    assert {"ustedes", "ayudan"} <= latam - spain


def test_commands_to_several_people_differ():
    latam, spain = (_words(content.unit("es-22", v)) for v in (LATAM, SPAIN))
    assert {"ven", "dime", "haz", "espere"} <= latam & spain
    assert {"venid", "esperad", "abrid"} <= spain - latam
    assert {"vengan", "esperen", "abran"} <= latam - spain
