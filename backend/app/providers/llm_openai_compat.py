import json
import re
import time
from collections.abc import AsyncIterator

import httpx

from app.config import Settings
from app.providers.base import TEMP_CHAT, Message

AVAILABLE_FOR_S = 15  # how long an answer to "is the model there?" is kept

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


def strip_reasoning(text: str) -> str:
    return _THINK_RE.sub("", text).strip()


class ReasoningFilter:
    """Removes <think>...</think> spans from a token stream.

    Reasoning models (e.g. Qwen3) emit their chain of thought inline; it must never
    reach the transcript or the TTS. Tags can be split across stream chunks, so up to
    len(tag)-1 trailing chars are withheld until flush().
    """

    OPEN = "<think>"
    CLOSE = "</think>"

    def __init__(self) -> None:
        self._buf = ""
        self._inside = False

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        out: list[str] = []
        while True:
            if self._inside:
                i = self._buf.find(self.CLOSE)
                if i < 0:
                    self._buf = self._buf[-(len(self.CLOSE) - 1) :]
                    return "".join(out)
                self._buf = self._buf[i + len(self.CLOSE) :]
                self._inside = False
            else:
                i = self._buf.find(self.OPEN)
                if i >= 0:
                    out.append(self._buf[:i])
                    self._buf = self._buf[i + len(self.OPEN) :]
                    self._inside = True
                    continue
                hold = len(self.OPEN) - 1
                if len(self._buf) > hold:
                    out.append(self._buf[:-hold])
                    self._buf = self._buf[-hold:]
                return "".join(out)

    def flush(self) -> str:
        out = "" if self._inside else self._buf
        self._buf = ""
        self._inside = False
        return out


NO_THINK = "/no_think"


def with_thinking_disabled(messages: list[Message]) -> list[Message]:
    """Qwen3's soft switch: '/no_think' in the system prompt skips the reasoning
    phase on every backend (Ollama, vLLM, llama.cpp) - no server flag needed.
    The model still emits an empty <think></think> pair, which ReasoningFilter
    and strip_reasoning remove."""
    out = [dict(m) for m in messages]
    if out and out[0]["role"] == "system":
        out[0]["content"] = f"{out[0]['content']}\n\n{NO_THINK}"
    else:
        out.insert(0, {"role": "system", "content": NO_THINK})
    return out


def uses_soft_think_switch(model: str) -> bool:
    return "qwen3" in model.lower()


class OpenAICompatLLM:
    """Chat client for any OpenAI-compatible endpoint: Ollama, vLLM, Groq, OpenRouter."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.llm_base_url.rstrip("/")
        self._model = settings.llm_model
        self._no_think = not settings.llm_thinking and uses_soft_think_switch(self._model)
        headers = {}
        if settings.llm_api_key:
            headers["Authorization"] = f"Bearer {settings.llm_api_key}"
        self._client = httpx.AsyncClient(headers=headers, timeout=settings.llm_timeout_s)
        self._seen: tuple[float, bool] | None = None  # when we last looked, and the answer

    async def available(self) -> bool:
        """Whether a model server answers at all. Lessons, review and pronunciation don't
        need one, so the app also runs without; it should then say so, not fail."""
        now = time.monotonic()
        if self._seen is None or now - self._seen[0] > AVAILABLE_FOR_S:
            try:
                resp = await self._client.get(f"{self._base_url}/models", timeout=2)
                up = resp.status_code < 500
            except httpx.ReadTimeout:
                up = True  # it took the call: busy, not gone
            except httpx.HTTPError:
                up = False
            self._seen = (now, up)
        return self._seen[1]

    def _prepare(self, messages: list[Message]) -> list[Message]:
        return with_thinking_disabled(messages) if self._no_think else messages

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        payload = {
            "model": self._model,
            "messages": self._prepare(messages),
            "stream": True,
            "temperature": TEMP_CHAT,
            "top_p": 0.8,
        }
        async with self._client.stream(
            "POST", f"{self._base_url}/chat/completions", json=payload
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[len("data:") :].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
                if delta:
                    yield delta

    async def complete(
        self, messages: list[Message], json_mode: bool = False, temperature: float | None = None
    ) -> str:
        payload: dict = {
            "model": self._model,
            "messages": self._prepare(messages),
            "stream": False,
            "temperature": TEMP_CHAT if temperature is None else temperature,
        }
        if json_mode:
            # Widely supported (Ollama, vLLM, Groq); harmless where ignored.
            payload["response_format"] = {"type": "json_object"}
        resp = await self._client.post(f"{self._base_url}/chat/completions", json=payload)
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"] or ""
        return strip_reasoning(text)
