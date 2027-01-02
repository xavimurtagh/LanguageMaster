"""Course content: units authored as TOML files in content/<lang>/, validated on load.

Content is written once and reviewed - not generated per learner - so the free
course costs nothing to run beyond serving files and cached audio.
"""

import re
import tomllib
from functools import lru_cache, wraps
from pathlib import Path
from threading import RLock
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.config import settings
from app.course.goals import Goal
from app.languages import VARIANTS, Variant, find_variant, variants

CONTENT_DIR = Path(__file__).parent / "content"
# Written and checked, but not switched on: the same folders as content/ (docs/COURSE_PLAN.md).
# Read only with LM_DRAFTS=true, to try them. Moving a file into content/ publishes it.
DRAFTS_DIR = Path(__file__).resolve().parents[2] / "drafts"

_made: list = []
_making = RLock()  # one for all: what is made here is often made of other things made here


def made_once(make):
    """Kept once made, until the drafts are switched on or off. For anything worked out from the course
    files. Who asks while it is being made waits for it: ten learners who each made it took 6 s, not 0.5."""
    kept: dict = {}

    @wraps(make)
    def get(*args):
        try:
            return kept[args]
        except KeyError:
            pass
        with _making:
            if args not in kept:
                kept[args] = make(*args)
            return kept[args]

    get.cache_clear = kept.clear
    _made.append(get)
    return get


# Override tables a course file may use, by the variant they belong to.
_OVERRIDE_KEYS = {v.content_key for vs in VARIANTS.values() for v in vs if v.content_key}


class Overridable(BaseModel):
    """Content that can differ between variants of a language. In the TOML an item
    carries a table for each variant that says it differently, holding only the
    fields that change:

        term = "el celular"
        es_ES = { term = "el móvil", example = "¿Dónde está mi móvil?" }

    `other_forms` is filled in when the course is resolved for one variant: the
    other variants' way of saying it, accepted from the learner with a note.
    """

    es_ES: dict | None = Field(default=None, exclude=True)
    other_forms: list[str] = Field(default_factory=list, exclude=True)

    @model_validator(mode="after")
    def _overrides_name_real_fields(self):
        for key in _OVERRIDE_KEYS:
            table = getattr(self, key)
            if table is None:
                continue
            allowed = set(type(self).model_fields) - _OVERRIDE_KEYS - {"other_forms"}
            unknown = set(table) - allowed
            if unknown:
                raise ValueError(f"{key} overrides unknown fields: {sorted(unknown)}")
            if not table:
                raise ValueError(f"{key} is empty")
        return self


# A number ("12", "350", "10000") or a time ("2:30", "7:00 morning"), drawn by the app; "?" is a clock without hands.
_PIC = r"^(|\?|[1-9]\d?|[1-9]\d0|[1-9]000|10000|([1-9]|1[0-2]):(00|15|30|45)( (morning|afternoon|night))?)$"


class Pictured(Overridable):
    """Something with a picture of its number or its time: shown with its card and after every answer."""

    pic: str = Field(default="", pattern=_PIC)


class Word(Pictured):
    term: str
    meaning: str
    example: str
    example_en: str
    reading: str | None = None  # Japanese words with kanji: the hiragana reading
    accept: list[str] = Field(default_factory=list)  # other right answers when the meaning is asked
    form: str = ""  # shown on its card: who a verb form speaks of, how to be formal, where the others are taught
    note: str = ""  # shown on its card: how other regions say it (docs/SPANISH_VARIANTS.md)
    lesson: Literal["words1", "words2", "grammar"] | None = None  # where it is taught; default: half and half


class Kanji(BaseModel):
    """A kanji introduced by a unit. From then on it may appear in any text,
    always shown with furigana."""

    char: str = Field(min_length=1, max_length=1)
    meaning: str
    readings: str  # e.g. "にち・に (on) / ひ・び (kun)"
    words: list[str] = Field(min_length=1)  # words from the course that use it, "日本 (にほん)"


