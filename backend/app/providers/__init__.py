from app.config import Settings
from app.providers.base import LLMProvider, STTProvider, TTSProvider


def get_providers(settings: Settings) -> tuple[STTProvider, LLMProvider, TTSProvider]:
    if settings.providers == "mock":
        from app.providers.mock import MockLLM, MockSTT, MockTTS

        return MockSTT(), MockLLM(), MockTTS()

    from app.providers.llm_openai_compat import OpenAICompatLLM
    from app.providers.stt_faster_whisper import FasterWhisperSTT
    from app.providers.tts_kokoro import KokoroTTS

    return (
        FasterWhisperSTT(settings),
        OpenAICompatLLM(settings),
        KokoroTTS(settings),
    )
