"""The API of the cards: those that are due, each asked with as much help as it still needs, and the
new ones of the day: phrases with a picture first (phrases.py), then sentences and words from the
units (deck.py)."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app import billing
from app.auth import current_user
from app.course import content, deck, exercises, phrases
from app.course.api import MAX_AGO, _lang, _stamped_at, learner_variant
from app.course.phrases import Minutes
from app.languages import LANGUAGES
from app.models import GradeIn
from app.store import term_key

router = APIRouter(prefix="/api/review")
User = Annotated[str, Depends(current_user)]
MORE = 5  # new cards for "a few more"
ALIKE = 3  # sentences of the same pattern shown with an answer


def _units(request: Request, user: str, lang: str) -> tuple[list[int], set[int]]:
    """The units whose cards the learner may get, in the order to give them, and which of them they
    knew before coming: first what they finished here, then what they knew, from the latest back."""
    store = request.app.state.store
    done, known = store.lesson_progress(user, lang), store.known_items(user, lang)
    access = billing.access(request, user, lang)
    here, before = [], []
    for unit in content.units(lang):
        if access.locked(unit.id, lang):
            continue
        if _stamped_at([(done.get(f"{unit.id}/{l}") or {}).get("first") for l, _ in exercises.lessons(unit)]):
            here.append(unit.order)
        elif unit.id in known:
            before.append(unit.order)
    return here + before[::-1], set(before)


def _to_give(request: Request, user: str, lang: str, units: list[int]) -> list[tuple[str, str | None, str, str]]:
    by_unit: dict[int, list] = {}
    for item in deck.items(lang, learner_variant(request, user, lang)):
        by_unit.setdefault(item.after, []).append((item.term, item.reading, item.meaning, item.example))
    return [card for order in units for card in by_unit.get(order, [])]


def _pace(request: Request, user: str, lang: str) -> str:
    pace = request.app.state.store.get_pace(user, lang)
    return pace if pace in deck.PACES else deck.PACE


def hand_out(request: Request, user: str, lang: str, tz: int) -> tuple[set[int], list[content.PhraseCard]]:
    """The day's new cards. The pace is one number for all of them: today's phrases with a picture,
    which are met one by one, and as many from the units as still fit. Returns the units they knew
    before, and those phrases."""
    store = request.app.state.store
    store.let_in(user, lang)
    units, before = _units(request, user, lang)
    new, _, met = phrases.new(request, user, lang, tz)
    room = deck.PACES[_pace(request, user, lang)] - len(new) - met
    if room > 0:
        store.give(user, lang, _to_give(request, user, lang, units), room)
    return before, new


def _card(card: dict, lang: str, before: set[int], met: list[str], pictures: dict, drawn: dict) -> dict:
    """A card as the app shows it. Their own Anki cards stay as they made them: read, then the answer.
    A phrase is shown as the course has it now, so a line corrected there is corrected in every deck;
    one that has left the course stays an ordinary card."""
    knew, last, own = card.pop("knew"), card.pop("last"), card.pop("deck_id") is not None
    phrase = drawn.get(card["phrase"])
    out = {**card, "picture": pictures.get(card["term"]), "figure": None, "stage": deck.READ, "first": False, "about": None,
           "phrase": phrases.card(phrase, lang) if phrase else None, "line": None}
    if own and not phrase:
        return out
    out["figure"] = exercises.figures(lang).get(phrase.text if phrase else card["term"])
    if lang == "ja":
        out["line"] = exercises.said(lang, card["term"])  # with furigana, as in the lessons
    item = deck.details(lang).get(phrase.text if phrase else card["term"])
    # What they knew before coming here needs no reading first: straight to saying it.
    out["stage"] = deck.stage(knew + (deck.SAY if item and item.after in before else 0), last)
    if not card["meaning_en"]:
        out["stage"] = deck.READ
    if item is None or phrase:
        return out
    out["first"] = last is None and not item.taught
    pattern = deck.patterns(lang).get(item.family or "")
    details = deck.details(lang)
    alike = [t for t in met if t != item.term and t in details and details[t].family == item.family] if pattern else []
    out["about"] = {
        "kind": item.kind, "pieces": list(item.pieces), "when": item.when, "example_en": item.example_en,
        "new": [{"t": t, "en": en} for t, en in item.new], "accept": list(item.accept),
        "pattern": {**pattern, "alike": [{"t": t, "en": details[t].meaning} for t in alike[:ALIKE]]} if pattern else None,
    }
    return out


def as_shown(request: Request, user: str, lang: str, before: set[int], cards: list[dict]) -> list[dict]:
    """Cards from the store as the app shows them."""
    pictures, drawn = exercises.pictures(lang), content.phrase_cards(lang, learner_variant(request, user, lang))
    met = [c["term"] for c in request.app.state.store.learned(user, lang)]
    return [_card(c, lang, before, met, pictures, drawn) for c in cards]


@router.get("/due")
def due(request: Request, user: User, lang: str = "es", limit: int = 20, tz: Minutes = 0) -> dict:
    """The next cards. `total`: all that are due. `again`: when none are, today's new cards for
    the second time, a few minutes early."""
    if lang not in LANGUAGES:
        return {"cards": [], "total": 0, "again": []}
    store = request.app.state.store
    before, _ = hand_out(request, user, lang, tz)
    cards = store.due_cards(user, lang, limit=limit)
    again = [] if cards else store.due_cards(user, lang, limit=limit, ahead=True)
    cards, again = (as_shown(request, user, lang, before, some) for some in (cards, again))
    return {"cards": cards, "again": again, "total": store.due_count(user, lang)}


@router.get("/today")
def today(request: Request, user: User, lang: str = "es", tz: Minutes = 0) -> dict:
    """What the cards hold today, for the home page and the end of a lesson: how many are due, how
    many phrases are new, and the picture of the first."""
    _lang(lang)
    _, new = hand_out(request, user, lang, tz)
    return {"due": request.app.state.store.due_count(user, lang), "new": len(new),
            "peek": phrases.card(new[0], lang)["picture"] if new else None}


@router.post("/grade")
def grade(body: GradeIn, request: Request, user: User) -> dict:
    due = request.app.state.store.grade_card(body.card_id, body.rating, user)
    if due is None:
        return {"ok": False, "error": "unknown card"}
    return {"ok": True, "due": due}


class LateGrade(GradeIn):
    ago: float = Field(ge=0, le=MAX_AGO)  # seconds since it was answered


class LateIn(BaseModel):
    grades: list[LateGrade] = Field(max_length=500)


@router.post("/late")
def late(body: LateIn, request: Request, user: User) -> dict:
    """Cards answered without a connection, oldest first. One that is gone since is passed over."""
    for g in body.grades:
        request.app.state.store.grade_card(g.card_id, g.rating, user, g.ago)
    return {"ok": True}


@router.get("/standing")
def standing(request: Request, user: User, lang: str = "es", tz: Minutes = 0) -> dict:
    """Where the learner stands, by their own answers: what they understand by ear and what they can
    say, how many new cards come a day, and how many more there are: `phrases` with a picture beyond
    today's, and `waiting` in the units they have done."""
    _lang(lang)
    store = request.app.state.store
    units, before = _units(request, user, lang)
    details, counts = deck.details(lang), {"understand": 0, "say": 0}
    for card in store.learned(user, lang):
        item = details.get(card["term"])
        if card["last"] == 1:
            continue
        knew = card["knew"] + (deck.SAY if item and item.after in before else 0)
        counts["understand"] += knew > deck.HEAR  # known when only heard
        counts["say"] += knew > deck.SAY
    have = store.term_keys(user, lang)
    left = {term_key(t, lang) for t, *_ in _to_give(request, user, lang, units)} - have
    pace = _pace(request, user, lang)
    _, open_phrases, _ = phrases.new(request, user, lang, tz)
    return {**counts, "phrases": open_phrases, "waiting": len(left), "more": MORE, "pace": pace, "paces": deck.PACES}


class LangIn(BaseModel):
    lang: str


@router.post("/more")
def more(body: LangIn, request: Request, user: User) -> dict:
    """A few more new cards now, for someone who wants them."""
    lang = _lang(body.lang)
    units, _ = _units(request, user, lang)
    given = request.app.state.store.give(user, lang, _to_give(request, user, lang, units), 0, more=MORE)
    return {"added": given}


class PaceIn(LangIn):
    pace: Literal["calm", "steady", "fast"]


@router.put("/pace")
def set_pace(body: PaceIn, request: Request, user: User) -> dict:
    request.app.state.store.set_pace(user, _lang(body.lang), body.pace)
    return {"pace": body.pace}
