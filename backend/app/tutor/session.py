import asyncio
import re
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

# Parentheticals are reading aids - an English hint for beginners, or a rephrase.
# They stay on screen but aren't spoken: a Spanish voice reading an English hint,
# or the same question twice, sounds broken.
_PARENTHETICAL = re.compile(r"\s*[(（][^)）]*[)）]")


def speakable(sentence: str) -> str:
    return _PARENTHETICAL.sub("", sentence).strip()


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
        sentence = speakable(sentence)
        if not sentence:
            continue
        wav = await tts.synthesize(sentence, lang, tts_speed(level))
        if timings is not None and "first_audio_ms" not in timings:
            timings["first_audio_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
        await send_bytes(wav)


async def _stream_and_speak(
    *,
    send_json: SendJson,
    send_bytes: SendBytes,
    llm: LLMProvider,
    tts: TTSProvider,
    lang: LanguageConfig,
    level: str,
    messages: list[Message],
    timings: dict,
    on_text_done: Callable[[str], Awaitable[None]] | None = None,
) -> str:
    """Stream the model's reply to the client and speak it sentence by sentence
    while it is still being written. Returns the full visible reply text.

    `on_text_done(text)` runs the moment the text is complete - before the
    remaining sentences have been spoken - so follow-up work overlaps the speech."""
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

    async def emit(visible: str) -> None:
        if "first_token_ms" not in timings:
            timings["first_token_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
        parts.append(visible)
        await send_json({"type": "reply_delta", "text": visible})
        for sentence in chunker.feed(visible):
            sentence_queue.put_nowait(sentence)

    try:
        async for chunk in llm.stream_chat(messages):
            visible = reasoning_filter.feed(chunk)
            if visible:
                await emit(visible)
        tail = reasoning_filter.flush()
        if tail:
            await emit(tail)
        last = chunker.flush()
        if last:
            sentence_queue.put_nowait(last)
    finally:
        sentence_queue.put_nowait(None)
    timings["reply_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
    text = "".join(parts).strip()
    try:
        if on_text_done is not None:
            await on_text_done(text)
    finally:
        try:
            await worker
        except Exception:
            pass  # a TTS failure must not lose the turn; the text already reached the client
    return text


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

    async def show(text: str) -> None:
        await send_json(_with_ruby({"type": "greeting", "text": text}, text, lang))

    await _stream_and_speak(
        send_json=send_json,
        send_bytes=send_bytes,
        llm=llm,
        tts=tts,
        lang=lang,
        level=level,
        messages=messages,
        timings={"t0": time.monotonic()},
        on_text_done=show,
    )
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
    analysis_parallel: bool = False,
    analysis_gate: asyncio.Semaphore | None = None,
) -> "asyncio.Task[TurnAnalysis] | None":
    """One conversational exchange: (audio->STT) -> streamed reply -> TTS, then the
    analysis (corrections, vocab, goals) finishes in the background.

    Returns once Kai has spoken, with a task for the pending analysis (None if
    nothing was heard). The caller must not wait for that task before listening
    again: on a CPU the analysis can take longer than the learner's next turn.

    Latency design: TTS is fed sentence-by-sentence while the model is still
    writing, so the learner hears the first sentence long before the full reply
    exists. The analysis call (corrections, vocab, goals) is the learner's to read
    later, so it must never delay the reply: by default it starts once the reply
    text is complete, overlapping the remaining speech. Single-slot servers
    (llama.cpp, Ollama with one parallel slot, any CPU box) process requests one
    at a time, so starting it earlier would queue the reply behind it. Batching
    GPU servers (vLLM) can set analysis_parallel to start both at once.

    `analysis_gate` caps analyses in flight app-wide (queued, never dropped), so
    a backlog can't occupy every server slot and stall the next reply.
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
    analysis_task: asyncio.Task[TurnAnalysis] | None = None

    async def analyze() -> TurnAnalysis:
        if analysis_gate is None:
            return await run_analysis(llm, lang, level, user_text, goals)
        async with analysis_gate:
            return await run_analysis(llm, lang, level, user_text, goals)

    def start_analysis() -> None:
        nonlocal analysis_task
        if analysis_task is None:
            analysis_task = asyncio.create_task(analyze())

    async def on_text_done(reply: str) -> None:
        start_analysis()
        await send_json(_with_ruby({"type": "reply", "text": reply}, reply, lang))

    if analysis_parallel:
        start_analysis()

    messages = [
        _system_message(store, lang, level, user_id, ctx),
        *_history_messages(store, lang, user_id, ctx),
        {"role": "user", "content": user_text},
    ]
    try:
        reply = await _stream_and_speak(
            send_json=send_json,
            send_bytes=send_bytes,
            llm=llm,
            tts=tts,
            lang=lang,
            level=level,
            messages=messages,
            timings=timings,
            on_text_done=on_text_done,
        )
    except Exception:
        if analysis_task is not None:
            analysis_task.cancel()
        raise
    assert analysis_task is not None
    # Stored now, so the next turn's history includes it even if the analysis is
    # still running; corrections and level are filled in when it finishes.
    turn_id = store.add_turn(
        user_id,
        lang.code,
        user_text,
        reply,
        [],
        None,
        session_id=ctx.session_id,
        scenario=scenario.id if scenario else None,
    )
    timings["total_ms"] = round((time.monotonic() - timings["t0"]) * 1000)
    timings.pop("t0")
    await send_json({"type": "timing", **timings})

    async def finish() -> TurnAnalysis:
        analysis = await analysis_task
        store.set_turn_analysis(turn_id, analysis.corrections, analysis.level_estimate)
        added = []
        for item in analysis.new_vocab:
            if item.term.strip() and store.add_card(
                user_id, lang.code, item.term.strip(), item.reading, item.meaning_en, item.example
            ):
                added.append(item.term.strip())
        try:
            await send_json(
                {
                    "type": "analysis",
                    "corrections": [c.model_dump() for c in analysis.corrections],
                    "new_vocab": [v.model_dump() for v in analysis.new_vocab],
                    "cards_added": added,
                    "level_estimate": analysis.level_estimate,
                    "suggested_level": suggest_level(
                        level, store.level_estimates(user_id, lang.code)
                    ),
                }
            )
        except Exception:
            pass  # the learner left; the analysis is saved all the same
        return analysis

    return asyncio.create_task(finish())
