"""Pictures and sounds from a learner's own Anki decks: private files, one folder each.

Files are named after their content and get their type from it too, never from the deck,
so nothing a browser would run (HTML, SVG) can be stored or served."""

import hashlib
import re
import shutil
from pathlib import Path

from app.config import settings

TYPES = {
    "jpg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp", "avif": "image/avif",
    "mp3": "audio/mpeg", "ogg": "audio/ogg", "wav": "audio/wav", "m4a": "audio/mp4", "flac": "audio/flac",
}
_NAME = re.compile(r"[0-9a-f]{40}\.([a-z0-9]{3,4})")


def _kind(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if data[:4] == b"RIFF":
        return {b"WEBP": "webp", b"WAVE": "wav"}.get(data[8:12])
    if data[4:8] == b"ftyp":
        return {b"avif": "avif", b"M4A ": "m4a"}.get(data[8:12])
    if data.startswith(b"OggS"):
        return "ogg"
    if data.startswith(b"fLaC"):
        return "flac"
    if data.startswith(b"ID3") or (len(data) > 2 and data[0] == 0xFF and data[1] in (0xFB, 0xFA, 0xF3, 0xF2)):
        return "mp3"
    return None


def folder(user: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", user):
        raise ValueError("user id")
    return Path(settings.media_dir) / user


def used(user: str) -> int:
    """Bytes a learner's files take up."""
    d = folder(user)
    return sum(f.stat().st_size for f in d.iterdir()) if d.is_dir() else 0


def save(user: str, data: bytes, sort: str) -> str | None:
    """Keep a file; returns its name, or None if it isn't a `sort` ("image" or "audio") we can show."""
    kind = _kind(data)
    if kind is None or not TYPES[kind].startswith(sort):
        return None
    name = f"{hashlib.sha256(data).hexdigest()[:40]}.{kind}"
    path = folder(user) / name
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return name


def find(user: str, name: str) -> tuple[Path, str] | None:
    """A learner's file and its type, by the name `save` gave it."""
    m = _NAME.fullmatch(name)
    if m is None or m[1] not in TYPES:
        return None
    path = folder(user) / name
    return (path, TYPES[m[1]]) if path.is_file() else None


def remove(user: str, names: set[str]) -> None:
    for name in names:
        if found := find(user, name):
            found[0].unlink(missing_ok=True)


def remove_all(user: str) -> None:
    shutil.rmtree(folder(user), ignore_errors=True)
