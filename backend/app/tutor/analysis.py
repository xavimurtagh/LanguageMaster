import re

from app.languages import LanguageConfig
from app.models import Correction, TurnAnalysis
from app.providers.base import TEMP_PRECISE, LLMProvider
from app.tutor.ja_grammar import find_errors
from app.tutor.jsonparse import extract_json
from app.tutor.prompts import build_analysis_messages
from app.tutor.ruby import reading_of

_IGNORED = re.compile(r"[\W_]+", re.UNICODE)


def _same(a: str, b: str) -> bool:
    """Equal once casing, spacing and punctuation are ignored (STT noise, not errors)."""
    return _IGNORED.sub("", a.casefold()) == _IGNORED.sub("", b.casefold())


def parse_analysis_json(text: str) -> TurnAnalysis:
    """Small open models sometimes wrap or mangle JSON; degrade to empty, never raise."""
    data = extract_json(text)
    if data is None:
        return TurnAnalysis()
    try:
        analysis = TurnAnalysis.model_validate(data)
    except Exception:
        return TurnAnalysis()
    # Small models sometimes "correct" a phrase into itself ("fui -> fui",
    # explanation "no error"). Showing that would teach the learner nothing.
    corrections = [
        c
        for c in analysis.corrections
        if c.original.strip() and c.corrected.strip() and not _same(c.original, c.corrected)
    ]
    analysis.corrections = [c for c in corrections if not _covered(c, corrections)][:3]
    analysis.new_vocab = analysis.new_vocab[:3]
    return analysis


def _covered(broad: Correction, corrections: list[Correction]) -> bool:
    """True if `broad` (often the whole sentence) is fully explained by the more
    specific corrections inside it - then it only repeats them. If it also fixes
    something they don't, it stays."""
    inner = [
        o
        for o in corrections
        if o is not broad
        and _norm(o.original)
        and _norm(o.original) in _norm(broad.original)
        and _norm(o.original) != _norm(broad.original)
    ]
    if not inner:
        return False
    text = broad.original
    for o in inner:
        text = text.replace(o.original, o.corrected)
    return _same(text, broad.corrected)


_ARTICLE = re.compile(r"^(el|la|los|las|un|una)\s+", re.I)


def drop_correctly_used_vocab(analysis: TurnAnalysis, utterance: str) -> TurnAnalysis:
    """Review cards are for words the learner struggled with. Qwen3-8B tends to
    list words they used perfectly ("casa", "fui"); if a term appears in what they
    said and no correction touches it, it was used correctly - drop it."""
    said = _norm(utterance)
    touched = " ".join(_norm(c.original) + " " + _norm(c.corrected) for c in analysis.corrections)
    kept = []
    for item in analysis.new_vocab:
        term = _norm(_ARTICLE.sub("", item.term.strip()))
        if term and term in said and term not in touched:
            continue
        kept.append(item)
    analysis.new_vocab = kept
    return analysis


def _with_rule_findings(corrections: list[Correction], utterance: str) -> list[Correction]:
    """Add rule-detected errors the model missed (see ja_grammar)."""
    out = list(corrections)
    for fix in find_errors(utterance):
        if any(_norm(fix.original) in _norm(c.original) for c in out):
            continue
        out.insert(
            0,
            Correction(
                original=fix.original,
                corrected=fix.corrected,
                explanation=fix.explanation,
                error_type=fix.error_type,
            ),
        )
    return out[:3]


def _norm(text: str) -> str:
    return _IGNORED.sub("", text.casefold())


async def run_analysis(
    llm: LLMProvider,
    lang: LanguageConfig,
    level: str,
    utterance: str,
    goals: tuple[str, ...] | None = None,
) -> TurnAnalysis:
    if not utterance.strip():
        return TurnAnalysis()
    try:
        raw = await llm.complete(
            build_analysis_messages(lang, level, utterance, goals),
            json_mode=True,
            temperature=TEMP_PRECISE,
        )
    except Exception:
        return TurnAnalysis()
    analysis = drop_correctly_used_vocab(parse_analysis_json(raw), utterance)
    if lang.code == "ja":
        analysis.corrections = _with_rule_findings(analysis.corrections, utterance)
        for item in analysis.new_vocab:
            item.reading = reading_of(item.term) or item.reading
    n_goals = len(goals) if goals else 0
    analysis.goals_met = sorted({g for g in analysis.goals_met if 0 <= g < n_goals})
    return analysis
