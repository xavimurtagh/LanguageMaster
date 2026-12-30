"""Bring your own Anki deck: upload it, check what goes where, and add it to Review."""

import asyncio
import re
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import anki, card_media
from app.auth import client_ip, current_user, fair_use
from app.config import settings
from app.languages import LANGUAGES
from app.store import FEED, term_key

router = APIRouter(prefix="/api/anki")
User = Annotated[str, Depends(current_user)]

MAX_TERM = 200  # what the voices read in one go
MAX_MEANING = 500
MAX_EXAMPLE = 300
MEDIA_SECONDS = 120  # spent on one deck's pictures and sounds
SAMPLE = 60  # notes looked at to tell the fields apart
SHOWN_KINDS = 8
UPLOAD_HOURS = 2  # a deck uploaded and never added is thrown away
ROLES = ("term", "reading", "meaning", "example")

_gate = asyncio.Semaphore(2)  # big files: a few at a time


# -- uploads: one waiting file per learner ----------------------------------------------


def _uploads() -> Path:
    return Path(settings.media_dir) / "uploads"


def clear_uploads(user: str | None = None) -> None:
    """The learner's own waiting file, and everyone's old ones."""
    old = time.time() - UPLOAD_HOURS * 3600
    for f in _uploads().glob("*.apkg"):
        try:
            if (user and f.name.startswith(f"{user}.")) or f.stat().st_mtime < old:
                f.unlink()
        except OSError:
            pass  # gone already, or still open on Windows: next time


