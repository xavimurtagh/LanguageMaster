"""Lines said ahead of time are played instead of the voices that speak on the spot."""

import asyncio
import io
import json
import os
import wave
import zipfile
from array import array

import pytest

pytest.importorskip("av")

from app.config import settings  # noqa: E402
from app.course import sound  # noqa: E402
from app.languages import language_config  # noqa: E402
from app.providers.recorded import RecordedVoices  # noqa: E402
from tests.test_tts_short import voice  # noqa: E402

RATE = 24000


def pack(path, seconds: float = 1.0) -> str:
    line = array("h", (8000 if i // 50 % 2 else -8000 for i in range(int(seconds * RATE))))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("f/1.mp3", sound._mp3(line, RATE))
        z.writestr("index.json", json.dumps({"lines": {"f": {"Quiero pan.": "f/1.mp3"}, "m": {}}}))
    return str(path)


def length(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav)) as w:
        assert w.getframerate() == RATE  # the lines of a talk are joined, so all need the same
        return w.getnframes() / RATE


@pytest.fixture
def tts(tmp_path):
    t = voice(0.3)
    t._spain, t._recorded = None, RecordedVoices(pack(tmp_path / "v.zip"))
    return t


def test_a_recorded_line_keeps_the_pace_that_was_asked_for(tts):
    def say(speed, cast=None):
        return length(asyncio.run(tts.synthesize("Quiero pan.", language_config("es", "es-419", cast), speed)))

    plain = say(1.0)
    assert 0.95 < plain < 1.15
    assert say(0.8) == pytest.approx(plain / 0.8, rel=0.05)
    assert say(1.0, "f2") == pytest.approx(plain, rel=0.05)  # deeper, not slower
    assert say(0.8, "f3") == pytest.approx(plain / 0.8, rel=0.05)
    assert tts._kokoro.said == []


def test_everything_else_is_said_on_the_spot(tts):
    for text, variant, cast in (("Quiero té.", "es-419", None), ("Quiero pan.", "es-ES", None), ("Quiero pan.", "es-419", "m")):
        asyncio.run(tts.synthesize(text, language_config("es", variant, cast), 1.0))
    assert len(tts._kokoro.said) == 3


def test_sound_kept_from_before_the_recordings_is_not_used(tmp_path, monkeypatch):
    path = tmp_path / "v.zip"
    monkeypatch.setattr(settings, "recorded_voices_path", str(path))
    here, spain = language_config("es", "es-419"), language_config("es", "es-ES")
    before = [sound.cache_path(c, "Quiero pan.", 0.8) for c in (here, spain)]
    pack(path)
    after = [sound.cache_path(c, "Quiero pan.", 0.8) for c in (here, spain)]
    assert after[0] != before[0] and after[1] == before[1]
    os.utime(path, ns=(1, 1))
    assert sound.cache_path(here, "Quiero pan.", 0.8) != after[0]
