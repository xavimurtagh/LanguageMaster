from collections.abc import AsyncIterator
from typing import Protocol

from app.languages import LanguageConfig

Message = dict[str, str]  # {"role": "system"|"user"|"assistant", "content": str}


class STTProvider(Protocol):
    async def transcribe(self, audio: bytes, language: str) -> str: ...


class LLMProvider(Protocol):
    def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]: ...

    async def complete(self, messages: list[Message], json_mode: bool = False) -> str: ...


class TTSProvider(Protocol):
    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes: ...
