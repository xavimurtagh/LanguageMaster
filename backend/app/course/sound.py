"""The course's sound: every line made once and kept, and for Listen whole talks as one file.

A round of Listen has to be a single file. A phone with its screen off goes on playing what it
plays, but iPhones don't let a page start the next file (WebKit bugs 261554 and 267606). So each
talk is made and kept on its own, shared by all learners, and the ones a learner hears are joined
when asked for."""

import asyncio
import hashlib
import io
import json
import math
import os
import re
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path

from fastapi import Request, Response

from app.config import settings
from app.languages import LanguageConfig
from app.providers.recorded import VARIANT, mark

_locks: dict[str, asyncio.Lock] = {}
_latest: dict[Path, bytes] = {}
_VOICE_VERSION = 8  # goes up when the same text is said better, so old audio isn't served
_TRACK_VERSION = 1  # the same for how lines become a talk

NATURAL = 1.0
# In seconds. The two soft notes say "something new begins" to someone who isn't looking, and wake
# up wireless headphones, which swallow the start of a sound.
CUE, BEFORE, BETWEEN, AFTER = 0.5, 0.55, 0.55, 1.1
_LOUD = 0.14  # every voice as loud as the next, for a bus: root mean square, of 1
_KNEE = 0.8  # louder peaks than this are rounded off, not cut
_BITS = 48_000  # MP3, a second: speech needs no more, and four minutes come to 1.4 MB


def in_parts(request: Request, body: bytes, kind: str, headers: dict[str, str]) -> Response:
    """Sound that can be asked for in parts: iPhones do, and may play nothing if they get it whole."""
    headers = {"Accept-Ranges": "bytes", **headers}
    m = re.fullmatch(r"bytes=([0-9]{0,15})-([0-9]{0,15})", request.headers.get("range", ""))
    if not m or m[0] == "bytes=-":
        return Response(body, media_type=kind, headers=headers)
    first = int(m[1]) if m[1] else max(0, len(body) - int(m[2]))
    last = min(int(m[2]), len(body) - 1) if m[1] and m[2] else len(body) - 1
    if first > last:
        return Response(status_code=416, headers={"Content-Range": f"bytes */{len(body)}"})
    return Response(body[first:last + 1], 206, media_type=kind,
                    headers={**headers, "Content-Range": f"bytes {first}-{last}/{len(body)}"})


# -- one line ----------------------------------------------------------------------


def stands_in(tts, cfg: LanguageConfig) -> bool:
    """Is another voice speaking, because the right one isn't there?"""
    return getattr(tts, "stands_in", lambda _cfg: False)(cfg)


def cache_path(cfg: LanguageConfig, text: str, speed: float) -> Path:
    recorded = mark(settings.recorded_voices_path) if cfg.variant == VARIANT else ""
    key = hashlib.sha256(f"{_VOICE_VERSION}|{settings.providers}|{cfg.tts_lang}|{cfg.tts_voice}|{cfg.pitch}|{speed}|{text}{recorded}".encode()).hexdigest()
    return Path(settings.audio_cache_dir) / cfg.code / f"{key[:2]}" / f"{key}.wav"


