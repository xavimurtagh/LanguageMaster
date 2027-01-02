"""Turns course content into lessons of exercises - by code, not by a model.

Each unit becomes five lessons: story-first ones where the unit has scenes (listen,
learn its words and say them, hold a conversation), otherwise two of words, then
grammar, phrases and conversation. Each kana set is one lesson. Exercises are shuffled from a seed, so a retry
can mix things up while a given seed always gives the same lesson (testable,
and cache-friendly).

Exercise kinds the player understands:
  info    - a card that teaches (word, a set of pictures, grammar point, dialogue, kana)
  choose  - pick one of several choices; `answer` is the index. With `guess`, the word
            hasn't been taught yet: its card follows and is dropped if the guess is right
  tiles   - build a sentence from word tiles; `answer` is the token list
  type    - type the answer; checked on the server (`accepted`)
  speak   - say it; the pronunciation coach listens (never blocks progress). With a
            `cue`, it's the learner's turn in a conversation; with `recall`, the words
            stay hidden until asked for
  mission - a conversation whose next turn depends on what the learner says (`fits`)

A number or a time has a picture (`pic`, content.Pictured). On the prompt it is part of the question, on a
choice it is the answer to pick, and on the item it comes back after every answer, as a reminder.
"""

import random
import re
import unicodedata
from dataclasses import dataclass

from app.config import settings
from app.course import choices, content, deck, kana
from app.course.answers import ja_romaji
from app.tutor.ruby import annotate
from app.course.content import Cloze, Line, MissionTurn, Phrase, PictureSet, Row, Scene, SceneCheck, Turn, Unit, Word
from app.course.content import Story
from app.languages import CastVoice
from app.languages import variants as lang_variants

# Everyone in the course has a voice of their own (languages.PITCH); a new name must be added here.
VOICES: dict[str, CastVoice] = {
    "Ana": "f", "Lucía": "f2", "Sofía": "f3", "Eva": "f3", "Marta": "f",
    "Camila": "f3", "Clienta": "f", "Elena": "f2", "Médica": "f2", "Paula": "f", "Sara": "f3", "Valeria": "f",
    "Vendedora": "f2",
    "Carlos": "m", "Pedro": "m2", "Luis": "m2", "Diego": "m3",
    "Andrés": "m", "Camarero": "m2", "Cliente": "m", "Javier": "m", "Lucas": "m3", "Martín": "m", "Mateo": "m3",
    "Mesero": "m2", "Pablo": "m3", "Paciente": "m", "Tom": "m3", "Tomás": "m2",
    "アナ": "f", "ゆみ": "f3", "てんいん": "f3", "フロント": "f2", "おかあさん": "f2",
    "けん": "m", "ケン": "m", "たなか": "m2", "えきいん": "m3", "やまだ": "f3",
}


def voice_of(speaker: str) -> CastVoice:
    return VOICES[speaker]


LESSONS = [
    ("words1", "New words"),
    ("words2", "More words"),
    ("grammar", "How it works"),
    ("phrases", "Phrases"),
    ("dialogue", "Conversation"),
]
LESSON_IDS = [k for k, _ in LESSONS]


def lessons(unit: Unit) -> list[tuple[str, str]]:
    """(id, title) of a unit's lessons. The ids are the same in every unit, so
    progress survives when a unit gets scenes."""
    titles = {s.lesson: s.title for s in unit.scenes}
    if unit.less_help:
        titles |= {"phrases": unit.retell.title, "dialogue": unit.mission.title}
    return [(k, titles.get(k, title)) for k, title in LESSONS]


@dataclass
class Ctx:
    lang: str
    rng: random.Random
    n: int = 0

    def next_id(self, kind: str) -> str:
        self.n += 1
        return f"{kind}-{self.n}"


def _roma(lang: str, text: str) -> str | None:
    return ja_romaji(text) if lang == "ja" else None


_KANJI = re.compile(r"[\u3400-\u9fff々]")


def _ruby(lang: str, text: str) -> list[dict] | None:
    """Furigana segments, only for Japanese text that has kanji."""
    if lang != "ja" or not _KANJI.search(text):
        return None
    return annotate(text, "ja")


def _part(lang: str, whole: str, begin: int, end: int) -> dict:
    """A piece of a sentence, read as it is read there: 何 is なに in 何を食べますか and
    なん in 何ですか, and nothing but the sentence can tell."""
    text = whole[begin:end]
    alone = _t(lang, text)
    if "ruby" not in alone:
        return alone
    cut, at = [], 0
    for seg in annotate(whole, lang) or []:
        start, at = at, at + len(seg["t"])
        if at <= begin or start >= end:
            continue
        if start < begin or at > end:
            if seg["furi"]:
                return alone  # one reading runs across the edge: it can't be divided
            seg = {**seg, "t": whole[max(start, begin):min(at, end)]}
        cut.append(seg)
    said = lambda segs: "".join(s["furi"] or s["t"] for s in segs)
    if said(cut) == said(alone["ruby"]):
        return alone
    return {**alone, "ruby": cut, "roma": _roma(lang, said(cut))}


def _t(lang: str, text: str) -> dict:
    """A piece of target-language text, with romaji (and furigana over any
    kanji) for Japanese."""
    out = {"text": text, "lang": lang, "roma": _roma(lang, text)}
    ruby = _ruby(lang, text)
    if ruby:
        out["ruby"] = ruby
    return out


said, part = _t, _part  # for the parts of the course outside the lessons (phrases.py, grammar.py)


def _en(text: str) -> dict:
    return {"text": text, "lang": "en", "roma": None}


def _choose(ctx: Ctx, skill, instruction, prompt, right: dict, wrong: list[dict], **extra) -> dict:
    choices = [right, *wrong]
    ctx.rng.shuffle(choices)
    return {
        "id": ctx.next_id("choose"),
        "kind": "choose",
        "skill": skill,
        "instruction": instruction,
        "prompt": prompt,
        "choices": choices,
        "answer": choices.index(right),
        **extra,
    }


def _pick(ctx: Ctx, pool: list, exclude, k: int = 3) -> list:
    seen = set(exclude)
    unique = []
    for item in pool:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    near, far = unique[:12], unique[12:]  # same unit first: harder, more useful
    ctx.rng.shuffle(near)
    ctx.rng.shuffle(far)
    return (near + far)[:k]


# -- pictures of numbers and times -------------------------------------------


def _pic(pic: str) -> dict:
    return {"pic": pic} if pic else {}


def _sort(pic: str) -> str | None:
    """Numbers are only asked beside numbers, and times beside times."""
    return None if pic in ("", "?") else "time" if ":" in pic else "number"


def _taught(unit: Unit, lesson: str) -> list[Word | PictureSet]:
    """What a lesson teaches, in order: its words, each set of pictures in its place."""
    sets = [s for s in unit.sets if s.lesson == lesson]
    words = [x for w in lesson_terms(unit, lesson) for x in (*(s for s in sets if s.before == w.term), w)]
    return [*words, *(s for s in sets if s.before is None)]


