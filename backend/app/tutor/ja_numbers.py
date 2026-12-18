"""Japanese numbers and counters, read correctly.

Dictionaries read numerals and counters separately, or mistake a pair for a name
(三本 as "Mimoto"), so a learner would see 一本 as いちほん and 三階 as さんかい.
Counter readings follow a closed set of sound changes, implemented here:

- gemination (促音): 一本 いっぽん, 六杯 ろっぱい, 十回 じゅっかい, 百本 ひゃっぽん
- voicing / p-sounds: 三本 さんぼん, 三階 さんがい, 一分 いっぷん, 何本 なんぼん
- reading shifts: 四時 よじ, 九月 くがつ, 四人 よにん, 四年 よねん
- native forms: 一人 ひとり, 二日 ふつか, 二十日 はつか, 一つ ひとつ, 二十歳 はたち
"""

import re

_FULLWIDTH = str.maketrans("０１２３４５６７８９", "0123456789")
_KANJI_DIGITS = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
                 "六": 6, "七": 7, "八": 8, "九": 9}
_UNITS = {"十": 10, "百": 100, "千": 1000}
NUMERAL_RE = re.compile(r"[0-9０-９〇零一二三四五六七八九十百千万]+")

_DIGIT = {1: "いち", 2: "に", 3: "さん", 4: "よん", 5: "ご", 6: "ろく", 7: "なな",
          8: "はち", 9: "きゅう"}
_THOUSANDS = {1: "せん", 3: "さんぜん", 8: "はっせん"}
_HUNDREDS = {1: "ひゃく", 3: "さんびゃく", 6: "ろっぴゃく", 8: "はっぴゃく"}


def parse_number(text: str) -> int | None:
    """Kanji (二十一, 三百, 一万二千), positional kanji (二〇二六), Arabic or
    full-width digits. None if the text is not a plain number."""
    text = text.translate(_FULLWIDTH)
    if not text:
        return None
    if text.isdigit():
        return int(text)
    total = section = 0
    current: int | None = None
    for ch in text:
        if ch in _KANJI_DIGITS:
            current = _KANJI_DIGITS[ch] if current is None else current * 10 + _KANJI_DIGITS[ch]
        elif ch in _UNITS:
            section += (1 if current is None else current) * _UNITS[ch]
            current = None
        elif ch == "万":
            total += (section + (current or 0) or 1) * 10000
            section, current = 0, None
        else:
            return None
    return total + section + (current or 0)


