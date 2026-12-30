"""Reads Anki decks (.apkg), as today's Anki and older ones export them.

An .apkg is a zip: a SQLite collection, a list of the media names, and the media itself
under plain numbers. The current format compresses each part with Zstandard. The file comes
from a stranger, so every size is capped, nothing is unpacked under a name it chooses, and
what comes out is plain text.
"""

import json
import lzma
import math
import re
import sqlite3
import tempfile
import time
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import IO
from urllib.parse import unquote

try:
    from compression import zstd  # Python 3.14
except ImportError:
    from backports import zstd

MAX_COLLECTION = 300_000_000  # bytes, unpacked
MAX_NAMES = 20_000_000
MAX_MEDIA = 5_000_000  # one picture or sound
MAX_FILES = 200_000
MAX_LISTING = 40_000_000  # bytes of the zip's own list of files
MAX_VALUE = 20_000_000  # bytes of one value in the collection
MAX_NOTES = 20_000
QUERY_SECONDS = 20


class NotADeck(ValueError):
    """The message is for the learner."""


NOT_ANKI = "This isn't an Anki deck. In Anki, export it as an “Anki Deck Package (.apkg)”."
BROKEN = "This file can't be read. Try exporting the deck from Anki again."


@dataclass(frozen=True)
class Progress:
    """Where Anki had got to with a card."""

    interval: int  # days
    due: datetime
    ease: int  # 2500 is Anki's normal
    stability: float | None = None  # when Anki itself used FSRS
    difficulty: float | None = None


@dataclass(frozen=True)
class Note:
    kind: str
    fields: tuple[str, ...]  # as Anki has them: HTML
    progress: Progress | None


@dataclass
class Kind:
    """A note type: the same fields on every card."""

    id: str
    name: str
    fields: list[str]
    notes: list[Note] = field(default_factory=list)


def _read_capped(src: IO[bytes], cap: int) -> bytes:
    data = src.read(cap + 1)
    if len(data) > cap:
        raise NotADeck("A part of this deck is too big to import.")
    return data


def _media_names(data: bytes) -> list[str]:
    """The current format's list: protobuf `repeated MediaEntry { string name = 1; ... } = 1`."""

    def varint(b: bytes, i: int) -> tuple[int, int]:
        n = shift = 0
        while True:
            n |= (b[i] & 0x7F) << shift
            i, shift = i + 1, shift + 7
            if b[i - 1] < 0x80:
                return n, i
            if shift > 63:
                raise ValueError("varint")

    def parts(b: bytes) -> Iterator[tuple[int, bytes]]:
        i = 0
        while i < len(b):
            key, i = varint(b, i)
            if key & 7 == 0:
                _, i = varint(b, i)
            elif key & 7 == 2:
                n, i = varint(b, i)
                if i + n > len(b):
                    raise ValueError("length")
                yield key >> 3, b[i : i + n]
                i += n
            else:
                raise ValueError("wire type")

    return [next((v.decode() for k, v in parts(entry) if k == 1), "") for n, entry in parts(data) if n == 1]


# What a damaged or hostile file can raise on its way through zip, Zstandard, SQLite and JSON.
_UNREADABLE = (
    zipfile.BadZipFile, zlib.error, lzma.LZMAError, zstd.ZstdError, sqlite3.Error, OSError, EOFError, ValueError,
    KeyError, IndexError, TypeError, AttributeError, NotImplementedError, RuntimeError, OverflowError,
)


