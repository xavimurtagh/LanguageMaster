"""Latency ordering of one turn, measured on real models (scripts/check_local_models.py).

On a single-slot server (llama.cpp, default Ollama, any CPU box) requests run one at
a time. Starting the analysis together with the reply made Kai's first word wait
~48 s behind a 45 s analysis on a 4-core CPU. These tests pin down the fix.
"""

import asyncio

from app.languages import LANGUAGES
from app.providers.mock import MockLLM
from app.store import Store
from app.tutor.session import run_turn, send_greeting


class RecordingLLM(MockLLM):
    def __init__(self, log: list[str]) -> None:
        self.log = log

    async def stream_chat(self, messages):
        self.log.append("reply:start")
        async for chunk in super().stream_chat(messages):
            yield chunk
            await asyncio.sleep(0)
        self.log.append("reply:end")

    async def complete(self, messages, json_mode=False, temperature=None):
        self.log.append("analysis:start" if json_mode else "complete")
        return await super().complete(messages, json_mode, temperature)


class SlowTTS:
    def __init__(self, log: list[str]) -> None:
        self.log = log

    async def synthesize(self, text, lang, speed):
        await asyncio.sleep(0.01)
        self.log.append("tts")
        return b"RIFF"


def run(tmp_path, analysis_parallel: bool) -> list[str]:
    log: list[str] = []

    async def send_json(msg: dict) -> None:
        log.append(f"send:{msg['type']}")

    async def send_bytes(_b: bytes) -> None:
        pass

    async def turn() -> None:
        pending = await run_turn(
            send_json=send_json,
            send_bytes=send_bytes,
            stt=None,
            llm=RecordingLLM(log),
            tts=SlowTTS(log),
            store=Store(str(tmp_path / "t.db")),
            lang=LANGUAGES["es"],
            level="A2",
            user_id="u",
            text="Yo sabo hablar",
            analysis_parallel=analysis_parallel,
        )
        log.append("turn:returned")
        await pending

    asyncio.run(turn())
    return log


def test_analysis_waits_for_the_reply_text_by_default(tmp_path):
    log = run(tmp_path, analysis_parallel=False)
    assert log.index("reply:end") < log.index("analysis:start")


def test_reply_text_is_sent_before_speech_finishes(tmp_path):
    """The final reply (with furigana) must not wait for every sentence's audio."""
    log = run(tmp_path, analysis_parallel=False)
    last_tts = len(log) - 1 - log[::-1].index("tts")
    assert log.index("send:reply") < last_tts


def test_analysis_overlaps_speech(tmp_path):
    log = run(tmp_path, analysis_parallel=False)
    last_tts = len(log) - 1 - log[::-1].index("tts")
    assert log.index("analysis:start") < last_tts


def test_parallel_mode_starts_analysis_first(tmp_path):
    log = run(tmp_path, analysis_parallel=True)
    assert log.index("analysis:start") < log.index("reply:end")
    assert log[-1] == "send:analysis"
    assert log.index("turn:returned") < log.index("send:analysis")


def test_greeting_is_streamed_and_spoken_before_it_completes(tmp_path):
    log: list[str] = []

    async def send_json(msg: dict) -> None:
        log.append(f"send:{msg['type']}")

    async def send_bytes(_b: bytes) -> None:
        pass

    asyncio.run(
        send_greeting(
            send_json=send_json,
            send_bytes=send_bytes,
            llm=RecordingLLM(log),
            tts=SlowTTS(log),
            store=Store(str(tmp_path / "g.db")),
            lang=LANGUAGES["es"],
            level="A2",
            user_id="u",
        )
    )
    assert "complete" not in log  # streamed, not one blocking completion
    assert log.index("send:reply_delta") < log.index("send:greeting")
    assert log.index("send:greeting") < log.index("send:ready")
    assert log[-1] == "send:ready"


class SlowAnalysisLLM(MockLLM):
    """An analysis that takes far longer than a turn, as on a CPU."""

    def __init__(self) -> None:
        self.release = asyncio.Event()

    async def complete(self, messages, json_mode=False, temperature=None):
        if json_mode:
            await self.release.wait()
        return await super().complete(messages, json_mode, temperature)


