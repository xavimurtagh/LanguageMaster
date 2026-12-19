"""Session-end memory: distill the conversation into a short learner profile that
is injected into Kai's system prompt next time, so sessions build on each other."""

import re

from app.languages import LanguageConfig
from app.providers.base import TEMP_SUMMARY, LLMProvider
from app.store import Store

PROFILE_SYSTEM = (
    "You maintain a concise learner profile for a language-learning app. "
    "Output plain text only - no lists, no markdown, no preamble."
)

PROFILE_TEMPLATE = """\
Existing profile: {existing}

Recent conversation (learner is studying {language}):
{convo}

Rewrite the profile in at most 60 words. Keep only what helps a tutor personalize
future conversations: interests, goals, personal facts the learner shared, and
persistent struggles. Merge new information with the existing profile and drop
anything stale.
Use only facts the learner actually stated - never guess age, background or
feelings. A struggle must be a language mistake they actually made in this
conversation (quote it briefly, e.g. "said 'yo jugo' for 'yo juego'"); if they
made none, mention no struggles. Plain text only."""

MAX_SUMMARY_CHARS = 500

_NUMBER = re.compile(r",?\s*\b(\d+)\b(?:\s*(?:years? old|años))?")


def drop_invented_numbers(summary: str, evidence: str) -> str:
    """Remove numbers the learner never said. Qwen3-8B sometimes adds an age
    ("Marta, 25") from nowhere; an invented fact in the profile would be repeated
    to Kai in every future session."""
    cleaned = _NUMBER.sub(lambda m: m.group(0) if m.group(1) in evidence else "", summary)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


async def update_profile_summary(
    llm: LLMProvider, store: Store, lang: LanguageConfig, user_id: str
) -> None:
    # Roleplay lines are fiction ("I've had a headache for days") - never profile them.
    turns = store.recent_turns(user_id, lang.code, limit=10, free_chat_only=True)
    if not turns:
        return
    convo = "\n".join(f"Learner: {t['user_text']}\nKai: {t['reply_text']}" for t in turns)
    profile = store.get_profile(user_id, lang.code)
    existing = (profile or {}).get("summary") or "(none yet)"
    try:
        summary = await llm.complete(
            [
                {"role": "system", "content": PROFILE_SYSTEM},
                {
                    "role": "user",
                    "content": PROFILE_TEMPLATE.format(
                        existing=existing, language=lang.name_en, convo=convo
                    ),
                },
            ],
            temperature=TEMP_SUMMARY,
        )
    except Exception:
        return
    summary = drop_invented_numbers(summary.strip(), f"{existing}\n{convo}")
    if summary:
        store.update_summary(user_id, lang.code, summary[:MAX_SUMMARY_CHARS])
