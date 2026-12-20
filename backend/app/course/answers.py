"""Checks a typed answer against the accepted ones - kindly.

Verdicts: "correct", "almost" (right, with something worth noticing: a missing
accent, a long vowel, a one-letter slip) or "wrong". "Almost" still counts as
right in a lesson; the note is there so the learner sees the detail.

Japanese is compared in spoken romaji, so a learner can type kana (with an IME)
or romaji and both are checked the same way: わたしは, watashi wa and
"watashiwa" are all the same answer.
"""

import re
import unicodedata

from app.tutor.ruby import annotate, morphemes

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_KANA_KANJI_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fffー]")
_KANJI_RE = re.compile(r"[\u3400-\u9fff々]")


def _levenshtein(a: str, b: str, cap: int = 2) -> int:
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


# -- Spanish -----------------------------------------------------------------


def _es_norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s.lower().replace("’", "'"))
    s = _PUNCT_RE.sub(" ", s)  # ¿ ¡ ? ! . , and friends
    return " ".join(s.split())


def _accent_diff(expected: str, given: str) -> list[str]:
    """Words of `expected` whose accents or ñ the learner left out."""
    exp, got = expected.split(), given.split()
    if len(exp) != len(got):
        return [w for w in exp if w != _strip_accents(w)][:3]
    return [e for e, g in zip(exp, got) if e != g and _strip_accents(e) == g]


def check_es(answer: str, accepted: list[str]) -> dict:
    given = _es_norm(answer)
    if not given:
        return {"verdict": "wrong", "expected": accepted[0], "note": ""}
    norms = [_es_norm(a) for a in accepted]
    for a, n in zip(accepted, norms):
        if given == n:
            return {"verdict": "correct", "expected": a, "note": ""}
    for a, n in zip(accepted, norms):
        if _strip_accents(given) == _strip_accents(n):
            words = _accent_diff(n, given)
            if words:
                note = "Watch the accents: " + ", ".join(words)
            else:
                note = "Check the accents."
            if "ñ" in n and "ñ" not in given:
                note = "Remember the ñ: " + ", ".join(w for w in n.split() if "ñ" in w)
            return {"verdict": "almost", "expected": a, "note": note}
    for a, n in zip(accepted, norms):
        if len(n) >= 6 and _levenshtein(_strip_accents(given), _strip_accents(n), 1) <= 1:
            return {"verdict": "almost", "expected": a, "note": "Small typo - check the spelling."}
    return {"verdict": "wrong", "expected": accepted[0], "note": ""}


# -- Japanese ----------------------------------------------------------------

# Kunrei-shiki and other common spellings -> the Hepburn we generate.
_KUNREI = [
    ("sya", "sha"), ("syu", "shu"), ("syo", "sho"), ("tya", "cha"), ("tyu", "chu"),
    ("tyo", "cho"), ("zya", "ja"), ("zyu", "ju"), ("zyo", "jo"), ("jya", "ja"),
    ("jyu", "ju"), ("jyo", "jo"), ("si", "shi"), ("ti", "chi"), ("tu", "tsu"),
    ("hu", "fu"), ("zi", "ji"), ("di", "ji"), ("du", "zu"),
]
_MACRONS = {"ā": "aa", "ī": "ii", "ū": "uu", "ē": "ee", "ō": "ou", "â": "aa",
            "î": "ii", "û": "uu", "ê": "ee", "ô": "ou"}
_SPELLED_PARTICLES = {"は": "ha", "を": "wo", "へ": "he"}


def _canon(roma: str) -> str:
    """One spelling per sound: no spaces or apostrophes, Hepburn, and おう written
    the same whether typed ou, oo or ō."""
    s = roma.lower()
    for k, v in _MACRONS.items():
        s = s.replace(k, v)
    s = re.sub(r"[^a-z]", "", s)
    s = s.replace("shi", "\0").replace("chi", "\1").replace("tsu", "\2")
    for k, v in _KUNREI:
        s = s.replace(k, v)
    s = s.replace("\0", "shi").replace("\1", "chi").replace("\2", "tsu")
    s = s.replace("mb", "nb").replace("mp", "np").replace("mm", "nm")  # shimbun/shinbun
    return s.replace("ou", "oo")


def _collapse_long(s: str) -> str:
    return re.sub(r"([aiueo])\1", r"\1", s)


