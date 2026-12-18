import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.languages import LanguageConfig, tts_speed
from app.providers.base import LLMProvider, Message, STTProvider, TTSProvider
from app.providers.llm_openai_compat import ReasoningFilter
from app.store import Store
from app.tutor.analysis import run_analysis
from app.tutor.chunking import SentenceChunker, split_sentences
from app.tutor.level import suggest_level
from app.models import TurnAnalysis
from app.tutor.prompts import (
    DISCUSSION_GREETING_INSTRUCTION,
    GREETING_INSTRUCTION,
    SCENARIO_GREETING_INSTRUCTION,
    build_system_prompt,
    topic_greeting_instruction,
)
from app.tutor.ruby import annotate
from app.tutor.scenarios import Scenario

SendJson = Callable[[dict], Awaitable[None]]
SendBytes = Callable[[bytes], Awaitable[None]]

FOCUS_MIN_COUNT = 2  # a single slip is noise; a weak spot recurs


@dataclass(frozen=True)
class SessionContext:
    """What kind of conversation one connection is."""

    scenario: Scenario | None = None
    session_id: str | None = None
    discussion: str | None = None  # system-prompt section: a text the learner just read
    topic: str | None = None  # opening topic for free chat (e.g. the daily topic)

    def greeting_instruction(self) -> str:
        if self.scenario:
            return SCENARIO_GREETING_INSTRUCTION
        if self.discussion:
            return DISCUSSION_GREETING_INSTRUCTION
        if self.topic:
            return topic_greeting_instruction(self.topic)
        return GREETING_INSTRUCTION


def _system_message(
    store: Store, lang: LanguageConfig, level: str, user_id: str, ctx: SessionContext
) -> Message:
    profile = store.get_profile(user_id, lang.code)
    summary = profile["summary"] if profile else None
    recents = store.recent_corrections(user_id, lang.code)
    focus = [
        f["error_type"]
        for f in store.error_focus(user_id, lang.code, turns=40, top=2)
        if f["count"] >= FOCUS_MIN_COUNT
    ]
    return {
        "role": "system",
        "content": build_system_prompt(
            lang,
            level,
            summary,
            recents,
            ctx.scenario,
            focus_areas=focus,
            discussion=ctx.discussion,
        ),
    }


def _history_messages(
    store: Store, lang: LanguageConfig, user_id: str, ctx: SessionContext
) -> list[Message]:
    """Free chat continues across sessions; a roleplay scene starts fresh each time."""
    if ctx.scenario is not None:
        turns = store.recent_turns(user_id, lang.code, session_id=ctx.session_id)
    else:
        turns = store.recent_turns(user_id, lang.code, free_chat_only=True)
    messages: list[Message] = []
    for turn in turns:
        messages.append({"role": "user", "content": turn["user_text"]})
        messages.append({"role": "assistant", "content": turn["reply_text"]})
    return messages


def _with_ruby(payload: dict, text: str, lang: LanguageConfig) -> dict:
    ruby = annotate(text, lang.code)
    if ruby is not None:
        payload["ruby"] = ruby
    return payload


async def _speak_sentences(
    send_bytes: SendBytes,
    tts: TTSProvider,
    sentences: list[str],
    lang: LanguageConfig,
    level: str,
    timings: dict | None = None,
) -> None:
    for sentence in sentences:
        wav = await tts.synthesize(sentence, lang, tts_speed(level))
        if timings is not None and "first_audio_ms" not in timings:
            timings["first_audio_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
        await send_bytes(wav)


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
    ctx: SessionContext = SessionContext(),
) -> None:
    messages = [
        _system_message(store, lang, level, user_id, ctx),
        *_history_messages(store, lang, user_id, ctx),
        {"role": "user", "content": ctx.greeting_instruction()},
    ]
    text = await llm.complete(messages)
    await send_json(_with_ruby({"type": "greeting", "text": text}, text, lang))
    await _speak_sentences(send_bytes, tts, split_sentences(text), lang, level)
    await send_json({"type": "ready"})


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
    ctx: SessionContext = SessionContext(),
) -> TurnAnalysis | None:
    """One conversational exchange: (audio->STT) -> streamed reply -> TTS -> analysis.

    Latency design: the analysis call runs concurrently with reply generation, and TTS
    is fed sentence-by-sentence while the model is still writing, so the learner hears
    the first sentence long before the full reply exists.
    """
    timings: dict = {"t0": time.monotonic()}

    if audio is not None:
        user_text = await stt.transcribe(audio, lang.stt_code)
        timings["stt_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
        await send_json({"type": "stt", "text": user_text})
    else:
        user_text = text or ""
    if not user_text.strip():
        await send_json({"type": "error", "message": "I couldn't hear that - try again?"})
        return None

    scenario = ctx.scenario
    goals = scenario.goals if scenario else None
    analysis_task = asyncio.create_task(run_analysis(llm, lang, level, user_text, goals))

    messages = [
        _system_message(store, lang, level, user_id, ctx),
        *_history_messages(store, lang, user_id, ctx),
        {"role": "user", "content": user_text},
    ]

    sentence_queue: asyncio.Queue[str | None] = asyncio.Queue()

    async def tts_worker() -> None:
        while True:
            sentence = await sentence_queue.get()
            if sentence is None:
                return
            await _speak_sentences(send_bytes, tts, [sentence], lang, level, timings)

    worker = asyncio.create_task(tts_worker())

    reasoning_filter = ReasoningFilter()
    chunker = SentenceChunker()
    parts: list[str] = []
    try:
        async for chunk in llm.stream_chat(messages):
            visible = reasoning_filter.feed(chunk)
            if not visible:
                continue
            if "first_token_ms" not in timings:
                timings["first_token_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
            parts.append(visible)
            await send_json({"type": "reply_delta", "text": visible})
            for sentence in chunker.feed(visible):
                sentence_queue.put_nowait(sentence)
        tail = reasoning_filter.flush()
        if tail:
            parts.append(tail)
            await send_json({"type": "reply_delta", "text": tail})
            for sentence in chunker.feed(tail):
                sentence_queue.put_nowait(sentence)
        last = chunker.flush()
        if last:
            sentence_queue.put_nowait(last)
    finally:
        sentence_queue.put_nowait(None)

    reply = "".join(parts).strip()
    timings["reply_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
    await send_json(_with_ruby({"type": "reply", "text": reply}, reply, lang))

    await worker

    analysis = await analysis_task
    store.add_turn(
        user_id,
        lang.code,
        user_text,
        reply,
        analysis.corrections,
        analysis.level_estimate,
        session_id=ctx.session_id,
        scenario=scenario.id if scenario else None,
    )
    added = []
    for item in analysis.new_vocab:
        if item.term.strip() and store.add_card(
            user_id, lang.code, item.term.strip(), item.reading, item.meaning_en, item.example
        ):
            added.append(item.term.strip())

    timings["total_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
    timings.pop("t0")
    await send_json({"type": "timing", **timings})

    await send_json(
        {
            "type": "analysis",
            "corrections": [c.model_dump() for c in analysis.corrections],
            "new_vocab": [v.model_dump() for v in analysis.new_vocab],
            "cards_added": added,
            "level_estimate": analysis.level_estimate,
            "suggested_level": suggest_level(level, store.level_estimates(user_id, lang.code)),
        }
    )
    return analysis
