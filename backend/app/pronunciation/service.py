"""Run a pronunciation attempt through the models, and gather practice material."""

from app.languages import LanguageConfig
from app.pronunciation.coach import Assessment, assess_japanese, assess_spanish
from app.pronunciation.es_g2p import sentence_phones
from app.pronunciation.issues import ISSUES, LANGUAGE_ISSUES
from app.providers.base import STTProvider
from app.store import Store
from app.tutor.chunking import split_sentences

MAX_TEXT_CHARS = 200
WEAK_MIN_COUNT = 2  # one slip is noise; a weak sound recurs


async def assess(
    audio: bytes, text: str, lang: LanguageConfig, stt: STTProvider, recognizer
) -> Assessment:
    # Alone, "un té" is written "unte" and "un pan" something worse. In Japanese a hint would hide the long
    # vowels and small っ that only this transcript shows.
    heard = await stt.transcribe(audio, lang.stt_code, hint=text.strip(" …") if lang.code == "es" else "")
    if lang.code == "es":
        distincion = lang.variant == "es-ES"  # Spain: θ in "gracias"; either is accepted
        phones = None
        if recognizer is not None:
            hint = [p for _w, ps in sentence_phones(text, distincion) for p in ps]
            phones = await recognizer.recognize(audio, hint)
        return assess_spanish(text, heard, phones, distincion)
    return assess_japanese(text, heard)


def _practice_sentences(texts: list[str], lang_code: str, limit: int) -> list[str]:
    """Short, whole sentences: the Japanese check needs a sentence, and long
    ones are hard to repeat."""
    out: list[str] = []
    for t in texts:
        for s in split_sentences(t):
            s = s.strip()
            short = len(s) <= 40 if lang_code == "ja" else len(s.split()) <= 12
            long_enough = len(s) >= 6 if lang_code == "ja" else len(s.split()) >= 3
            if short and long_enough and "(" not in s and s not in out:
                out.append(s)
    return out[:limit]


def practice(store: Store, user: str, lang: LanguageConfig, method: str) -> dict:
    summary = store.pron_summary(user, lang.code)
    weak = [
        {**_issue(i["id"]), "count": i["count"]}
        for i in summary["issues"]
        if i["count"] >= WEAK_MIN_COUNT and i["id"] in ISSUES and ISSUES[i["id"]].drills
    ][:3]
    replies = [t["reply_text"] for t in reversed(store.recent_turns(user, lang.code, limit=10))]
    examples = [c["example"] for c in store.recent_cards(user, lang.code, limit=12) if c.get("example")]
    return {
        "method": method,
        "summary": {k: summary[k] for k in ("attempts", "clear_words", "total_words")},
        "weak": weak,
        "drills": [_issue(i) for i in LANGUAGE_ISSUES[lang.code]],
        "from_conversation": _practice_sentences(replies, lang.code, 6),
        "from_deck": _practice_sentences(examples, lang.code, 6),
    }


def _issue(issue_id: str) -> dict:
    i = ISSUES[issue_id]
    return {"id": i.id, "title": i.title, "tip": i.tip, "drills": list(i.drills)}
