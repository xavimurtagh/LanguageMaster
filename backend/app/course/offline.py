"""Lessons to keep on a phone, for when there is no connection (docs/OFFLINE.md).

`GET /api/offline/unit/<id>` and `/kana/<id>` give a unit's lessons, just as they are online, with
what the app needs to check typed answers by itself and a list of the sounds they play. The app then
asks for those sounds a few at a time (`POST /api/offline/sounds`). `/cards` gives the cards of the next
days in the same way. Part of Plus (docs/BUSINESS_MODEL.md)."""

import json
import struct
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app import billing
from app.auth import current_user
from app.course import answers, content, exercises, kana, review, sound
from app.course.api import PACE, _lang, _unit_or_404, kana_lesson, learner_pace, learner_variant, unit_lesson
from app.course.phrases import Minutes
from app.languages import CastVoice, LanguageConfig, language_config, variants

router = APIRouter(prefix="/api/offline")
User = Annotated[str, Depends(current_user)]
CARDS_FOR = timedelta(days=3)  # a weekend away
MOST_CARDS = 100
AT_ONCE = 12  # sounds in one request: one that has to be made first takes about a second


class Said(BaseModel):
    """One sound, as the app asks for it: `voice` None is the course's own."""

    text: str = Field(min_length=1, max_length=200)
    voice: CastVoice | None = None
    fast: bool = False  # at least natural speed


def _require_plus(request: Request, user: str, lang: str) -> None:
    if billing.access(request, user, lang).plan != "plus":
        raise HTTPException(402, billing.PLUS_REQUIRED)


# -- which sounds a lesson plays ---------------------------------------------------


def _texts(item: dict, lang: str) -> Iterator[tuple[str | None, dict]]:
    """Everything in a lesson's step that can be heard, with who says it. Follows what the app plays
    (LessonPlayer.tsx, Scene.tsx, Mission.tsx); e2e/offline.js notices what is forgotten here."""
    info = item.get("info", {})
    for t in (item.get("prompt"), item.get("full"), item.get("cue"), item.get("after"), *item.get("choices", []),
              *info.get("rows", []), *info.get("examples", []), *info.get("lines", [])):
        if t:
            yield t.get("audio") or (t.get("text") if t["lang"] == lang else None), t
    yield info.get("example"), {"voice": info.get("example_voice")}
    for line in info.get("lines", []):  # a word tapped in a text
        yield from ((p["t"], line) for p in line.get("parts") or [] if p.get("en"))
    yield from ((g["kana"], {}) for g in info.get("grid", []))
    yield from ((t, {}) for t in (*item.get("tiles", []), *item.get("accepted", [])))
    for turn in item.get("turns", []):
        yield turn["text"], turn
        yield turn["reply"]["text"], {}
        yield item["again"], turn
    if "ending" in item:
        yield item["ending"]["text"], item["ending"]


def sounds(items: list[dict], lang: str, picked: str | None) -> list[Said]:
    return _each_once((t for item in items for t in _texts(item, lang)), lang, picked)


def _each_once(texts: Iterable[tuple[str | None, dict]], lang: str, picked: str | None) -> list[Said]:
    """`picked`: the voice the learner chose for the course, as in `audioUrl` (lib/learn.ts)."""
    known, out = exercises.course_texts(lang), {}
    for text, who in texts:
        text = (text or "").replace("〜", "").strip()
        if text in known:
            said = Said(text=text, voice=who.get("voice") or picked or who.get("by"), fast=bool(who.get("fast")))
            out[(said.text, said.voice, said.fast)] = said
    return list(out.values())


def _card_texts(card: dict) -> Iterator[tuple[str | None, dict]]:
    """What a card plays (`playCard` in lib/learn.ts, ReviewFace.tsx, Phrase.tsx)."""
    if card["phrase"]:
        yield from ((t["text"], card["phrase"]) for t in (card["phrase"]["line"], *card["phrase"]["swaps"]))
    else:
        yield card["term"], card["picture"] or {}
        yield card["example"], {}


# -- checking a typed answer without the server ------------------------------------


def _with_answers(item: dict, lang: str) -> dict:
    """Spanish is checked from the item itself (lib/answers.ts). Japanese needs a dictionary, which
    stays here, so its answers travel with everything it would have said about them."""
    if item["kind"] != "type" or lang != "ja":
        return item
    return {**item, "check": answers.ja_targets(item["accepted"])}


# -- the API -----------------------------------------------------------------------


def _speeds(request: Request, user: str, lang: str, unit: content.Unit | None) -> dict[bool, float]:
    """Normal and `fast`. By the time the unit is done they will have reached it, so it is said at its own pace."""
    pace = learner_pace(request, user, lang)
    if unit:
        pace = max([pace, *(speed for first, speed in PACE.get(lang, ()) if first <= unit.order)])
    return {False: pace, True: max(1.0, pace)}


