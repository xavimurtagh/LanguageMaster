"""Pronunciation assessment: which words came through, which sounds to work on.

Spanish uses two signals. A phoneme recognizer (wav2vec2, no language model)
hears the sounds actually produced; Whisper says whether each word was
understood. A word with no sound errors is clear; a word with sound errors that
Whisper still understood is "close" (understood, worth polishing); otherwise
"unclear".

Japanese uses Whisper alone: on Japanese the phoneme recognizer misheard even
native speech (き as dʒ/tʃ/ɕ, no っ), and false alarms on correct speech would be
the worst failure. Whisper's text is turned into kana by the furigana engine
and compared mora by mora with the target - the level where long vowels, っ
and ん live. Whisper is only reliable on sentences, so practice uses sentences.

Everything here is pure (no models), so it is fully testable.
"""

import difflib
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from app.pronunciation.align import VOWELS, align, canon_es, edit_align
from app.pronunciation.es_g2p import sentence_phones
from app.pronunciation.issues import ISSUES


@dataclass
class WordResult:
    text: str
    status: str | None  # "good" | "close" | "unclear"; None for punctuation
    issues: list[str] = field(default_factory=list)
    sounds: list[str] = field(default_factory=list)  # e.g. "r→ɹ", for debugging


@dataclass
class Assessment:
    lang: str
    text: str
    heard: str
    method: str  # "sounds+words" | "words" | "beats"
    words: list[WordResult]
    issues: list[dict]  # [{"id", "title", "tip", "words", "drills"}], most frequent first

    @property
    def clear(self) -> int:
        return sum(w.status == "good" for w in self.words)

    @property
    def total(self) -> int:
        return sum(w.status is not None for w in self.words)

    def to_dict(self) -> dict:
        return {
            "lang": self.lang,
            "text": self.text,
            "heard": self.heard,
            "method": self.method,
            "clear": self.clear,
            "total": self.total,
            "words": [
                {"text": w.text, "status": w.status, "issues": w.issues, "sounds": w.sounds}
                for w in self.words
            ],
            "issues": self.issues,
        }


def _summarize(results: list[WordResult]) -> list[dict]:
    counts: Counter[str] = Counter()
    where: dict[str, list[str]] = {}
    for w in results:
        for issue in dict.fromkeys(w.issues):
            counts[issue] += 1
            where.setdefault(issue, []).append(w.text)
    generic = {"es_sound", "ja_sound"}
    order = sorted(counts, key=lambda i: (i in generic, -counts[i]))
    return [
        {
            "id": i,
            "title": ISSUES[i].title,
            "tip": ISSUES[i].tip,
            "words": where[i],
            "drills": list(ISSUES[i].drills),
        }
        for i in order
    ]


# =========================================================================== Spanish

_ENGLISH_R = {"ɹ", "ɚ", "ɻ", "ɝ"}
_REDUCED = {"ə", "ɐ", "ɚ", "ᵻ", "ɪ", "ʊ", "ʌ", "ɜ"}
_GLIDES = {"eɪ", "oʊ", "əʊ", "aɪ", "aʊ", "ɔɪ"}


def _norm_word(w: str) -> str:
    w = unicodedata.normalize("NFD", w.lower())
    return "".join(c for c in w if c.isalpha() and not unicodedata.combining(c))