def _row(w: Word) -> Row:
    return Row(text=w.term, en=w.meaning, pic=w.pic)


def _numbers_met(unit: Unit, lesson: str, last: str | None = None) -> list[Row]:
    """The unit's numbers up to this lesson, or up to the word `last` in it."""
    rows: list[Row] = []
    for x in (x for l in LESSON_IDS[:LESSON_IDS.index(lesson) + 1] for x in _taught(unit, l)):
        rows += x.rows if isinstance(x, PictureSet) else [_row(x)]
        if isinstance(x, Word) and x.term == last:
            break
    return list({r.text: r for r in rows if _sort(r.pic) == "number"}.values())


def _wrong(ctx: Ctx, unit: Unit, w: Word) -> list[Row]:
    """The three wrong answers for a word, with their pictures where its own has one."""
    sort = _sort(w.pic)
    if sort is None:
        return [Row(text=r.term, en=r.meaning, pic="") for r in choices.rivals(ctx, unit, w)]
    pool = [_row(x) for x in unit.words if _sort(x.pic) == sort]
    if sort == "number":
        met = _numbers_met(unit, w.lesson or "words1", w.term)
        pool = met if len(met) > 3 else pool  # the first ones have too few before them
    return _three(ctx, _row(w), pool, close=sort == "number")


def _three(ctx: Ctx, right: Row, pool: list[Row], close: bool) -> list[Row]:
    """`close`: the ones that begin alike (seis, siete, sesenta, setenta), then the last ones met."""
    others = [r for r in pool if r.pic != right.pic]
    if not close:
        return ctx.rng.sample(others, 3)
    late = others[-6:]
    return sorted(others, key=lambda r: (r.text[0] != right.text[0], r not in late, ctx.rng.random()))[:3]


def _meaning(r: Row) -> dict:
    """In English, with its picture: but not the empty clock, which only the right answer would have."""
    return {**_en(r.en), **(_pic(r.pic) if _sort(r.pic) else {})}


def _set_info(ctx: Ctx, s: PictureSet) -> dict:
    return {
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "intro",
        "info": {"type": "pictures", "title": s.title, "note": s.note or None,
                 "rows": [{**_t(ctx.lang, r.text), "en": r.en, "pic": r.pic, **({"kanji": r.kanji} if r.kanji else {})}
                          for r in s.rows]},
    }


def _ask_picture(ctx: Ctx, r: Row, pool: list[Row], heard: bool, close: bool = False) -> dict:
    """Hear it and pick its picture, or see the picture and pick what is said."""
    wrong, full = _three(ctx, r, pool, close), {**_t(ctx.lang, r.text), "en": r.en}
    if heard:
        return _choose(
            ctx, "listening", "Which one did you hear?",
            {"text": None, "lang": ctx.lang, "audio": r.text, "roma": None},
            _meaning(r), [_meaning(x) for x in wrong], full=full, **_pic(r.pic),
        )
    return _choose(
        ctx, "recall", "How do you say it?", _meaning(r),
        _t(ctx.lang, r.text), [_t(ctx.lang, x.text) for x in wrong], full=full, **_pic(r.pic),
    )


def _set_pool(unit: Unit, s: PictureSet) -> list[Row]:
    """What a picture of the set is asked beside: with numbers, the ones before it too."""
    if _sort(s.rows[0].pic) != "number":
        return s.rows
    met = _numbers_met(unit, s.lesson, s.before)
    return [r for r in met if r.text != s.before]


def _sets_again(ctx: Ctx, unit: Unit, lesson: str) -> list[dict]:
    """One more question about each set, later in the lesson."""
    sets = [s for s in unit.sets if s.lesson == lesson]
    return [_ask_picture(ctx, ctx.rng.choice(s.rows), _set_pool(unit, s), heard=bool(n % 2),
                         close=_sort(s.rows[0].pic) == "number") for n, s in enumerate(sets)]


# -- words -------------------------------------------------------------------


def _form(w: Word, example: str) -> str | None:
    """What to know about a verb form. Left out where it speaks of an example that isn't the one shown."""
    return w.form if w.form and ("In the example" not in w.form or example == w.example) else None


def _word_info(ctx: Ctx, w: Word, example: tuple[str, str] | None = None) -> dict:
    text, en = example or (w.example, w.example_en)
    return {
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "intro",
        "info": {
            "type": "word",
            "term": w.term,
            "ruby": _ruby(ctx.lang, w.term),
            "roma": _roma(ctx.lang, w.term),
            "meaning": w.meaning,
            "example": text,
            "example_ruby": _ruby(ctx.lang, text),
            "example_roma": _roma(ctx.lang, text),
            "example_en": en,
            "note": w.note or None,
            "form": _form(w, text),
            **_pic(w.pic),
        },
        "prompt": {"audio": _speakable(w.term), "lang": ctx.lang},
        "term": w.term,
    }


def _kanji_info(ctx: Ctx, k) -> dict:
    return {
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "intro",
        "info": {"type": "kanji", "kanji": k.char, "meaning": k.meaning,
                 "readings": k.readings, "words": k.words},
    }


def _speakable(term: str) -> str:
    return term.replace("〜", "")


def _pick_word(ctx: Ctx, unit: Unit, w: Word) -> dict:
    return _choose(
        ctx, "recall", "Pick the word", _meaning(_row(w)),
        _t(ctx.lang, w.term), [_t(ctx.lang, r.text) for r in _wrong(ctx, unit, w)],
        term=w.term, **_pic(w.pic),
    )


