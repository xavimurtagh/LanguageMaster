"""The Review API: the cards that are due, each asked with as much help as it still needs, and
the new ones the course gives every day (app/course/deck.py)."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app import billing
from app.auth import current_user
from app.course import content, deck, exercises
from app.course.api import _lang, _stamped_at, learner_variant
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


def _card(card: dict, lang: str, before: set[int], met: list[str], pictures: dict) -> dict:
    """A card as the app shows it. Their own Anki cards stay as they made them: read, then the answer."""
    knew, last, own = card.pop("knew"), card.pop("last"), card.pop("deck_id") is not None
    out = {**card, "picture": pictures.get(card["term"]), "stage": deck.READ, "first": False, "about": None}
    if own:
        return out
    item = deck.details(lang).get(card["term"])
    # What they knew before coming here needs no reading first: straight to saying it.
    out["stage"] = deck.stage(knew + (deck.SAY if item and item.after in before else 0), last)
    if not card["meaning_en"]:
        out["stage"] = deck.READ
    if item is None:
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


@router.get("/due")
def due(request: Request, user: User, lang: str = "es", limit: int = 20) -> dict:
    """The next cards. `total`: all that are due. `again`: when none are, today's new cards for
    the second time, a few minutes early."""
    if lang not in LANGUAGES:
        return {"cards": [], "total": 0, "again": []}
    store = request.app.state.store
    store.let_in(user, lang)
    units, before = _units(request, user, lang)
    store.give(user, lang, _to_give(request, user, lang, units), deck.PACES[_pace(request, user, lang)])
    cards = store.due_cards(user, lang, limit=limit)
    again = [] if cards else store.due_cards(user, lang, limit=limit, ahead=True)
    pictures = exercises.pictures(lang)
    met = [c["term"] for c in store.learned(user, lang)]
    cards, again = ([_card(c, lang, before, met, pictures) for c in some] for some in (cards, again))
    return {"cards": cards, "again": again, "total": store.due_count(user, lang)}


@router.post("/grade")
def grade(body: GradeIn, request: Request, user: User) -> dict:
    due = request.app.state.store.grade_card(body.card_id, body.rating, user)
    if due is None:
        return {"ok": False, "error": "unknown card"}
    return {"ok": True, "due": due}


@router.get("/standing")
def standing(request: Request, user: User, lang: str = "es") -> dict:
    """Where the learner stands, by their own answers: what they understand by ear and what they can
    say, how many new cards come a day, and how many the units they have done still hold."""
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
    return {**counts, "waiting": len(left), "more": MORE, "pace": pace, "paces": deck.PACES}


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