class Cloze(Pictured):
    sentence: str  # with ___ for the gap
    options: list[str] = Field(min_length=2)
    answer: int
    en: str
    explain: str = ""

    @field_validator("answer")
    @classmethod
    def _in_range(cls, v: int, info) -> int:
        if not 0 <= v < len(info.data.get("options", [])):
            raise ValueError("answer index out of range")
        return v


class Grammar(Overridable):
    title: str
    explanation: str
    examples: list[tuple[str, str]] = Field(default_factory=list)
    practice: list[Cloze] = Field(default_factory=list)


class Row(BaseModel):
    """One picture of a set, with what is said for it."""

    text: str
    en: str
    pic: str = Field(pattern=_PIC)
    kanji: str = ""  # Japanese: how it is written, shown beside it; then it needs no card of its own


class PictureSet(BaseModel):
    """A few numbers or times seen and heard together, then asked at once: no cards, they are what the
    words after it stand on. Shown just before the word `before`, else after the lesson's words."""

    lesson: Literal["words1", "words2", "grammar"]
    before: str | None = None
    title: str
    note: str = ""
    rows: list[Row] = Field(min_length=4)  # one right answer and three wrong ones


class Phrase(Pictured):
    text: str
    en: str
    tokens: list[str] | None = None  # tiles; default: words split on spaces
    accept: list[str] = Field(default_factory=list)  # other correct translations


class Line(Pictured):
    speaker: str
    text: str
    en: str


class SceneLine(Line):
    time: Literal["morning", "afternoon", "night"] | None = None  # changes the picture


class SceneCheck(BaseModel):
    """Did the learner follow the scene? Asked in English, answered from meaning; with
    `en`, asked and answered in the language, and `en` is what the question means."""

    question: str
    en: str | None = None
    options: list[str] = Field(min_length=2)
    answer: int
    line: int = Field(ge=0)  # the line that holds the answer, to hear again

    @model_validator(mode="after")
    def _answer_in_range(self):
        if not 0 <= self.answer < len(self.options):
            raise ValueError("answer index out of range")
        return self


class Turn(Overridable):
    """One turn of the learner's own conversation at the end of a lesson."""

    speaker: str
    text: str  # what they say to the learner
    en: str
    say: str  # what the learner should say, in English
    reply: str  # and in the language; a final … stands for the learner's own name
    after: str | None = None  # what they say back
    after_en: str | None = None


class Scene(Overridable):
    """A lesson told as a story: listen first, then its words, then a conversation
    of your own. A unit either has one scene for every lesson, or none (its lessons
    are then generated from words, phrases and dialogue)."""

    lesson: str
    title: str  # what the learner will be able to do
    setting: str
    art: Literal["doorstep", "street", "cafe", "day", "party"]
    words: list[str] = Field(default_factory=list)  # terms of the unit it introduces
    glossed: list[tuple[str, str]] = Field(default_factory=list)  # guessable extras
    grammar: bool = False  # the unit's grammar notes are taught here
    lines: list[SceneLine] = Field(min_length=2)
    checks: list[SceneCheck] = Field(min_length=1)
    exchange: list[Turn] = Field(min_length=1)

    @model_validator(mode="after")
    def _checks_point_at_lines(self):
        if any(c.line >= len(self.lines) for c in self.checks):
            raise ValueError("a check points at a line that doesn't exist")
        return self


class Moment(Overridable):
    """A sentence the learner says about a picture, to tell an episode in their own words."""

    who: list[str] = Field(min_length=1, max_length=2)
    speaker: str
    say: str  # in English
    text: str


class Retell(Overridable):
    """The whole episode again at full speed, then told back: one picture at a time, then all of it."""

    title: str
    moments: list[Moment] = Field(min_length=2)


class MissionAnswer(BaseModel):
    """What the learner may say: one of the words or phrases in every `need` ("café|té"),
    none of those in `never`. Accents, capitals and punctuation don't matter, but with "=" in
    front the accents do ("=té" isn't the "te" of "¿cómo te llamas?")."""

    need: list[str] = Field(min_length=1)
    never: str | None = None
    go: str  # the turn it leads to, or "end"


