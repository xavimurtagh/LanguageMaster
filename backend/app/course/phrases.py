"""Phrase cards: whole sentences people really say, met a few a day beside the lessons (docs/PHRASES.md).

A set opens with the first lesson of its unit. New phrases are shown once with their picture,
and from then on they come back in Review like any other card."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel

from app import billing
from app.auth import current_user
from app.course import content, exercises
from app.languages import LANGUAGES, find_variant

router = APIRouter(prefix="/api")
User = Annotated[str, Depends(current_user)]
Minutes = Annotated[int, Query(ge=-14 * 60, le=14 * 60)]  # the learner's minutes east of UTC

NEW_A_DAY = 5  # what a month of it does to the daily reviews: docs/PHRASES.md


def card(p: content.PhraseCard, lang: str) -> dict:
    """A phrase card as the app shows it, with furigana and romaji for Japanese."""
    speaker = p.picture.who[0]
    return {
        "id": p.id, "line": exercises.said(lang, p.text), "en": p.en,
        "words": [{**exercises.said(lang, w.strip()), "en": en} for w, en in p.words],
        "cue": p.cue, "note": p.note or None,
        "swaps": [{**exercises.said(lang, t), "en": en} for t, en in p.swaps],
        "picture": {**p.picture.model_dump(), "speaker": speaker}, "voice": exercises.voice_of(speaker),
    }


def _way_round(seen: int) -> str:
    """Understand it twice; after that, every other time say it yourself from the picture."""
    return "say" if seen >= 2 and seen % 2 == 0 else "understand"


def with_phrases(cards: list[dict], lang: str, variant: str | None) -> list[dict]:
    """Review cards, the phrases among them as the course has them now: a line corrected in the
    content is corrected in every deck. One that has left the course stays an ordinary card."""
    known = content.phrase_cards(lang, variant)
    out = []
    for c in cards:
        p = known.get(c.pop("phrase") or "")
        out.append({**c, "phrase": card(p, lang) if p else None, "ask": _way_round(c["seen"]) if p else "understand"})
    return out


def _variant(request: Request, user: str, lang: str) -> str | None:
    if lang not in LANGUAGES:
        raise HTTPException(400, "No course for that language yet.")
    v = find_variant(lang, request.app.state.store.get_variant(user, lang))
    return v.code if v else None


def _open(request: Request, user: str, lang: str, variant: str | None) -> list[content.PhraseCard]:
    """The phrases of every unit the learner has begun or knew already, in order."""
    store = request.app.state.store
    access = billing.access(request, user, lang)
    begun = {item.partition("/")[0] for item in store.lesson_progress(user, lang)} | set(store.known_items(user, lang))
    orders = {u.order for u in content.units(lang, variant) if u.id in begun and not access.locked(u.id, lang)}
    return [p for s in content.phrase_sets(lang, variant) if s.after in orders for p in s.phrases]


def _new(request: Request, user: str, lang: str, tz: int, more: bool = False) -> tuple[list, int]:
    """Today's phrases still to meet, and how many open ones wait after them."""
    now = datetime.now(timezone.utc)
    midnight = (now + timedelta(minutes=tz)).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(minutes=tz)
    kept, today = request.app.state.store.kept_phrases(user, lang, midnight)
    waiting = [p for p in _open(request, user, lang, _variant(request, user, lang)) if p.id not in kept]
    n = NEW_A_DAY if more else max(0, NEW_A_DAY - today)
    return waiting[:n], len(waiting[n:])


@router.get("/phrases/new")
def new_phrases(request: Request, user: User, lang: str = "es", tz: Minutes = 0, more: bool = False) -> dict:
    """`more`: the learner has done today's and asked for another handful."""
    today, waiting = _new(request, user, lang, tz, more)
    return {"phrases": [card(p, lang) for p in today], "waiting": waiting}


class KeepIn(BaseModel):
    lang: str
    id: str


@router.post("/phrases/keep")
def keep_phrase(body: KeepIn, request: Request, user: User) -> dict:
    """The learner has met this phrase: from now on it comes back in Review."""
    p = next((p for p in _open(request, user, body.lang, _variant(request, user, body.lang)) if p.id == body.id), None)
    if p is None:
        raise HTTPException(404, "That phrase isn't open yet.")
    request.app.state.store.keep_phrase(user, body.lang, p.id, p.text, p.en)
    return {"ok": True}


@router.get("/cards/today")
def cards_today(request: Request, user: User, lang: str = "es", tz: Minutes = 0) -> dict:
    """What the cards hold today, for the home page and the end of a lesson."""
    store = request.app.state.store
    new, _ = _new(request, user, lang, tz)
    store.let_in(user, lang)
    return {"due": store.count_due(user, lang), "new": len(new), "peek": card(new[0], lang)["picture"] if new else None}