def _keep(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


async def passing(tts, cfg: LanguageConfig, text: str, speed: float) -> bytes:
    """A line that isn't kept on disk. The latest stay in memory: whoever asks for a sound in parts
    needs parts of the same one, and a voice says nothing twice in quite the same way."""
    path = cache_path(cfg, text, speed)
    if path not in _latest:
        _latest[path] = await tts.synthesize(text, cfg, speed)
    while len(_latest) > 50:
        del _latest[next(iter(_latest))]
    return _latest[path]


async def line(tts, cfg: LanguageConfig, text: str, speed: float) -> bytes:
    """A line of the course, made once and then read from disk."""
    if stands_in(tts, cfg):  # not kept: it would go on sounding wrong after the right voice arrives
        return await passing(tts, cfg, text, speed)
    path = cache_path(cfg, text, speed)
    if not path.is_file():
        async with _locks.setdefault(str(path), asyncio.Lock()):  # two learners at once: made once
            if not path.is_file():
                _keep(path, await tts.synthesize(text, cfg, speed))
        _locks.pop(str(path), None)
    return path.read_bytes()


async def small(tts, cfg: LanguageConfig, text: str, speed: float) -> tuple[bytes, str]:
    """A line to be kept on a phone, and its type: an MP3 is an eighth of the size."""
    wav = await line(tts, cfg, text, speed)
    if not _mp3_there():
        return wav, "audio/wav"
    if stands_in(tts, cfg):
        return await asyncio.to_thread(lambda: _mp3(*_samples(wav)[::-1])), "audio/mpeg"
    path = cache_path(cfg, text, speed).with_suffix(".mp3")
    async with _locks.setdefault(str(path), asyncio.Lock()):
        if not path.is_file():
            await asyncio.to_thread(lambda: _keep(path, _mp3(*_samples(wav)[::-1])))
    _locks.pop(str(path), None)
    return path.read_bytes(), "audio/mpeg"


# -- a whole talk --------------------------------------------------------------------


@dataclass(frozen=True)
class Track:
    path: Path
    seconds: float
    starts: tuple[float, ...]  # when each line begins

    @property
    def key(self) -> str:
        return self.path.stem


def _mp3_there() -> bool:
    try:
        import av  # noqa: F401  comes with the voices ([speech] extra)
    except ImportError:
        return False
    return True


def _samples(wav: bytes) -> tuple[int, array]:
    with wave.open(io.BytesIO(wav)) as w:
        return w.getframerate(), array("h", w.readframes(w.getnframes()))


def _wav(samples: array, rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buf.getvalue()


def _mp3(samples: array, rate: int) -> bytes:
    """Bare frames, all the same size and without a header of their own: files made like this can
    be put one after the other, and a player finds any moment in them."""
    import av

    buf = io.BytesIO()
    with av.open(buf, "w", format="mp3", options={"write_xing": "0", "id3v2_version": "0"}) as out:
        stream = out.add_stream("libmp3lame", rate=rate)
        stream.bit_rate, stream.layout, stream.format = _BITS, "mono", "s16p"
        frame = av.AudioFrame(format="s16", layout="mono", samples=len(samples))
        frame.sample_rate = rate
        frame.planes[0].update(samples.tobytes())
        for part in av.AudioResampler(format="s16p", layout="mono", rate=rate).resample(frame):
            out.mux(stream.encode(part))
        out.mux(stream.encode(None))
    return buf.getvalue()


def _even(samples: array) -> array:
    """The line at the loudness all lines have."""
    top = max((abs(s) for s in samples), default=0)
    speech = [s for s in samples if abs(s) > 0.02 * top]
    if not speech:
        return samples
    gain = _LOUD / math.sqrt(sum(s * s for s in speech) / len(speech))  # from here on, 1 is the loudest there is

    def soft(x: float) -> float:
        over = abs(x) - _KNEE
        return x if over <= 0 else math.copysign(_KNEE + (1 - _KNEE) * math.tanh(over / (1 - _KNEE)), x)

    return array("h", (int(32767 * soft(s * gain)) for s in samples))


def _cue(rate: int) -> array:
    """Two soft notes, the second one higher."""
    def at(t: float) -> float:
        notes = ((0.0, 392.0), (0.16, 523.25))
        return sum(0.09 * min(1.0, (t - t0) / 0.012) * math.exp(-9 * (t - t0)) * math.sin(2 * math.pi * hz * (t - t0))
                   for t0, hz in notes if t >= t0)

    return array("h", (int(32767 * at(i / rate)) for i in range(int(CUE * rate))))


def lay_out(wavs: list[bytes]) -> tuple[array, int, list[float]]:
    """The lines of a talk as one sound: its samples, their rate, and when each line begins."""
    lines = [_samples(w) for w in wavs]
    rate = lines[0][0]
    if any(r != rate for r, _ in lines):
        raise ValueError("The lines of a talk need one sampling rate.")

    def silence(seconds: float) -> array:
        return array("h", bytes(2 * int(seconds * rate)))

    out, starts = _cue(rate) + silence(BEFORE), []
    for i, (_, samples) in enumerate(lines):
        if i:
            out += silence(BETWEEN)
        starts.append(round(len(out) / rate, 3))
        out += _even(samples)
    return out + silence(AFTER), rate, starts


def _track_path(tts, lines: list[tuple[LanguageConfig, str]], mp3: bool) -> Path:
    # Made of the names of its lines, so whatever changes how they sound changes this too.
    made_of = "|".join(cache_path(cfg, text, NATURAL).stem + "?" * stands_in(tts, cfg) for cfg, text in lines)
    key = hashlib.sha256(f"{_TRACK_VERSION}|{made_of}".encode()).hexdigest()[:32]
    return Path(settings.audio_cache_dir) / lines[0][0].code / "listen" / f"{key}.{'mp3' if mp3 else 'wav'}"


def made(tts, lines: list[tuple[LanguageConfig, str]]) -> Track | None:
    """The talk's file, if there is one already."""
    path = _track_path(tts, lines, _mp3_there())
    try:
        about = json.loads(path.with_suffix(".json").read_text())
    except FileNotFoundError:
        return None
    return Track(path, about["seconds"], tuple(about["starts"])) if path.is_file() else None


async def track(tts, lines: list[tuple[LanguageConfig, str]]) -> Track:
    """The lines (each with the voice that says it) at natural speed as one file. The first time
    takes about as long as listening to half of it; from then on nothing."""
    found = made(tts, lines)
    if found:
        return found
    mp3 = _mp3_there()
    path = _track_path(tts, lines, mp3)
    async with _locks.setdefault(str(path), asyncio.Lock()):
        if not made(tts, lines):
            wavs = [await line(tts, cfg, text, NATURAL) for cfg, text in lines]

            def make() -> None:
                samples, rate, starts = lay_out(wavs)
                data = _mp3(samples, rate) if mp3 else _wav(samples, rate)
                seconds = len(data) * 8 / _BITS if mp3 else len(samples) / rate
                _keep(path, data)
                _keep(path.with_suffix(".json"), json.dumps({"seconds": round(seconds, 3), "starts": starts}).encode())

            await asyncio.to_thread(make)
    _locks.pop(str(path), None)
    return made(tts, lines)


def join(tracks: list[Track]) -> tuple[bytes, str]:
    """Several talks as one file, and its type."""
    if tracks[0].path.suffix == ".mp3":
        return b"".join(t.path.read_bytes() for t in tracks), "audio/mpeg"
    parts = [_samples(t.path.read_bytes()) for t in tracks]
    whole = array("h")
    for _, samples in parts:
        whole += samples
    return _wav(whole, parts[0][0]), "audio/wav"
