"""Where to start: a short adaptive test drawn from the units themselves.

The course is a line of units, and a learner knows it up to some point. Each answer moves
the odds of where that point is; the next question comes from the unit the odds leave most
open, so it gets harder after a right answer and easier after a wrong one. The result leans
early: a unit that feels easy costs a few minutes, one that is too hard costs the learner.

Japanese reads kana first, because every unit is written in them. Those questions are typed,
so they can't be guessed.

Nothing is kept between questions: the same seed and the same answers always lead to the
same next question, so the client sends its answers so far each time.
"""

import random
import re
from dataclasses import dataclass, field

from app.course import content, exercises
from app.course.content import Phrase, Unit
from app.languages import LEVELS

BACKGROUNDS = ("some", "chat")  # "a few words and phrases", "I can hold a simple chat"
MAX_UNIT_QUESTIONS = 12
MIN_UNIT_QUESTIONS = 4
SURE = 0.85  # stop early when the starting point is this certain, give or take one unit
KEEP = 0.65  # how sure it must be that a unit is known before it is skipped

# Per kind: (chance of a right answer without knowing it, chance of a wrong one despite knowing it)
_ODDS = {"listen": (0.25, 0.12), "gap": (None, 0.12), "build": (0.1, 0.2), "type": (0.03, 0.25)}
KINDS = ("listen", "gap", "build", "type")

_KATAKANA = re.compile(r"[ァ-ヺ]")


@dataclass(frozen=True)
class Stage:
    """A step of reading kana: `need` right answers pass it, two wrong ones end it."""

    sets: tuple[str, ...]  # known once it is passed
    words_from: tuple[str, ...]
    need: int

    @property
    def most(self) -> int:
        return self.need + 1


KANA_STAGES = (
    Stage(tuple(f"h{i}" for i in range(1, 10)), ("h4", "h5", "h6", "h7", "h8", "h9"), 2),
    Stage(("h10", "h11"), ("h10", "h11"), 1),
    Stage(tuple(f"k{i}" for i in range(1, 7)), ("k3", "k4", "k5", "k6"), 2),
)


@dataclass
class Step:
    """The next question, or (no item) the ids of the units and kana sets already known."""

    item: dict | None = None
    asked: int = 0
    most: int = 0  # how many questions it can take at most
    known: list[str] = field(default_factory=list)


def _kana_question(ctx: exercises.Ctx, word: str) -> dict:
    return {
        "id": ctx.next_id("type"),
        "kind": "type",
        "skill": "reading",
        "instruction": "How is this read? Type it in romaji",
        "prompt": {"text": word, "lang": "ja", "roma": None, "big": True},  # never with its romaji
        "accepted": [word],
        "answer_lang": "ja",
    }


def _lines(unit: Unit) -> list[Phrase]:
    """Whole sentences of a unit: long enough that hearing them tells something."""
    lines = [*unit.phrases, *unit.dialogue, *(l for s in unit.scenes for l in s.lines)]
    seen: dict[str, Phrase] = {}
    for l in lines:
        p = l if isinstance(l, Phrase) else Phrase(text=l.text, en=l.en)
        if len(p.text) >= (6 if unit.lang == "ja" else 10):
            seen.setdefault(p.text, p)
    return list(seen.values())


def _buildable(unit: Unit) -> list[Phrase]:
    # Japanese has no spaces to split a dialogue line on; its phrases have hand-made tiles.
    pool = unit.phrases if unit.lang == "ja" else _lines(unit)
    return [p for p in pool if 3 <= len(content.phrase_tokens(p)) <= 7]


def _pool(unit: Unit, kind: str) -> list:
    if kind == "listen":
        return _lines(unit)
    if kind == "gap":
        gaps = [c for g in unit.grammar for c in g.practice]
        return [c for c in gaps if len(c.options) > 2] or gaps
    if kind == "build":
        return _buildable(unit)
    # Not "hotel", nor "ago (hace + a time)": the English would give the answer away.
    return [w for w in unit.words if not w.term.startswith("〜")
            and not any(a.lower() in w.meaning.lower() for a in exercises.accepted_words(unit.lang, w))]


def _text(source) -> str:
    return " ".join([getattr(source, "text", ""), getattr(source, "sentence", ""), getattr(source, "term", ""),
                     *getattr(source, "options", [])])


def _apart(right: str, others: list[str]) -> list[str]:
    """Leaves out the ones that say the same and more, or less: "Me too! Do you like dancing?" """
    def core(s: str) -> str:
        return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()

    return [o for o in others if core(o) not in core(right) and core(right) not in core(o)]