class Deck:
    """An open .apkg. Use `open_deck`."""

    def __init__(self, archive: zipfile.ZipFile, folder: Path) -> None:
        self._zip = archive
        self._entries = {i.filename: i for i in archive.infolist()}
        if len(self._entries) > MAX_FILES:
            raise NotADeck("This deck has too many files to import.")
        # Newest first: next to a new collection, Anki leaves an old one that only says "please update".
        name = next((n for n in ("collection.anki21b", "collection.anki21", "collection.anki2") if n in self._entries), None)
        if name is None:
            raise NotADeck(NOT_ANKI)
        self._packed = name.endswith("b")
        self._media = self._read_media_names()
        path = folder / "collection.db"
        self._unpack(name, path)
        self.kinds = self._read_collection(path)

    # -- parts of the zip ----------------------------------------------------------

    @contextmanager
    def _open(self, name: str):
        with self._zip.open(self._entries[name]) as raw:
            if self._packed:
                with zstd.ZstdFile(raw) as f:
                    yield f
            else:
                yield raw

    def _unpack(self, name: str, path: Path) -> None:
        left = MAX_COLLECTION
        with self._open(name) as src, path.open("wb") as out:
            while chunk := src.read(1 << 20):
                left -= len(chunk)
                if left < 0:
                    raise NotADeck("This deck is too big to import. Export it from Anki in smaller parts.")
                out.write(chunk)

    def _read_media_names(self) -> dict[str, str]:
        """The name a card uses for a file -> its name in the zip."""
        if "media" not in self._entries:
            return {}
        with self._open("media") as f:
            data = _read_capped(f, MAX_NAMES)
        if self._packed:
            return {name: str(i) for i, name in enumerate(_media_names(data)) if name}
        listed = json.loads(data or b"{}")
        return {str(name): str(number) for number, name in listed.items()}

    def media(self, name: str) -> bytes | None:
        """A picture or sound by the name its card uses; None if it isn't there or is too big."""
        number = self._media.get(name) or self._media.get(unquote(name))
        if number is None or number not in self._entries:
            return None
        try:
            with self._open(number) as f:
                return _read_capped(f, MAX_MEDIA)
        except (NotADeck, *_UNREADABLE):
            return None  # one broken picture shouldn't stop the deck

    # -- the collection ------------------------------------------------------------

    def _read_collection(self, path: Path) -> list[Kind]:
        db = sqlite3.connect(f"{path.as_uri()}?mode=ro&immutable=1", uri=True)
        try:
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE)
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.create_collation("unicase", lambda a, b: (a.casefold() > b.casefold()) - (a.casefold() < b.casefold()))
            stop = time.monotonic() + QUERY_SECONDS
            db.set_progress_handler(lambda: time.monotonic() > stop, 100_000)
            db.text_factory = lambda b: b.decode("utf-8", "replace")
            tables = {n for (n,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"notes", "cards", "col"} <= tables:  # a view with that name could be anything
                raise NotADeck(BROKEN)
            kinds = self._read_kinds(db, "notetypes" in tables)
            self._read_notes(db, kinds)
        finally:
            db.close()
        return sorted((k for k in kinds.values() if k.notes), key=lambda k: -len(k.notes))

    def _read_kinds(self, db: sqlite3.Connection, own_table: bool) -> dict[str, Kind]:
        if own_table:
            kinds = {str(i): Kind(str(i), n, []) for i, n in db.execute("SELECT id, name FROM notetypes LIMIT 10000")}
            rows = db.execute("SELECT ntid, ord, name FROM fields LIMIT 100000").fetchall()
            for ntid, _ord, name in sorted(rows, key=lambda r: (r[0], r[1])):
                if str(ntid) in kinds:
                    kinds[str(ntid)].fields.append(name)
            return kinds
        models = json.loads(db.execute("SELECT models FROM col").fetchone()[0])
        return {
            str(i): Kind(str(i), str(m["name"]), [str(f["name"]) for f in sorted(m["flds"], key=lambda f: f["ord"])])
            for i, m in models.items()
        }

    def _read_notes(self, db: sqlite3.Connection, kinds: dict[str, Kind]) -> None:
        count = db.execute("SELECT count(*) FROM notes").fetchone()[0]
        if count > MAX_NOTES:
            raise NotADeck(f"This deck has {count:,} notes; {MAX_NOTES:,} is the most at once. Export it in smaller parts.")
        created = db.execute("SELECT crt FROM col").fetchone()[0]
        start = datetime.fromtimestamp(int(created), timezone.utc)
        # A note can have several cards (word to meaning and back); the first one speaks for it.
        cards: dict[int, tuple] = {}
        for nid, *card in db.execute(
            "SELECT nid, type, queue, due, ivl, factor, odue, odid, data FROM cards"
            " WHERE nid IN (SELECT id FROM notes) ORDER BY nid, ord"
        ):
            cards.setdefault(nid, tuple(card))
        rows = []
        for nid, mid, text in db.execute("SELECT id, mid, flds FROM notes"):
            kind = kinds.get(str(mid))
            if kind is None or nid not in cards:
                continue
            ctype, queue, due, *_ = cards[nid]
            progress = self._progress(cards[nid], start)
            fields = (text.split("\x1f") + [""] * len(kind.fields))[: len(kind.fields)]
            # New cards keep the order Anki would have shown them in.
            rows.append((due if ctype == 0 and queue != -1 else 0, nid, Note(kind.id, tuple(fields), progress)))
        for _due, _nid, note in sorted(rows, key=lambda r: r[:2]):
            kinds[note.kind].notes.append(note)

    @staticmethod
    def _progress(card: tuple, start: datetime) -> Progress | None:
        ctype, queue, due, ivl, factor, odue, odid, data = card
        # Only cards in long-term review have a schedule worth keeping; suspended ones start again.
        if ctype != 2 or queue == -1 or ivl < 1:
            return None
        if odid:  # borrowed by a filtered deck: its own date is kept aside
            due = odue
        try:
            days = min(int(ivl), 36500)
            when = start + timedelta(days=int(due))
            when - timedelta(days=days)  # the last review has to be a date too
            memory = json.loads(data) if data and data.startswith("{") else {}
            s, d = (float(memory.get(k) or 0) for k in "sd")
            return Progress(
                days, when, int(factor) or 2500,
                s if math.isfinite(s) and s > 0 else None, d if math.isfinite(d) and d > 0 else None,
            )
        except (OverflowError, ValueError, TypeError, AttributeError):
            return None


@contextmanager
def open_deck(path: Path) -> Iterator[Deck]:
    try:
        # Python reads the whole list of files into memory, so look at its size before.
        with path.open("rb") as f:
            end = zipfile._EndRecData(f)
        if end and end[zipfile._ECD_SIZE] > MAX_LISTING:
            raise NotADeck("This deck has too many files to import.")
        archive = zipfile.ZipFile(path)
    except NotADeck:
        raise
    except _UNREADABLE as e:
        raise NotADeck(NOT_ANKI) from e
    with archive, tempfile.TemporaryDirectory(prefix="deck-") as folder:
        try:
            deck = Deck(archive, Path(folder))
        except NotADeck:
            raise
        except _UNREADABLE as e:
            raise NotADeck(BROKEN) from e
        yield deck


# -- from a field to plain text ---------------------------------------------------------

_SOUND = re.compile(r"\[sound:([^\]]+)\]")
_SPOKEN = re.compile(r"\[anki:tts[^\]]*\]|\[/anki:tts\]")
# Every repeat is bounded, so a field built to be slow isn't.
_CLOZE = re.compile(r"\{\{c\d{1,3}::(.{0,500}?)(?:::[^{}:]{0,100})?\}\}", re.S)
_KANA = "\u3040-\u30ffー"
# Anki's furigana: " 食[た]べる". A space ends the word before it.
_FURIGANA = re.compile(rf" ?([^ \[\]\n]{{1,40}})\[([{_KANA}]{{1,40}})[^\]]{{0,40}}\]")
_BREAKS = frozenset(("br", "div", "p", "li", "tr", "hr", "h1", "h2", "h3"))


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.pictures: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("style", "script"):
            self._skip += 1
        elif tag in _BREAKS:
            self.out.append("\n")
        elif tag == "img":
            src = dict(attrs).get("src")
            if src:
                self.pictures.append(src)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in ("style", "script"):
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("style", "script"):
            self._skip = max(0, self._skip - 1)
        elif tag in _BREAKS:
            self.out.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.out.append(data)


@dataclass(frozen=True)
class Clean:
    text: str
    reading: str  # the text in kana, when the field has furigana


_MARKUP = re.compile(r"[<&\[{]")
MAX_FIELD = 5000  # characters; far more than a card can show


def files(html: str) -> tuple[list[str], list[str]]:
    """The names of a field's pictures and sounds, without reading its text."""
    html = html[:MAX_FIELD]
    pictures: list[str] = []
    if "<img" in html.lower():
        parser = _Text()
        parser.feed(html)
        parser.close()
        pictures = parser.pictures
    return pictures, _SOUND.findall(html)


def clean(html: str) -> Clean:
    html = html[:MAX_FIELD]
    if not _MARKUP.search(html):
        return Clean(" ".join(html.split()), "")
    html = _SPOKEN.sub("", _SOUND.sub(" ", html))
    for _ in range(3):  # a cloze can hold another
        html = _CLOZE.sub(r"\1", html)
    parser = _Text()
    parser.feed(html)
    parser.close()
    raw = "".join(parser.out).replace("\xa0", " ")

    def tidy(s: str) -> str:
        return " ".join(s.split())

    has_furigana = _FURIGANA.search(raw) is not None
    return Clean(
        tidy(_FURIGANA.sub(r"\1", raw)), tidy(_FURIGANA.sub(r"\2", raw)) if has_furigana else "")
