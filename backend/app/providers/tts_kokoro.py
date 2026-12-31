import asyncio
import io
import logging
import re
import struct
import threading
import wave
from dataclasses import replace

from app.config import Settings
from app.languages import LANGUAGES, LanguageConfig

log = logging.getLogger("uvicorn.error")  # shown in the window the app runs in


def pcm_float_to_wav(samples, sample_rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        ints = (max(-32768, min(32767, int(s * 32767))) for s in samples)
        w.writeframes(b"".join(struct.pack("<h", i) for i in ints))
    return buf.getvalue()


# The Spanish voices need a running start for lines that open on a vowel: without it a
# consonant appears in front ("hola" as "vola"). So the voice says a word first, pauses,
# and that part is cut off.
_LEAD_IN = "Bueno. "
_OPENS_ON_VOWEL = re.compile(r"\W*h?[aeiouáéíóú]", re.I)
_FRAME_S = 0.01
_MIN_PAUSE_S = 0.05  # measured: 0.05-0.14 s, about 0.45 s in at normal speed
_PAUSE_BY_S = 0.56  # at normal speed; a later pause belongs to the phrase: don't cut there


def after_the_pause(samples, sample_rate: int, speed: float = 1.0):
    """What follows the pause after the lead-in; None if there is no clear one."""
    frame = int(sample_rate * _FRAME_S)
    peaks = [max(abs(float(s)) for s in samples[i:i + frame]) for i in range(0, len(samples) - frame + 1, frame)]
    if not peaks or max(peaks) == 0:
        return None
    floor = 0.05 * max(peaks)
    loud = [i for i, p in enumerate(peaks) if p >= floor]
    pause, start = next(
        ((a, b) for a, b in zip(loud, loud[1:]) if b - a - 1 >= round(_MIN_PAUSE_S / _FRAME_S)), (None, None)
    )
    if pause is None or pause * _FRAME_S > _PAUSE_BY_S / speed:
        return None
    return samples[max(0, start - 3) * frame:]  # keep 30 ms, so the first sound isn't clipped


def deeper_or_higher(wav: bytes, pitch: float) -> bytes:
    """The same words from a different-sounding person: played slower (deeper) or faster
    (higher). The voice was asked to speak that much faster or slower before, so the pace stays."""
    import numpy as np

    with wave.open(io.BytesIO(wav)) as w:
        rate, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    if not len(x):
        return wav
    y = np.interp(np.arange(0, len(x) - 1, pitch), np.arange(len(x)), x) / 32768
    return pcm_float_to_wav(y, rate)


class KokoroTTS:
    """Kokoro-82M via ONNX: CPU-viable, Apache-2.0, speaks Spanish and Japanese.
    Requires the [speech] extra plus the two model files (see README)."""

    def __init__(self, settings: Settings) -> None:
        from kokoro_onnx import Kokoro  # lazy: heavy import, [speech] extra

        self._kokoro = Kokoro(settings.kokoro_model_path, settings.kokoro_voices_path)
        self._lock = threading.Lock()
        self._spain = None
        try:
            from app.providers.tts_piper import PiperTTS

            self._spain = PiperTTS(settings.spain_voice_path)
        except Exception as e:  # not downloaded: Spain's Spanish still works, with the wrong accent
            log.warning("The voices of Spain aren't there (%s). Run scripts/fetch_models.py.", e)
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

    def stands_in(self, lang: LanguageConfig) -> bool:
        """Is another voice speaking, because the right one isn't there?"""
        return lang.tts_voice.startswith("piper:") and self._spain is None

    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        # "…です。" leaves room for your name. The voices turn the dots into a sound of their own.
        wav = await self._speak(text.lstrip("… ") or text, lang, speed / lang.pitch)
        return wav if lang.pitch == 1 else await asyncio.to_thread(deeper_or_higher, wav, lang.pitch)

    async def _speak(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        if lang.tts_voice.startswith("piper:"):
            if self._spain is not None:
                return await self._spain.synthesize(text, lang, speed)
            lang = replace(lang, tts_voices=LANGUAGES[lang.code].tts_voices)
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

        def say(what: str):
            with self._lock:  # one ONNX run at a time; it already uses every core
                return self._kokoro.create(
                    what, voice=lang.tts_voice, speed=speed, lang=lang.tts_lang, is_phonemes=is_phonemes
                )

        if lang.code == "es" and _OPENS_ON_VOWEL.match(text):
            samples, sample_rate = say(f"{_LEAD_IN}{text}" if text[-1:] in ".!?" else f"{_LEAD_IN}{text}.")
            phrase = after_the_pause(samples, sample_rate, speed)
            if phrase is not None:
                return pcm_float_to_wav(phrase, sample_rate)
        samples, sample_rate = say(text)
        return pcm_float_to_wav(samples, sample_rate)
