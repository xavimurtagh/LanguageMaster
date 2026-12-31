"""The phrasebook: ready sentences for real places, and what people may say back. Free for everyone.

It is there once content/<lang>/phrasebook.toml is. Until a native speaker has read the draft, only
LM_DRAFTS=true shows it. The whole book goes out at once, so searching and turning its pages needs
no connection; only the sound does (made once per line and kept, like all sound of the course)."""

import re
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import current_user
from app.course import content
from app.course.exercises import said
from app.course.sound import NATURAL
from app.languages import LANGUAGES, LanguageConfig, language_config, tts_speed, variant_state
from app.store import term_key
from app.tutor.ruby import _romaji as romaji

router = APIRouter(prefix="/api")
User = Annotated[str, Depends(current_user)]

# Japanese inside an English note, with the marks and spaces that belong to it.
JAPANESE = r"[぀-ヿ㐀-鿿々〜ー…。、？！!? ]*[぀-ヿ㐀-鿿々]+[぀-ヿ㐀-鿿々〜ー…。、？！!?　]*(?: [぀-ヿ㐀-鿿々ー…。、？！!?]+)*"
_WORDS = {"ja": rf"\*(?P<marked>{JAPANESE})\*|(?P<bare>{JAPANESE})", "es": r"\*(?P<marked>[^*]+)\*"}


def note(lang: str, text: str) -> list[dict]:
    """A note in pieces: English as {"t"}, words of the language as the app shows them everywhere,
    with furigana and romaji for Japanese."""
    out: list[dict] = []

    def english(t: str) -> None:
        if t:
            out.append({"t": t.replace("**", "")})

    last = 0
    for m in re.finditer(_WORDS[lang], text):
        words = m["marked"] or m["bare"]
        english(text[last:m.start()] + " " * words.startswith(" "))
        out.append(said(lang, words.strip()))
        last = m.end() - words.endswith(" ")
    english(text[last:])
    return out


def number(lang: str, word: str) -> dict:
    """A number's word. In kana it is one word, which the reader of whole sentences would cut up (san biya ku)."""
    return {"text": word, "roma": romaji(word), "lang": lang} if lang == "ja" else said(lang, word)


@content.made_once
def _book(lang: str, variant: str | None) -> tuple[dict, ...]:
    return tuple({
        "id": s.id, "title": said(lang, s.title), "title_en": s.title_en, "pics": s.pics,
        "phrases": [{
            "line": said(lang, p.text), "en": p.en, "note": note(lang, p.note) or None,
            "hear": [{"line": said(lang, r.text), "en": r.en} for r in p.hear],
        } for p in s.phrases],
    } for s in content.phrasebook(lang, variant))


def sounds(lang: str, variant: str | None) -> Iterator[tuple[LanguageConfig, str, float]]:
    """What people will tap: each line in the voice, and at the speed, the page asks for first. What
    you say comes at a beginner's speed in either voice; what you hear back as people say it."""
    for p in (p for s in content.phrasebook(lang, variant) for p in s.phrases):
        for voice in ("f", "m"):
            yield language_config(lang, variant, voice), p.text, tts_speed("A1")
            yield from ((language_config(lang, variant, voice), r.text, NATURAL) for r in p.hear)
    for _figure, word in content.book_numbers(lang):
        yield from ((language_config(lang, variant, voice), word, NATURAL) for voice in ("f", "m"))


@router.get("/phrasebook")
def phrasebook(request: Request, user: User, lang: str = "es") -> dict:
    """Empty `sections`: this course has none yet. `kept`: the learner has the line in their cards."""
    if lang not in LANGUAGES:
        raise HTTPException(400, "No course for that language yet.")
    store = request.app.state.store
    state = variant_state(lang, store.get_variant(user, lang))
    mine = store.term_keys(user, lang)
    return {
        "lang": lang, **state,
        "sections": [{**s, "phrases": [{**p, "kept": term_key(p["line"]["text"], lang) in mine} for p in s["phrases"]]}
                     for s in _book(lang, state["variant"])],
        "numbers": [{"figure": figure, "line": number(lang, word)} for figure, word in content.book_numbers(lang)],
    }