class MissionTurn(Overridable):
    id: str
    speaker: str
    text: str
    en: str
    say: str  # what the learner is trying to do, in English
    reply: str  # one good way to say it, shown on request
    answers: list[MissionAnswer] = Field(min_length=1)  # the first that fits is taken


class MissionGoal(BaseModel):
    text: str
    at: str  # reached with this turn


class Mission(Overridable):
    """A conversation without a script: what the learner says decides what happens next."""

    title: str
    setting: str
    art: str
    glossed: list[tuple[str, str]] = Field(default_factory=list)
    goals: list[MissionGoal] = Field(min_length=2)
    again: str  # said when the answer isn't understood
    turns: list[MissionTurn] = Field(min_length=3)
    ending: Line

    @model_validator(mode="after")
    def _every_way_leads_somewhere(self):
        ids = [t.id for t in self.turns]
        if len(set(ids)) != len(ids) or "end" in ids:
            raise ValueError("turn ids must be different, and none of them 'end'")
        for go in [a.go for t in self.turns for a in t.answers] + [g.at for g in self.goals]:
            if go not in ids and go != "end":
                raise ValueError(f"no turn called {go}")
        return self


# With less help (docs/METHOD.md) the last two lessons retell the episode and use it.
EPISODE_LESSONS = ["words1", "words2", "grammar"]


class Unit(Overridable):
    id: str
    order: int
    level: str
    title: str
    title_en: str
    can_do: str
    after_kana: str | None = None  # Japanese: the kana set this unit needs
    kanji: list[Kanji] = Field(default_factory=list)  # Japanese: kanji this unit introduces
    words: list[Word] = Field(min_length=1)
    sets: list[PictureSet] = Field(default_factory=list)
    grammar: list[Grammar] = Field(default_factory=list)
    phrases: list[Phrase] = Field(default_factory=list)
    dialogue: list[Line] = Field(default_factory=list)
    scenes: list[Scene] = Field(default_factory=list)
    retell: Retell | None = None  # these two make it a unit with less help: its scenes
    mission: Mission | None = None  # are one episode in three parts, heard before they are read
    variant: str | None = Field(default=None, exclude=True)  # set when resolved

    @property
    def lang(self) -> str:
        return self.id.split("-")[0]

    @property
    def less_help(self) -> bool:
        return self.mission is not None

    @model_validator(mode="after")
    def _every_word_has_its_lesson(self):
        placed = [w.lesson for w in self.words if w.lesson]
        if placed and len(placed) != len(self.words):
            raise ValueError("say the lesson of every word, or of none")
        for s in self.sets:
            if s.before and s.before not in [w.term for w in self.words if w.lesson == s.lesson]:
                raise ValueError(f"{s.title!r} comes before a word its lesson doesn't teach")
        return self

    @model_validator(mode="after")
    def _an_episode_is_whole(self):
        if (self.retell is None) != (self.mission is None):
            raise ValueError("retell and mission belong together")
        if self.less_help and [s.lesson for s in self.scenes] != EPISODE_LESSONS:
            raise ValueError(f"an episode needs scenes for {EPISODE_LESSONS}")
        return self


Art = Literal["doorstep", "street", "cafe", "day", "party", "station", "school", "konbini", "hotel", "home", "office", "concert", "cinema", "onsen"]
Mood = Literal["happy", "sad", "shock", "angry", "tired", "love", "unsure"]


class Panel(Line):
    """One moment of a story: a picture and what someone says in it."""

    art: Art
    time: Literal["morning", "afternoon", "night"] | None = None
    who: list[str] = Field(min_length=1, max_length=2)  # in the picture, left to right
    mood: Mood | None = None  # the speaker's face
    glossed: list[tuple[str, str]] = Field(default_factory=list)  # words not taught yet

    @model_validator(mode="after")
    def _speaker_is_in_the_picture(self):
        if self.speaker not in self.who:
            raise ValueError(f"{self.speaker} speaks but isn't in the picture")
        return self