def _question(ctx: exercises.Ctx, unit: Unit, kind: str, source) -> dict:
    if kind == "listen":
        others = _apart(source.en, [p.en for p in _lines(unit)])
        return exercises.listen_line(ctx, source, others, "Listen. What does it mean?")
    if kind == "gap":
        return exercises.gap(ctx, source)
    if kind == "build":
        return exercises.build_sentence(ctx, source, _buildable(unit))
    return exercises.type_word(ctx, source)


def _odds(kind: str, source) -> tuple[float, float]:
    guess, slip = _ODDS[kind]
    return (1 / len(source.options) if guess is None else guess), slip


def _prior(n: int, background: str) -> list[float]:
    """How likely each starting point is before any question (n: past the last unit)."""
    if background == "chat":
        return [1 / (n + 1)] * (n + 1)
    weights = [0.88 ** k for k in range(n + 1)]
    return [w / sum(weights) for w in weights]


def _update(p: list[float], unit: int, right: bool, guess: float, slip: float) -> list[float]:
    """Bayes: p[k] is the chance that exactly the first k units are known."""
    out = []
    for k, prob in enumerate(p):
        chance = 1 - slip if k > unit else guess
        out.append(prob * (chance if right else 1 - chance))
    total = sum(out)
    return [x / total for x in out]


def _knows(p: list[float], unit: int) -> float:
    return sum(p[unit + 1:])


def _settled(p: list[float]) -> bool:
    # Past the end is not "give or take one": is there anything left to teach, or not?
    return max(p[0], p[-1], *(p[k] + p[k + 1] for k in range(len(p) - 2))) >= SURE


def step(lang: str, variant: str | None, seed: int, background: str, answers: list[bool]) -> Step:
    """Replays the test up to the next question. `answers`: right or not, in order."""
    rng = random.Random(f"placement:{lang}:{seed}")
    ctx = exercises.Ctx(lang, rng)
    given = iter(answers)
    asked = 0
    known: list[str] = []
    reads_katakana = True

    if lang == "ja":
        later = sum(s.most for s in KANA_STAGES) + MAX_UNIT_QUESTIONS
        for stage in KANA_STAGES:
            words = [w for s in stage.words_from for w, _r, _m in exercises.kana_cards(s) if len(w) >= 3]
            rng.shuffle(words)
            right = wrong = 0
            most = asked + later
            while right < stage.need and wrong < 2:
                answer = next(given, None)
                if answer is None:
                    ctx.n = asked  # ids follow the questions
                    return Step(item=_kana_question(ctx, words[right + wrong]), asked=asked, most=most)
                asked += 1
                right, wrong = right + answer, wrong + (not answer)
            later -= stage.most
            if right >= stage.need:
                known += stage.sets
            elif stage is KANA_STAGES[-1]:
                reads_katakana = False  # it comes after unit 1; the units are still worth asking
            else:
                return Step(asked=asked, most=asked, known=known)

    units = list(content.units(lang, variant))
    p = _prior(len(units), background)
    times = [0] * len(units)
    used: set[tuple[str, str]] = set()
    most = asked + MAX_UNIT_QUESTIONS
    for n in range(MAX_UNIT_QUESTIONS):
        if n >= MIN_UNIT_QUESTIONS and _settled(p):
            break
        # The unit whose odds are nearest even says the most; one asked before says less.
        at = min(range(len(units)), key=lambda u: abs(_knows(p, u) - 0.5) + 0.12 * times[u])
        unit = units[at]
        times[at] += 1
        for kind in KINDS[n % 4:] + KINDS[:n % 4]:
            sources = [s for s in _pool(unit, kind) if (unit.id, _text(s)) not in used
                       and (reads_katakana or not _KATAKANA.search(_text(s)))]
            if sources:
                break
        else:  # every question of this unit is used up (or unreadable): the odds stand
            break
        source = rng.choice(sources)
        used.add((unit.id, _text(source)))
        answer = next(given, None)
        if answer is None:
            ctx.n = asked
            return Step(item=_question(ctx, unit, kind, source), asked=asked, most=most)
        asked += 1
        p = _update(p, at, answer, *_odds(kind, source))

    start = max(k for k in range(len(units) + 1) if k == 0 or sum(p[k:]) >= KEEP)
    known += [u.id for u in units[:start]]
    return Step(asked=asked, most=asked, known=known)


def level_of(lang: str, known: list[str]) -> str:
    """The level to speak at: that of the first unit not known; past the last one, the next level."""
    units = content.units(lang)
    level = next((u.level for u in units if u.id not in known), None)
    if level:
        return level
    return LEVELS[min(LEVELS.index(units[-1].level) + 1, len(LEVELS) - 1)]
