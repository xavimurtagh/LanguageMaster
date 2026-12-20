"""The Learn path API: the course map, lessons, answer checking, completion,
and cached audio for course content."""

import asyncio
import hashlib
import os
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.auth import current_user, fair_use
from app.config import settings
from app.course import answers, content, exercises, kana
from app.languages import LANGUAGES, tts_speed
from app.tutor.ruby import reading_of

router = APIRouter(prefix="/api")
User = Annotated[str, Depends(current_user)]
MAX_TEXT = 200


def _lang(lang: str) -> str:
    if lang not in LANGUAGES or not (content.CONTENT_DIR / lang).is_dir():
        raise HTTPException(400, "No course for that language yet.")
    return lang


def _unit_or_404(unit_id: str) -> content.Unit:
    unit = content.unit(unit_id)
    if unit is None:
        raise HTTPException(404, "Unit not found.")
    return unit


def _lesson_list(unit: content.Unit, done: dict) -> list[dict]:
    out = []
    for lesson_id, title in exercises.LESSONS:
        p = done.get(f"{unit.id}/{lesson_id}")
        out.append({"id": lesson_id, "title": title, "done": p is not None,
                    "best": p["best"] if p else None})
    return out


def _unit_node(unit: content.Unit, done: dict) -> dict:
    lessons = _lesson_list(unit, done)
    return {
        "type": "unit",
        "id": unit.id,
        "order": unit.order,
        "level": unit.level,
        "title": unit.title,
        "title_en": unit.title_en,
        "can_do": unit.can_do,
        "after_kana": unit.after_kana,
        "lessons": lessons,
        "done": sum(l["done"] for l in lessons),
        "total": len(lessons),
    }


def _kana_node(set_id: str, done: dict) -> dict:
    _sid, title, script, chars = kana.set_by_id(set_id)
    p = done.get(f"kana/{set_id}")
    return {
        "type": "kana",
        "id": set_id,
        "title": title,
        "script": script,
        "chars": [k for k, _ in chars][:6],
        "count": len(chars),
        "done": 1 if p else 0,
        "total": 1,
        "best": p["best"] if p else None,
    }


def course_path(lang: str, done: dict) -> list[dict]:
    """The course in learning order. For Japanese the kana sets come first and
    each unit sits right after the kana set it needs."""
    units = list(content.units(lang))
    if lang != "ja":
        return [_unit_node(u, done) for u in units]
    path = []
    for set_id in kana.SET_IDS:
        path.append(_kana_node(set_id, done))
        path.extend(_unit_node(u, done) for u in units if u.after_kana == set_id)
    placed = {n["id"] for n in path}
    path.extend(_unit_node(u, done) for u in units if u.id not in placed)
    return path


def _recommended(path: list[dict]) -> dict | None:
    for node in path:
        if node["done"] < node["total"]:
            if node["type"] == "kana":
                return {"type": "kana", "id": node["id"], "title": node["title"]}
            lesson = next(l for l in node["lessons"] if not l["done"])
            return {"type": "unit", "id": node["id"], "title": node["title"],
                    "lesson": lesson["id"], "lesson_title": lesson["title"]}
    return None


@router.get("/learn/course")
def course(request: Request, user: User, lang: str = "es") -> dict:
    _lang(lang)
    done = request.app.state.store.lesson_progress(user, lang)
    path = course_path(lang, done)
    return {"lang": lang, "path": path, "recommended": _recommended(path)}


@router.get("/learn/unit/{unit_id}")
def unit_overview(unit_id: str, request: Request, user: User) -> dict:
    unit = _unit_or_404(unit_id)
    done = request.app.state.store.lesson_progress(user, unit.lang)
    roma = (lambda t: answers.ja_romaji(t)) if unit.lang == "ja" else (lambda t: None)
    return {
        **_unit_node(unit, done),
        "lang": unit.lang,
        "words": [{"term": w.term, "roma": roma(w.term), "meaning": w.meaning} for w in unit.words],
        "grammar": [g.title for g in unit.grammar],
    }


@router.get("/learn/lesson/{unit_id}/{lesson}")
def unit_lesson(unit_id: str, lesson: str, user: User, seed: int = 0) -> dict:
    unit = _unit_or_404(unit_id)
    if lesson not in exercises.LESSON_IDS:
        raise HTTPException(404, "Lesson not found.")
    title = dict(exercises.LESSONS)[lesson]
    return {
        "lang": unit.lang,
        "item": f"{unit.id}/{lesson}",
        "title": title,
        "unit": {"id": unit.id, "title": unit.title, "title_en": unit.title_en},
        "items": exercises.unit_lesson(unit, lesson, seed),
    }


