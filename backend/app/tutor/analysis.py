import json
import re

from app.languages import LanguageConfig
from app.models import TurnAnalysis
from app.providers.base import LLMProvider
from app.tutor.prompts import build_analysis_messages

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_analysis_json(text: str) -> TurnAnalysis:
    """Small open models sometimes wrap or mangle JSON; degrade to empty, never raise."""
    for candidate in _candidates(text):
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        try:
            analysis = TurnAnalysis.model_validate(data)
        except Exception:
            continue
        analysis.corrections = analysis.corrections[:3]
        analysis.new_vocab = analysis.new_vocab[:3]
        return analysis
    return TurnAnalysis()


def _candidates(text: str):
    text = text.strip()
    yield text
    m = _FENCE_RE.search(text)
    if m:
        yield m.group(1)
    m = _OBJECT_RE.search(text)
    if m:
        yield m.group(0)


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
            build_analysis_messages(lang, level, utterance, goals), json_mode=True
        )
    except Exception:
        return TurnAnalysis()
    analysis = parse_analysis_json(raw)
    n_goals = len(goals) if goals else 0
    analysis.goals_met = sorted({g for g in analysis.goals_met if 0 <= g < n_goals})
    return analysis
