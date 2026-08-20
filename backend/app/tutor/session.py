import asyncio
from collections.abc import Awaitable, Callable

from app.languages import LanguageConfig, tts_speed
from app.providers.base import LLMProvider, Message, STTProvider, TTSProvider
from app.providers.llm_openai_compat import ReasoningFilter
from app.store import Store
from app.tutor.analysis import run_analysis
from app.tutor.prompts import GREETING_INSTRUCTION, build_system_prompt

SendJson = Callable[[dict], Awaitable[None]]
SendBytes = Callable[[bytes], Awaitable[None]]


def _system_message(store: Store, lang: LanguageConfig, level: str, user_id: str) -> Message:
    profile = store.get_profile(user_id, lang.code)
    summary = profile["summary"] if profile else None
    recents = store.recent_corrections(user_id, lang.code)
    return {
        "role": "system",
        "content": build_system_prompt(lang, level, summary, recents),
    }


def _history_messages(store: Store, lang: LanguageConfig, user_id: str) -> list[Message]:
    messages: list[Message] = []
    for turn in store.recent_turns(user_id, lang.code):
        messages.append({"role": "user", "content": turn["user_text"]})
        messages.append({"role": "assistant", "content": turn["reply_text"]})
    return messages


async def send_greeting(
    *,
    send_json: SendJson,
    send_bytes: SendBytes,
    llm: LLMProvider,
    tts: TTSProvider,
    store: Store,
    lang: LanguageConfig,
    level: str,
    user_id: str,
) -> None:
    messages = [
        _system_message(store, lang, level, user_id),
        *_history_messages(store, lang, user_id),
        {"role": "user", "content": GREETING_INSTRUCTION},
    ]
    text = await llm.complete(messages)
    await send_json({"type": "greeting", "text": text})
    await send_bytes(await tts.synthesize(text, lang, tts_speed(level)))


async def run_turn(
    *,
    send_json: SendJson,
    send_bytes: SendBytes,
    stt: STTProvider,
    llm: LLMProvider,
    tts: TTSProvider,
    store: Store,
    lang: LanguageConfig,
    level: str,
    user_id: str,
    text: str | None = None,
    audio: bytes | None = None,
) -> None:
    """One conversational exchange: (audio->STT) -> streamed reply -> TTS -> analysis.

    The analysis call runs concurrently with reply generation so corrections and vocab
    capture never add to voice latency.
    """
    if audio is not None:
        user_text = await stt.transcribe(audio, lang.stt_code)
        await send_json({"type": "stt", "text": user_text})
    else:
        user_text = text or ""
    if not user_text.strip():
        await send_json({"type": "error", "message": "I couldn't hear that - try again?"})
        return

    analysis_task = asyncio.create_task(run_analysis(llm, lang, level, user_text))

    messages = [
        _system_message(store, lang, level, user_id),
        *_history_messages(store, lang, user_id),
        {"role": "user", "content": user_text},
    ]

    reasoning_filter = ReasoningFilter()
    parts: list[str] = []
    async for chunk in llm.stream_chat(messages):
        visible = reasoning_filter.feed(chunk)
        if visible:
            parts.append(visible)
            await send_json({"type": "reply_delta", "text": visible})
    tail = reasoning_filter.flush()
    if tail:
        parts.append(tail)
        await send_json({"type": "reply_delta", "text": tail})
    reply = "".join(parts).strip()
    await send_json({"type": "reply", "text": reply})

    await send_bytes(await tts.synthesize(reply, lang, tts_speed(level)))

    analysis = await analysis_task
    store.add_turn(user_id, lang.code, user_text, reply, analysis.corrections)
    added = []
    for item in analysis.new_vocab:
        if item.term.strip() and store.add_card(
            user_id, lang.code, item.term.strip(), item.reading, item.meaning_en, item.example
        ):
            added.append(item.term.strip())
    store.upsert_profile(user_id, lang.code, level)
    await send_json(
        {
            "type": "analysis",
            "corrections": [c.model_dump() for c in analysis.corrections],
            "new_vocab": [v.model_dump() for v in analysis.new_vocab],
            "cards_added": added,
            "level_estimate": analysis.level_estimate,
        }
    )
