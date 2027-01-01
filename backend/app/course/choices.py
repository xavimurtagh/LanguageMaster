"""Which wrong answers stand beside the right one: words of the same kind, ones already met first. With "coffee"
and "tea" beside it, "I want" gives itself away; beside "I have" and "you are" it has to be known."""

import re

from app.course import content
from app.course.content import Unit, Word

_PERSON = re.compile(r"(I|you|we|it) [a-z]|he/she is|there is|do you|my name is", re.I)
_ASKS = re.compile(r"(what|where|who|how|which|at what)\b(?!.*[.!])", re.I)
# Said for the same thing, though the English differs.
_SAME = [{"¿cómo estás?", "¿qué tal?"}, {"después", "luego"}, {"はじめまして", "よろしくおねがいします"},
         {"ください", "おねがいします"}]
# By what the English says, so that one list serves both languages.
_LISTS = {
    "thing": "student|teacher|book|pen|bag|tea|water|coffee|bread|toilet|desk|cat|dog|umbrella|money|movie|name|email|"
             "photo|day off|company|friend|party|mountain|river|sea|hot spring|trip|train|car|weather|rain|summer|winter",
    "place": "japan|america|the uk|spain|tokyo",
    "pointing": "this|that(?!')",
    "greeting": "hello|hi|good morning|good afternoon|good evening|goodbye|see you|nice to meet|thank you|thanks|"
                "you're welcome|please|excuse me|pleased to meet|welcome|of course|don't worry",
    "number": "one|two|three|four|five|ten|twelve|fifteen|twenty|fifty|one hundred|hundred|thousand|ten thousand|"
              "yen|o'clock|half past|quarter past",
    "day": "monday|tuesday|wednesday|thursday|friday|saturday|sunday|the weekend|weekend",
    "color": "red|blue|black|white",
    "quality": "big|small|cheap|expensive|new|old|tasty|pretty|tired|happy|fun|boring|great|fast|comfortable|sick|"
               "mexican|liked|disliked|hot|cold|true|together",
    "time": "today|tomorrow|yesterday|last|ago|always|never|sometimes|every day|all day|now|right now|early|late|"
            "already|not yet|ever|first|then|afterwards|finally|when|this morning|in the morning|in the afternoon|morning|"
            "evening|someday|for the first time|as a child",
    "where": "near|far|on the|straight|under|in|behind|next to|in front",
    "whose": "my|your|our|their|'s",
}
_KINDS = {name: re.compile(rf"({words})(?![a-z])", re.I) for name, words in _LISTS.items()}


def kind(w: Word) -> str:
    """What sort of word it is, for the choices only."""
    means = re.sub(r"^\([^)]*\) ", "", w.meaning)
    if w.term.split(" ")[0] in {"el", "la", "los", "las"}:
        return next((k for k in ("day", "time") if _KINDS[k].match(means)), "thing")
    if "(to a friend)" in w.meaning and w.term not in {"tu"}:
        return "command"
    if _PERSON.match(means):
        return "person"  # a verb that says who: "I want"
    if w.term.startswith("¿") or _ASKS.match(means):
        return "question"
    if re.match(r"to (?!us|them|you)", means):
        return "action"
    return next((name for name, r in _KINDS.items() if r.match(means)), "other")


def _senses(w: Word) -> set[str]:
    return {s.strip().lower() for s in re.split(r"[,;?!…]", re.sub(r"\([^)]*\)", "", w.meaning)) if s.strip()}


def _gender(w: Word) -> str | None:
    m = re.search(r"\((masculine|feminine)\)", w.meaning)
    return m[1] if m else None


def both_right(a: Word, b: Word) -> bool:
    """Could one be taken for the other? Then a question may not offer both."""
    if a.term in b.accept or b.term in a.accept or {a.term, b.term} in _SAME:
        return True
    if _gender(a) and _gender(b) and _gender(a) != _gender(b):
        return False
    return bool(_senses(a) & _senses(b))


def rivals(ctx, unit: Unit, word: Word) -> list[Word]:
    """Three wrong answers: the same kind of word, met by now (or soon), from this unit."""
    here = {w.term for w in unit.words}
    pool = {}
    for u in content.units(unit.lang, unit.variant):  # the unit's own variant: never "el móvil" beside "el celular"
        for w in u.words:
            pool.setdefault(w.term, (max(0, u.order - unit.order), w.term not in here, w))
    mine = kind(word)
    able = [(kind(w) != mine, later, away, ctx.rng.random(), w)
            for later, away, w in pool.values() if w.term != word.term and not both_right(w, word)]
    # Another kind only if the whole course hasn't three; those come from this unit first.
    out: list[Word] = []
    for *_rank, w in sorted(able, key=lambda x: x[:4]):
        if w.meaning != word.meaning and all(not both_right(w, o) for o in out):
            out.append(w)
        if len(out) == 3:
            break
    return out
