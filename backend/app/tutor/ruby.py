"""Reading annotations for Japanese text (furigana + romaji), computed server-side
so the frontend can render <ruby> without shipping a dictionary to the browser.

Wrong furigana teaches wrong words, and beginners can't spot the mistakes, so
readings come from layers, each fixing what the one below gets wrong:

1. Sudachi (long-unit mode) for broad, modern vocabulary: it reads compounds as
   wholes (お母さん, 日本人, 土曜日, 魚市場), where a small dictionary guesses
   per character (おははさん, にほんにん).
2. A compound lexicon for the few multi-token cases it still splits.
3. Counter phonology (ja_numbers) for numbers: no dictionary reads 三本, 一分 or
   四時 reliably, but the sound changes are a closed, rule-governed system.
4. Spoken-form romaji: particles は/へ/を -> wa/e/o, a token-final っ doubles the
   next consonant (頑張って -> ganbatte).

Furigana covers only kanji; okurigana stays bare.
"""

import re
import threading
from dataclasses import dataclass
from functools import lru_cache

from app.tutor.ja_numbers import COUNTERS, NUMERAL_RE, counted_reading, number_reading, parse_number

_KANJI_RE = re.compile(r"[一-鿿々〆ヶ]")
_KANA_RE = re.compile(r"^[ぁ-ゖァ-ヺー]+$")
_COUNTER_ALT = "|".join(re.escape(c) for c in COUNTERS)
_NUM_COUNTER_RE = re.compile(rf"(?P<num>{NUMERAL_RE.pattern}|何)(?P<counter>{_COUNTER_ALT})?")

# Multi-token compounds Sudachi splits, with their reading.
_COMPOUNDS = {
    "何曜日": "なんようび", "何泊": "なんぱく", "三泊": "さんぱく",
    "日本中": "にほんじゅう",
    "一日中": "いちにちじゅう",
    "一年中": "いちねんじゅう",
    "一晩中": "ひとばんじゅう",
    "この間": "このあいだ",
    "いつの間にか": "いつのまにか",
    "避難所": "ひなんじょ",
    "野菜不足": "やさいぶそく",
    "第一話": "だいいちわ",
    "一泊": "いっぱく",
    "搭乗口": "とうじょうぐち",
    "川沿い": "かわぞい",
    "一目惚れ": "ひとめぼれ",
    "日焼け止め": "ひやけどめ",
    **{f"{day}間": f"{said}かん" for day, said in {
        "二日": "ふつか", "三日": "みっか", "四日": "よっか", "五日": "いつか", "六日": "むいか",
        "七日": "なのか", "八日": "ようか", "九日": "ここのか", "十日": "とおか"}.items()},
}
# Single words where the dictionary's pick is rarer than everyday usage.
READING_OVERRIDES = {
    "明日": "あした", "市場": "いちば", "日本": "にほん", "私": "わたし",
    # The dictionary prefers いつ ("when"); in learner text 何時 is "what time".
    "何時": "なんじ",
    "富士山": "ふじさん",
    "表側": "おもてがわ",
    "深い": "ふかい",
    "箱": "はこ",
    "鶏肉": "とりにく",
    "数日間": "すうにちかん",
    "言う": "いう",
    "辛い": "からい", "辛く": "からく",  # spicy; つらい is mostly written in kana
}
# 何 is なに before these particles, before a verb (何してる？) and as a question (何？); なん elsewhere,
# also as an entry of its own (unit 5 teaches 何 (なん)).
_NANI_BEFORE = {"を", "が", "も", "か", "に"}
_SPOKEN_PARTICLES = {"は": "わ", "へ": "え", "を": "お"}
_PUNCT = {"。": ".", "、": ",", "！": "!", "？": "?", "「": '"', "」": '"'}

_lock = threading.Lock()  # Sudachi tokenizers are not safe to share across threads


