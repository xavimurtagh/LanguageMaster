"""Checks a typed answer against the accepted ones - kindly.

Verdicts: "correct", "almost" (right, with something worth noticing: a missing
accent, a long vowel, a one-letter slip) or "wrong". "Almost" still counts as
right in a lesson; the note is there so the learner sees the detail.

Japanese is compared in spoken romaji, so a learner can type kana (with an IME)
or romaji and both are checked the same way: わたしは, watashi wa and
"watashiwa" are all the same answer.
"""

import re
from functools import lru_cache
import unicodedata

from app.tutor.ruby import _romaji, annotate, morphemes

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_KANA_KANJI_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fffー]")
_KANJI_RE = re.compile(r"[\u3400-\u9fff々]")
_KANA_ONLY_RE = re.compile(r"^[ぁ-ゖ]+$")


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


_ES_UNITS = {
    "cero": 0, "uno": 1, "una": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "trece": 13, "catorce": 14, "quince": 15, "dieciséis": 16, "diecisiete": 17,
    "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintiún": 21,
    "veintidós": 22, "veintitrés": 23, "veinticuatro": 24, "veinticinco": 25,
    "veintiséis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
}
_ES_TENS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70,
            "ochenta": 80, "noventa": 90}
_ES_NUMBER_RE = re.compile(
    rf"\b(?:({'|'.join(_ES_TENS)})(?: y ({'|'.join(k for k, v in _ES_UNITS.items() if 0 < v < 10)}))?"
    rf"|(cien)|({'|'.join(k for k in _ES_UNITS if k not in ('un', 'una', 'uno'))}))\b"
)


def _es_digits(s: str) -> str:
    """Number words as digits, so "tengo 20 años" == "tengo veinte años". Only
    from dos up: un/una/uno are usually articles, not counts."""
    def repl(m: re.Match) -> str:
        if m.group(1):
            return str(_ES_TENS[m.group(1)] + (_ES_UNITS[m.group(2)] if m.group(2) else 0))
        if m.group(3):
            return "100"
        return str(_ES_UNITS[m.group(4)])
    return _ES_NUMBER_RE.sub(repl, s)


def check_es(answer: str, accepted: list[str]) -> dict:
    given = _es_norm(answer)
    if any(c.isdigit() for c in given):  # the learner wrote a number in digits
        for a in accepted:
            if _es_digits(_es_norm(a)) == given:
                return {"verdict": "correct", "expected": a, "note": ""}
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
        if _strip_accents(given).replace(" ", "") == _strip_accents(n).replace(" ", ""):
            return {"verdict": "almost", "expected": a, "note": "Watch the spaces between the words."}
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
_OWN_WORD = {"です", "でした", "じゃ", "ありません", "では", "だ", "だっ", "だった", "でしょう", "でし", "なら"}


def _word_starts(text: str) -> set[int]:
    starts: set[int] = set()
    prev_pos = prev_surface = ""
    for m in morphemes(text):
        if m.pos in _CONTENT_POS and prev_pos != "接頭辞" and prev_surface != "ご" and m.surface != "泊":  # goyukkuri, nihaku
            starts.add(m.begin)
        elif m.pos == "助詞" and not (m.surface in ("て", "で") and (prev_pos == "動詞" or prev_surface in ("ない", "まし"))):
            starts.add(m.begin)
        elif m.surface in _OWN_WORD and not (m.surface == "だ" and prev_pos == "動詞"):  # およいだ
            starts.add(m.begin)
        elif m.surface == "で" and m.pos == "助動詞" and prev_pos in ("名詞", "形状詞"):  # nama de, genki de
            starts.add(m.begin)
        if m.pos != "空白":
            prev_pos, prev_surface = m.pos, m.surface
    return starts


@lru_cache(maxsize=1)
def _course_kana_words() -> tuple[str, ...]:
    """Kana words the course teaches. In text without kanji the dictionary
    sometimes splits them (かいしゃ as か + いしゃ "doctor"); the course knows better."""
    from app.course import content  # here, not at import: content is optional for the checker

    words = {w.term.replace("〜", "") for u in content.units("ja") for w in u.words}
    _mn, sets = content.kana_content()
    words |= {w.word for s in sets.values() for w in s.words}
    # Words a story explains, but not its set phrases (そうですか).
    words |= {t for s in content.stories("ja") for p in s.panels for t, _ in p.glossed if "です" not in t}
    words.add("どうも")
    kana_only = (w for w in words if len(w) >= 2 and not _KANJI_RE.search(w) and " " not in w)
    return tuple(sorted(kana_only, key=len, reverse=True))


