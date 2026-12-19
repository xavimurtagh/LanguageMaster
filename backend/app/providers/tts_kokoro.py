import asyncio
import threading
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
        self._lock = threading.Lock()
        self._warm_up_japanese()

    @staticmethod
    def _warm_up_japanese() -> None:
        """Load OpenJTalk now (first use costs seconds and may download its
        dictionary) rather than during a learner's first Japanese sentence."""
        try:
            from app.providers.ja_phonemes import japanese_phonemes

            japanese_phonemes("こんにちは")
        except Exception:
            pass  # Japanese extras not installed; Spanish still works

    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        return await asyncio.to_thread(self._synthesize_sync, text, lang, speed)

    def _synthesize_sync(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        if lang.code == "ja":
            # espeak-ng (Kokoro's default phonemizer) can't read Japanese.
            from app.providers.ja_phonemes import japanese_phonemes

            text, is_phonemes = japanese_phonemes(text), True
            if not text:
                return pcm_float_to_wav([], 24000)
        else:
            is_phonemes = False
        with self._lock:  # one ONNX run at a time; it already uses every core
            samples, sample_rate = self._kokoro.create(
                text,
                voice=lang.tts_voice,
                speed=speed,
                lang=lang.tts_lang,
                is_phonemes=is_phonemes,
            )
        return pcm_float_to_wav(samples, sample_rate)
