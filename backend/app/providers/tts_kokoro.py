import asyncio
import io
import logging
import re
import struct
import threading
import wave
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from app.config import Settings
from app.languages import LANGUAGES, LanguageConfig
from app.providers.recorded import VARIANT, RecordedVoices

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


# A word alone comes out clearer said at normal speed and slowed down after: asked to speak slowly,
# the voice puts a vowel in front ("pan" as "el pan"). Sentences don't need it (docs/SOUNDS.md).
_ONE_WORD = re.compile(r"\W*\w+\W*")


def slowed(samples, sample_rate: int, speed: float):
    """The same recording, longer or shorter, at the same pitch (speed 0.5 to 2)."""
    import av  # [speech] extra
    import numpy as np

    graph = av.filter.Graph()
    source = graph.add_abuffer(format="flt", sample_rate=sample_rate, layout="mono", time_base=Fraction(1, sample_rate))
    steps = [source, graph.add("atempo", f"{speed:.4f}"), graph.add("abuffersink")]
    for a, b in zip(steps, steps[1:]):
        a.link_to(b)
    graph.configure()
    frame = av.AudioFrame.from_ndarray(np.asarray(samples, dtype=np.float32).reshape(1, -1), format="flt", layout="mono")
    frame.sample_rate, frame.pts = sample_rate, 0
    source.push(frame)
    source.push(None)
    out = []
    while True:
        try:
            out.append(steps[-1].pull().to_ndarray().reshape(-1))
        except (av.error.EOFError, av.error.BlockingIOError):
            return np.concatenate(out) if out else np.zeros(0, dtype=np.float32)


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
        self._recorded = None
        if Path(settings.recorded_voices_path).is_file():
            try:
                self._recorded = RecordedVoices(settings.recorded_voices_path)
            except Exception as e:  # damaged: the other voices speak
                log.warning("The recorded voices can't be read (%s).", e)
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
        voice = (lang.voice or "f")[0]
        if self._recorded is not None and lang.variant == VARIANT and self._recorded.has(text, voice):
            return await asyncio.to_thread(self._from_recording, text, voice, speed, lang.pitch)
        # "…です。" leaves room for your name. The voices turn the dots into a sound of their own.
        wav = await self._speak(text.lstrip("… ") or text, lang, speed / lang.pitch)
        return wav if lang.pitch == 1 else await asyncio.to_thread(deeper_or_higher, wav, lang.pitch)

    def _from_recording(self, text: str, voice: str, speed: float, pitch: float) -> bytes:
        samples, rate = self._recorded.say(text, voice)
        if speed != pitch:
            samples = slowed(samples, rate, speed / pitch)
        wav = pcm_float_to_wav(samples, rate)
        return wav if pitch == 1 else deeper_or_higher(wav, pitch)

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

        if lang.code == "es" and 0.5 <= speed < 1 and _ONE_WORD.fullmatch(text):
            return self._slow_word(text, lang, speed)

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

    def _slow_word(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        with wave.open(io.BytesIO(self._synthesize_sync(text, lang, 1.0))) as w:
            rate, pcm = w.getframerate(), w.readframes(w.getnframes())
        samples = [i / 32767 for (i,) in struct.iter_unpack("<h", pcm)]
        return pcm_float_to_wav(slowed(samples, rate, speed), rate)
