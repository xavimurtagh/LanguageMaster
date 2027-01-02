"""The wrong answers beside the right one (app/course/choices.py), and what a card says about a verb form."""

import random
import re
from types import SimpleNamespace

import pytest

from app.course import choices, content, exercises, grammar

COURSES = [("es", "es-419"), ("es", "es-ES"), ("ja", None)]


def words():
    return [(u, w) for l, v in COURSES for u in content.units(l, v) for w in u.words]


def rivals(unit, word, seed=0):
    return choices.rivals(SimpleNamespace(rng=random.Random(seed)), unit, word)


def word(unit_id, term):
    unit = content.unit(unit_id)
    return unit, next(w for w in unit.words if w.term == term)


def test_three_wrong_answers_and_none_of_them_right():
    for unit, w in words():
        others = rivals(unit, w)
        assert len({o.term for o in others} | {w.term}) == len({o.meaning for o in others} | {w.meaning}) == 4, w.term
        assert not any(choices.both_right(w, o) for o in others), w.term


def test_i_want_isnt_given_away_by_coffee_and_tea():
    for seed in range(20):
        assert {choices.kind(o) for o in rivals(*word("es-05", "quiero"), seed)} == {"person"}
        assert {o.term for o in rivals(*word("es-05", "el té"), seed)} < {"el café", "el agua", "la leche", "el pan", "la cuenta"}
        assert {choices.kind(o) for o in rivals(*word("ja-05", "食べます"), seed)} == {"action"}


@pytest.mark.parametrize("a, b", [("soy", "estoy"), ("¿cómo estás?", "¿qué tal?"), ("tu", "su"), ("dar", "regalar"), ("conocer", "verse")])
def test_words_that_could_both_be_right_never_stand_together(a, b):
    words = {w.term: w for u in content.units("es") for w in u.words}
    assert choices.both_right(words[a], words[b]) and choices.both_right(words[b], words[a])


def test_tired_for_a_man_and_for_a_woman_can_be_told_apart():
    words = {w.term: w for u in content.units("es") for w in u.words}
    assert not choices.both_right(words["cansado"], words["cansada"])


# -- verb forms ------------------------------------------------------------------


@pytest.mark.parametrize("variant", ["es-419", "es-ES"])
def test_a_conjugated_word_says_which_form_it_is(variant):
    forms = {f.replace("|", "") for v in grammar.shelf("es").table.verbs for f in v.said_in("now")}
    for u in content.units("es", variant):
        for w in u.words:
            if choices.kind(w) in ("person", "command") or set(re.findall(r"\w+", w.term.lower())) & forms:
                assert w.form, f"{u.id} {w.term}"


def test_what_a_card_says_about_a_form_is_true_of_it():
    for unit, w in words():
        if "In the example, " in w.form:  # it speaks of a word that is really there, in this variant too
            shown = re.search(r"In the example, \*([^*]+)\*", w.form)[1]
            assert shown in w.example.lower(), w.term
        for n in re.findall(r"(?<!as in )unit (\d+)", w.form):  # a later unit, that exists
            assert unit.order < int(n) <= len(content.units(unit.lang, unit.variant)), w.term


def test_the_card_and_the_guess_both_carry_it():
    unit, w = word("es-11", "¿quieres…?")
    items = exercises.unit_lesson(unit, "words2", guess=True)
    mine = [i for i in items if i.get("term") == w.term]
    assert next(i for i in mine if i["kind"] == "info")["info"]["form"] == w.form
    assert next(i for i in mine if i.get("guess"))["form"] == w.form  # a right guess drops the card
