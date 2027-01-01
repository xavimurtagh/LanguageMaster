"""The Sounds page: one sound at a time, from hearing it to saying it in a line (docs/SOUNDS.md).

It shows the sound cards that have steps. Until drafts/es/sounds.toml is in the course, only LM_SOUNDS=true
(or LM_DRAFTS=true) shows it. The learner's recordings never reach the server: the page plays them
back beside the voice, and gives no verdict on them."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import current_user
from app.course import content
from app.languages import LANGUAGES, variant_state

router = APIRouter(prefix="/api")
User = Annotated[str, Depends(current_user)]


def _words(words: list[tuple[str, str]]) -> list[dict]:
    return [{"text": text, "en": en} for text, en in words]


def _card(c: content.SoundCard) -> dict:
    return {
        "id": c.id, "title": c.title, "promise": c.promise, "like": c.like, "how": c.how, "hook": c.hook, "accent": c.accent,
        "pairs": [_words([(p.a, p.a_en), (p.b, p.b_en)]) for p in c.pairs], "frames": c.frames,
        "steps": [{"title": s.title, "how": s.how, "say": s.say, "words": _words(s.words)} for s in c.steps],
        "line": c.line, "line_en": c.line_en,
    }


@router.get("/sounds")
def sounds(request: Request, user: User, lang: str = "es") -> dict:
    """Empty `sounds`: this course has none to practise yet."""
    if lang not in LANGUAGES:
        raise HTTPException(400, "No course for that language yet.")
    state = variant_state(lang, request.app.state.store.get_variant(user, lang))
    return {"lang": lang, **state, "sounds": [_card(c) for c in content.sounds(lang, state["variant"]) if c.steps]}