class StoryQuestion(Overridable):
    text: str  # asked in the language, with the English under it
    en: str
    options: list[str] = Field(min_length=2)  # the first is right; they are shuffled when shown
    panel: int = Field(ge=0)  # the moment that answers it


class Story(Overridable):
    """A picture story told with the words of the units up to `after`, then asked about."""

    id: str
    after: int  # the order of the unit it follows
    goal: Goal | None = None  # a side trip for learners with this goal; everyone can read it
    title: str
    title_en: str
    about: str  # one line that makes you want to know
    laugh: int | None = None  # the panel with the punchline: only words met before it (docs/COURSE_PLAN.md)
    panels: list[Panel] = Field(min_length=3)
    questions: list[StoryQuestion] = Field(min_length=2)
    turn: Turn  # the learner joins in
    variant: str | None = Field(default=None, exclude=True)  # set when resolved

    @property
    def lang(self) -> str:
        return self.id.split("-")[0]

    @model_validator(mode="after")
    def _questions_point_at_panels(self):
        if any(n >= len(self.panels) for n in (*(q.panel for q in self.questions), self.laugh or 0)):
            raise ValueError("a question or the punchline points at a panel that doesn't exist")
        return self


class Pack(Overridable):
    """About twenty words on one topic, each in a sentence, for Review: a few a day beside the
    lessons. Units can't carry enough words on their own (docs/COURSE_PLAN.md)."""

    id: str
    order: int
    after: int  # the order of the unit whose words and grammar its sentences may use
    level: str
    title: str
    title_en: str
    can_do: str
    words: list[Word] = Field(min_length=10, max_length=22)
    listen: list[Line] = Field(default_factory=list)  # a minute's talk that uses them, to hear first
    variant: str | None = Field(default=None, exclude=True)  # set when resolved


class CardPicture(BaseModel):
    """The hint on a phrase card: who says it, where, how they feel, and what it is about."""

    art: Art
    time: Literal["morning", "afternoon", "night"] | None = None
    who: list[str] = Field(min_length=1, max_length=2)  # left to right; the first one speaks
    mood: Mood
    shows: list[str] = Field(min_length=1, max_length=2)  # drawings in the bubble (frontend/public/pics)


class PhraseCard(Overridable):
    """A whole sentence people really say, learnt in Review: seen in a picture first, then taken
    apart, and later said from the picture alone (docs/PHRASES.md)."""

    id: str  # learners' cards point at it, so it never changes
    text: str
    en: str
    words: list[tuple[str, str]] = Field(min_length=1)  # the sentence piece by piece, with what each says
    cue: str  # the situation to say it in
    swaps: list[tuple[str, str]] = Field(default_factory=list, max_length=2)  # the same pattern, other words
    note: str = ""
    picture: CardPicture

    @model_validator(mode="after")
    def _words_make_the_sentence(self):
        if "".join(w for w, _ in self.words).replace(" ", "") != self.text.replace(" ", ""):
            raise ValueError(f"{self.id}: the words don't make “{self.text}”")
        return self


class PhraseSet(BaseModel):
    """Ten phrase cards that open together, with the first lesson of the unit `after`."""

    id: str
    after: int
    title: str
    title_en: str
    phrases: list[PhraseCard] = Field(min_length=5, max_length=12)


class PhraseDeck(BaseModel):
    sets: list[PhraseSet] = Field(min_length=1)


class Sentence(Overridable):
    """A line people really say, for Review: short, everyday, one new word at most. What it shows
    of word order and verbs is its frame, in [brackets]."""

    text: str
    en: str
    family: str  # the sentences it belongs with: a pattern, or a moment of the day
    said: int  # times in 15 million lines of film and series subtitles (docs/COURSE_PLAN.md)
    when: str = ""  # shown with the English, when that alone would not tell what to say
    new: list[tuple[str, str]] = Field(default_factory=list)  # a word met here first, and its meaning
    accept: list[str] = Field(default_factory=list)  # other right answers
    after: int = 0  # the order of the unit that comes before it; from its file

    @property
    def plain(self) -> str:
        return self.text.replace("[", "").replace("]", "")

    @property
    def pieces(self) -> list[dict]:
        """The line in pieces, its frame marked."""
        return [{"t": t, **({"mark": True} if i % 2 else {})}
                for i, t in enumerate(re.split(r"[\[\]]", self.text)) if t]