def _key(tts, cfg: LanguageConfig, text: str, speed: float) -> str:
    """Names a sound by all that changes how it sounds, so the app only fetches what is new."""
    return sound.cache_path(cfg, text, speed).stem[:24] + "?" * sound.stands_in(tts, cfg)


def _listed(request: Request, user: str, lang: str, variant: str | None, said: list[Said],
            unit: content.Unit | None = None) -> list[dict]:
    tts, speeds = request.app.state.providers[2], _speeds(request, user, lang, unit)
    return [{**s.model_dump(), "speed": speeds[s.fast],
             "key": _key(tts, language_config(lang, variant, s.voice), s.text, speeds[s.fast])} for s in said]


def _pack(request: Request, user: str, lang: str, id: str, lessons: list[dict], voice: str | None,
          unit: content.Unit | None = None) -> dict:
    variant = learner_variant(request, user, lang)
    listed = _listed(request, user, lang, variant, sounds([i for l in lessons for i in l["items"]], lang, voice), unit)
    return {
        "id": id, "lang": lang, "variant": variant, "sounds": listed, "at_once": AT_ONCE,
        "lessons": [{**l, "items": [_with_answers(i, lang) for i in l["items"]]} for l in lessons],
    }


@router.get("/unit/{unit_id}")
def unit_pack(unit_id: str, request: Request, user: User, voice: CastVoice | None = None) -> dict:
    unit = _unit_or_404(unit_id, request, user)
    _require_plus(request, user, unit.lang)
    lessons = [unit_lesson(unit_id, l, request, user) for l, _title in exercises.lessons(unit)]
    return _pack(request, user, unit.lang, unit_id, lessons, voice, unit)


@router.get("/kana/{set_id}")
def kana_pack(set_id: str, request: Request, user: User, voice: CastVoice | None = None) -> dict:
    if kana.set_by_id(set_id) is None:
        raise HTTPException(404, "Kana set not found.")
    _require_plus(request, user, "ja")
    return _pack(request, user, "ja", set_id, [kana_lesson(set_id, user)], voice)


@router.get("/cards")
def cards_pack(request: Request, user: User, lang: str = "es", tz: Minutes = 0, voice: CastVoice | None = None) -> dict:
    """The cards that are due now or in the next days, soonest first. Not those of their own Anki decks: what
    is on them isn't the course's, so it can't be kept with its sound."""
    _require_plus(request, user, _lang(lang))
    before, _ = review.hand_out(request, user, lang, tz)
    known, now = exercises.course_texts(lang), datetime.now(timezone.utc)
    rows = [c for c in request.app.state.store.due_cards(user, lang, now=now + CARDS_FOR, limit=3 * MOST_CARDS)
            if c["deck_id"] is None and c["term"].replace("〜", "").strip() in known][:MOST_CARDS]
    cards, variant = review.as_shown(request, user, lang, before, rows), learner_variant(request, user, lang)
    said = _each_once((t for c in cards for t in _card_texts(c)), lang, voice)
    return {"lang": lang, "variant": variant, "now": now.isoformat(), "cards": cards, "at_once": AT_ONCE,
            "sounds": _listed(request, user, lang, variant, said)}


class SoundsIn(BaseModel):
    lang: str
    variant: str | None = None
    unit: str | None = None  # whose pace; none for kana
    sounds: list[Said] = Field(min_length=1, max_length=AT_ONCE)


@router.post("/sounds")
async def sounds_pack(body: SoundsIn, request: Request, user: User) -> Response:
    """The sounds asked for as one file: the length of a list (4 bytes, little-endian), the list in
    JSON (`size`, `type` and `speed` of each), then the sounds one after the other."""
    lang = _lang(body.lang)
    _require_plus(request, user, lang)
    if body.variant is not None and body.variant not in {v.code for v in variants(lang)}:
        raise HTTPException(400, "Unknown variant.")
    if any(s.text not in exercises.course_texts(lang) for s in body.sounds):
        raise HTTPException(400, "Only the course's own sentences can be kept.")
    unit = _unit_or_404(body.unit, request, user) if body.unit else None
    variant, speeds = body.variant or learner_variant(request, user, lang), _speeds(request, user, lang, unit)
    tts, about, data = request.app.state.providers[2], [], []
    for s in body.sounds:
        made, kind = await sound.small(tts, language_config(lang, variant, s.voice), s.text, speeds[s.fast])
        about.append({"size": len(made), "type": kind, "speed": speeds[s.fast]})
        data.append(made)
    head = json.dumps(about).encode()
    return Response(struct.pack("<I", len(head)) + head + b"".join(data), media_type="application/octet-stream",
                    headers={"Cache-Control": "no-store"})