@dataclass
class _Unit:
    surface: str
    kana: str | None  # hiragana reading, None when there is nothing to read
    pos: str  # coarse part of speech
    fixed: bool = False  # reading already final (numbers, compounds)
    proper: bool = False  # tagged as a proper noun


def _to_hiragana(kana: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in kana)


@lru_cache(maxsize=1)
def _tokenizer():
    from sudachipy import Dictionary, SplitMode

    return Dictionary(dict="core").tokenizer(mode=SplitMode.C)


@lru_cache(maxsize=1)
def _kakasi():
    import pykakasi

    return pykakasi.kakasi()


# Sounds from other languages, which the converter reads letter by letter (てぃ as "tei").
_FOREIGN = {"てぃ": "ti", "でぃ": "di", "とぅ": "tu", "どぅ": "du", "うぃ": "wi", "うぇ": "we", "うぉ": "wo",
            "ふぁ": "fa", "ふぃ": "fi", "ふぇ": "fe", "ふぉ": "fo", "しぇ": "she", "じぇ": "je", "ちぇ": "che",
            "ゔぁ": "va", "ゔぃ": "vi", "ゔぇ": "ve", "ゔぉ": "vo", "ゔ": "vu"}
_FOREIGN_RE = re.compile(f"(っ?)({'|'.join(_FOREIGN)})(ー*)")


def _romaji(hira: str) -> str:
    out, at = [], 0
    for m in _FOREIGN_RE.finditer(hira):
        roma = _FOREIGN[m.group(2)]
        out += [_plain_romaji(hira[at:m.start()]), roma[0] if m.group(1) else "", roma, roma[-1] * len(m.group(3))]
        at = m.end()
    return "".join([*out, _plain_romaji(hira[at:])])


def _plain_romaji(hira: str) -> str:
    return "".join(item["hepburn"] for item in _kakasi().convert(hira)) if hira else ""


@dataclass(frozen=True)
class Morpheme:
    surface: str
    pos: str  # top-level part of speech, e.g. 形容詞
    dictionary_form: str
    normalized: str = ""  # canonical form: すき -> 好き, のり -> 乗る
    begin: int = 0
    end: int = 0
    reading: str = ""  # hiragana


def morphemes(text: str) -> list[Morpheme]:
    """Sudachi morphemes (shared tokenizer and lock) for grammar checks."""
    if not text:
        return []
    with _lock:
        return [
            Morpheme(
                m.surface(),
                m.part_of_speech()[0],
                m.dictionary_form(),
                m.normalized_form(),
                m.begin(),
                m.end(),
                _to_hiragana(m.reading_form()) if m.reading_form() else "",
            )
            for m in _tokenizer().tokenize(text)
        ]


# Numbers written in kana (さんびゃく円, はっせん円): the dictionary chops them
# into odd pieces (さん / び / ゃ / く), so a run of number words right before
# a counter is kept as one word.
_KANA_DIGIT = "(?:いち|いっ|に|さん|よん|ご|ろく|ろっ|なな|はち|はっ|きゅう|じゅう|じゅっ)"
_KANA_BIG = "(?:ひゃく|びゃく|ぴゃく|せん|ぜん|まん)"
_KANA_NUMBER_RE = re.compile(
    rf"(?:{_KANA_DIGIT}?{_KANA_BIG})+{_KANA_DIGIT}?(?:{_KANA_DIGIT})?(?=円|えん)"
    rf"|{_KANA_DIGIT}?じゅう{_KANA_DIGIT}?(?=円|えん)"
)


# One spelling, two words: which is meant depends on what stands just before it.
# (written, after one of these, the dictionary's reading, the right one)
_BY_CONTEXT = (
    ("降", ("雨", "雪", "あめ", "ゆき"), "お", "ふ"),  # 雨が降ります, but バスを降ります
    ("描", ("絵", "え"), "えが", "か"),  # 絵を描きます
)


