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


def _is_japanese(messages: list[Message]) -> bool:
    # The analysis template mentions "Japanese" for every language (kana rule),
    # so match only the phrasings that identify the *target* language.
    return any(
        "Japanese (日本語)" in m["content"]
        or "studying Japanese" in m["content"]
        or "learner of Japanese" in m["content"]
        for m in messages
    )


def _is_profile_task(messages: list[Message]) -> bool:
    return bool(messages) and "learner profile" in messages[0]["content"]


class MockSTT:
    CANNED = {
        "es": "hola, yo sabo un poco de español",
        "ja": "こんにちは、日本語を勉強しています",
    }

    async def transcribe(self, audio: bytes, language: str) -> str:
        return self.CANNED.get(language, "hello, I am practicing")


class MockLLM:
    REPLY_CHUNKS = {
        "es": ["¡Qué bien! Yo también quiero practicar contigo. ", "¿Qué hiciste hoy?"],
        "ja": ["こんにちは！日本語の勉強、", "頑張っていますね。今日は何をしましたか？"],
    }
    GREETINGS = {
        "es": "¡Hola! Soy Kai, tu compañero de idiomas. ¿Cómo estás hoy?",
        "ja": "こんにちは！カイです。今日は元気ですか？",
    }
    PROFILE_SUMMARY = "Practices daily; interested in travel; struggles with irregular verbs."
    ANALYSES = {
        "es": json.dumps(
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
                "goals_met": [0, 7],  # 7 is out of range: exercises sanitizing
            }
        ),
        "ja": json.dumps(
            {
                "corrections": [
                    {
                        "original": "勉強します",
                        "corrected": "勉強しています",
                        "explanation": "ongoing action needs the te-iru form",
                        "error_type": "conjugation",
                    }
                ],
                "new_vocab": [
                    {
                        "term": "勉強",
                        "reading": "べんきょう",
                        "meaning_en": "study",
                        "example": "毎日日本語を勉強しています。",
                    }
                ],
                "level_estimate": "A1",
                "goals_met": [0, 7],
            }
        ),
    }
    PLACEMENT_JSON = json.dumps({"level_estimate": "B1"})

    @staticmethod
    def _lang(messages: list[Message]) -> str:
        return "ja" if _is_japanese(messages) else "es"

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        for chunk in self.REPLY_CHUNKS[self._lang(messages)]:
            yield chunk

    async def complete(self, messages: list[Message], json_mode: bool = False) -> str:
        if json_mode:
            if messages and "placement examiner" in messages[0]["content"]:
                return self.PLACEMENT_JSON
            return self.ANALYSES[self._lang(messages)]
        if _is_profile_task(messages):
            return self.PROFILE_SUMMARY
        return self.GREETINGS[self._lang(messages)]


class MockTTS:
    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        return make_beep_wav()