def _terms(n: int) -> list[tuple[str, str]]:
    """Kana terms of n with a key for the last one: '1'..'9' (ends in a digit),
    '10', '100', '1000' or '10000'. Counters change only the last term."""
    if n == 0:
        return [("ぜろ", "0")]
    terms: list[tuple[str, str]] = []
    if n >= 10000:
        man = "".join(t for t, _ in _terms(n // 10000))
        terms.append((man + "まん", "10000"))
        n %= 10000
    th, h, t, o = n // 1000, n // 100 % 10, n // 10 % 10, n % 10
    if th:
        terms.append((_THOUSANDS.get(th, _DIGIT.get(th, "") + "せん"), "1000"))
    if h:
        terms.append((_HUNDREDS.get(h, _DIGIT.get(h, "") + "ひゃく"), "100"))
    if t:
        terms.append(("じゅう" if t == 1 else _DIGIT[t] + "じゅう", "10"))
    if o:
        terms.append((_DIGIT[o], str(o)))
    return terms


def number_reading(n: int) -> str:
    return "".join(t for t, _ in _terms(n))


def _geminate(term: str) -> str:
    for plain, gem in (("いち", "いっ"), ("ろく", "ろっ"), ("はち", "はっ"),
                       ("じゅう", "じゅっ"), ("ゃく", "ゃっ")):
        if term.endswith(plain):
            return term[: -len(plain)] + gem
    return term


def _with_last(n: int, change) -> str:
    terms = _terms(n)
    head = "".join(t for t, _ in terms[:-1])
    last, key = terms[-1]
    return head + change(last, key)


def _shift(mapping: dict[str, str]):
    """Change the reading of a final digit: e.g. 4 -> よ before 時."""
    return lambda last, key: mapping.get(key, last) if key in mapping else last


# Counters whose sound changes follow the gemination pattern.
# keys: the final-term keys (see _terms) that take the form; "nan" is 何.
_PATTERNED = {
    # h-row: 1 6 8 10 100 geminate + p; 3 (and 1000, 何) voice to b
    "本": ("ほん", {"1", "6", "8", "10", "100"}, "ぽん", {"3", "1000", "10000", "nan"}, "ぼん"),
    "杯": ("はい", {"1", "6", "8", "10", "100"}, "ぱい", {"3", "1000", "10000", "nan"}, "ばい"),
    "匹": ("ひき", {"1", "6", "8", "10", "100"}, "ぴき", {"3", "1000", "10000", "nan"}, "びき"),
    "分": ("ふん", {"1", "6", "8", "10", "100"}, "ぷん", {"3", "4", "1000", "10000", "nan"}, "ぷん"),
    # k-row: 1 6 8 10 100 geminate
    "回": ("かい", {"1", "6", "8", "10", "100"}, "かい", set(), ""),
    "個": ("こ", {"1", "6", "8", "10", "100"}, "こ", set(), ""),
    "階": ("かい", {"1", "6", "8", "10", "100"}, "かい", {"3", "nan"}, "がい"),
    "軒": ("けん", {"1", "6", "8", "10", "100"}, "けん", {"3", "nan"}, "げん"),
    "曲": ("きょく", {"1", "6", "8", "10", "100"}, "きょく", set(), ""),
    "ヶ月": ("かげつ", {"1", "6", "8", "10", "100"}, "かげつ", set(), ""),
    "か月": ("かげつ", {"1", "6", "8", "10", "100"}, "かげつ", set(), ""),
    "カ月": ("かげつ", {"1", "6", "8", "10", "100"}, "かげつ", set(), ""),
    "ヵ月": ("かげつ", {"1", "6", "8", "10", "100"}, "かげつ", set(), ""),
    # s/t-row: 1 8 10 100 geminate
    "冊": ("さつ", {"1", "8", "10", "100"}, "さつ", set(), ""),
    "歳": ("さい", {"1", "8", "10", "100"}, "さい", set(), ""),
    "才": ("さい", {"1", "8", "10", "100"}, "さい", set(), ""),
    "足": ("そく", {"1", "8", "10", "100"}, "そく", {"3", "nan"}, "ぞく"),
    "週間": ("しゅうかん", {"1", "8", "10", "100"}, "しゅうかん", set(), ""),
    "着": ("ちゃく", {"1", "8", "10"}, "ちゃく", set(), ""),
    "通": ("つう", {"1", "8", "10"}, "つう", set(), ""),
    "点": ("てん", {"1", "8", "10"}, "てん", set(), ""),
    "頭": ("とう", {"1", "8", "10"}, "とう", set(), ""),
}

# Counters with no sound change.
_PLAIN = {"枚": "まい", "台": "だい", "番": "ばん", "度": "ど", "秒": "びょう",
          "名": "めい", "万": "まん", "ページ": "ぺーじ", "キロ": "きろ", "メートル": "めーとる"}

_DATES = {2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか", 6: "むいか", 7: "なのか",
          8: "ようか", 9: "ここのか", 10: "とおか", 14: "じゅうよっか", 20: "はつか",
          24: "にじゅうよっか"}
_TSU = {1: "ひとつ", 2: "ふたつ", 3: "みっつ", 4: "よっつ", 5: "いつつ", 6: "むっつ",
        7: "ななつ", 8: "やっつ", 9: "ここのつ"}

# Longest first so 時間 wins over 時 and 年生 over 年.
COUNTERS = sorted(
    list(_PATTERNED) + list(_PLAIN)
    + ["時間", "時", "年生", "年", "円", "月", "日", "人", "つ"],
    key=len,
    reverse=True,
)


def counted_reading(n: int | None, counter: str, after_month: bool = False) -> str | None:
    """Reading of number + counter (n=None means 何). None for unknown counters."""
    if n is None:
        return _nan_reading(counter)

    if counter == "人":
        if n == 1:
            return "ひとり"
        if n == 2:
            return "ふたり"
        return _with_last(n, _shift({"4": "よ"})) + "にん"
    if counter == "つ":
        return _TSU.get(n)
    if counter == "日":
        if n == 1:
            return "ついたち" if after_month else "いちにち"
        if n in _DATES:
            return _DATES[n]
        return _with_last(n, _shift({"4": "よ", "7": "しち", "9": "く"})) + "にち"
    if counter == "月":
        if 1 <= n <= 12:
            return _with_last(n, _shift({"4": "し", "7": "しち", "9": "く"})) + "がつ"
        return None
    if counter in ("時", "時間"):
        suffix = "じ" if counter == "時" else "じかん"
        return _with_last(n, _shift({"4": "よ", "7": "しち", "9": "く"})) + suffix
    if counter in ("年", "年生", "円"):
        suffix = {"年": "ねん", "年生": "ねんせい", "円": "えん"}[counter]
        return _with_last(n, _shift({"4": "よ"})) + suffix
    if counter in ("歳", "才") and n == 20:
        return "はたち"

    if counter in _PATTERNED:
        base, gem_keys, gem_form, alt_keys, alt_form = _PATTERNED[counter]

        def change(last: str, key: str) -> str:
            if key in gem_keys:
                return _geminate(last) + gem_form
            if key in alt_keys:
                return last + alt_form
            return last + base

        return _with_last(n, change)
    if counter in _PLAIN:
        return number_reading(n) + _PLAIN[counter]
    return None


def _nan_reading(counter: str) -> str | None:
    if counter in ("人", "日", "月", "時", "時間", "年", "年生", "円"):
        return "なん" + {"人": "にん", "日": "にち", "月": "がつ", "時": "じ",
                         "時間": "じかん", "年": "ねん", "年生": "ねんせい", "円": "えん"}[counter]
    if counter == "つ":
        return None  # 何つ is not used; いくつ is
    if counter in _PATTERNED:
        base, _gk, _gf, alt_keys, alt_form = _PATTERNED[counter]
        return "なん" + (alt_form if "nan" in alt_keys else base)
    if counter in _PLAIN:
        return "なん" + _PLAIN[counter]
    return None