def _read_by_context(units: list[_Unit]) -> None:
    for i, unit in enumerate(units):
        if unit.surface == "間":  # 日本に いる 間に, "while"; 間もなく and 時間 are other words
            before = next((u for u in reversed(units[:i]) if u.surface.strip()), None)
            if before and (before.pos in ("動詞", "助動詞", "形容詞") or before.surface == "の"):
                unit.kana = "あいだ"
        for start, before, wrong, right in _BY_CONTEXT:
            near = {u.surface for u in units[max(0, i - 4):i]}
            if unit.surface.startswith(start) and (unit.kana or "").startswith(wrong) and near & set(before):
                unit.kana = right + unit.kana[len(wrong):]


def _tokenize(text: str) -> list[_Unit]:
    units = _tokenize_raw(text)
    _read_by_context(units)
    spans = [(m.start(), m.end()) for m in _KANA_NUMBER_RE.finditer(text)]
    if not spans:
        return units
    out: list[_Unit] = []
    pos = 0
    for unit in units:
        begin, pos = pos, pos + len(unit.surface)
        span = next((s for s in spans if s[0] <= begin < s[1]), None)
        if span is None:
            out.append(unit)
        elif begin == span[0]:
            word = text[span[0]:span[1]]
            out.append(_Unit(word, word, "名詞", fixed=True))
        # else: inside a span already emitted
    return out


def _tokenize_raw(text: str) -> list[_Unit]:
    with _lock:
        morphemes = [
            (m.begin(), m.end(), m.reading_form(), m.part_of_speech())
            for m in _tokenizer().tokenize(text)
        ]
    units: list[_Unit] = []
    consumed = 0
    for begin, end, reading, pos_tags in morphemes:
        if begin > consumed:  # keep anything the tokenizer skipped
            units.append(_Unit(text[consumed:begin], None, "空白"))
        pos = pos_tags[0]
        hira = _to_hiragana(reading) if reading else ""
        kana = hira if _KANA_RE.match(hira or "x") and pos not in ("空白", "補助記号") else None
        units.append(_Unit(text[begin:end], kana, pos, proper=pos_tags[1] == "固有名詞"))
        consumed = end
    if consumed < len(text):
        units.append(_Unit(text[consumed:], None, "空白"))
    return units


def _merge_compounds(units: list[_Unit]) -> list[_Unit]:
    out: list[_Unit] = []
    i = 0
    while i < len(units):
        for size in (5, 4, 3, 2):
            joined = "".join(u.surface for u in units[i : i + size])
            if len(units[i : i + size]) == size and joined in _COMPOUNDS:
                out.append(_Unit(joined, _COMPOUNDS[joined], "名詞", fixed=True))
                i += size
                break
        else:
            out.append(units[i])
            i += 1
    return out


def _merge_numbers(units: list[_Unit]) -> list[_Unit]:
    """Fold numeral (+ counter) runs into one unit with a rule-based reading.
    Handles split tokens (三 + 本), tokens the dictionary merged or misread as a
    name (三本 as ミモト, 三百 as ミツオ), and 何 + counter."""
    out: list[_Unit] = []
    i = 0
    while i < len(units):
        unit = units[i]
        m = _NUM_COUNTER_RE.fullmatch(unit.surface)
        # A single ordinary token holding number + counter is a contextual call by
        # the dictionary (十分です = じゅうぶん, "enough"): trust it. Rules apply when
        # the pair was split (十 + 分 -> じゅっぷん) or misread as a name (三本 ミモト).
        trusted_word = m is not None and m.group("counter") is not None and not unit.proper
        if trusted_word and out and out[-1].surface.endswith("時") and m.group("counter") == "分":
            trusted_word = False  # 三時十分: minutes, not じゅうぶん "enough"
        nxt = units[i + 1] if i + 1 < len(units) else None
        if (
            m is not None and m.group("counter") is None and nxt is not None
            and (m2 := _NUM_COUNTER_RE.fullmatch(nxt.surface)) and m2.group("counter")
            and m2.group("num") != "何" and unit.surface != "何"
        ):
            # 四 + 十分 (split oddly by the dictionary): one number, one counter
            units = units[:i] + [_Unit(unit.surface + nxt.surface, None, "名詞")] + units[i + 2:]
            continue
        lone_nan = m is not None and m.group("num") == "何" and m.group("counter") is None and not (
            i + 1 < len(units) and units[i + 1].surface in COUNTERS
        )
        if m is None or trusted_word or lone_nan:
            out.append(unit)
            i += 1
            continue

        surface = unit.surface
        num_text, counter = m.group("num"), m.group("counter")
        j = i + 1
        if counter is None:
            # a numeral split across tokens (rare), then an optional counter token
            while j < len(units) and NUMERAL_RE.fullmatch(units[j].surface) and num_text != "何":
                num_text += units[j].surface
                surface += units[j].surface
                j += 1
            if j < len(units) and units[j].surface in COUNTERS:
                counter = units[j].surface
                surface += counter
                j += 1

        n = None if num_text == "何" else parse_number(num_text)
        after_month = bool(out) and out[-1].surface.endswith("月")
        reading = None
        if counter is not None and (n is not None or num_text == "何"):
            reading = counted_reading(n, counter, after_month=after_month)
        if reading is None and n is not None and counter is None:
            reading = number_reading(n)
        if reading is None:  # unknown combination: leave the dictionary's units alone
            out.append(unit)
            i += 1
            continue
        out.append(_Unit(surface, reading, "名詞", fixed=True))
        i = j
    return out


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


