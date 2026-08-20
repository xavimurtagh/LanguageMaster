import asyncio
import io
import struct
import wave

from app.config import Settings
from app.languages import LanguageConfig


def pcm_float_to_wav(samples, sample_rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        ints = (max(-32768, min(32767, int(s * 32767))) for s in samples)
        w.writeframes(b"".join(struct.pack("<h", i) for i in ints))
    return buf.getvalue()


class KokoroTTS:
    """Kokoro-82M via ONNX: CPU-viable, Apache-2.0, speaks Spanish and Japanese.
    Requires the [local] extra plus the two model files (see README)."""

    def __init__(self, settings: Settings) -> None:
        from kokoro_onnx import Kokoro  # lazy: heavy import, [local] extra

        self._kokoro = Kokoro(settings.kokoro_model_path, settings.kokoro_voices_path)

    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        return await asyncio.to_thread(self._synthesize_sync, text, lang, speed)

    def _synthesize_sync(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        samples, sample_rate = self._kokoro.create(
            text, voice=lang.tts_voice, speed=speed, lang=lang.tts_lang
        )
        return pcm_float_to_wav(samples, sample_rate)