class SentenceFile(BaseModel):
    after: int
    sentences: list[Sentence] = Field(min_length=1)


class Family(BaseModel):
    id: str
    title: str | None = None  # the pattern, "Tengo que …"; none for a moment of the day
    title_en: str
    note: str = ""


class Reply(Overridable):
    """What you may hear back. Only to understand, so it can go further than the phrase."""

    text: str
    en: str


class BookPhrase(Phrase):
    hear: list[Reply] = Field(default_factory=list)
    note: str = ""


class BookSection(BaseModel):
    id: str = Field(pattern=r"^[a-z]+$")  # stands in the page's address
    pics: tuple[str, str]  # drawings of frontend/public/pics
    title: str
    title_en: str
    phrases: list[BookPhrase] = Field(min_length=4)


class Phrasebook(BaseModel):
    """The survival phrasebook: ready sentences for real places, with the answers you'll hear."""

    numbers: list[tuple[str, str]]  # as written, and as said
    sections: list[BookSection] = Field(min_length=3)


class SoundPair(BaseModel):
    """Two words that differ only in this sound: which one did you hear?"""

    a: str
    a_en: str
    b: str
    b_en: str


class SoundStep(BaseModel):
    """One thing for the mouth to try, and what to say with it. Days may pass before the next one."""

    title: str
    how: str
    say: str = ""  # a noise to make, not a word: nobody says it for them
    words: list[tuple[str, str]] = Field(default_factory=list)  # from easy to hard

    @model_validator(mode="after")
    def _has_something_to_say(self):
        if not self.say and not self.words:
            raise ValueError(f"nothing to say in {self.title!r}")
        return self


class SoundCard(Overridable):
    """One sound (or a habit, like running words together): how to make it, and words to try it in."""

    id: str
    title: str
    spelled: list[str]  # the letters that make it
    phones: list[str]  # as the pronunciation coach writes it (es_g2p.py); none for a silent letter
    after: int  # shown once this unit is done: the first with words that need it
    like: str  # the nearest thing in English
    how: str  # what the mouth does
    hook: str  # something to remember it by
    words: list[tuple[str, str]] = Field(min_length=3)
    pairs: list[SoundPair] = Field(default_factory=list)
    line: str  # a sentence full of it
    line_en: str
    # The practice page shows only cards with steps (app/course/sounds.py).
    promise: str = ""  # said first: how long it takes, and what that means for the learner
    frames: list[str] = Field(default_factory=list)  # sentences that fit either word of a pair, at {}
    steps: list[SoundStep] = Field(default_factory=list)
    accent: str | None = None  # the variant whose voices say it, where the learner's own say it unclearly


class KanaWord(BaseModel):
    word: str
    meaning: str


class KanaSetContent(BaseModel):
    intro: str
    words: list[KanaWord] = Field(default_factory=list)


class Rewrite(BaseModel):
    """A piece of a content file, as it stands and as it should be."""

    lang: str
    file: str
    why: str
    was: str
    now: str


def _read(lang: str, pattern: str, drafts: bool = False) -> list[dict]:
    """The course files that match, and the drafts too when they are being tried."""
    folders = [CONTENT_DIR, DRAFTS_DIR] if settings.drafts or drafts else [CONTENT_DIR]
    out = []
    for path in (p for folder in folders for p in sorted((folder / lang).glob(pattern))):
        out.append(tomllib.loads(as_read(path)))
    return out


def as_read(path: Path) -> str:
    """A content file, with the new wording in it when the drafts are being tried."""
    text = path.read_text("utf-8")
    if settings.drafts and path.is_relative_to(CONTENT_DIR):
        for r in rewrites(path.relative_to(CONTENT_DIR).parts[0]):
            if path == CONTENT_DIR / r.lang / r.file:
                text = text.replace(r.was, r.now)
    return text


