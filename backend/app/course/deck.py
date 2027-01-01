"""What the cards draw from the course besides the phrases with a picture (phrases.py): the sentences
and the words of the packs, a few a day from the units a learner has finished (docs/PHRASES.md).

A sentence card carries more than a bare word: the order of the words, a verb in use, a phrase
to say again. Every card is the same card all along, asked with less help each time (`stage`)."""

import re
from dataclasses import dataclass, field

from app.course import content
from app.languages import variants
from app.store import term_key
from app.tutor.ruby import reading_of

PACES = {"calm": 5, "steady": 8, "fast": 12}  # new cards a day, the phrases among them
PACE = "steady"
# How a card is asked: read and heard, only heard, and said from the English.
READ, HEAR, SAY = 0, 1, 2


@dataclass(frozen=True)
class Item:
    term: str
    meaning: str
    kind: str  # "sentence", "word", or "phrase" (one with a picture)
    after: int
    example: str = ""
    example_en: str = ""
    reading: str | None = None
    family: str | None = None  # sentences with the same one are built alike
    pieces: tuple[dict, ...] = field(default=(), compare=False)
    when: str = ""
    new: tuple[tuple[str, str], ...] = ()
    accept: tuple[str, ...] = ()
    taught: bool = False  # met in a lesson, so nothing new when it comes to Review


def stage(knew: int, last: int | None) -> int:
    """How much help is left, from the times it was known (Good or Easy) and the last answer.
    After "I forgot" some help comes back."""
    now = min(SAY, knew)
    return max(READ, now - 1) if last == 1 else now


def _reading(lang: str, text: str) -> str | None:
    reading = reading_of(text) if lang == "ja" else None
    return None if reading == text else reading


_PLAIN = str.maketrans("áéíóúü", "aeiouu")


def _bones(word: str) -> str:
    """A word without what its other forms change: endings, gender, the vowels of its stem
    (almorzar, almuerzo; rubio, rubia)."""
    word = re.sub(r"(arse|erse|irse|ar|er|ir)$", "", word.lower().translate(_PLAIN))
    return word[:1] + re.sub(r"[aeiou]", "", word[1:])


def _marked(lang: str, term: str, example: str) -> tuple[dict, ...]:
    """An example with its word marked, in whatever form it takes there; unmarked if it can't be found."""
    bare = re.sub(r"^(el|la|los|las|un|una) ", "", term.strip("¿?¡!… ").lower()) if lang == "es" else term
    at = example.lower().find(bare)
    span = (at, at + len(bare)) if at >= 0 else None
    if lang == "es" and " " not in bare and not re.search(rf"(?<!\w){re.escape(bare)}(?!\w)", example, flags=re.I):
        forms = [w for w in re.finditer(r"\w+", example) if len(_bones(bare)) > 1 and _bones(w[0]).startswith(_bones(bare))]
        span = forms[0].span() if forms else None
    if not span:
        return ({"t": example},)
    a, b = span
    return tuple(p for p in ({"t": example[:a]}, {"t": example[a:b], "mark": True}, {"t": example[b:]}) if p["t"])


def _of_unit(lang: str, unit: content.Unit) -> list[Item]:
    """The sentences a unit taught: its phrases, and the examples of its grammar, which share a pattern."""
    taught = [Item(t, en, "sentence", unit.order, reading=_reading(lang, t), family=f"{unit.id}/{i}", pieces=({"t": t},), taught=True)
              for i, g in enumerate(unit.grammar) for t, en in g.examples if len(t.split()) > 1]
    return taught + [Item(p.text, p.en, "sentence", unit.order, reading=_reading(lang, p.text),
                          pieces=({"t": p.text},), accept=tuple(p.accept), taught=True) for p in unit.phrases]


def _in_turn(*rows: list[Item]) -> list[Item]:
    """The rows as one, each spread evenly from the first card to the last."""
    placed = [((i + 0.5) / len(row), n, item) for n, row in enumerate(rows) for i, item in enumerate(row)]
    return [item for _, _, item in sorted(placed, key=lambda p: p[:2])]


@content.made_once
def items(lang: str, variant: str | None = None) -> tuple[Item, ...]:
    """Every card the course can give, in order: unit by unit, sentences and words in turn. A line
    that is also a phrase card is left to that one, which has a picture."""
    out: dict[str, Item] = {}
    drawn = {term_key(p.text, lang) for p in content.phrase_cards(lang, variant).values()}
    sentences, packs = content.sentences(lang, variant), content.packs(lang, variant)
    for unit in content.units(lang, variant):
        said = [Item(s.plain, s.en, "sentence", s.after, family=s.family, pieces=tuple(s.pieces), when=s.when,
                     new=tuple(n for n in s.new if n[0] in s.plain.lower()), accept=tuple(s.accept))
                for s in sentences if s.after == unit.order]
        words = [Item(w.term, w.meaning, "word", p.after, w.example, w.example_en, pieces=_marked(lang, w.term, w.example),
                      accept=tuple(w.accept)) for p in packs if p.after == unit.order for w in p.words]
        for item in _in_turn(_of_unit(lang, unit), said, words):
            if term_key(item.term, lang) not in drawn:
                out.setdefault(item.term, item)
    return tuple(out.values())


@content.made_once
def details(lang: str) -> dict[str, Item]:
    """What the course knows about a card, by its text, in any variant: also the words of the
    lessons, which come into Review with the lesson itself."""
    out: dict[str, Item] = {}
    for v in [v.code for v in variants(lang)] or [None]:
        for item in items(lang, v):
            out.setdefault(item.term, item)
        for s in content.phrase_sets(lang, v):
            for p in s.phrases:
                out.setdefault(p.text, Item(p.text, p.en, "phrase", s.after, reading=_reading(lang, p.text), taught=True))
        for u in content.units(lang, v):
            for w in u.words:
                out.setdefault(w.term, Item(w.term, w.meaning, "word", u.order, w.example, w.example_en,
                                            pieces=_marked(lang, w.term, w.example), accept=tuple(w.accept),
                                            taught=True))
    return out


@content.made_once
def patterns(lang: str) -> dict[str, dict]:
    """What the sentences of a family share, for the ones that are a pattern."""
    out = {f.id: {"title": f.title, "title_en": f.title_en, "note": f.note}
           for f in content.families(lang).values() if f.title}
    for u in content.units(lang):
        for i, g in enumerate(u.grammar):
            out[f"{u.id}/{i}"] = {"title": None, "title_en": g.title, "note": "", "ref": f"{u.id}/{i}"}
    return out