def annotate(text: str, lang_code: str) -> list[dict] | None:
    """Returns [{"t": segment, "furi": hiragana|None, "roma": hepburn|None}, ...]
    for Japanese, or None for languages that need no reading help. Joining the
    "t" fields always reproduces the input exactly."""
    if lang_code != "ja" or not text:
        return None
    try:
        units = _merge_numbers(_merge_compounds(_tokenize(text)))
    except Exception:
        return None

    # Pass 1: units -> segment groups, each with the kana used for romaji.
    groups: list[tuple[list[dict], str | None]] = []
    for i, unit in enumerate(units):
        surface = unit.surface
        if surface in _PUNCT:
            groups.append(([{"t": surface, "furi": None, "roma": _PUNCT[surface]}], None))
            continue
        if unit.kana is None:
            groups.append(([{"t": surface, "furi": None, "roma": None}], None))
            continue

        reading = unit.kana
        if not unit.fixed:
            reading = READING_OVERRIDES.get(surface, reading)
            if surface == "何":
                nxt = next((u for u in units[i + 1:] if u.surface.strip()), None)
                asked = nxt is not None and nxt.pos in ("動詞", "補助記号")
                reading = "なに" if asked or (nxt and nxt.surface in _NANI_BEFORE) else "なん"

        spoken = reading
        if unit.pos == "助詞" and surface in _SPOKEN_PARTICLES:
            spoken = _SPOKEN_PARTICLES[surface]
        elif unit.pos == "感動詞" and surface.endswith("は") and reading.endswith("は"):
            spoken = reading[:-1] + "わ"  # こんにちは, こんばんは

        if _KANJI_RE.search(surface):
            parts = split_okurigana(surface, reading)
        else:
            parts = [(surface, None)]
        groups.append(([{"t": t, "furi": f, "roma": None} for t, f in parts], spoken))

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


_KANA_RE = re.compile(r"^[\u3040-\u30ffー]+$")


def reading_of(term: str) -> str | None:
    """The hiragana reading of a Japanese word or phrase, from the same engine
    that renders furigana, so a gloss card or flashcard never disagrees with the
    reading shown above the word in the text. None if it can't be read fully."""
    term = term.strip()
    if not term:
        return None
    if _KANA_RE.match(term):
        return term
    segments = annotate(term, "ja")
    if not segments:
        return None
    out = []
    for seg in segments:
        if seg["furi"]:
            out.append(seg["furi"])
        elif _KANA_RE.match(seg["t"]):
            out.append(seg["t"])
        else:
            return None  # unread kanji or Latin text
    return "".join(out)