def _understood(target: list[str], heard_text: str) -> set[int]:
    """Indices of target words that Whisper heard (allowing near-misses like
    accents or one letter)."""
    heard = [_norm_word(w) for w in re.findall(r"[^\W\d_]+", heard_text)]
    tgt = [_norm_word(w) for w in target]
    found: set[int] = set()
    sm = difflib.SequenceMatcher(None, tgt, heard, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            found.update(range(i1, i2))
        elif op == "replace" and i2 - i1 != j2 - j1 and difflib.SequenceMatcher(
                None, "".join(tgt[i1:i2]), "".join(heard[j1:j2])).ratio() >= 0.9:
            found.update(range(i1, i2))  # the same sounds, cut into words elsewhere: "unte" is "un té"
        elif op == "replace":
            for k, i in enumerate(range(i1, i2)):
                j = j1 + k
                if j < j2 and difflib.SequenceMatcher(None, tgt[i], heard[j]).ratio() >= 0.8:
                    found.add(i)
    return found


def collapse_held(phones: list[str]) -> list[str]:
    """A held consonant can come out of the recognizer twice ("m u tʃ tʃ o",
    "ɾ r"). Consonant length never changes meaning in Spanish (and tap vs trill
    is not judged), so repeats of the same consonant count once. Vowels are kept:
    "la ambulancia" really has two a's."""
    out: list[str] = []
    for p in phones:
        if out and p not in VOWELS and canon_es(p) == canon_es(out[-1]):
            continue
        out.append(p)
    return out


def _classify_es(op: str, expected: str | None, heard: str | None, word: str, first: bool) -> str:
    ce = canon_es(expected) if expected else None
    ch = canon_es(heard) if heard else None
    if op == "sub":
        if ch == "x" and first and word.lower().startswith("h"):
            return "es_silent_h"  # an audible h where the spelling has a silent one
        if ce == "ʝ" and heard in ("l", "ɫ"):
            return "es_ll"  # ll read as English l (calle -> "cal")
        if ce == "r" and (heard in _ENGLISH_R or heard in ("l", "w", "ʋ")):
            return "es_r"
        if ce in ("a", "e", "i", "o", "u") and heard in _GLIDES:
            return "es_glide_vowel"
        if ce in ("a", "e", "i", "o", "u") and heard in _REDUCED:
            return "es_reduced_vowel"
        if ce == "a" and heard in ("æ", "ɛ", "e"):
            return "es_a_vowel"
        if ce in ("t", "d") and ch == "r":
            return "es_flap"
        if ce == "ɲ" and heard == "n":
            return "es_enye"
        if ce == "x" and heard in ("k", "ɡ", "g"):
            return "es_jota"
        return "es_sound"
    if op == "del":
        return "es_r" if ce == "r" else "es_sound"
    # insertion
    if ch == "x" and first and word.lower().startswith("h"):
        return "es_silent_h"
    if heard in _ENGLISH_R:
        return "es_r"
    return "es_sound"


# In a word or three the recognizer has little to go on: it misheard native voices'
# vowels and added sounds at the edges (docs/REAL_MODELS.md). There, a word that was
# understood is only marked for the differences it gets right even so.
_SHORT_WORDS = 3
_SURE_WHEN_SHORT = {"es_r", "es_ll", "es_silent_h"}


def assess_spanish(
    text: str, heard_text: str, phones: list[str] | None, distincion: bool = False
) -> Assessment:
    """A text ending in … ("Me llamo …") is finished by the learner with words of
    their own; those are not judged."""
    open_end = text.rstrip().endswith("…")
    target = sentence_phones(text, distincion)
    words = [w for w, _ in target]
    understood = _understood(words, heard_text)
    results: list[WordResult] = []
    if phones is None:
        for i, w in enumerate(words):
            results.append(WordResult(w, "good" if i in understood else "unclear"))
        return Assessment("es", text, heard_text, "words", results, _summarize(results))

    alignment = align([p for _, p in target], collapse_held(phones), open_end)
    for i, (w, wa) in enumerate(zip(words, alignment)):
        issues, sounds = [], []
        for k, step in enumerate(wa.steps):
            if step.op == "ok":
                continue
            first = all(s.op == "ins" for s in wa.steps[:k])
            issues.append(_classify_es(step.op, step.expected, step.heard, w, first))
            sounds.append(f"{step.expected or '∅'}→{step.heard or '∅'}")
        if len(words) <= _SHORT_WORDS and i in understood:
            issues = [x for x in issues if x in _SURE_WHEN_SHORT]
        if not issues:
            status = "good"
        elif i in understood:
            status = "close"
        else:
            status = "unclear"
        results.append(WordResult(w, status, list(dict.fromkeys(issues)), sounds))
    return Assessment("es", text, heard_text, "sounds+words", results, _summarize(results))


# =========================================================================== Japanese

_SMALL = set("ゃゅょぁぃぅぇぉゎ")
_VOWEL_OF = {}
for _v, _row in {
    "a": "あかさたなはまやらわがざだばぱぁゃ",
    "i": "いきしちにひみりぎじぢびぴぃ",
    "u": "うくすつぬふむゆるぐずづぶぷぅゅ",
    "e": "えけせてねへめれげぜでべぺぇ",
    "o": "おこそとのほもよろをごぞどぼぽぉょ",
}.items():
    for _k in _row:
        _VOWEL_OF[_k] = _v
_BARE_VOWEL = {"あ": "a", "い": "i", "う": "u", "え": "e", "お": "o"}
_KANA = re.compile(r"[\u3041-\u3096ー]")


def _hira(text: str) -> str:
    out = []
    for ch in unicodedata.normalize("NFKC", text):
        code = ord(ch)
        out.append(chr(code - 0x60) if 0x30A1 <= code <= 0x30F6 else ch)
    return "".join(out)


def morae(kana: str) -> list[str]:
    out: list[str] = []
    for ch in _hira(kana):
        if not _KANA.match(ch):
            continue
        if ch in _SMALL and out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def beats(kana: str) -> list[str]:
    """Morae with vowel extensions written as ー, so おう / おお / おー compare equal
    and a missing long vowel shows up as a missing ー."""
    out: list[str] = []
    for m in morae(kana):
        prev_vowel = _VOWEL_OF.get(out[-1][-1]) if out and out[-1] not in ("ー", "っ", "ん") else None
        if out and out[-1] == "ー":
            prev_vowel = next(
                (_VOWEL_OF.get(x[-1]) for x in reversed(out) if x not in ("ー", "っ", "ん")), None
            )
        if m == "ー":
            out.append("ー")
        elif m in _BARE_VOWEL and prev_vowel and (
            _BARE_VOWEL[m] == prev_vowel
            or (m == "う" and prev_vowel in ("o", "u"))
            or (m == "い" and prev_vowel == "e")
        ):
            out.append("ー")
        else:
            out.append(m)
    return out


_CONTENT = {"名詞", "動詞", "形容詞", "副詞", "代名詞", "形状詞", "感動詞", "連体詞", "接続詞", "接頭辞"}
_ATTACH = {"助動詞", "接尾辞"}
_CONJUNCTIVE = {"て", "で", "ば", "たり", "だり", "ながら"}
_VERBAL = {"動詞", "形容詞", "助動詞"}
_PUNCT_POS = {"補助記号", "空白", "記号"}


def _japanese_units(text: str) -> list[tuple[str, str | None]]:
    """[(surface, hiragana reading or None for punctuation)] grouped for display."""
    from app.tutor.ruby import morphemes

    units: list[list] = []  # [surface, reading, pos_of_head]
    prev_pos = None
    for m in morphemes(text):
        if m.pos in _PUNCT_POS:
            units.append([m.surface, None, m.pos])
            prev_pos = m.pos
            continue
        reading = _hira(m.surface) if _KANA.match(m.surface[:1]) and all(
            _KANA.match(c) or c in "ー" for c in _hira(m.surface)
        ) else (m.reading or _hira(m.surface))
        attach = units and units[-1][1] is not None and (
            m.pos in _ATTACH
            or prev_pos == "接頭辞"
            or (m.pos == "助詞" and m.surface in _CONJUNCTIVE and prev_pos in _VERBAL)
        )
        if attach:
            units[-1][0] += m.surface
            units[-1][1] += reading
        else:
            units.append([m.surface, reading, m.pos])
        prev_pos = m.pos
    return [(s, r) for s, r, _ in units]


def _heard_kana(heard_text: str) -> str:
    from app.tutor.ruby import reading_of

    cleaned = re.sub(r"[\s、。，．！？!?,.「」・…]", "", heard_text)
    if not cleaned:
        return ""
    return reading_of(cleaned) or _hira(cleaned)


_SPECIAL = ("ー", "っ", "ん")
_SPECIAL_ISSUE = {"ー": "ja_long_vowel", "っ": "ja_small_tsu", "ん": "ja_n"}


def _classify_ja(target: str | None, heard: str | None) -> str:
    # The target beat decides first: ちょーと for ちょっと is a っ problem.
    if target in _SPECIAL:
        return _SPECIAL_ISSUE[target]
    if heard in _SPECIAL:
        return _SPECIAL_ISSUE[heard]
    if target and heard and len(target) == len(heard) == 1 and target != heard:
        # Same row (consonant), different vowel: ま -> め.
        from app.tutor.ruby import _romaji

        rt, rh = _romaji(target), _romaji(heard)
        if rt[:-1] == rh[:-1] and rt[-1:] != rh[-1:]:
            return "ja_vowel"
    return "ja_sound"


# Written differently, said the same: を/お, and は/へ as particles (わ/え).
_SAME_SOUND = {frozenset(p) for p in (("を", "お"), ("は", "わ"), ("へ", "え"), ("ぢ", "じ"), ("づ", "ず"))}


def same_beat(a: str, b: str) -> bool:
    return a == b or frozenset((a, b)) in _SAME_SOUND


def _beat_cost(a: str, b: str) -> float:
    if same_beat(a, b):
        return 0.0
    if (a in _SPECIAL) != (b in _SPECIAL):
        return 1.2
    va, vb = _VOWEL_OF.get(a[-1]), _VOWEL_OF.get(b[-1])
    return 0.7 if va and va == vb else 0.9


def assess_japanese(text: str, heard_text: str) -> Assessment:
    units = _japanese_units(text)
    # Beats are computed on the whole sentence (the long-vowel rule looks at the
    # previous mora, which may belong to the previous word), then mapped back.
    joined, owner = "", []
    for ui, (_s, reading) in enumerate(units):
        if reading:
            for m in morae(reading):
                joined += m
                owner.append(ui)
    target_beats = beats(joined)
    # morae() and beats() keep one token per mora, so owners line up.
    target = list(zip(target_beats, owner))
    heard_beats = beats(_heard_kana(heard_text))

    errors: dict[int, list[str]] = {}
    sounds: dict[int, list[str]] = {}
    last_unit = target[0][1] if target else 0
    for op, ti, hi in edit_align([b for b, _ in target], heard_beats, _beat_cost, same_beat):
        if op == "ok":
            last_unit = target[ti][1]
            continue
        b = target[ti][0] if ti is not None else None
        h = heard_beats[hi] if hi is not None else None
        ui = target[ti][1] if ti is not None else last_unit
        errors.setdefault(ui, []).append(_classify_ja(b, h))
        sounds.setdefault(ui, []).append(f"{b or '∅'}→{h or '∅'}")
        if ti is not None:
            last_unit = ui

    results: list[WordResult] = []
    for ui, (surface, reading) in enumerate(units):
        if reading is None:
            results.append(WordResult(surface, None))
            continue
        errs = errors.get(ui, [])
        # Whisper is the only Japanese signal, so any beat difference means the
        # listener heard a different sequence - often a different word (おばさん
        # "aunt" for おばあさん "grandmother"). Never call that "understood".
        status = "unclear" if errs else "good"
        results.append(WordResult(surface, status, list(dict.fromkeys(errs)), sounds.get(ui, [])))
    return Assessment("ja", text, heard_text, "beats", results, _summarize(results))
