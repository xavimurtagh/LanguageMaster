import io
import json
import math
import struct
import wave
from collections.abc import AsyncIterator

from app.languages import LanguageConfig
from app.providers.base import Message


def make_beep_wav(duration_s: float = 0.25, freq: float = 440.0, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        n = int(duration_s * rate)
        frames = b"".join(
            struct.pack("<h", int(0.3 * 32767 * math.sin(2 * math.pi * freq * i / rate)))
            for i in range(n)
        )
        w.writeframes(frames)
    return buf.getvalue()


class MockSTT:
    CANNED = {
        "es": "hola, yo sabo un poco de español",
        "ja": "こんにちは、日本語を勉強しています",
    }

    async def transcribe(self, audio: bytes, language: str) -> str:
        return self.CANNED.get(language, "hello, I am practicing")


class MockLLM:
    REPLY_CHUNKS = ["¡Qué bien! Yo también quiero practicar contigo. ", "¿Qué hiciste hoy?"]
    GREETING = "¡Hola! Soy Kai, tu compañero de idiomas. ¿Cómo estás hoy?"
    ANALYSIS_JSON = json.dumps(
        {
            "corrections": [
                {
                    "original": "yo sabo",
                    "corrected": "yo sé",
                    "explanation": "saber is irregular in first person",
                    "error_type": "conjugation",
                }
            ],
            "new_vocab": [
                {
                    "term": "saber",
                    "reading": None,
                    "meaning_en": "to know (facts, how to)",
                    "example": "Yo sé hablar un poco de español.",
                }
            ],
            "level_estimate": "A2",
        }
    )

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        for chunk in self.REPLY_CHUNKS:
            yield chunk

    async def complete(self, messages: list[Message], json_mode: bool = False) -> str:
        return self.ANALYSIS_JSON if json_mode else self.GREETING


class MockTTS:
    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        return make_beep_wav()