@made_once
def rewrites(lang: str) -> tuple[Rewrite, ...]:
    """Lines of the course that are to sound more natural, once the owner says so (drafts/<lang>/rewrites.toml)."""
    path = DRAFTS_DIR / lang / "rewrites.toml"
    lines = tomllib.loads(path.read_text("utf-8"))["lines"] if path.exists() else []
    return tuple(Rewrite(lang=lang, **line) for line in lines)


@made_once
def _authored(lang: str) -> tuple[Unit, ...]:
    """The course files as written, overrides not applied."""
    out = [Unit.model_validate(data) for data in _read(lang, "[0-9]*.toml")]
    out.sort(key=lambda u: u.order)
    return tuple(out)


# What a learner might type for an item, used to accept the other variant's words.
_ANSWER_FIELDS = {"Word": ("term", "accept"), "Phrase": ("text", "accept"), "PhraseCard": ("text",),
                  "BookPhrase": ("text", "accept"), "Sentence": ("text", "accept")}


def _answers(model: type[BaseModel], data: dict) -> list[str]:
    out: list[str] = []
    for field in _ANSWER_FIELDS.get(model.__name__, ()):
        value = data[field]
        out.extend(value if isinstance(value, list) else [value])
    return out


def _resolve(item, variant: Variant, others: tuple[Variant, ...]):
    """`item` as said in `variant`, with nested content resolved too."""
    if isinstance(item, list):
        return [_resolve(x, variant, others) for x in item]
    if not isinstance(item, Overridable):
        return item
    fields = {name: _resolve(getattr(item, name), variant, others)
              for name in type(item).model_fields if name not in _OVERRIDE_KEYS | {"other_forms"}}
    mine = {**fields, **(getattr(item, variant.content_key) or {} if variant.content_key else {})}
    other_forms: list[str] = []
    for other in others:
        theirs = {**fields, **(getattr(item, other.content_key) or {} if other.content_key else {})}
        other_forms += [a for a in _answers(type(item), theirs)
                        if a not in _answers(type(item), mine) and a not in other_forms]
    # Validated again, so an override can't break a rule (e.g. a gap-fill's answer index).
    return type(item).model_validate({**mine, "other_forms": other_forms})


@made_once
def units(lang: str, variant: str | None = None) -> tuple[Unit, ...]:
    """The course for a language, in the learner's variant (the default if None)."""
    authored = _authored(lang)
    v = find_variant(lang, variant)
    if v is None:  # a language without variants
        return authored
    others = tuple(o for o in variants(lang) if o.code != v.code)
    out = []
    for u in authored:
        resolved = _resolve(u, v, others)
        out.append(resolved.model_copy(update={"variant": v.code}))
    return tuple(out)


def unit(unit_id: str, variant: str | None = None) -> Unit | None:
    lang = unit_id.split("-")[0]
    if not (CONTENT_DIR / lang).is_dir():
        return None
    return next((u for u in units(lang, variant) if u.id == unit_id), None)


@made_once
def stories(lang: str, variant: str | None = None) -> tuple[Story, ...]:
    """The picture stories of a course, in the order of the units they follow."""
    out = _in_variant(Story, lang, "stories/*.toml", variant)
    return tuple(sorted(out, key=lambda s: (s.after, s.id)))


def _in_variant(model: type[Overridable], lang: str, pattern: str, variant: str | None) -> list:
    """Whole files of one kind, each resolved for the learner's variant."""
    v = find_variant(lang, variant)
    items = [model.model_validate(data) for data in _read(lang, pattern)]
    if v is None:  # a language without variants
        return items
    others = tuple(o for o in variants(lang) if o.code != v.code)
    return [_resolve(i, v, others).model_copy(update={"variant": v.code}) for i in items]


@made_once
def packs(lang: str, variant: str | None = None) -> tuple[Pack, ...]:
    """The word packs of a course, in order. None is in the course yet, only among the drafts."""
    return tuple(sorted(_in_variant(Pack, lang, "packs/*.toml", variant), key=lambda p: p.order))


