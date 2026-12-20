"""Course content: units authored as TOML files in content/<lang>/, validated on load.

Content is written once and reviewed - not generated per learner - so the free
course costs nothing to run beyond serving files and cached audio.
"""

import tomllib
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, field_validator

CONTENT_DIR = Path(__file__).parent / "content"


class Word(BaseModel):
    term: str
    meaning: str
    example: str
    example_en: str
    reading: str | None = None  # Japanese words with kanji: the hiragana reading


class Kanji(BaseModel):
    """A kanji introduced by a unit. From then on it may appear in any text,
    always shown with furigana."""

    char: str = Field(min_length=1, max_length=1)
    meaning: str
    readings: str  # e.g. "にち・に (on) / ひ・び (kun)"
    words: list[str] = Field(min_length=1)  # words from the course that use it, "日本 (にほん)"


class Cloze(BaseModel):
    sentence: str  # with ___ for the gap
    options: list[str] = Field(min_length=2)
    answer: int
    en: str
    explain: str = ""

    @field_validator("answer")
    @classmethod
    def _in_range(cls, v: int, info) -> int:
        if not 0 <= v < len(info.data.get("options", [])):
            raise ValueError("answer index out of range")
        return v


class Grammar(BaseModel):
    title: str
    explanation: str
    examples: list[tuple[str, str]] = Field(default_factory=list)
    practice: list[Cloze] = Field(default_factory=list)


class Phrase(BaseModel):
    text: str
    en: str
    tokens: list[str] | None = None  # tiles; default: words split on spaces
    accept: list[str] = Field(default_factory=list)  # other correct translations


class Line(BaseModel):
    speaker: str
    text: str
    en: str


class Unit(BaseModel):
    id: str
    order: int
    level: str
    title: str
    title_en: str
    can_do: str
    after_kana: str | None = None  # Japanese: the kana set this unit needs
    kanji: list[Kanji] = Field(default_factory=list)  # Japanese: kanji this unit introduces
    words: list[Word] = Field(min_length=1)
    grammar: list[Grammar] = Field(default_factory=list)
    phrases: list[Phrase] = Field(default_factory=list)
    dialogue: list[Line] = Field(default_factory=list)

    @property
    def lang(self) -> str:
        return self.id.split("-")[0]


class KanaWord(BaseModel):
    word: str
    meaning: str


class KanaSetContent(BaseModel):
    intro: str
    words: list[KanaWord] = Field(default_factory=list)


@lru_cache(maxsize=None)
def units(lang: str) -> tuple[Unit, ...]:
    folder = CONTENT_DIR / lang
    out = []
    for path in sorted(folder.glob("[0-9]*.toml")):
        with open(path, "rb") as f:
            out.append(Unit.model_validate(tomllib.load(f)))
    out.sort(key=lambda u: u.order)
    return tuple(out)


def unit(unit_id: str) -> Unit | None:
    lang = unit_id.split("-")[0]
    if not (CONTENT_DIR / lang).is_dir():
        return None
    return next((u for u in units(lang) if u.id == unit_id), None)


@lru_cache(maxsize=1)
def kana_content() -> tuple[dict[str, str], dict[str, KanaSetContent]]:
    with open(CONTENT_DIR / "ja" / "kana.toml", "rb") as f:
        data = tomllib.load(f)
    sets = {k: KanaSetContent.model_validate(v) for k, v in data["sets"].items()}
    return data["mnemonics"], sets


def phrase_tokens(phrase: Phrase) -> list[str]:
    if phrase.tokens:
        return phrase.tokens
    return [t.strip("¿?¡!.,;:") for t in phrase.text.split() if t.strip("¿?¡!.,;:")]