def _upload_path(user: str, upload: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", upload):
        raise HTTPException(404, "Choose your deck again.")
    return _uploads() / f"{user}.{upload}.apkg"


# -- which field is what ----------------------------------------------------------------

_NAMES = {
    # Tried in order; the first list that matches a field's name decides.
    "example": r"sentence|example|ejemplo|frase|例文|context",
    "reading": r"reading|kana|furigana|pronunciation|yomi|読み|ふりがな|かな|ipa",
    "meaning": r"meaning|english|translation|definition|gloss|意味|inglés|ingles|significado",
    "term": r"expression|vocab|word|target|japanese|spanish|español|espanol|kanji|front|単語|日本語|palabra|line|term",
}
_NOTES = re.compile(
    r"audio|sound|image|picture|snapshot|photo|\bid\b|index|sequence|marker|number|\bno\b|tags?|note|source|part of speech|\bpos\b|frequency|音声|画像",
    re.I,
)
_JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
_KANJI = re.compile(r"[\u3400-\u9fff]")
_LETTER = re.compile(r"[^\W\d_]")
_EN = frozenset(
    "the a an to of and is are it in on at for with you i he she they we my your his her this that not be do have "
    "was what where who how from or up out one some please".split()
)
_ES = frozenset(
    "el la los las un una unos unas de y es son en con por para que no se lo mi tu su yo él ella está estoy tengo "
    "del al muy más qué dónde cómo cuándo o a este esta hay ser estar".split()
)


def _looks_spanish(texts: list[str]) -> float:
    """Above 0: more like Spanish than English."""
    score = 0
    for t in texts:
        words = re.findall(r"[^\W\d_]+", t.lower())
        score += sum((w in _ES) - (w in _EN) for w in words)
        score += 2 * bool(re.search(r"[ñáéíóú¿¡]", t.lower()))
        score += len(words) == 1 and words[0].endswith(("ar", "er", "ir", "ción", "dad", "o", "a"))
    return score / max(1, len(texts))


def _named(role: str, name: str) -> bool:
    return re.search(_NAMES[role], name, re.I) is not None


def guess(kind: anki.Kind, lang: str) -> dict[str, int | None]:
    """Which field holds the word, its reading, its meaning and an example: from what the
    fields hold first, and what they are called second."""
    step = max(1, len(kind.notes) // SAMPLE)
    notes = kind.notes[::step][:SAMPLE]
    columns = [[c.text for c in (anki.clean(n.fields[i]) for n in notes) if c.text] for i in range(len(kind.fields))]

    def share(i: int, test: Callable[[str], object]) -> float:
        return sum(bool(test(t)) for t in columns[i]) / max(1, len(columns[i]))

    # A field counts when it's text, and more than a few notes have it.
    usable = [
        i for i, col in enumerate(columns)
        if len(col) >= max(1, len(notes) // 10) and share(i, _LETTER.search) > 0.5 and not _NOTES.search(kind.fields[i])
    ]
    if lang == "ja":
        target = [i for i in usable if share(i, _JA.search) > 0.5]
        other = [i for i in usable if i not in target]
    else:
        ratings = {i: _looks_spanish(columns[i]) for i in usable}
        target = [i for i in usable if ratings[i] > 0]
        other = [i for i in usable if ratings[i] <= 0]
        if usable and not (target and other):  # can't tell them apart by content: go by name, then by order
            named = [i for i in usable if _named("meaning", kind.fields[i])] or usable[1:2]
            other = named
            target = [i for i in usable if i not in named]

    def pick(role: str, among: list[int]) -> int | None:
        return next((i for i in among if _named(role, kind.fields[i])), None)

    kana = [i for i in target if lang == "ja" and share(i, _KANJI.search) < 0.05]
    examples = [i for i in target if _named("example", kind.fields[i])]
    words = [i for i in target if i not in examples] or target
    # In a deck with words in kanji, the field in kana alone is their reading.
    in_kanji = [i for i in words if i not in kana]
    term = pick("term", [i for i in in_kanji if not _named("reading", kind.fields[i])])
    if term is None:
        term = next(iter([i for i in in_kanji if not _named("reading", kind.fields[i])] or in_kanji or words), None)
    rest = [i for i in target if i != term]
    reading = pick("reading", [i for i in rest if i not in examples]) if lang == "ja" else None
    if reading is None and in_kanji:
        reading = next((i for i in rest if i in kana and i not in examples), None)
    left = [i for i in rest if i != reading and i not in kana]
    example = next((i for i in left if i in examples), next(iter(left), None))
    not_example = [i for i in other if not _named("example", kind.fields[i])] or other
    meaning = pick("meaning", not_example)
    if meaning is None:
        meaning = next(iter(not_example), None)
    return {"term": term, "reading": reading, "meaning": meaning, "example": example}


# -- from notes to cards ----------------------------------------------------------------


class KindIn(BaseModel):
    id: str = Field(max_length=40)
    term: int
    reading: int | None = None
    meaning: int
    example: int | None = None


def _short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _files(note: anki.Note, order: list[int]) -> tuple[str | None, str | None]:
    """The card's picture and sound, as the deck names them. A deck can have one sound for the
    word and one for the sentence: the word's own field comes first, the example's last."""
    found = [anki.files(note.fields[i]) for i in order]
    return next((p for ps, _ in found for p in ps), None), next((s for _, ss in found for s in ss), None)


def _media_order(kind: anki.Kind, pick: KindIn) -> list[int]:
    late = {pick.example} | {i for i, n in enumerate(kind.fields) if _named("example", n) and i != pick.term}
    return sorted(range(len(kind.fields)), key=lambda i: (i != pick.term, i in late, i))


def _texts(note: anki.Note, pick: KindIn) -> dict[str, str]:
    def at(i: int | None) -> anki.Clean:
        return anki.clean(note.fields[i]) if i is not None else anki.Clean("", "")

    term, reading, example = at(pick.term), at(pick.reading), at(pick.example)
    said = reading.reading or reading.text or term.reading
    return {
        "term": term.text,
        "reading": _short(said, MAX_EXAMPLE) if said != term.text else "",
        "meaning_en": _short(at(pick.meaning).text, MAX_MEANING),
        "example": _short(example.text, MAX_EXAMPLE),
    }


def _state(p: anki.Progress | None, now: datetime) -> dict | None:
    """Anki's progress as an FSRS memory. At FSRS's 90% target an interval is the stability."""
    if p is None:
        return None
    last = min(p.due - timedelta(days=p.interval), now)
    return {
        "card_id": time.time_ns() // 1000,
        "state": 2,
        "step": None,
        "stability": min(max(p.stability or float(p.interval), 0.1), 36500.0),
        "difficulty": min(max(p.difficulty or 5 + (2500 - p.ease) / 300, 1.0), 10.0),
        "due": p.due.isoformat(),
        "last_review": last.isoformat(),
    }


def _check(kinds: list[anki.Kind], picks: list[KindIn]) -> list[tuple[anki.Kind, KindIn]]:
    by_id = {k.id: k for k in kinds}
    out = []
    for p in picks:
        kind = by_id.get(p.id)
        chosen = [i for i in (p.term, p.reading, p.meaning, p.example) if i is not None]
        if kind is None or any(k is kind for k, _ in out) or not all(
            0 <= i < len(kind.fields) for i in chosen
        ):
            raise HTTPException(400, "Those cards don't match the deck. Choose your deck again.")
        if len(set(chosen)) < len(chosen):
            raise HTTPException(400, "Two parts of the card use the same field. Give each its own.")
        out.append((kind, p))
    return out


def _sample(html: str) -> dict[str, str]:
    c = anki.clean(html)
    return {"text": _short(c.text, MAX_TERM), "reading": _short(c.reading, MAX_TERM)}


def _preview(path: Path, lang: str) -> dict:
    with anki.open_deck(path) as deck:
        kinds = []
        for kind in deck.kinds[:SHOWN_KINDS]:
            some = kind.notes[:: max(1, len(kind.notes) // 3)][:3]
            kinds.append({
                "id": kind.id,
                "name": kind.name,
                "count": len(kind.notes),
                "fields": [
                    {"name": _short(name, 60), "samples": [_sample(n.fields[i]) for n in some]}
                    for i, name in enumerate(kind.fields)
                ],
                "guess": guess(kind, lang),
                "pictures": any("<img" in f for n in kind.notes[:SAMPLE] for f in n.fields),
                "sounds": any("[sound:" in f for n in kind.notes[:SAMPLE] for f in n.fields),
                "started": sum(n.progress is not None for n in kind.notes),
            })
    if not kinds:
        raise anki.NotADeck("There are no cards in this deck.")
    return {"kinds": kinds}


def _import(path: Path, store, user: str, lang: str, name: str, picks: list[KindIn]) -> dict:
    now = datetime.now(timezone.utc)
    have = store.term_keys(user, lang)
    left = settings.anki_media_mb * 1_000_000 - card_media.used(user)
    cards: list[dict] = []
    skipped = {"had": 0, "empty": 0, "long": 0}
    no_room = 0
    stop = time.monotonic() + MEDIA_SECONDS
    with anki.open_deck(path) as deck:
        kept: dict[tuple[str, str], str | None] = {}  # one file can be on many cards

        def keep(file: str | None, sort: str) -> str | None:
            nonlocal left, no_room
            if file is None:
                return None
            if (file, sort) not in kept:
                if time.monotonic() > stop:
                    no_room += 1
                    return None
                data = deck.media(file)
                if data is not None and len(data) > left:
                    no_room += 1
                    return None
                saved = card_media.save(user, data, sort) if data else None
                if saved and data:
                    left -= len(data)
                kept[file, sort] = saved
            return kept[file, sort]

        for kind, pick in _check(deck.kinds, picks):
            order = _media_order(kind, pick)
            for note in kind.notes:
                card = _texts(note, pick)
                if not card["term"] or not card["meaning_en"]:
                    skipped["empty"] += 1
                    continue
                if len(card["term"]) > MAX_TERM:
                    skipped["long"] += 1
                    continue
                key = term_key(card["term"], lang)
                if key in have:
                    skipped["had"] += 1
                    continue
                have.add(key)
                picture, sound = _files(note, order)
                cards.append({
                    **card, "reading": card["reading"] or None, "state": _state(note.progress, now),
                    "image": keep(picture, "image"), "sound": keep(sound, "audio"),
                })
    deck_id, added = store.add_deck(user, lang, name, cards) if cards else (None, 0)
    return {"deck_id": deck_id if added else None, "added": added, "skipped": skipped, "no_room": no_room}


# -- endpoints --------------------------------------------------------------------------


def _lang(lang: str) -> str:
    if lang not in LANGUAGES:
        raise HTTPException(400, "Unknown language.")
    return lang


@router.post("")
async def upload(request: Request, user: User, lang: str) -> dict:
    """The deck file itself is the request body. Answers with what is in it."""
    _lang(lang)
    fair_use("import", user)
    fair_use("import_ip", client_ip(request))
    cap = settings.anki_upload_mb * 1_000_000
    too_big = HTTPException(413, f"This file is over {settings.anki_upload_mb} MB. Export the deck in smaller parts.")
    if int(request.headers.get("content-length") or 0) > cap:
        raise too_big
    clear_uploads(user)
    _uploads().mkdir(parents=True, exist_ok=True)
    upload_id = uuid.uuid4().hex
    path = _upload_path(user, upload_id)
    ok = False
    try:
        size = 0
        with path.open("wb") as out:
            async for chunk in request.stream():
                size += len(chunk)
                if size > cap:
                    raise too_big
                await run_in_threadpool(out.write, chunk)
        async with _gate:
            found = await run_in_threadpool(_preview, path, lang)
        ok = True
    except anki.NotADeck as e:
        raise HTTPException(400, str(e)) from e
    finally:
        if not ok:
            path.unlink(missing_ok=True)
    return {"upload": upload_id, **found}


class ImportIn(BaseModel):
    lang: str
    upload: str
    name: str = Field(default="", max_length=200)
    kinds: list[KindIn] = Field(min_length=1, max_length=SHOWN_KINDS)


@router.post("/import")
async def add(body: ImportIn, request: Request, user: User) -> dict:
    _lang(body.lang)
    path = _upload_path(user, body.upload)
    if not path.is_file():
        raise HTTPException(404, "Choose your deck again: it was only kept for a short while.")
    name = " ".join(body.name.split())[:80] or "Anki deck"
    try:
        async with _gate:
            done = await run_in_threadpool(_import, path, request.app.state.store, user, body.lang, name, body.kinds)
    except anki.NotADeck as e:
        raise HTTPException(400, str(e)) from e
    clear_uploads(user)
    return done


@router.get("")
def decks(request: Request, user: User, lang: str) -> dict:
    return {
        "decks": request.app.state.store.decks(user, _lang(lang)),
        "max_mb": settings.anki_upload_mb,
        "new_a_day": FEED["new"],
    }


class MoreIn(BaseModel):
    lang: str


@router.post("/more")
def more(body: MoreIn, request: Request, user: User) -> dict:
    """Another day's cards now, for someone who wants them."""
    return {"added": request.app.state.store.let_in(user, _lang(body.lang), more=True)}


@router.delete("/{deck_id}")
def remove(deck_id: int, request: Request, user: User) -> dict:
    unused = request.app.state.store.delete_deck(user, deck_id)
    if unused is None:
        raise HTTPException(404, "That deck is already gone.")
    card_media.remove(user, unused)
    return {"ok": True}


@router.get("/media/{name}")
def media(name: str, user: User) -> FileResponse:
    found = card_media.find(user, name)
    if found is None:
        raise HTTPException(404, "No such file.")
    path, kind = found
    return FileResponse(path, media_type=kind, headers={"Cache-Control": "private, max-age=604800"})
