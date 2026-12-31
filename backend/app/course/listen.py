"""The Listen API: a few minutes of talk the learner has met, as one sound and without its text.
What can be played is in talks.py, how it becomes one file in sound.py."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app import billing
from app.auth import current_user
from app.course import sound, talks
from app.course.api import _lang, learner_variant
from app.course.exercises import _t

router = APIRouter(prefix="/api/listen")
User = Annotated[str, Depends(current_user)]
MOST = 60  # talks in one round
NATURAL_FROM = 5  # from this unit on, natural speed first (docs/COURSE_PLAN.md)


def _mine(request: Request, user: str, lang: str) -> list[talks.Talk]:
    return talks.open_to(request.app.state.store, user, lang, learner_variant(request, user, lang),
                         billing.access(request, user, lang))


def _sound(track: sound.Track | None) -> dict | None:
    return track and {"key": track.key, "seconds": track.seconds, "starts": track.starts}


def _open(request: Request, user: str, lang: str, ids: list[str]) -> list[talks.Talk]:
    mine = {t.id: t for t in _mine(request, user, _lang(lang))}
    if any(i not in mine for i in ids):
        raise HTTPException(404, "You haven't met that one yet.")
    return [mine[i] for i in ids]


def _tts(request: Request):
    return request.app.state.providers[2]


@router.get("")
def a_round(request: Request, user: User, lang: str = "es") -> dict:
    """The next few minutes, with the text for whoever asks for a line. `sound` is null while a
    talk has never been made: ask for its track first."""
    mine = _mine(request, user, _lang(lang))
    heard = request.app.state.store.listened(user, lang)
    return {
        "lang": lang, "variant": learner_variant(request, user, lang),
        "natural": any(t.unit.order >= NATURAL_FROM for t in mine),
        "talks": [{
            "id": t.id, "kind": t.kind, "title": t.title, "setting": t.setting, "unit": t.unit.order,
            "lines": [{"speaker": l.speaker, "voice": voice, "picture": picture, **_t(lang, l.text), "en": l.en}
                      for l, voice, picture in zip(t.lines, t.voices, t.pictures)],
            "sound": _sound(sound.made(_tts(request), t.spoken)),
        } for t in talks.next_round(mine, heard)],
    }


@router.get("/track")
async def track(request: Request, user: User, lang: str, talk: str) -> dict:
    """Makes a talk's sound if nobody has heard it before, and says when each line begins."""
    [t] = _open(request, user, lang, [talk])
    return _sound(await sound.track(_tts(request), t.spoken))


@router.get("/sound")
def whole(request: Request, user: User, lang: str, of: str) -> Response:
    """Several talks, named with commas between them, as one file."""
    ids = of.split(",")
    if len(ids) > MOST:
        raise HTTPException(400, "Too many at once.")
    tracks = [sound.made(_tts(request), t.spoken) for t in _open(request, user, lang, ids)]
    if None in tracks:
        raise HTTPException(409, "Not made yet: ask for its track first.")
    data, kind = sound.join(tracks)
    # The page puts the talks' keys in the address, so a new voice or text is a new address.
    return sound.in_parts(request, data, kind, {"Cache-Control": "private, max-age=604800"})


class HeardIn(BaseModel):
    lang: str
    talk: str
    helped: int = Field(ge=0, le=500)  # lines they stopped at to have them explained


@router.post("/heard")
def heard(body: HeardIn, request: Request, user: User) -> dict:
    """A talk was heard to its end. `minutes`: all they have listened to here so far."""
    [t] = _open(request, user, body.lang, [body.talk])
    store = request.app.state.store
    there = sound.made(_tts(request), t.spoken)
    store.add_listen(user, body.lang, t.id, there.seconds if there else round(t.seconds, 1), min(body.helped, len(t.lines)))
    return {"minutes": round(sum(h["seconds"] for h in store.listened(user, body.lang).values()) / 60)}