# Where romaji puts spaces, as textbooks write it: "watashi wa gakusei desu",
# "arigatou gozaimasu", "onegai shimasu" - but "matte", "nihonjin", "kimashita".
_CONTENT_POS = {"名詞", "代名詞", "動詞", "形容詞", "形状詞", "副詞", "感動詞", "連体詞",
                "接続詞", "接頭辞"}
_OWN_WORD = {"です", "でした", "じゃ", "ありません", "では"}


def _word_starts(text: str) -> set[int]:
    starts: set[int] = set()
    prev_pos = ""
    for m in morphemes(text):
        if m.pos in _CONTENT_POS and prev_pos != "接頭辞":
            starts.add(m.begin)
        elif m.pos == "助詞" and not (m.surface in ("て", "で") and prev_pos == "動詞"):
            starts.add(m.begin)
        elif m.surface in _OWN_WORD:
            starts.add(m.begin)
        if m.pos != "空白":
            prev_pos = m.pos
    return starts


def ja_romaji(text: str, spelled_particles: bool = False) -> str | None:
    """Spoken romaji of Japanese text (は→wa), or with spelled_particles the way
    a beginner might type it letter by letter (は→ha). None if part of the text
    couldn't be read."""
    segs = annotate(text, "ja")
    if segs is None:
        return None
    try:
        starts = _word_starts(text)
    except Exception:
        starts = set()
    words: list[str] = []
    offset = 0
    for seg in segs:
        t, roma = seg["t"], seg["roma"]
        begin, offset = offset, offset + len(t)
        if not t.strip():
            continue
        if spelled_particles and t in _SPELLED_PARTICLES:
            roma = _SPELLED_PARTICLES[t]
        elif spelled_particles and t.endswith("は") and (roma or "").endswith("wa"):
            roma = roma[:-2] + "ha"  # こんにちは typed konnichiha
        if not roma:
            # Okurigana (願+い) and the half after a small tsu (きっ+て) were
            # romanized with the segment before; only a kanji nobody could read
            # leaves a real gap.
            if seg["furi"] is None and _KANJI_RE.search(t):
                return None
            continue
        if not roma[0].isalnum():  # punctuation sticks to the word before it
            if words:
                words[-1] += roma
            continue
        if words and begin not in starts and not words[-1][-1:] in ".,?!":
            words[-1] += roma
        else:
            words.append(roma)
    return " ".join(words)


def _ja_given(answer: str) -> str:
    if _KANA_KANJI_RE.search(answer):
        return _canon(ja_romaji(answer) or "")
    return _canon(answer)


def check_ja(answer: str, accepted: list[str]) -> dict:
    given = _ja_given(answer)
    if not given:
        return {"verdict": "wrong", "expected": accepted[0], "note": ""}
    targets = []
    for a in accepted:
        spoken = ja_romaji(a)
        if spoken is None:
            continue
        targets.append((a, _canon(spoken), _canon(ja_romaji(a, spelled_particles=True) or "")))
    for a, spoken, _ in targets:
        if given == spoken:
            return {"verdict": "correct", "expected": a, "note": ""}
    for a, spoken, spelled in targets:
        if given == spelled:
            return {
                "verdict": "almost",
                "expected": a,
                "note": "As particles, は is said 'wa', を 'o' and へ 'e'.",
            }
    for a, spoken, _ in targets:
        if _collapse_long(given) == _collapse_long(spoken):
            return {
                "verdict": "almost",
                "expected": a,
                "note": f"Mind the long vowels: {ja_romaji(a)}. Holding a vowel changes the word.",
            }
    for a, spoken, _ in targets:
        if len(spoken) >= 6 and _levenshtein(given, spoken, 1) <= 1:
            return {"verdict": "almost", "expected": a, "note": "Small typo - check the spelling."}
    return {"verdict": "wrong", "expected": accepted[0], "note": ""}


def check(lang: str, answer: str, accepted: list[str]) -> dict:
    accepted = [a for a in accepted if a.strip()]
    if not accepted:
        raise ValueError("nothing to compare with")
    result = check_ja(answer, accepted) if lang == "ja" else check_es(answer, accepted)
    if lang == "ja":
        result["romaji"] = ja_romaji(result["expected"])
    return result
