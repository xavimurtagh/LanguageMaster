"""Align expected sounds with heard sounds, word by word.

Weighted edit distance with a backtrace. "Equivalent" sounds cost nothing:
allophones (b/β, d/ð, g/ɣ), regional variants (ll/y, s/θ, j/h), vowel length
and the mid-vowel range (e/ɛ, o/ɔ) never affect intelligibility in Spanish.
Everything English-like (ɹ, ə, eɪ, oʊ, æ...) stays a difference.
"""

from dataclasses import dataclass, field

# Canonical forms for Spanish. Both sides are mapped before comparing.
_ES_CANON = {
    "ɾ": "r",
    "β": "b", "v": "b",
    "ð": "d",
    "ɣ": "ɡ", "g": "ɡ",
    "θ": "s", "z": "s",
    "h": "x", "χ": "x",
    "ʎ": "ʝ", "dʒ": "ʝ", "ʒ": "ʝ", "ʃ": "ʝ", "ɟʝ": "ʝ", "y": "ʝ",
    "ŋ": "n",
    "ɫ": "l",
    "ɛ": "e", "eː": "e", "e̞": "e",
    "ɔ": "o", "oː": "o",
    "iː": "i", "uː": "u",
    "aː": "a", "ɑ": "a", "ɑː": "a", "ä": "a",
}
# Context-free pairs that are also fine: glides, and n assimilating to m.
_ES_PAIRS = {
    frozenset(("i", "j")), frozenset(("u", "w")), frozenset(("ʝ", "j")),
    frozenset(("n", "m")),
}

VOWELS = {
    "a", "e", "i", "o", "u", "ə", "ɐ", "ɚ", "ᵻ", "ɪ", "ʊ", "ʌ", "ɜ", "æ", "ɛ", "ɔ",
    "ɑ", "eɪ", "oʊ", "aɪ", "aʊ", "ɔɪ", "əʊ", "iː", "uː", "oː", "eː", "aː", "ɑː", "y",
}


def canon_es(p: str) -> str:
    return _ES_CANON.get(p, p)


def same_es(expected: str, heard: str) -> bool:
    a, b = canon_es(expected), canon_es(heard)
    return a == b or frozenset((a, b)) in _ES_PAIRS


@dataclass
class Step:
    op: str  # "ok" | "sub" | "del" | "ins"
    expected: str | None
    heard: str | None
    word: int  # index of the word this step belongs to


@dataclass
class WordAlignment:
    steps: list[Step] = field(default_factory=list)

    @property
    def errors(self) -> list[Step]:
        return [s for s in self.steps if s.op != "ok"]


def _sub_cost_es(e: str, h: str) -> float:
    if same_es(e, h):
        return 0.0
    if canon_es(e) == "r" and h in ("ɚ", "ɝ"):
        return 0.8  # the English r-coloured vowel standing in for r
    # Keep vowels aligned with vowels and consonants with consonants: a
    # cross-class substitution costs more than deleting one and inserting the other.
    return 0.8 if (e in VOWELS) == (h in VOWELS) else 1.6


def edit_align(
    expected: list[str],
    heard: list[str],
    sub_cost,
    same,
    open_end: bool = False,
) -> list[tuple[str, int | None, int | None]]:
    """Optimal weighted alignment. Returns [(op, expected_index, heard_index)] with
    op in ok/sub/del/ins. Unlike difflib's greedy matching, this stays sensible
    when the heard sequence is very different (heavily accented speech).

    `open_end`: the speaker goes on after the expected text (their own name), so
    whatever follows the best match is ignored instead of counted as extra sounds."""
    n, m = len(expected), len(heard)
    cost = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        cost[i][0], back[i][0] = float(i), "del"
    for j in range(1, m + 1):
        cost[0][j], back[0][j] = float(j), "ins"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost[i][j], back[i][j] = min(
                (
                    (cost[i - 1][j - 1] + sub_cost(expected[i - 1], heard[j - 1]), "diag"),
                    (cost[i - 1][j] + 1.0, "del"),
                    (cost[i][j - 1] + 1.0, "ins"),
                ),
                key=lambda o: o[0],
            )
    out: list[tuple[str, int | None, int | None]] = []
    i, j = n, m
    if open_end:
        j = min(range(m + 1), key=lambda k: cost[n][k])  # the earliest best ending
    while i > 0 or j > 0:
        move = back[i][j]
        if move == "diag":
            op = "ok" if same(expected[i - 1], heard[j - 1]) else "sub"
            out.append((op, i - 1, j - 1))
            i, j = i - 1, j - 1
        elif move == "del":
            out.append(("del", i - 1, None))
            i -= 1
        else:
            out.append(("ins", None, j - 1))
            j -= 1
    out.reverse()
    return out


def align(
    expected_words: list[list[str]], heard: list[str], open_end: bool = False
) -> list[WordAlignment]:
    """expected_words: phones per word. heard: the recognizer's flat phone list.
    Returns one WordAlignment per expected word; insertions go to the word on
    their left (or the first word, at the very start)."""
    exp: list[tuple[str, int]] = [(p, wi) for wi, ps in enumerate(expected_words) for p in ps]
    steps: list[Step] = []
    for op, ei, hi in edit_align([p for p, _ in exp], heard, _sub_cost_es, same_es, open_end):
        e, wi = exp[ei] if ei is not None else (None, -1)
        steps.append(Step(op, e, heard[hi] if hi is not None else None, wi))

    # Attach insertions to the preceding word (or the first word).
    last = 0
    for s in steps:
        if s.word == -1:
            s.word = last
        else:
            last = s.word
    out = [WordAlignment() for _ in expected_words]
    for s in steps:
        if out:
            out[s.word].steps.append(s)
    return out