def _word_drills(ctx: Ctx, unit: Unit, words: list[Word], typed: int, guessed: bool) -> list[dict]:
    """Each word is picked for its meaning. Half of them are asked once more: by ear after a guess, which was
    about the meaning; else for the meaning, because they were asked by ear just after their card."""
    lang = ctx.lang
    out = []
    again = {w.term for w in ctx.rng.sample(words, (len(words) + 1) // 2)}
    for w in words:
        out.append(_pick_word(ctx, unit, w))
        if w.term not in again:
            continue
        if guessed:
            out.append(_choose(
                ctx, "listening", "What did you hear?",
                {"text": None, "lang": lang, "audio": _speakable(w.term), "roma": None},
                _t(lang, w.term), [_t(lang, r.text) for r in _wrong(ctx, unit, w)],
                term=w.term, **_pic(w.pic),
            ))
        else:
            out.append(_choose(
                ctx, "meaning", "What does this mean?", {**_t(lang, w.term), "audio": _speakable(w.term)},
                _meaning(_row(w)), [_meaning(r) for r in _wrong(ctx, unit, w)],
                term=w.term, **_pic(w.pic),
            ))
    ctx.rng.shuffle(out)
    # Typing comes last: recall is hardest once the words are familiar.
    typeable = [w for w in words if not w.term.startswith("〜")]
    for w in ctx.rng.sample(typeable, min(typed, len(typeable))):
        out.append(type_word(ctx, w))
    return out


def _also(lang: str, other_forms: list[str]) -> dict:
    """The other variant's way of saying it: accepted, with a note (see answers.check)."""
    forms = [f for o in other_forms for f in [o, *_article_free(lang, o)]]
    return {"also": forms} if forms else {}


def _article_free(lang: str, term: str) -> list[str]:
    """'el café' also accepts 'café' - the article is shown in the answer, though."""
    if lang != "es":
        return []
    first, _, rest = term.partition(" ")
    return [rest] if first.lower() in {"el", "la", "los", "las", "un", "una"} and rest else []


def accepted_words(lang: str, w: Word) -> list[str]:
    return [form for t in [w.term, *w.accept] for form in [t, *_article_free(lang, t)]]


def _type_instruction(lang: str) -> str:
    return "Type it in Japanese (kana or romaji)" if lang == "ja" else "Type it in Spanish"


# From this unit on, a new word may be guessed before it is taught: by who came with some of the language
# (docs/METHOD.md). Who started from nothing is taught first: guessing was a waste of their time.
GUESS_FROM = 5


def _guess_word(ctx: Ctx, unit: Unit, w: Word, example: tuple[str, str] | None = None) -> dict:
    """Met in a sentence before its card. The player drops the card and most drills after a
    right guess; a wrong one leads to the card and never counts as a mistake."""
    text, en = example or (w.example, w.example_en)
    return _choose(
        ctx, "meaning", "Take a guess: what does this mean?",
        {**_t(ctx.lang, w.term), "audio": _speakable(w.term)},
        _meaning(_row(w)), [_meaning(r) for r in _wrong(ctx, unit, w)], **_pic(w.pic),
        term=w.term, guess=True, form=_form(w, text), context=_t(ctx.lang, text), full={**_t(ctx.lang, text), "en": en},
    )


def _teach_word(ctx: Ctx, unit: Unit, w: Word, guess: bool, example: tuple[str, str] | None = None) -> list[dict]:
    """Guessed and then shown, or shown and then asked: one word at a time."""
    if guess:
        return [_guess_word(ctx, unit, w, example), _word_info(ctx, w, example)]
    return [_word_info(ctx, w, example), _hear_word(ctx, unit, w, "What does this mean?")]


def _teach(ctx: Ctx, unit: Unit, lesson: str, guess: bool) -> list[dict]:
    """The lesson's words and sets of pictures, each asked about at once. The unit's kanji come before the
    first word, which may use them: but not the ones a set has shown."""
    out = []
    shown = {k for s in unit.sets if s.lesson == lesson for r in s.rows for k in r.kanji}
    kanji = [k for k in unit.kanji if k.char not in shown] if lesson == "words1" else []
    for x in _taught(unit, lesson):
        if isinstance(x, Word):
            out += [_kanji_info(ctx, k) for k in kanji]
            kanji = []
            out += _teach_word(ctx, unit, x, guess)
            continue
        out.append(_set_info(ctx, x))
        pool = _set_pool(unit, x)
        out += [_ask_picture(ctx, r, pool, heard=n != 1) for n, r in enumerate(ctx.rng.sample(x.rows, 3))]
    return out


def _words_lesson(ctx: Ctx, unit: Unit, part: int, guess: bool) -> list[dict]:
    lesson = f"words{part}"
    new = lesson_terms(unit, lesson)
    guess = guess and unit.order >= GUESS_FROM
    items = _teach(ctx, unit, lesson, guess)
    drills = _word_drills(ctx, unit, new, typed=2, guessed=guess)
    for again in _sets_again(ctx, unit, lesson):
        drills.insert(ctx.rng.randrange(len(drills) - 1), again)
    if part == 2 and unit.kanji:  # and are checked once the words are known
        meanings = [k.meaning for k in unit.kanji] + [
            k.meaning for u in content.units(unit.lang, unit.variant) for k in u.kanji
        ]
        for k in unit.kanji:
            drills.append(_choose(
                ctx, "kanji", "What does this kanji mean?",
                {"text": k.char, "lang": "ja", "roma": None, "big": True},
                _en(k.meaning), [_en(m) for m in _pick(ctx, meanings, [k.meaning])],
            ))
    if part == 2:  # a quick look back at the first half
        first = lesson_terms(unit, "words1")
        for w in ctx.rng.sample(first, min(3, len(first))):
            drills.insert(ctx.rng.randrange(len(drills) - 1), _choose(
                ctx, "review", "Remember this one?", {**_t(ctx.lang, w.term), "audio": _speakable(w.term)},
                _meaning(_row(w)), [_meaning(r) for r in _wrong(ctx, unit, w)],
                term=w.term, **_pic(w.pic),
            ))
    return items + drills


# -- sentences ---------------------------------------------------------------


def _tile_ruby(lang: str, phrase: Phrase) -> dict[str, list[dict]]:
    """Furigana for a phrase's tiles, as they are read in the phrase."""
    out, at = {}, 0
    for t in content.phrase_tokens(phrase):
        begin = phrase.text.find(t, at)
        if begin < 0:
            ruby = _ruby(lang, t)
        else:
            at = begin + len(t)
            ruby = _part(lang, phrase.text, begin, at).get("ruby")
        if ruby:
            out.setdefault(t, ruby)
    return out


def build_sentence(ctx: Ctx, phrase: Phrase, pool: list[Phrase], skill="sentence") -> dict:
    tokens = content.phrase_tokens(phrase)
    others = [t for p in pool if p is not phrase for t in content.phrase_tokens(p)]
    extra = _pick(ctx, others, tokens, k=2 if len(tokens) < 6 else 3)
    tiles = tokens + extra
    ctx.rng.shuffle(tiles)
    ruby: dict[str, list[dict]] = {}
    for p in (phrase, *pool):  # this phrase's own reading comes first
        ruby = {**_tile_ruby(ctx.lang, p), **ruby}
    return {
        "id": ctx.next_id("tiles"),
        "kind": "tiles",
        "skill": skill,
        "instruction": "Build the sentence",
        "prompt": {**_en(phrase.en), **_pic(phrase.pic)},
        **_pic(phrase.pic),
        "tiles": tiles,
        "tile_ruby": {t: ruby[t] for t in set(tiles) if t in ruby},
        "answer": tokens,
        "full": _t(ctx.lang, phrase.text),
        "lang": ctx.lang,
    }


def type_word(ctx: Ctx, w: Word) -> dict:
    return {
        "id": ctx.next_id("type"),
        "kind": "type",
        "skill": "recall",
        "instruction": _type_instruction(ctx.lang),
        "prompt": _meaning(_row(w)),
        **_pic(w.pic),
        "accepted": accepted_words(ctx.lang, w),
        **_also(ctx.lang, w.other_forms),
        "answer_lang": ctx.lang,
        "term": w.term,
    }


def _dictation(ctx: Ctx, text: str, en: str, pic: str = "") -> dict:
    return {
        "id": ctx.next_id("type"),
        "kind": "type",
        "skill": "listening",
        "instruction": "Type what you hear",
        "prompt": {"text": None, "lang": ctx.lang, "audio": text, "roma": None, "en": en},
        **_pic(pic),
        "accepted": [text],
        "answer_lang": ctx.lang,
    }


def _speak(ctx: Ctx, text: str, en: str, pic: str = "") -> dict:
    return {
        "id": ctx.next_id("speak"),
        "kind": "speak",
        "skill": "speaking",
        "instruction": "Say it out loud",
        "prompt": {**_t(ctx.lang, text), "audio": text, "en": en, **_pic(pic)},
    }


def _gap_text(lang: str, c: Cloze) -> dict:
    """The sentence with its gap, each side read as in the full sentence."""
    out = _t(lang, c.sentence)
    if "ruby" not in out:
        return out
    before, after = c.sentence.split("___")
    whole = before + c.options[c.answer] + after
    sides = [_part(lang, whole, 0, len(before)), _part(lang, whole, len(whole) - len(after), len(whole))]
    ruby = [s for side in sides for s in (*side.get("ruby", [{"t": side["text"], "furi": None, "roma": None}]),
                                          {"t": "___", "furi": None, "roma": None})][:-1]
    said = lambda segs: "".join(s["furi"] or s["t"] for s in segs)
    if said(ruby) == said(out["ruby"]):
        return out
    return {**out, "ruby": ruby, "roma": _roma(lang, said(ruby))}


def gap(ctx: Ctx, c: Cloze) -> dict:
    at = c.sentence.index("___")
    options = [_part(ctx.lang, c.sentence.replace("___", o), at, at + len(o)) for o in c.options]
    return _choose(
        ctx, "grammar", "Fill the gap",
        {**_gap_text(ctx.lang, c), "en": c.en},
        options[c.answer],
        [o for i, o in enumerate(options) if i != c.answer],
        explain=c.explain, **_pic(c.pic),
        full=_t(ctx.lang, c.sentence.replace("___", c.options[c.answer])),
    )


def listen_line(ctx: Ctx, line: Phrase | Line, ens: list[str], instruction: str) -> dict:
    """Hear a line, pick its meaning among `ens`."""
    return _choose(
        ctx, "listening", instruction,
        {"text": None, "lang": ctx.lang, "audio": line.text, "roma": None},
        _en(line.en), [_en(e) for e in _pick(ctx, ens, [line.en])],
        full=_t(ctx.lang, line.text), **_pic(line.pic),
    )


def _grammar_notes(ctx: Ctx, unit: Unit) -> list[dict]:
    """Each grammar point, explained and then practised."""
    out = []
    for g in unit.grammar:
        out.append({
            "id": ctx.next_id("info"),
            "kind": "info",
            "skill": "intro",
            "info": {
                "type": "grammar",
                "title": g.title,
                "body": " ".join(g.explanation.split()),
                "examples": [
                    {**_t(ctx.lang, t), "en": en} for t, en in g.examples
                ],
            },
        })
        practice = []
        for c in g.practice:
            practice.append(gap(ctx, c))
        ctx.rng.shuffle(practice)
        out.extend(practice)
    return out


def _grammar_lesson(ctx: Ctx, unit: Unit, guess: bool) -> list[dict]:
    out = [*_teach(ctx, unit, "grammar", guess and unit.order >= GUESS_FROM), *_grammar_notes(ctx, unit)]
    again = [*(_pick_word(ctx, unit, w) for w in lesson_terms(unit, "grammar")), *_sets_again(ctx, unit, "grammar")]
    ctx.rng.shuffle(again)
    out += again
    for p in ctx.rng.sample(unit.phrases, min(2, len(unit.phrases))):
        out.append(build_sentence(ctx, p, unit.phrases))
    return out


def _phrases_lesson(ctx: Ctx, unit: Unit) -> list[dict]:
    phrases = list(unit.phrases)
    out = []
    for p in phrases:
        out.append(build_sentence(ctx, p, unit.phrases))
    ctx.rng.shuffle(out)
    dictation = ctx.rng.sample(phrases, min(2, len(phrases)))
    for p in dictation:
        out.append(_dictation(ctx, p.text, p.en, p.pic))
    rest = [p for p in phrases if p not in dictation] or phrases
    for p in ctx.rng.sample(rest, min(2, len(rest))):
        out.append({
            "id": ctx.next_id("type"),
            "kind": "type",
            "skill": "recall",
            "instruction": _type_instruction(ctx.lang),
            "prompt": {**_en(p.en), **_pic(p.pic)},
            **_pic(p.pic),
            "accepted": [p.text, *p.accept],
            **_also(ctx.lang, p.other_forms),
            "answer_lang": ctx.lang,
        })
    for p in ctx.rng.sample(phrases, min(2, len(phrases))):
        out.append(_speak(ctx, p.text, p.en, p.pic))
    return out


def _dialogue_lesson(ctx: Ctx, unit: Unit) -> list[dict]:
    lines = unit.dialogue
    out = [{
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "intro",
        "info": {
            "type": "dialogue",
            "title": unit.title_en,
            "lines": [{"speaker": l.speaker, "voice": voice_of(l.speaker), **_t(ctx.lang, l.text), "en": l.en}
                      for l in lines],
        },
    }]
    ens = [l.en for l in lines] + [p.en for p in unit.phrases]
    drills = []
    for i, line in enumerate(lines):
        if i % 2 == 0:
            drills.append(listen_line(ctx, line, ens, f"Listen: what does {line.speaker} say?"))
        else:
            drills.append(_choose(
                ctx, "reading", "What does this mean?",
                {**_t(ctx.lang, line.text), "audio": line.text},
                _en(line.en), [_en(e) for e in _pick(ctx, ens, [line.en])], **_pic(line.pic),
            ))
    out.extend(drills)
    # Answer for yourself: the reply lines become tiles and speaking practice.
    replies = [l for i, l in enumerate(lines) if i % 2 == 1] or list(lines)
    for line in replies[:2]:
        said = Phrase(text=line.text, en=line.en, tokens=_line_tokens(ctx, line.text), pic=line.pic)
        out.append(build_sentence(ctx, said, unit.phrases))
    out.append(_speak(ctx, replies[0].text, replies[0].en, replies[0].pic))
    return out


def _line_tokens(ctx: Ctx, text: str) -> list[str] | None:
    """Dialogue lines have no hand-written tiles; Japanese splits on its spaces
    (beginner text is written with spaces between phrases)."""
    if ctx.lang != "ja":
        return None
    return [t.strip("、。？！") for t in text.replace("、", " ").replace("。", " ").split() if t.strip("、。？！")]


# -- scenes ------------------------------------------------------------------


def own_words(text: str) -> str:
    """What can be read aloud: "Me llamo …" leaves the learner's own name out."""
    return text.rstrip("… ")


def _scene_lines(ctx: Ctx, scene: Scene) -> list[dict]:
    return [{"speaker": l.speaker, "voice": voice_of(l.speaker), "time": l.time, **_t(ctx.lang, l.text), "en": l.en}
            for l in scene.lines]


def _scene_info(ctx: Ctx, scene: Scene) -> dict:
    return {
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "intro",
        "info": {
            "type": "scene",
            "title": scene.title,
            "setting": scene.setting,
            "art": scene.art,
            "lines": _scene_lines(ctx, scene),
            "glossed": [{"text": t, "en": en} for t, en in scene.glossed],
        },
    }


def _in_scene(scene: Scene, term: str) -> tuple[str, str] | None:
    """The first line that uses a word: a better example than one never heard."""
    for form in (_speakable(term), _bare(term)):
        said = next(((l.text, l.en) for l in scene.lines if form.lower() in l.text.lower()), None)
        if said:
            return said
    return None


def _turn(ctx: Ctx, turn: Turn) -> dict:
    voice = voice_of(turn.speaker)
    after = {**_t(ctx.lang, turn.after), "en": turn.after_en or "", "voice": voice} if turn.after else None
    return {
        "id": ctx.next_id("speak"),
        "kind": "speak",
        "skill": "conversation",
        "instruction": f"Your turn: talk to {turn.speaker}",
        "prompt": {**_t(ctx.lang, turn.reply), "audio": own_words(turn.reply), "en": turn.say},
        "cue": {**_t(ctx.lang, turn.text), "speaker": turn.speaker, "voice": voice,
                "audio": turn.text, "en": turn.en},
        **({"after": after} if after else {}),
    }


def _hear_word(ctx: Ctx, unit: Unit, w: Word, instruction: str) -> dict:
    return _choose(
        ctx, "listening", instruction,
        {"text": None, "lang": ctx.lang, "audio": _speakable(w.term), "roma": None},
        _meaning(_row(w)), [_meaning(r) for r in _wrong(ctx, unit, w)],
        term=w.term, full=_t(ctx.lang, w.term), **_pic(w.pic),
    )


def _scene_check(ctx: Ctx, scene: Scene, c: SceneCheck) -> dict:
    said = scene.lines[c.line]
    if c.en is None:
        return _choose(
            ctx, "listening", "What happened?", {**_en(c.question), "audio": said.text},
            _en(c.options[c.answer]), [_en(o) for i, o in enumerate(c.options) if i != c.answer],
        )
    return _choose(
        ctx, "listening", "What happened?", {**_t(ctx.lang, c.question), "audio": c.question, "en": c.en},
        _t(ctx.lang, c.options[c.answer]), [_t(ctx.lang, o) for i, o in enumerate(c.options) if i != c.answer],
        full={**_t(ctx.lang, said.text), "en": said.en},
    )


# -- episodes: less help (docs/METHOD.md) --------------------------------------


def _marked(ctx: Ctx, text: str, marks: list[tuple[str, str, str | None]]) -> list[dict]:
    """`text` in pieces, so that the words in `marks` (as said, meaning, term) can be tapped."""
    if not marks:
        return [{"t": text}]
    by_form = {form.lower(): (en, term) for form, en, term in marks}
    longest_first = sorted(by_form, key=len, reverse=True)
    out = []
    for piece in re.split(rf"((?<!\w)(?:{'|'.join(map(re.escape, longest_first))})(?!\w))", text, flags=re.I):
        if piece:
            en, term = by_form.get(piece.lower(), (None, None))
            out.append({"t": piece, **({"en": en} if en else {}), **({"term": term} if term else {})})
    return out


def _bare(term: str) -> str:
    """A word as it appears in a sentence: "café" for "el café", "cuánto cuesta" without its marks."""
    return (_article_free("es", term) or [term])[0].strip("¿?¡! ")


def _episode_lesson(ctx: Ctx, unit: Unit, scene: Scene, guess: bool) -> list[dict]:
    """Heard before it is read; then its words are taught where they were met. Who came with some of the
    language guesses them first, and is taught and asked only the ones they didn't know."""
    new = [w for t in scene.words for w in unit.words if w.term == t]
    marks = [(_bare(w.term), w.meaning, w.term) for w in new] + [(t, en, None) for t, en in scene.glossed]
    heard = _scene_info(ctx, scene)
    heard["info"] |= {"listen": True, "glossed": []}  # what they mean would give the story away
    out = [heard, *(_scene_check(ctx, scene, c) for c in scene.checks)]
    read = _scene_info(ctx, scene)
    read["info"] |= {"read": True, "glossed": []}
    for line in read["info"]["lines"]:
        line["parts"] = _marked(ctx, line["text"], marks)
    out.append(read)
    for w in new:
        met = _in_scene(scene, w.term)
        first, then = _teach_word(ctx, unit, w, guess, met)
        out += [{**first, "enough": True}, then] if guess else [first, then]
    if scene.grammar:
        out.extend(_grammar_notes(ctx, unit))
    drills = []
    for i, w in enumerate(new):
        drills.append(_pick_word(ctx, unit, w))
        if guess and i % 2 == 0:  # the others heard it just after its card
            drills.append(_hear_word(ctx, unit, w, "What does this mean?"))
    ctx.rng.shuffle(drills)
    out.extend(drills)
    out.append(type_word(ctx, ctx.rng.choice(new)))
    out.extend(_turn(ctx, t) for t in scene.exchange)
    if settings.natural and scene.natural and scene.natural.variant == unit.variant:
        out.extend(_natural(ctx, scene))
    return out


def _natural(ctx: Ctx, scene: Scene) -> list[dict]:
    """The scene as people would really say it, at natural speed: heard, then read. Its small words can be tapped."""
    told = scene.natural
    heard, read = (_scene_info(ctx, scene.model_copy(update={"lines": told.lines, "glossed": []})) for _ in range(2))
    for card, how in ((heard, "listen"), (read, "read")):
        card["info"] |= {how: True, "natural": True, "title": "How people really say it",
                         "setting": "The same scene, the way you'd hear it at a real café. You won't catch every word, and that's fine."}
        for line in card["info"]["lines"]:
            line["fast"] = True
    for line in read["info"]["lines"]:
        line["parts"] = _marked(ctx, line["text"], [(t, does, None) for t, does in told.small])
    return [heard, read]


def _tell(ctx: Ctx, instruction: str, text: str, say: str, pictures: list[dict]) -> dict:
    return {**_speak(ctx, text, say), "instruction": instruction, "recall": True, "pictures": pictures}


def _retell_lesson(ctx: Ctx, unit: Unit) -> list[dict]:
    """The whole episode at full speed, told back picture by picture, then in one go."""
    first = _scene_info(ctx, unit.scenes[0])
    lines = [{**l, "time": None} for s in unit.scenes for l in _scene_info(ctx, s)["info"]["lines"]]
    first["info"] |= {"listen": True, "glossed": [], "title": "The whole episode", "lines": lines,
                      "setting": "All three parts, without text. Listen for what you understand now."}
    pictures = [{"art": unit.scenes[0].art, "time": None, "who": m.who, "speaker": m.speaker} for m in unit.retell.moments]
    moments = unit.retell.moments
    out = [first]
    for m, picture in zip(moments, pictures):
        out.append(_tell(ctx, "Tell what happened", m.text, m.say, [picture]))
    out.append(_tell(ctx, "Now tell the whole story in one go", " ".join(m.text for m in moments),
                     " ".join(m.say for m in moments), pictures))
    return out


def _mission_lesson(ctx: Ctx, unit: Unit) -> list[dict]:
    m = unit.mission

    def line(speaker: str, text: str, en: str) -> dict:
        return {**_t(ctx.lang, text), "speaker": speaker, "voice": voice_of(speaker), "en": en}

    return [{
        "id": ctx.next_id("mission"),
        "kind": "mission",
        "skill": "conversation",
        "instruction": m.title,
        "unit": unit.id,
        "setting": m.setting,
        "art": m.art,
        "glossed": [{"text": t, "en": en} for t, en in m.glossed],
        "goals": [{"text": g.text, "at": g.at} for g in m.goals],
        "again": m.again,
        "turns": [{"id": t.id, **line(t.speaker, t.text, t.en), "say": t.say, "reply": _t(ctx.lang, t.reply),
                   "go": fits(t, t.reply)} for t in m.turns],
        "ending": line(m.ending.speaker, m.ending.text, m.ending.en),
    }]


def _plain(text: str, accents: bool = False) -> str:
    """Lower case, no punctuation (nor accents, unless asked for), and a space at both ends."""
    letters = text.lower()
    if not accents:
        letters = "".join(c for c in unicodedata.normalize("NFD", letters) if not unicodedata.combining(c))
    return f" {' '.join(re.findall(r'[^\W_]+', letters))} "


def _run_together(phrase: str, said: str) -> bool:
    """Is the phrase there if the spaces fell in the wrong place? Short words are often heard as one
    ("unte", "tesín leche"). Only a whole run of words counts, or a longer piece that can't be chance."""
    def glue(words: list[str]) -> str:
        return re.sub(r"(.)\1", r"\1", "".join(words))

    want, words = glue(_plain(phrase).split()), _plain(said).split()
    runs = {glue(words[i:j]) for i in range(len(words)) for j in range(i + 1, len(words) + 1)}
    return want in runs or (len(want) >= 4 and want in glue(words))


def fits(turn: MissionTurn, said: str) -> str | None:
    """Where a mission goes after what the learner said; None if it can't be made out."""
    said = unicodedata.normalize("NFC", said)

    def exactly(phrases: str) -> bool:
        return any(_plain(p, p.startswith("=")) in _plain(said, p.startswith("=")) for p in phrases.split("|"))

    def nearly(phrases: str) -> bool:
        return exactly(phrases) or any(_run_together(p, said) for p in phrases.split("|") if not p.startswith("="))

    return next((a.go for has in (exactly, nearly) for a in turn.answers
                 if all(has(n) for n in a.need) and not (a.never and nearly(a.never))), None)


def may_be_said(turn: MissionTurn) -> str:
    """The words a turn listens for: without them, a word or two alone are often misheard."""
    words = [p.lstrip("=") for a in turn.answers for n in a.need for p in n.split("|")]
    return ", ".join(dict.fromkeys([turn.reply, *words]))


def _scene_lesson(ctx: Ctx, unit: Unit, scene: Scene) -> list[dict]:
    """Understand a scene first, then take its words out and say them, and end by
    using them with someone."""
    by_term = {w.term: w for w in unit.words}
    new = [by_term[t] for t in scene.words]
    before = [by_term[t] for s in unit.scenes[:unit.scenes.index(scene)] for t in s.words]

    out = [_scene_info(ctx, scene)]
    for c in scene.checks:
        out.append(_scene_check(ctx, scene, c))
    for w in new:  # one at a time: see it, say it, know it by ear
        out.append(_word_info(ctx, w, _in_scene(scene, w.term)))
        out.append(_speak(ctx, w.term, w.meaning))
        out.append(_hear_word(ctx, unit, w, "What does this mean?"))
    if scene.grammar:
        out.extend(_grammar_notes(ctx, unit))

    mixed = [_pick_word(ctx, unit, w) for w in new]
    mixed += [_hear_word(ctx, unit, w, "Remember this one?")
              for w in ctx.rng.sample(before, min(3 if new else 5, len(before)))]
    lines = [Phrase(text=l.text, en=l.en, tokens=_line_tokens(ctx, l.text)) for l in scene.lines]
    sentences = [p for p in lines if len(content.phrase_tokens(p)) >= 3]
    mixed += [build_sentence(ctx, p, lines) for p in ctx.rng.sample(sentences, min(2, len(sentences)))]
    ctx.rng.shuffle(mixed)
    out.extend(mixed)

    typed = [w for w in (new or before) if not w.term.startswith("〜")]
    pair = ctx.rng.sample(typed, min(2, len(typed)))
    if pair:
        out.append(_dictation(ctx, pair[0].term, pair[0].meaning))
    out.extend(type_word(ctx, w) for w in pair[1:])
    out.extend(_turn(ctx, t) for t in scene.exchange)
    return out


# -- picture stories ---------------------------------------------------------


def panel_picture(story: Story, i: int) -> dict:
    p = story.panels[i]
    return {"art": p.art, "time": p.time, "who": p.who, "speaker": p.speaker, "mood": p.mood}


def story_items(story: Story, seed: int = 0) -> list[dict]:
    """The story moment by moment, then questions about it, then a turn of your own."""
    ctx = Ctx(story.lang, random.Random(f"{story.id}:{seed}"))
    out = [{
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "story",
        "info": {
            "type": "panel", "picture": panel_picture(story, i), "voice": voice_of(p.speaker),
            "line": {**_t(ctx.lang, p.text), "en": p.en},
            "glossed": [{"text": t, "en": en} for t, en in p.glossed],
        },
        "prompt": {"audio": p.text, "lang": ctx.lang, "voice": voice_of(p.speaker)},
    } for i, p in enumerate(story.panels)]
    for q in story.questions:
        said = story.panels[q.panel]
        out.append(_choose(
            ctx, "listening", "What happened?", {**_t(ctx.lang, q.text), "audio": q.text, "en": q.en},
            _t(ctx.lang, q.options[0]), [_t(ctx.lang, o) for o in q.options[1:]],
            full={**_t(ctx.lang, said.text), "voice": voice_of(said.speaker)},
        ))
    out.append(_turn(ctx, story.turn))
    return out


@content.made_once
def pictures(lang: str) -> dict[str, dict]:
    """The picture that goes with a line kept from a story, for its review card."""
    vs = [v.code for v in lang_variants(lang)] or [None]
    return {p.text: {**panel_picture(s, i), "voice": voice_of(p.speaker)}
            for v in reversed(vs) for s in content.stories(lang, v) for i, p in enumerate(s.panels)}


@content.made_once
def figures(lang: str) -> dict[str, str]:
    """The picture of a number or a time that goes with a word or phrase, for its review card."""
    vs = [v.code for v in lang_variants(lang)] or [None]
    return {text: x.pic for v in vs for u in content.units(lang, v)
            for x in (*u.words, *u.phrases) for text in [getattr(x, "term", None) or x.text] if x.pic}


_BUILDERS = {
    "words1": lambda ctx, u, guess: _words_lesson(ctx, u, 1, guess),
    "words2": lambda ctx, u, guess: _words_lesson(ctx, u, 2, guess),
    "grammar": _grammar_lesson,
    "phrases": lambda ctx, u, _guess: _phrases_lesson(ctx, u),
    "dialogue": lambda ctx, u, _guess: _dialogue_lesson(ctx, u),
}


def may_guess(unit_ids: set[str], lang: str) -> bool:
    """Did they know the first units before they came? `unit_ids`: what they were placed past."""
    return {u.id for u in content.units(lang) if u.order < GUESS_FROM} <= unit_ids


def unit_lesson(unit: Unit, lesson: str, seed: int = 0, guess: bool = False) -> list[dict]:
    """`guess`: from unit 5 on, its words are guessed before they are taught (see may_guess)."""
    if lesson not in _BUILDERS:
        raise KeyError(lesson)
    ctx = Ctx(unit.lang, random.Random(f"{unit.id}:{lesson}:{seed}"))
    scene = _scene_of(unit, lesson)
    if unit.less_help:
        items = _episode_lesson(ctx, unit, scene, guess) if scene else (
            _retell_lesson if lesson == "phrases" else _mission_lesson)(ctx, unit)
    else:
        items = _scene_lesson(ctx, unit, scene) if scene else _BUILDERS[lesson](ctx, unit, guess)
    _give_voices(items, unit)
    return items


_SPAIN_TH = re.compile(r"z|c[eiéí]", re.I)


def _give_voices(items: list[dict], unit: Unit) -> None:
    """Who reads what. A line from a scene keeps its speaker (`voice`). A word is read by whoever
    says it in the scene, or by a woman and a man in turn (`by`: unless the learner has picked a
    voice to copy). What the learner should say in a conversation is left to that voice."""
    lines = {l.text: voice_of(l.speaker) for s in unit.scenes for l in s.lines}
    lines |= {l.text: voice_of(l.speaker) for l in unit.dialogue}

    def speaker_of(said: str) -> CastVoice:
        if unit.variant == "es-ES" and _SPAIN_TH.search(said):
            return "m"  # the woman from Spain doesn't always make this sound (docs/REAL_MODELS.md)
        heard = next((v for text, v in lines.items() if said.lower() in text.lower()), None)
        return heard or ("f", "m")[sum(map(ord, said)) % 2]

    for item in items:
        if item.get("cue"):
            continue
        info = item.get("info", {})
        texts = [item.get("prompt"), item.get("full"), *item.get("choices", []), *info.get("examples", []),
                 *info.get("rows", [])]
        for t in texts:
            said = t and "voice" not in t and (t.get("audio") or (t["lang"] == unit.lang and t.get("text")))
            if said:
                t.update({"voice": lines[said]} if said in lines else {"by": speaker_of(said)})
        if "example" in info:
            said = info["example"]
            info["example_voice"] = lines.get(said) or speaker_of(said)


# -- then and now: an early unit again, at full speed and without its text ------

REPLAYS = {"es-01": "es-05"}  # the unit heard again: the unit that opens it


def replay_items(unit: Unit, seed: int = 0) -> list[dict]:
    """All of a unit's scenes in one go, then three of its lines to understand by ear. `line`
    counts through the whole unit, so a wrong answer marks the line it was about."""
    ctx = Ctx(unit.lang, random.Random(f"replay:{unit.id}:{seed}"))
    scenes = [{"setting": s.setting, "art": s.art, "lines": _scene_lines(ctx, s)} for s in unit.scenes]
    lines = [l for s in scenes for l in s["lines"]]
    meanings = list(dict.fromkeys(l["en"] for l in lines))

    def words(text: str) -> set[str]:
        return set(re.findall(r"\w+", text.lower()))

    def question(scene: dict) -> dict:
        said = max(scene["lines"], key=lambda l: len(l["text"].split()))
        # The other choices are like it, so one word caught isn't enough, but never by a single word.
        near = sorted((m for m in meanings if len(words(m) ^ words(said["en"])) > 1), key=lambda m: -len(words(m) & words(said["en"])))
        return _choose(
            ctx, "listening", "What did you hear?",
            {"text": None, "lang": ctx.lang, "audio": said["text"], "roma": None, "voice": said["voice"], "fast": True},
            _en(said["en"]), [_en(m) for m in near[:3]],
            full={**_t(ctx.lang, said["text"]), "voice": said["voice"]},
            line=next(i for i, l in enumerate(lines) if l is said),
        )

    asked = sorted(ctx.rng.sample(range(len(scenes)), min(3, len(scenes))))
    return [{"id": ctx.next_id("replay"), "kind": "replay", "skill": "listening", "scenes": scenes},
            *(question(scenes[i]) for i in asked)]


def _scene_of(unit: Unit, lesson: str) -> Scene | None:
    return next((s for s in unit.scenes if s.lesson == lesson), None)


def lesson_terms(unit: Unit, lesson: str) -> list[Word]:
    """Words that go into the review deck when this lesson is completed."""
    scene = _scene_of(unit, lesson)
    if scene:
        return [w for w in unit.words if w.term in scene.words]
    if unit.words[0].lesson:
        return [w for w in unit.words if w.lesson == lesson]
    half = (len(unit.words) + 1) // 2
    if lesson == "words1":
        return list(unit.words[:half])
    if lesson == "words2":
        return list(unit.words[half:])
    return []


# -- kana --------------------------------------------------------------------

_NOT_A_SOUND = {"っ", "ッ", "ー"}
_SIGNS = {
    "っ": "A small っ isn't a sound: it's a short pause that doubles the next consonant. "
          "がっこう = ga-k-kou.",
    "ッ": "Small ッ works like small っ: a tiny pause. ベッド = be-d-do.",
    "ー": "The long mark ー holds the vowel before it: ケーキ = keeki, コーヒー = koohii.",
}


def kana_lesson(set_id: str, seed: int = 0) -> list[dict]:
    found = kana.set_by_id(set_id)
    if found is None:
        raise KeyError(set_id)
    _sid, title, script, chars = found
    mnemonics, sets = content.kana_content()
    meta = sets[set_id]
    ctx = Ctx("ja", random.Random(f"kana:{set_id}:{seed}"))
    known = kana.known_before(set_id)
    sounds = [(k, r) for k, r in chars if k not in _NOT_A_SOUND]

    out: list[dict] = [{
        "id": ctx.next_id("info"),
        "kind": "info",
        "skill": "intro",
        "info": {"type": "kana-set", "title": title, "body": meta.intro, "script": script,
                 "grid": [{"kana": k, "romaji": r} for k, r in chars]},
    }]
    if len(sounds) <= 12:  # one card per character; bigger sets teach the pattern instead
        for k, r in sounds:
            out.append({
                "id": ctx.next_id("info"),
                "kind": "info",
                "skill": "intro",
                "info": {"type": "kana", "kana": k, "romaji": r, "mnemonic": mnemonics.get(k, "")},
                "prompt": {"audio": k, "lang": "ja"},
            })
    for k in _SIGNS:
        if k in dict(chars):
            out.append({
                "id": ctx.next_id("info"),
                "kind": "info",
                "skill": "intro",
                "info": {"type": "kana", "kana": k, "romaji": dict(chars)[k], "mnemonic": _SIGNS[k]},
            })

    same_script = [(k, r) for s in kana.SETS if s[2] == script for k, r in s[3]
                   if k in known and k not in _NOT_A_SOUND]
    pool_kana = [k for k, _ in sounds] + [k for k, _ in same_script]
    pool_roma = [r for _, r in sounds] + [r for _, r in same_script]
    sound = {k: r for k, r in [*same_script, *sounds]}

    def others(k: str) -> list[dict]:
        """Wrong characters to choose from: never two that sound the same (お and を, じ and ぢ)."""
        one_each: dict[str, str] = {}
        for x in pool_kana:
            one_each.setdefault(sound[x], x)
        pool = [x for r, x in one_each.items() if r != sound[k]]
        return [{"text": x, "lang": "ja", "roma": None} for x in _pick(ctx, pool, [k])]

    quiz = sounds if len(sounds) <= 10 else ctx.rng.sample(sounds, 10)
    drills = []
    for k, r in quiz:
        drills.append(_choose(
            ctx, "kana", "Which sound is this?", {"text": k, "lang": "ja", "roma": None, "big": True},
            _en(r), [_en(x) for x in _pick(ctx, pool_roma, [r])], term=k,
        ))
        drills.append(_choose(
            ctx, "listening", "Which one did you hear?",
            {"text": None, "lang": "ja", "audio": k, "roma": None},
            {"text": k, "lang": "ja", "roma": None}, others(k), term=k,
        ))
    ctx.rng.shuffle(drills)
    for k, r in quiz[: min(6, len(quiz))]:
        drills.append(_choose(
            ctx, "kana", f"Find “{r}”", _en(r),
            {"text": k, "lang": "ja", "roma": None}, others(k), term=k,
        ))
    out.extend(drills)

    # Read real words built only from what's been taught so far.
    meanings = [w.meaning for s in sets.values() for w in s.words]
    for w in meta.words:
        out.append(_choose(
            ctx, "reading", "Read it: what does it mean?",
            {"text": w.word, "lang": "ja", "roma": None, "audio": w.word, "big": True},
            _en(w.meaning), [_en(m) for m in _pick(ctx, [x.meaning for x in meta.words] + meanings, [w.meaning])],
            full={"text": w.word, "lang": "ja", "roma": ja_romaji(w.word)},
        ))
    for w in ctx.rng.sample(meta.words, min(3, len(meta.words))):
        out.append({
            "id": ctx.next_id("type"),
            "kind": "type",
            "skill": "reading",
            "instruction": "Type how it sounds in romaji",
            "prompt": {"text": w.word, "lang": "ja", "roma": None, "big": True, "en": w.meaning},
            "accepted": [w.word],
            "answer_lang": "ja",
        })
    return out


def kana_cards(set_id: str) -> list[tuple[str, str, str]]:
    """(word, reading, meaning) for the review deck after a kana lesson."""
    _mn, sets = content.kana_content()
    return [(w.word, w.word, w.meaning) for w in sets[set_id].words]


# -- audio whitelist ---------------------------------------------------------


def _turn_texts(t: Turn) -> set[str]:
    return {t.text, own_words(t.reply)} | ({t.after} if t.after else set())


def _answers_read_aloud(u: Unit) -> set[str]:
    """What the player says when an answer is given: the whole sentence, or a tile."""
    out = {c.sentence.replace("___", c.options[c.answer]) for g in u.grammar for c in g.practice}
    out.update(t for p in u.phrases for t in content.phrase_tokens(p))
    lines = [l.text for l in u.dialogue] + [l.text for s in u.scenes for l in s.lines]
    for text in lines:
        out.update(_line_tokens(Ctx(u.lang, random.Random()), text)
                   or content.phrase_tokens(Phrase(text=text, en="")))
    return out


@content.made_once
def course_texts(lang: str) -> frozenset[str]:
    """Every string the course may ask to hear. Only these are cached on disk,
    so audio for the whole course is made once and then served for free."""
    out: set[str] = set()
    variants = [v.code for v in lang_variants(lang)] or [None]
    for u in (u for v in variants for u in content.units(lang, v)):
        for w in u.words:
            out.update({_speakable(w.term), w.example})
        out.update(r.text for s in u.sets for r in s.rows)
        for g in u.grammar:
            out.update(t for t, _ in g.examples)
        for p in u.phrases:
            out.add(p.text)
        for l in u.dialogue:
            out.add(l.text)
        for s in u.scenes:
            out.update(l.text for l in s.lines)
            if s.natural and s.natural.variant == u.variant:
                out.update(l.text for l in s.natural.lines)
            for t in s.exchange:
                out |= _turn_texts(t)
            out.update(x for c in s.checks if c.en for x in (c.question, *c.options))
        if u.less_help:
            told = [m.text for m in u.retell.moments]
            out.update({*told, " ".join(told), u.mission.again, u.mission.ending.text})
            out.update(x for t in u.mission.turns for x in (t.text, t.reply))
        out |= _answers_read_aloud(u)
    for p in (p for v in variants for p in content.phrase_cards(lang, v).values()):
        out.update({p.text, *(t for t, _ in p.swaps)})
    for s in (s for v in variants for s in content.stories(lang, v)):
        out.update(p.text for p in s.panels)
        for q in s.questions:
            out.update({q.text, *q.options})
        out |= _turn_texts(s.turn)
    for item in (item for v in variants for item in deck.items(lang, v)):
        out.update({item.term, item.example} - {""})
    out.update(l.text for v in variants for p in content.packs(lang, v) for l in p.listen)
    for p in (p for v in variants for s in content.phrasebook(lang, v) for p in s.phrases):
        out.update({p.text, *(r.text for r in p.hear)})
    out.update(said for _figure, said in content.book_numbers(lang))
    out.update(text for v in variants for card in content.sounds(lang, v) for text in content.sound_texts(card))
    from app.course import grammar  # it is made of these exercises

    out |= grammar.sayings(lang)
    if lang == "ja":
        _mn, sets = content.kana_content()
        for s in kana.SETS:
            out.update(k for k, _ in s[3] if k not in _NOT_A_SOUND)
        for meta in sets.values():
            out.update(w.word for w in meta.words)
    return frozenset(out)