# Inside a course phrase, the only breaks textbooks write: arigatou | gozaimasu,
# yoroshiku | onegai | shimasu, sou | desu, hajimemashite (none).
_PHRASE_BREAKS = ("です", "ござい", "します", "しました", "しません", "しまして", "ください", "おねがい")
_ASKS_RE = re.compile(r"(?:です|ます|ました)か$")  # dou shimashita | ka


def _own_starts(word: str) -> frozenset[int]:
    asks = {len(word) - 1} if _ASKS_RE.search(word) else set()
    return frozenset(asks | {p for p in range(1, len(word)) if word.startswith(_PHRASE_BREAKS, p)})


def _known_word_breaks(text: str) -> tuple[set[int], set[int]]:
    """Inside course words: positions where a break must not go, and the
    conventional breaks that must (おはよう|ございます)."""
    forbid: set[int] = set()
    force: set[int] = set()
    for word in _course_kana_words():
        start = text.find(word)
        while start != -1:
            # Two kana turn up inside longer words, so they count only where a phrase starts.
            if len(word) == 2 and start and text[start - 1] not in " 、。「":
                start = text.find(word, start + 1)
                continue
            own = _own_starts(word)
            forbid.update(start + p for p in range(1, len(word)) if p not in own)
            force.update(start + p for p in own)
            start = text.find(word, start + 1)
    # しゃしんを とっても いいですか: "may I take", not the word とっても ("very").
    force.update(m.end() - 1 for m in re.finditer(r"を[ 　]?とっても", text))
    # いつから is "since when", not the word いつか with something after it.
    force.update(m.start() + 2 for m in re.finditer("いつから", text))
    return forbid - force, force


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
    forbid, force = _known_word_breaks(text)
    starts = (starts - forbid) | force
    words: list[str] = []
    offset = 0
    for seg in segs:
        t, roma = seg["t"], seg["roma"]
        begin, offset = offset, offset + len(t)
        if not t.strip():
            continue
        if not t.strip("_"):  # the gap in an exercise is shown, not skipped: tabe___ ka
            if words and (words[-1].endswith("_") or text[begin - 1] not in " 　、。？！「」"):
                words[-1] += t
            else:
                words.append(t)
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
        if roma == '"':
            continue  # 「」 quotes: romaji reads better without them
        if not roma[0].isalnum():  # punctuation sticks to the word before it
            if words:
                words[-1] += roma
            continue
        inside = sorted(p - begin for p in force if begin < p < offset)
        if inside and _KANA_ONLY_RE.match(t) and _romaji(t) == roma:  # おはよう|ございます is one dictionary word
            roma = " ".join(_romaji(t[a:b]) for a, b in zip([0, *inside], [*inside, len(t)]))
        if words and begin not in starts and not words[-1][-1:] in ".,?!":
            words[-1] += roma
        else:
            words.append(roma)
    return " ".join(words)


def _ja_given(answer: str) -> str:
    if _KANA_KANJI_RE.search(answer):
        return _canon(ja_romaji(answer) or "")
    return _canon(answer)


# -- a slip, or another word? One letter or one long vowel can be the whole
# difference: ううん (no) and うん (yes), これ and それ, は and が.

_PARTICLES = frozenset({"wa", "ga", "o", "ni", "de", "to", "mo", "no", "e", "ka"})
_MORE_WORDS = ("これ", "それ", "あれ", "この", "その", "あの", "ここ", "そこ", "あそこ",
               "おばさん", "おばあさん", "おじさん", "おじいさん")
_TE = {"い": "って", "ち": "って", "り": "って", "み": "んで", "び": "んで", "に": "んで",
       "き": "いて", "ぎ": "いで", "し": "して"}


def _verb_forms(masu: str) -> list[str]:
    """The forms the course teaches of a ます verb (kana): のみます -> のみました, のんで…
    The type of verb isn't known, so a few don't exist; nobody types those."""
    stem = masu[:-2]
    te = [stem + "て"] + ([stem[:-1] + _TE[stem[-1]]] if stem[-1:] in _TE else [])
    ta = [t[:-1] + ("だ" if t.endswith("で") else "た") for t in te]
    return [stem + e for e in ("ました", "ません", "ましょう", "たい")] + te + ta