@made_once
def phrase_sets(lang: str, variant: str | None = None) -> tuple[PhraseSet, ...]:
    """The phrase cards of a course, in the order they are learnt."""
    v = find_variant(lang, variant)
    others = tuple(o for o in variants(lang) if v and o.code != v.code)
    sets = [s for data in _read(lang, "phrases.toml") for s in PhraseDeck.model_validate(data).sets]
    if v is None:
        return tuple(sets)
    return tuple(s.model_copy(update={"phrases": _resolve(s.phrases, v, others)}) for s in sets)


@made_once
def phrase_cards(lang: str, variant: str | None = None) -> dict[str, PhraseCard]:
    return {p.id: p for s in phrase_sets(lang, variant) for p in s.phrases}


@made_once
def phrasebook(lang: str, variant: str | None = None) -> tuple[BookSection, ...]:
    """The survival phrasebook, section by section; empty for a course without one."""
    v = find_variant(lang, variant)
    others = tuple(o for o in variants(lang) if v and o.code != v.code)
    sections = [s for data in _read(lang, "phrasebook.toml") for s in Phrasebook.model_validate(data).sections]
    if v is None:
        return tuple(sections)
    return tuple(s.model_copy(update={"phrases": _resolve(s.phrases, v, others)}) for s in sections)


@made_once
def book_numbers(lang: str) -> tuple[tuple[str, str], ...]:
    """The numbers at the end of the phrasebook: prices, times, platforms."""
    return tuple(n for data in _read(lang, "phrasebook.toml") for n in Phrasebook.model_validate(data).numbers)


@made_once
def sounds(lang: str, variant: str | None = None) -> tuple[SoundCard, ...]:
    """The sound cards of a course, in the order they are needed."""
    v = find_variant(lang, variant)
    others = tuple(o for o in variants(lang) if v and o.code != v.code)
    cards = [SoundCard.model_validate(c) for data in _read(lang, "sounds.toml", settings.sounds) for c in data["sounds"]]
    return tuple(_resolve(cards, v, others) if v else cards)


def sound_texts(card: SoundCard) -> list[str]:
    """Everything a sound card may ask to hear."""
    either = [w for p in card.pairs for w in (p.a, p.b)]
    return [card.line, *either, *(f.format(w) for f in card.frames for w in either),
            *(w for w, _ in card.words), *(w for s in card.steps for w, _ in s.words)]


@made_once
def sentences(lang: str, variant: str | None = None) -> tuple[Sentence, ...]:
    """The sentences for Review, in the order they are met. A language without any has none."""
    v = find_variant(lang, variant)
    others = tuple(o for o in variants(lang) if v and o.code != v.code)
    files = sorted((SentenceFile.model_validate(d) for d in _read(lang, "sentences/[0-9]*.toml")), key=lambda f: f.after)
    out = [s.model_copy(update={"after": f.after}) for f in files for s in f.sentences]
    return tuple(_resolve(out, v, others) if v else out)


@made_once
def families(lang: str) -> dict[str, Family]:
    found = [Family.model_validate(f) for data in _read(lang, "sentences/families.toml") for f in data["families"]]
    return {f.id: f for f in found}


def try_drafts(on: bool = True) -> None:
    """Read the drafts as part of the course, or stop: for the plan tool and the tests."""
    settings.drafts = on
    for made in _made:
        made.cache_clear()


def story_unit(story: Story) -> Unit:
    """The unit whose words a story needs."""
    return next(u for u in units(story.lang, story.variant) if u.order == story.after)


@lru_cache(maxsize=1)
def kana_content() -> tuple[dict[str, str], dict[str, KanaSetContent]]:
    with open(CONTENT_DIR / "ja" / "kana.toml", "rb") as f:
        data = tomllib.load(f)
    sets = {k: KanaSetContent.model_validate(v) for k, v in data["sets"].items()}
    return data["mnemonics"], sets


def phrase_tokens(phrase: Phrase) -> list[str]:
    if phrase.tokens:
        return phrase.tokens
    return [t.strip("¿?¡!.,;:") for t in phrase.text.split() if t.strip("¿?¡!.,;:")]
