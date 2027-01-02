"""Japanese text -> Kokoro phonemes.

Kokoro-onnx phonemizes with espeak-ng, whose Japanese support is unusable: every
kanji is read aloud as "Chinese letter" and kana lose their vowels. Kokoro's
Japanese voices were trained on phonemes from misaki's cutlet converter. The
kana -> phoneme rules below are misaki's (so the voices hear exactly the symbols
they were trained on), but word readings come from OpenJTalk, a dictionary built
for Japanese TTS, corrected with the same overrides the furigana use.

The rules are copied rather than imported because misaki needs packages with no
Windows or recent-Python builds. They are adapted from hexgrad/misaki (Apache-2.0),
itself adapted from polm/cutlet (MIT, (c) Paul O'Leary McCann).

Requires pyopenjtalk (the pyopenjtalk-plus build: dictionary included) and jaconv.
"""

import re
import threading
import unicodedata

from app.tutor.ruby import READING_OVERRIDES

# OpenJTalk reads this compound as にっぽんじん; everyday speech says にほんじん.
# 円 after a number in kana (いちまん円) came out as まる, "circle".
# The rest are words of the course plan it reads as a rarer word or a name (scripts/check_voice.py finds them).
_TTS_OVERRIDES = {  # a long vowel is written ー, as it sounds
    "日本人": "にほんじん", "円": "えん", "まん円": "まんえん",
    "丈夫": "じょーぶ", "言う": "ゆー", "分別": "ぶんべつ", "叩き": "たたき", "叩い": "たたい", "年月": "としつき",
    "章": "しょー", "綿": "めん",
}
# What a word alone can't settle: 怒り is いかり, "anger", but おこり in 怒ります.
_SPELLED_OUT = (
    (re.compile("怒り(?![まそなたや])"), "いかり"),
    (re.compile("(?<!いつの)(?<=[うくぐすつぬぶむるいの])( ?)間(?=に(?!合)|は|、|。|$)"), r"\1あいだ"),
    (re.compile("太陽光"), "たいようこう"),
    (re.compile("搭乗口"), "とうじょうぐち"),
    (re.compile("十分(?=[ぐく]らい|ほど|間|前|後)"), "じゅっぷん"),  # ten minutes; alone it is "enough"
    (re.compile("お入り"), "おはいり"),
    (re.compile("八百(?!屋)"), "はっぴゃく"),  # alone it was read やお, as in 八百屋, the greengrocer's
)
_KANA_ONLY = re.compile(r"[^\u3040-\u30ffー]")
_KANA = re.compile(r"[ぁ-ゖァ-ヺ]")
_lock = threading.Lock()  # OpenJTalk's frontend is not thread-safe
_reader = None

# Kana, then its sound: one kana each, then pairs with a small kana.
_ONE = """
    ぁa あa ぃi いi ぅɯ うɯ ぇe えe ぉo おo かka がɡa きkʲi ぎɡʲi くkɯ ぐɡɯ けke げɡe こko ごɡo さsa ざʣa しɕi
    じʥi すsɨ ずzɨ せse ぜʣe そso ぞʣo たta だda ちʨi ぢʥi つʦɨ づzɨ てte でde とto どdo なna にɲi ぬnɯ ねne
    のno はha ばba ぱpa ひçi びbʲi ぴpʲi ふɸɯ ぶbɯ ぷpɯ へhe べbe ぺpe ほho ぼbo ぽpo まma みmʲi むmɯ めme
    もmo ゃja やja ゅjɯ ゆjɯ ょjo よjo らɾa りɾʲi るɾɯ れɾe ろɾo ゎβa わβa ゐi ゑe をo ゔvɯ ゕka ゖke ヷva
    ヸvʲi ヹve ヺvo
"""
_TWO = """
    いぇje うぃβi うぇβe うぉβo きぇkʲe きゃkʲa きゅkʲɨ きょkʲo ぎゃɡʲa ぎゅɡʲɨ ぎょɡʲo くぁkᵝa くぃkᵝi くぇkᵝe
    くぉkᵝo ぐぁɡᵝa ぐぃɡᵝi ぐぇɡᵝe ぐぉɡᵝo しぇɕe しゃɕa しゅɕɨ しょɕo じぇʥe じゃʥa じゅʥɨ じょʥo ちぇʨe ちゃʨa ちゅʨɨ
    ちょʨo ぢゃʥa ぢゅʥɨ ぢょʥo つぁʦa つぃʦʲi つぇʦe つぉʦo てぃtʲi てゅtʲɨ でぃdʲi でゅdʲɨ とぅtɯ どぅdɯ にぇɲe にゃɲa
    にゅɲɨ にょɲo ひぇçe ひゃça ひゅçɨ ひょço びゃbʲa びゅbʲɨ びょbʲo ぴゃpʲa ぴゅpʲɨ ぴょpʲo ふぁɸa ふぃɸʲi ふぇɸe
    ふぉɸo ふゅɸʲɨ ふょɸʲo みゃmʲa みゅmʲɨ みょmʲo りゃɾʲa りゅɾʲɨ りょɾʲo ゔぁva ゔぃvʲi ゔぇve ゔぉvo ゔゅbʲɨ
    ゔょbʲo
"""
_SOUND = {e[0]: e[1:] for e in _ONE.split()} | {e[:2]: e[2:] for e in _TWO.split()}
_SMALL = frozenset("ゃゅょぁぃぅぇぉ")
_MARKS = {
    "。": ".", "、": ",", "？": "?", "！": "!", "：": ":", "；": ";", "，": ",", "・": " ",
    "「": "“", "」": "”", "『": "“", "』": "”", "«": "“", "»": "”",
    "（": "«", "）": "»", "(": "«", ")": "»", "《": "«", "》": "»",
    "【": "[", "】": "]", "～": "—", "〜": "—",
}  # fmt: skip


