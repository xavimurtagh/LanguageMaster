"""Deterministic checks for the commonest beginner Japanese errors.

Mistakes that dominate both learner speech and small-model output:
  - おいしいかった: past of an i-adjective formed on the dictionary form
    (should be おいしかった)
  - たのしいでした: i-adjective + でした (should be たのしかったです)
  - ねこを すきです / バスを のりました: を before a predicate whose particle is
    fixed (好き takes が, 乗る takes に). Qwen3-8B judged ねこを すきです correct
    and never proposed the fix, so a closed list of predicates does it.

Qwen3-8B wrote おいしいかったです into an A1 story, and its turn analysis missed
たのしいでした when it followed a correct sentence (4/4 runs). Sudachi tags these
patterns exactly - and tags きれい / ゆうめい / きらい as na-adjectives or nouns, so
the correct きれいでした is never flagged. A rule can't be talked out of a fix.
"""

from dataclasses import dataclass

from app.tutor.ruby import morphemes

_GOOD = {"いい": "よ", "良い": "良", "よい": "よ"}  # いい conjugates on よ-


@dataclass(frozen=True)
class GrammarFix:
    original: str
    corrected: str
    explanation: str
    error_type: str = "conjugation"


def _stem(adjective: str, dictionary_form: str) -> str | None:
    if not adjective.endswith("い"):
        return None
    if dictionary_form in _GOOD or adjective in _GOOD:
        return _GOOD.get(adjective, _GOOD.get(dictionary_form))
    return adjective[:-1]


def find_adjective_errors(text: str) -> list[GrammarFix]:
    """Finds i-adjective past-tense errors. Each fix's `original` is an exact
    substring of `text`."""
    ms = morphemes(text)
    fixes: list[GrammarFix] = []
    for i, m in enumerate(ms[:-2]):
        if m.pos != "形容詞" or not m.surface.endswith("い"):
            continue
        nxt, after = ms[i + 1], ms[i + 2]
        stem = _stem(m.surface, m.dictionary_form)
        if stem is None:
            continue
        # おいしい + かっ(かう) + た
        if nxt.surface == "かっ" and after.surface == "た":
            fixes.append(
                GrammarFix(
                    m.surface + "かった",
                    stem + "かった",
                    "past of an i-adjective: drop い, add かった",
                )
            )
        # たのしい + でし + た
        elif nxt.surface == "でし" and after.surface == "た":
            fixes.append(
                GrammarFix(
                    m.surface + "でした",
                    stem + "かったです",
                    "past of an i-adjective is 〜かったです, not 〜いでした",
                )
            )
    return fixes


# Predicates whose object takes が, not を (textbook standard taught at A1-A2).
_GA = {"好き", "嫌い", "上手", "下手", "欲しい", "分かる"}
# Verbs whose target takes に, not を.
_NI = {"乗る", "会う", "あう"}
_SKIP = {"空白"}


def find_particle_errors(text: str) -> list[GrammarFix]:
    ms = [m for m in morphemes(text) if m.pos not in _SKIP]
    fixes: list[GrammarFix] = []
    for i, m in enumerate(ms[1:-1], start=1):
        if m.surface != "を" or m.pos != "助詞":
            continue
        pred = ms[i + 1]
        key = pred.normalized or pred.dictionary_form
        if key in _GA:
            particle, why = "が", f"{pred.surface} takes が, not を"
        elif key in _NI and pred.pos == "動詞":
            particle, why = "に", f"{pred.dictionary_form} takes に, not を"
        else:
            continue
        start, end = ms[i - 1].begin, pred.end
        original = text[start:end]
        corrected = text[start : m.begin] + particle + text[m.end : end]
        fixes.append(GrammarFix(original, corrected, why, "particle"))
    return fixes


def find_errors(text: str) -> list[GrammarFix]:
    return find_adjective_errors(text) + find_particle_errors(text)


def apply_fixes(text: str, fixes: list[GrammarFix]) -> str:
    for fix in fixes:
        text = text.replace(fix.original, fix.corrected)
    return text