@router.get("/learn/kana/{set_id}")
def kana_lesson(set_id: str, user: User, seed: int = 0) -> dict:
    found = kana.set_by_id(set_id)
    if found is None:
        raise HTTPException(404, "Kana set not found.")
    return {
        "lang": "ja",
        "item": f"kana/{set_id}",
        "title": found[1],
        "items": exercises.kana_lesson(set_id, seed),
    }


class CheckIn(BaseModel):
    lang: str
    answer: str = Field(max_length=MAX_TEXT)
    accepted: list[str] = Field(min_length=1, max_length=10)


@router.post("/learn/check")
def check_answer(body: CheckIn, user: User) -> dict:
    _lang(body.lang)
    if any(len(a) > MAX_TEXT for a in body.accepted):
        raise HTTPException(400, "Answer too long.")
    try:
        return answers.check(body.lang, body.answer, body.accepted)
    except ValueError:
        raise HTTPException(400, "Nothing to compare with.")


class CompleteIn(BaseModel):
    item: str  # "es-01/words1" or "kana/h3"
    correct: int = Field(ge=0)
    total: int = Field(ge=1, le=500)


@router.post("/learn/complete")
def complete(body: CompleteIn, request: Request, user: User) -> dict:
    store = request.app.state.store
    head, _, tail = body.item.partition("/")
    cards: list[tuple[str, str | None, str, str]] = []
    if head == "kana":
        if kana.set_by_id(tail) is None:
            raise HTTPException(404, "Kana set not found.")
        lang = "ja"
        cards = [(w, None, m, "") for w, _r, m in exercises.kana_cards(tail)]
    else:
        unit = _unit_or_404(head)
        if tail not in exercises.LESSON_IDS:
            raise HTTPException(404, "Lesson not found.")
        lang = unit.lang
        for w in exercises.lesson_terms(unit, tail):
            reading = reading_of(w.term) if lang == "ja" else None
            if reading == w.term:
                reading = None  # all kana already: nothing to add
            cards.append((w.term, reading, w.meaning, w.example))
    correct = min(body.correct, body.total)
    store.complete_lesson(user, lang, body.item, correct, body.total)
    added = sum(store.add_card(user, lang, t, r, m, e) for t, r, m, e in cards)
    return {"ok": True, "cards_added": added, "score": round(correct / body.total, 3)}


# -- audio -------------------------------------------------------------------

_locks: dict[str, asyncio.Lock] = {}


def _cache_path(lang: str, text: str, speed: float) -> Path:
    key = hashlib.sha256(f"{settings.providers}|{lang}|{speed}|{text}".encode()).hexdigest()
    return Path(settings.audio_cache_dir) / lang / f"{key[:2]}" / f"{key}.wav"


@router.get("/audio")
async def audio(request: Request, user: User, lang: str, text: str, slow: bool = False) -> Response:
    """Course audio, made once and then served from disk. Text outside the
    course still works, but counts towards fair use and isn't kept."""
    if lang not in LANGUAGES:
        raise HTTPException(400, "Unknown language.")
    text = text.strip()
    if not text or len(text) > MAX_TEXT:
        raise HTTPException(400, "Pick a sentence of up to 200 characters.")
    speed = 0.7 if slow else tts_speed("A1")
    _stt, _llm, tts = request.app.state.providers
    headers = {"Cache-Control": "private, max-age=604800"}

    if text not in exercises.course_texts(lang):
        fair_use("speak", user)
        wav = await tts.synthesize(text, LANGUAGES[lang], speed)
        return Response(content=wav, media_type="audio/wav")

    path = _cache_path(lang, text, speed)
    if path.is_file():
        return Response(content=path.read_bytes(), media_type="audio/wav", headers=headers)
    lock = _locks.setdefault(str(path), asyncio.Lock())
    async with lock:  # two learners asking at once synthesize it once
        if not path.is_file():
            wav = await tts.synthesize(text, LANGUAGES[lang], speed)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_bytes(wav)
            tmp.replace(path)
    _locks.pop(str(path), None)
    return Response(content=path.read_bytes(), media_type="audio/wav", headers=headers)