def _sound_of_n(following: str | None) -> str:
    """ん takes the shape of the sound after it."""
    nxt = _SOUND.get(following or "", "")
    if nxt[:1] in ("m", "p", "b"):
        return "m"
    if nxt[:1] in ("k", "ɡ"):
        return "ŋ"
    if nxt[:1] in ("ɲ", "ʨ", "ʥ"):
        return "ɲ"
    if nxt[:1] in ("n", "t", "d", "ɾ", "z"):
        return "n"
    return "ɴ"


def kana_sounds(hira: str) -> str:
    """The phonemes of one word written in hiragana."""
    out = ""
    for i, kana in enumerate(hira):
        before = hira[i - 1] if i else ""
        after = hira[i + 1] if i + 1 < len(hira) else ""
        if before + kana in _SOUND and before:
            out += _SOUND[before + kana]
        elif after and kana + after in _SOUND:
            continue  # said with the small kana that follows
        elif after in _SMALL and after:
            out += _SOUND.get(kana, "")[:-1] + _SOUND[after]  # a rare pair, e.g. すぃ
        elif kana in _SMALL:
            continue
        elif kana == "ー":
            out += "ː"
        elif kana == "っ":
            out += "ʔ" if after else ""
        elif kana == "ん":
            out += _sound_of_n(after)
        else:
            out += _SOUND.get(kana, "")
    return out


def _belongs_to_previous(node: dict, previous: dict | None, hira: str) -> bool:
    """Whether OpenJTalk split what is said as one word: 入っ|て, 行き|ませ|ん, 何|時.
    It matters because っ and ん take their sound from what follows inside a word."""
    if previous is None:
        return False
    if hira.endswith("っ") or node["pron"].startswith("ー"):
        return True  # neither can end or start a word
    if previous["string"] in ("お", "ご") and previous["pos"] == "接頭詞":
        return True
    if previous["string"] == "何" and (node["pos_group1"] == "接尾" or node["string"] == "曜日"):
        return True
    if previous["pos"] not in ("動詞", "形容詞", "助動詞") or previous["string"] in _COPULA:
        return False
    if node["pos"] == "助動詞":
        return node["string"] not in _COPULA or (node["string"] == "だ" and hira.endswith("ん"))
    return node["pos"] == "助詞" and node["string"] in ("て", "で") and node["pos_group1"] == "接続助詞"


_COPULA = frozenset(("です", "でし", "でしょ", "だ", "だっ", "だろ", "じゃ", "な"))


def _join(tokens: list[str]) -> str:
    """Words get a space between them; punctuation hugs the word before it."""
    out = ""
    for tok in tokens:
        if tok and tok in "”».,?!:;]":
            out = out.rstrip(" ") + tok + " "
        elif tok and tok in "“«[":
            out += tok
        elif tok:
            out += tok + " "
    return re.sub(r"\s+", " ", out).strip()


def _build_reader():
    import jaconv
    import pyopenjtalk

    overrides = {**READING_OVERRIDES, **_TTS_OVERRIDES}

    def read(text: str) -> list[tuple[str, bool]]:
        # Half-width katakana and full-width letters to their usual forms, but "3〜5" is "3から5".
        text = unicodedata.normalize("NFKC", re.sub(r"[〜～](?=\d)", "から", text)).strip()
        if not text:
            return []
        for written, said in _SPELLED_OUT:
            text = written.sub(said, text)
        out = []  # finished: words in hiragana, and marks
        word, previous = "", None  # the word being built, in hiragana
        for node in pyopenjtalk.run_frontend(text):
            surface = node["string"]
            # A lone ノ counts as a mark in the dictionary, but is said.
            if (node["pos"] == "記号" or node["mora_size"] == 0) and not _KANA.search(surface):
                out.append((word, False))
                word, previous = "", None
                marks = unicodedata.normalize("NFKC", surface)
                out += [(_MARKS.get(c, _MARKS.get(unicodedata.normalize("NFKC", c), c)), True) for c in marks]
                continue
            hira = overrides.get(surface) or jaconv.kata2hira(
                _KANA_ONLY.sub("", node["pron"]) or _KANA_ONLY.sub("", surface))
            if not _belongs_to_previous(node, previous, word):
                out.append((word, False))
                word = ""
            elif word == "なに":
                word = "なん"  # 何曜日
            word, previous = word + hira, node
        return [*out, (word, False)]

    return read


def _read(text: str) -> list[tuple[str, bool]]:
    """What the voice will say: words in hiragana, and (True) the marks between them."""
    global _reader
    with _lock:
        if _reader is None:
            _reader = _build_reader()
        return _reader(text)


def japanese_reading(text: str) -> str:
    """The reading in hiragana, to compare with the furigana (scripts/check_voice.py)."""
    return "".join(word for word, is_mark in _read(text) if not is_mark)


def japanese_phonemes(text: str) -> str:
    return _join([word if is_mark else kana_sounds(word) for word, is_mark in _read(text)])
