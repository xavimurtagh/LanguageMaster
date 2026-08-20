"""Reading annotations for Japanese text (furigana + romaji), computed server-side
so the frontend can render <ruby> without shipping a dictionary to the browser."""

import re
from functools import lru_cache

_KANJI_RE = re.compile(r"[一-鿿々]")


@lru_cache(maxsize=1)
def _kakasi():
    import pykakasi

    return pykakasi.kakasi()


def annotate(text: str, lang_code: str) -> list[dict] | None:
    """Returns [{"t": segment, "furi": hiragana|None, "roma": hepburn|None}, ...]
    for Japanese, or None for languages that need no reading help."""
    if lang_code != "ja" or not text:
        return None
    try:
        items = _kakasi().convert(text)
    except Exception:
        return None
    segments = []
    for item in items:
        orig = item.get("orig", "")
        if not orig:
            continue
        has_kanji = bool(_KANJI_RE.search(orig))
        segments.append(
            {
                "t": orig,
                "furi": item.get("hira") if has_kanji else None,
                "roma": item.get("hepburn") or None,
            }
        )
    return segments
