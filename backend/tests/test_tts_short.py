"""Spanish lines that open on a vowel are said after a lead-in word, which is then cut off."""

import pytest

from app.providers.tts_kokoro import KokoroTTS, after_the_pause
from app.languages import language_config

RATE = 1000  # 10 samples per 10 ms frame


def tone(seconds: float, level: float = 0.5) -> list[float]:
    return [level if i % 2 else -level for i in range(int(seconds * RATE))]


def silence(seconds: float) -> list[float]:
    return [0.0] * int(seconds * RATE)


def test_keeps_what_follows_the_pause():
    out = after_the_pause(tone(0.4) + silence(0.3) + tone(0.6, 0.4) + silence(0.5), RATE)
    assert len(out) == 1130  # 30 ms of pause, the phrase, and its tail
    assert max(out[30:]) == 0.4 and out[:30] == silence(0.03)


def test_only_the_lead_in_is_cut_from_a_phrase_with_pauses():
    out = after_the_pause(tone(0.4) + silence(0.2) + tone(0.6, 0.3) + silence(0.6) + tone(0.6, 0.4), RATE)
    assert len(out) == 1830


def test_no_clear_pause_means_no_cut():
    assert after_the_pause(tone(1.0), RATE) is None
    assert after_the_pause(tone(0.4) + silence(0.03) + tone(0.4), RATE) is None  # inside a word
    assert after_the_pause(tone(1.3) + silence(0.2) + tone(0.4), RATE) is None  # inside the phrase
    assert after_the_pause(silence(1.0), RATE) is None
    assert after_the_pause([], RATE) is None


class FakeKokoro:
    def __init__(self, pause: float):
        self.pause, self.said = pause, []

    def create(self, text, **_kw):
        self.said.append(text)
        return tone(0.4) + silence(self.pause) + tone(0.5), RATE


class SpeedKokoro:
    """Notes the speed it was asked for."""

    def __init__(self):
        self.asked = []

    def create(self, text, speed, **_kw):
        self.asked.append((text, speed))
        return [s for s in tone(0.5) for _ in range(24)], 24000


def voice(pause: float) -> KokoroTTS:
    import threading

    tts = KokoroTTS.__new__(KokoroTTS)  # without loading the model
    tts._kokoro, tts._lock = FakeKokoro(pause), threading.Lock()
    tts._recorded = None
    return tts


def test_lines_opening_on_a_vowel_get_a_lead_in():
    es = language_config("es", "es-ES")
    tts = voice(0.3)
    short = tts._synthesize_sync("hola", es, 1.0)
    whole = tts._synthesize_sync("Me gusta mucho el café.", es, 0.8)
    tts._synthesize_sync("¡Hola! ¿Cómo te llamas?", es, 0.8)
    tts._synthesize_sync("Hoy es un buen día.", es, 0.8)
    tts._synthesize_sync("mucho gusto", es, 0.8)  # "mu-cho" has a pause of its own
    assert tts._kokoro.said == ["Bueno. hola.", "Me gusta mucho el café.",
                                "Bueno. ¡Hola! ¿Cómo te llamas?", "Bueno. Hoy es un buen día.", "mucho gusto"]
    assert len(short) < len(whole)


def test_dots_that_stand_for_your_own_word_are_not_said():
    import asyncio

    tts = voice(0.3)
    tts._spain = None
    for line in ("… de Canadá.", "Soy…", "…"):
        asyncio.run(tts.synthesize(line, language_config("es", "es-419"), 1.0))
    assert tts._kokoro.said == ["de Canadá.", "Soy…", "…"]


def test_without_a_pause_the_phrase_is_said_plainly():
    tts = voice(0.0)
    tts._synthesize_sync("hola", language_config("es", "es-ES"), 1.0)
    assert tts._kokoro.said == ["Bueno. hola.", "hola"]


def test_a_word_alone_is_said_at_normal_speed_and_slowed_down_after():
    pytest.importorskip("av")
    es, tts = language_config("es", "es-419"), voice(0.3)
    tts._kokoro = SpeedKokoro()
    slow = tts._synthesize_sync("¿pan?", es, 0.8)
    plain = tts._synthesize_sync("pan", es, 1.0)
    tts._synthesize_sync("pan con queso", es, 0.8)  # more than a word: the voice itself slows down
    assert tts._kokoro.asked == [("¿pan?", 1.0), ("pan", 1.0), ("pan con queso", 0.8)]
    assert 1.2 < len(slow) / len(plain) < 1.3
