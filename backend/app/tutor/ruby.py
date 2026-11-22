"""Reading annotations for Japanese text (furigana + romaji), computed server-side
so the frontend can render <ruby> without shipping a dictionary to the browser.

Readings come from MeCab (fugashi + UniDic), which reads words in context:
a context-free dictionary would render 今日は as the greeting こんにちは, and a
wrong reading teaches a wrong word. Furigana covers only the kanji (okurigana
stays bare), and particles are romanized as spoken (は -> wa, を -> o, へ -> e).
"""

import re
from functools import lru_cache

_KANJI_RE = re.compile(r"[一-鿿々〆ヶ]")
_KANA_RE = re.compile(r"^[ぁ-ゖァ-ヺー]+$")

# Known UniDic picks that are rarer than everyday usage.
_READING_OVERRIDES = {"日本": "にほん"}
# 何 is なに before these particles, なん elsewhere (何で, 何の, 何時...).
_NANI_BEFORE = {"を", "が", "も", "か", "に"}

_PUNCT = {"。": ".", "、": ",", "！": "!", "？": "?", "「": '"', "」": '"'}


def _to_hiragana(kana: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in kana)


@lru_cache(maxsize=1)
def _tagger():
    from fugashi import Tagger

    return Tagger()


@lru_cache(maxsize=1)
def _kakasi():
    import pykakasi

    return pykakasi.kakasi()


def _romaji(hira: str) -> str:
    return "".join(item["hepburn"] for item in _kakasi().convert(hira))


def split_okurigana(surface: str, reading: str) -> list[tuple[str, str | None]]:
    """頑張っ/がんばっ -> [("頑張", "がんば"), ("っ", None)]; お茶/おちゃ ->
    [("お", None), ("茶", "ちゃ")]. Only the kanji core carries furigana."""
    head = 0
    while (
        head < len(surface)
        and head < len(reading)
        and not _KANJI_RE.match(surface[head])
        and surface[head] == reading[head]
    ):
        head += 1
    tail = 0
    while (
        tail < len(surface) - head
        and tail < len(reading) - head
        and not _KANJI_RE.match(surface[-1 - tail])
        and surface[-1 - tail] == reading[-1 - tail]
    ):
        tail += 1
    core_end = len(surface) - tail
    core, core_reading = surface[head:core_end], reading[head : len(reading) - tail]
    parts: list[tuple[str, str | None]] = []
    if head:
        parts.append((surface[:head], None))
    parts.append((core, core_reading or None))
    if tail:
        parts.append((surface[core_end:], None))
    return parts


def _feature(word, name: str) -> str | None:
    value = getattr(word.feature, name, None)
    return value if value and value != "*" else None


def annotate(text: str, lang_code: str) -> list[dict] | None:
    """Returns [{"t": segment, "furi": hiragana|None, "roma": hepburn|None}, ...]
    for Japanese, or None for languages that need no reading help. Joining the
    "t" fields always reproduces the input exactly."""
    if lang_code != "ja" or not text:
        return None
    try:
        words = list(_tagger()(text))
    except Exception:
        return None

    # Pass 1: tokens -> segment groups, each with the kana used for romaji.
    groups: list[tuple[list[dict], str | None]] = []
    consumed = 0
    for i, word in enumerate(words):
        surface = word.surface
        # MeCab drops whitespace between tokens; keep it so text round-trips.
        start = text.find(surface, consumed)
        if start > consumed:
            groups.append(([{"t": text[consumed:start], "furi": None, "roma": None}], None))
        consumed = (start if start >= 0 else consumed) + len(surface)

        kana = _feature(word, "kana")
        if surface in _PUNCT:
            groups.append(([{"t": surface, "furi": None, "roma": _PUNCT[surface]}], None))
            continue
        if kana is None:
            groups.append(([{"t": surface, "furi": None, "roma": None}], None))
            continue

        reading = _READING_OVERRIDES.get(surface, _to_hiragana(kana))
        if surface == "何":
            nxt = words[i + 1].surface if i + 1 < len(words) else ""
            reading = "なに" if nxt in _NANI_BEFORE else "なん"

        # Particles and set greetings are romanized as spoken: は->wa, こんにちは->konnichiwa.
        as_spoken = _feature(word, "pos1") in ("助詞", "感動詞")
        spoken = _to_hiragana(_feature(word, "pron") or kana) if as_spoken else reading

        if _KANJI_RE.search(surface):
            parts = split_okurigana(surface, reading)
        else:
            parts = [(surface, None)]
        groups.append(([{"t": t, "furi": f, "roma": None} for t, f in parts], spoken))

    if consumed < len(text):
        groups.append(([{"t": text[consumed:], "furi": None, "roma": None}], None))

    # Pass 2: romaji. A token-final っ doubles the next consonant (頑張っ+て ->
    # ganbatte), so it is romanized together with the following token.
    i = 0
    while i < len(groups):
        segs, spoken = groups[i]
        if spoken:
            if spoken.endswith("っ") and i + 1 < len(groups) and groups[i + 1][1]:
                segs[0]["roma"] = _romaji(spoken + groups[i + 1][1])
                i += 2
                continue
            segs[0]["roma"] = _romaji(spoken)
        i += 1

    return [seg for segs, _ in groups for seg in segs]