def test_turn_returns_before_a_slow_analysis_and_stores_the_turn(tmp_path):
    """The next turn must not wait for this one's analysis - and must see it in history."""
    store = Store(str(tmp_path / "s.db"))
    sent: list[dict] = []

    async def send_json(msg: dict) -> None:
        sent.append(msg)

    async def send_bytes(_b: bytes) -> None:
        pass

    async def scenario() -> None:
        llm = SlowAnalysisLLM()
        pending = await run_turn(
            send_json=send_json,
            send_bytes=send_bytes,
            stt=None,
            llm=llm,
            tts=SlowTTS([]),
            store=store,
            lang=LANGUAGES["es"],
            level="A2",
            user_id="u",
            text="Yo sabo hablar",
        )
        assert not pending.done()
        turns = store.recent_turns("u", "es")
        assert [t["user_text"] for t in turns] == ["Yo sabo hablar"]
        assert store.recent_corrections("u", "es") == []
        assert all(m["type"] != "analysis" for m in sent)

        llm.release.set()
        analysis = await pending
        assert analysis.corrections[0].corrected == "yo sé"
        assert store.recent_corrections("u", "es")[0].corrected == "yo sé"
        assert sent[-1]["type"] == "analysis"
        assert sent[-1]["cards_added"] == ["saber"]

    asyncio.run(scenario())


def test_analysis_is_saved_even_if_the_socket_is_gone(tmp_path):
    store = Store(str(tmp_path / "c.db"))
    closed = False

    async def send_json(msg: dict) -> None:
        if closed:
            raise RuntimeError("socket closed")

    async def send_bytes(_b: bytes) -> None:
        pass

    async def scenario() -> None:
        nonlocal closed
        llm = SlowAnalysisLLM()
        pending = await run_turn(
            send_json=send_json,
            send_bytes=send_bytes,
            stt=None,
            llm=llm,
            tts=SlowTTS([]),
            store=store,
            lang=LANGUAGES["es"],
            level="A2",
            user_id="u",
            text="Yo sabo hablar",
        )
        closed = True
        llm.release.set()
        await pending
        assert store.recent_corrections("u", "es")[0].corrected == "yo sé"

    asyncio.run(scenario())


def test_analysis_gate_caps_analyses_in_flight(tmp_path):
    """Three quick turns: only one analysis runs at a time; none is dropped."""
    store = Store(str(tmp_path / "gate.db"))
    running = 0
    peak = 0

    class CountingLLM(MockLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            nonlocal running, peak
            if json_mode:
                running += 1
                peak = max(peak, running)
                await asyncio.sleep(0.05)
                running -= 1
            return await super().complete(messages, json_mode, temperature)

    async def send_json(msg: dict) -> None:
        pass

    async def send_bytes(_b: bytes) -> None:
        pass

    async def scenario() -> None:
        gate = asyncio.Semaphore(1)
        llm = CountingLLM()
        pendings = []
        for text in ("Yo sabo hablar", "Yo sabo nadar", "Yo sabo cocinar"):
            pendings.append(
                await run_turn(
                    send_json=send_json,
                    send_bytes=send_bytes,
                    stt=None,
                    llm=llm,
                    tts=SlowTTS([]),
                    store=store,
                    lang=LANGUAGES["es"],
                    level="A2",
                    user_id="u",
                    text=text,
                    analysis_gate=gate,
                )
            )
        results = await asyncio.gather(*pendings)
        assert len(results) == 3 and all(r.corrections for r in results)

    asyncio.run(scenario())
    assert peak == 1


def test_parentheticals_are_shown_but_not_spoken():
    from app.tutor.session import speakable

    assert speakable("¿Qué hicieron allí? (¿Qué actividades tuvieron?)") == "¿Qué hicieron allí?"
    assert speakable("¿Tienes hermanos? (Do you have siblings?)") == "¿Tienes hermanos?"
    assert speakable("(Do you have siblings?)") == ""
    assert speakable("いいですね（とても）！") == "いいですね！"
    assert speakable("Hola, ¿cómo estás?") == "Hola, ¿cómo estás?"
