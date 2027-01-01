from collections.abc import AsyncIterator
from typing import Protocol

from app.languages import LanguageConfig

Message = dict[str, str]  # {"role": "system"|"user"|"assistant", "content": str}

# Sampling temperature by task. Grading and lookups must be consistent run to run
# (at the server default a model can miss "yo sabo" one call and catch it the next);
# conversation and stories should vary.
TEMP_PRECISE = 0.2  # analysis, glosses
TEMP_SUMMARY = 0.3  # learner-profile memory
TEMP_CHAT = 0.7  # conversation (Qwen3's recommended non-thinking setting)
TEMP_CREATIVE = 0.8  # graded stories and adaptations


class STTProvider(Protocol):
    async def transcribe(self, audio: bytes, language: str, hint: str = "") -> str:
        """`hint`: words that may come, for what is too short to be told from its sound alone ("Un té")."""
        ...


class LLMProvider(Protocol):
    def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]: ...

    async def complete(
        self, messages: list[Message], json_mode: bool = False, temperature: float | None = None
    ) -> str: ...

    async def available(self) -> bool: ...


class TTSProvider(Protocol):
    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes: ...
