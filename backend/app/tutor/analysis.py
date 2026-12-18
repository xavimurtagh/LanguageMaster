from app.languages import LanguageConfig
from app.models import TurnAnalysis
from app.providers.base import LLMProvider
from app.tutor.jsonparse import extract_json
from app.tutor.prompts import build_analysis_messages


def parse_analysis_json(text: str) -> TurnAnalysis:
    """Small open models sometimes wrap or mangle JSON; degrade to empty, never raise."""
    data = extract_json(text)
    if data is None:
        return TurnAnalysis()
    try:
        analysis = TurnAnalysis.model_validate(data)
    except Exception:
        return TurnAnalysis()
    analysis.corrections = analysis.corrections[:3]
    analysis.new_vocab = analysis.new_vocab[:3]
    return analysis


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
