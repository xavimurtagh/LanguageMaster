"""Session-end memory: distill the conversation into a short learner profile that
is injected into Kai's system prompt next time, so sessions build on each other."""

from app.languages import LanguageConfig
from app.providers.base import LLMProvider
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
anything stale. Plain text only."""

MAX_SUMMARY_CHARS = 500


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
            ]
        )
    except Exception:
        return
    summary = summary.strip()
    if summary:
        store.update_summary(user_id, lang.code, summary[:MAX_SUMMARY_CHARS])