@lru_cache(maxsize=1)
def _course_words() -> dict[str, frozenset[str]]:
    """Every Japanese word the course teaches, as compared (_canon), with the
    words that are right in its place: those aren't "another word"."""
    from app.course import content
    from app.tutor.ruby import reading_of

    groups = [[w.term.replace("〜", ""), *w.accept] for u in content.units("ja") for w in u.words]
    _mn, sets = content.kana_content()
    groups += [[w.word] for s in sets.values() for w in s.words] + [[w] for w in _MORE_WORDS]
    out: dict[str, set[str]] = {}
    for group in groups:
        same = {_canon(ja_romaji(w) or "") for w in group} - {""}
        for w in same:
            out.setdefault(w, set()).update(same)
        for w in group:
            kana = reading_of(w) or ""
            if len(kana) > 3 and kana.endswith("ます"):
                for form in _verb_forms(kana):
                    out.setdefault(_canon(ja_romaji(form) or ""), set())
    out.pop("", None)
    return {w: frozenset(same) for w, same in out.items() if w not in _PARTICLES}


def _another_word(given: str, expected: str) -> str | None:
    """The word that was said instead, if `given` is the expected sentence with one
    word (or particle) changed into a different real one."""
    words = [_canon(w) for w in (ja_romaji(expected) or "").split()]
    known = _course_words()
    for i, word in enumerate(words):
        before, after = "".join(words[:i]), "".join(words[i + 1:])
        if not (given.startswith(before) and given.endswith(after)):
            continue
        said = given[len(before):len(given) - len(after)]
        if said == word:
            continue
        if (word in _PARTICLES and said in _PARTICLES) or (
            word not in _PARTICLES and said in known and said not in known.get(word, ())
        ):
            return said
    return None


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
        close = _collapse_long(given) == _collapse_long(spoken) or _levenshtein(given, spoken, 1) <= 1
        if close and (said := _another_word(given, a)):
            return {"verdict": "wrong", "expected": a, "note": f"Close, but \"{said}\" is a different word."}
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


@lru_cache(maxsize=2048)
def _near(word: str) -> tuple[str, ...]:
    """The course words one slip away from this one."""
    known = _course_words()
    return tuple(w for w in known if w != word and w not in known.get(word, ())
                 and (_collapse_long(w) == _collapse_long(word) or _levenshtein(w, word, 1) <= 1))


def ja_targets(accepted: list[str]) -> list[dict]:
    """What check_ja knows about these answers, for a phone without a connection, where there is no
    dictionary (frontend/lib/answers.ts). `other`: whole answers that look like a slip but hold another
    word, and that word; `other_kana`: the same as kana spells them, は as "ha". e2e/typed.js compares the two checkers over the whole course."""
    out = []
    for a in accepted:
        roma = ja_romaji(a)
        if roma is None:
            continue
        spoken, other, in_kana = _canon(roma), {}, {}
        by_letter = ja_romaji(a, spelled_particles=True) or ""
        words, letters = [_canon(w) for w in roma.split()], [_canon(w) for w in by_letter.split()]
        for i, word in enumerate(words):
            before, after = "".join(words[:i]), "".join(words[i + 1:])
            for said in _PARTICLES if word in _PARTICLES else _near(word):
                given = before + said + after
                close = _collapse_long(given) == _collapse_long(spoken) or _levenshtein(given, spoken, 1) <= 1
                if said != word and given != spoken and close:
                    other.setdefault(given, said)
                    if len(letters) == len(words):
                        as_typed = {"wa": "ha", "o": "wo", "e": "he"}.get(said, said) if word in _PARTICLES else said
                        in_kana.setdefault("".join([*letters[:i], as_typed, *letters[i + 1:]]), said)
        out.append({"text": a, "romaji": roma, "spoken": spoken,
                    "spelled": _canon(by_letter), "other": other, "other_kana": in_kana,
                    "readings": {s["t"]: s["furi"] for s in annotate(a, "ja") or [] if s["furi"]}})
    return out


def check(
    lang: str,
    answer: str,
    accepted: list[str],
    also: list[str] | None = None,
    here: str | None = None,
    there: str | None = None,
) -> dict:
    """`also`: the other variant's way of saying it (e.g. "el celular" in the Spain
    course). It is right, so it counts, with a note naming `here` (the learner's
    region) and `there` (where the answer comes from)."""
    accepted = [a for a in accepted if a.strip()]
    if not accepted:
        raise ValueError("nothing to compare with")
    result = check_ja(answer, accepted) if lang == "ja" else check_es(answer, accepted)
    other = [a for a in also or [] if a.strip()]
    if result["verdict"] != "correct" and other and lang == "es":
        if check_es(answer, other)["verdict"] == "correct":
            note = f'Also right: that\'s how it\'s said in {there}. In {here} you\'ll usually hear "{accepted[0]}".'
            result = {"verdict": "correct", "expected": accepted[0], "note": note}
    if lang == "ja":
        result["romaji"] = ja_romaji(result["expected"])
    return result
