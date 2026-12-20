"""Hiragana and katakana: the table, the teaching order, and the sets.

The table is code (correct by construction); memory aids and example words live
in content/ja/kana.toml so reviewers can read and improve them.
"""

# Gojūon order. Romaji is Hepburn, as learners meet it on signs and in apps.
_ROWS: list[list[tuple[str, str]]] = [
    [("あ", "a"), ("い", "i"), ("う", "u"), ("え", "e"), ("お", "o")],
    [("か", "ka"), ("き", "ki"), ("く", "ku"), ("け", "ke"), ("こ", "ko")],
    [("さ", "sa"), ("し", "shi"), ("す", "su"), ("せ", "se"), ("そ", "so")],
    [("た", "ta"), ("ち", "chi"), ("つ", "tsu"), ("て", "te"), ("と", "to")],
    [("な", "na"), ("に", "ni"), ("ぬ", "nu"), ("ね", "ne"), ("の", "no")],
    [("は", "ha"), ("ひ", "hi"), ("ふ", "fu"), ("へ", "he"), ("ほ", "ho")],
    [("ま", "ma"), ("み", "mi"), ("む", "mu"), ("め", "me"), ("も", "mo")],
    [("や", "ya"), ("ゆ", "yu"), ("よ", "yo")],
    [("ら", "ra"), ("り", "ri"), ("る", "ru"), ("れ", "re"), ("ろ", "ro")],
    [("わ", "wa"), ("を", "o"), ("ん", "n")],
]
_VOICED: list[tuple[str, str]] = [
    ("が", "ga"), ("ぎ", "gi"), ("ぐ", "gu"), ("げ", "ge"), ("ご", "go"),
    ("ざ", "za"), ("じ", "ji"), ("ず", "zu"), ("ぜ", "ze"), ("ぞ", "zo"),
    ("だ", "da"), ("ぢ", "ji"), ("づ", "zu"), ("で", "de"), ("ど", "do"),
    ("ば", "ba"), ("び", "bi"), ("ぶ", "bu"), ("べ", "be"), ("ぼ", "bo"),
    ("ぱ", "pa"), ("ぴ", "pi"), ("ぷ", "pu"), ("ぺ", "pe"), ("ぽ", "po"),
]
_COMBOS: list[tuple[str, str]] = [
    ("きゃ", "kya"), ("きゅ", "kyu"), ("きょ", "kyo"),
    ("しゃ", "sha"), ("しゅ", "shu"), ("しょ", "sho"),
    ("ちゃ", "cha"), ("ちゅ", "chu"), ("ちょ", "cho"),
    ("にゃ", "nya"), ("にゅ", "nyu"), ("にょ", "nyo"),
    ("ひゃ", "hya"), ("ひゅ", "hyu"), ("ひょ", "hyo"),
    ("みゃ", "mya"), ("みゅ", "myu"), ("みょ", "myo"),
    ("りゃ", "rya"), ("りゅ", "ryu"), ("りょ", "ryo"),
    ("ぎゃ", "gya"), ("ぎゅ", "gyu"), ("ぎょ", "gyo"),
    ("じゃ", "ja"), ("じゅ", "ju"), ("じょ", "jo"),
    ("びゃ", "bya"), ("びゅ", "byu"), ("びょ", "byo"),
    ("ぴゃ", "pya"), ("ぴゅ", "pyu"), ("ぴょ", "pyo"),
]


def to_katakana(hira: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in hira)


def _kata(items: list[tuple[str, str]]) -> list[tuple[str, str]]:
    return [(to_katakana(k), r) for k, r in items]


# Teaching sets: (id, title, script, characters introduced). Hiragana goes row by
# row (five new characters is a comfortable chunk); katakana moves faster, two
# rows at a time, since the sounds are already known.
SETS: list[tuple[str, str, str, list[tuple[str, str]]]] = [
    ("h1", "あ い う え お", "hiragana", _ROWS[0]),
    ("h2", "か き く け こ", "hiragana", _ROWS[1]),
    ("h3", "さ し す せ そ", "hiragana", _ROWS[2]),
    ("h4", "た ち つ て と", "hiragana", _ROWS[3]),
    ("h5", "な に ぬ ね の", "hiragana", _ROWS[4]),
    ("h6", "は ひ ふ へ ほ", "hiragana", _ROWS[5]),
    ("h7", "ま み む め も", "hiragana", _ROWS[6]),
    ("h8", "や ゆ よ · わ を ん", "hiragana", _ROWS[7] + _ROWS[9]),
    ("h9", "ら り る れ ろ", "hiragana", _ROWS[8]),
    ("h10", "が ざ だ ば ぱ - voiced sounds", "hiragana", _VOICED),
    ("h11", "きゃ しゅ ちょ · small っ", "hiragana", _COMBOS + [("っ", "(pause)")]),
    ("k1", "ア · カ rows · long ー", "katakana", _kata(_ROWS[0] + _ROWS[1]) + [("ー", "(long)")]),
    ("k2", "サ · タ rows", "katakana", _kata(_ROWS[2] + _ROWS[3])),
    ("k3", "ナ · ハ rows", "katakana", _kata(_ROWS[4] + _ROWS[5])),
    ("k4", "マ · ヤ · ラ · ワ rows · ン", "katakana", _kata(_ROWS[6] + _ROWS[7] + _ROWS[8] + _ROWS[9])),
    ("k5", "ガ ザ ダ バ パ · small ッ", "katakana", _kata(_VOICED) + [("ッ", "(pause)")]),
    ("k6", "シャ ジュ チョ · new sounds", "katakana", _kata(_COMBOS)
     + [("ティ", "ti"), ("ディ", "di"), ("ファ", "fa"), ("フィ", "fi"), ("フェ", "fe"), ("フォ", "fo"), ("ウィ", "wi"), ("ウェ", "we"), ("ヴ", "vu")]),
]

SET_IDS = [s[0] for s in SETS]


def set_by_id(set_id: str):
    for s in SETS:
        if s[0] == set_id:
            return s
    return None


def known_before(set_id: str) -> set[str]:
    """Every character taught before this set (plus this set)."""
    known: set[str] = set()
    for sid, _title, _script, chars in SETS:
        known.update(k for k, _r in chars)
        if sid == set_id:
            break
    return known


def readable_with(word: str, known: set[str]) -> bool:
    """Can a learner read `word` using only `known` characters? (Combinations
    count as their parts; っ/ッ and ー need to have been taught.)"""
    i = 0
    while i < len(word):
        two = word[i : i + 2]
        if two in known:
            i += 2
            continue
        if word[i] not in known:
            return False
        i += 1
    return True
