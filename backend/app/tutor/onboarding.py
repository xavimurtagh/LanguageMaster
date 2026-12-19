"""Placement onboarding: a CEFR can-do self-assessment plus short open-ended
answers scored by the model, combined conservatively, and a profile seed from the
learner's goal and interests so the first conversation is already personal."""

import json
import re

from app.languages import LEVELS, LanguageConfig
from app.providers.base import TEMP_PRECISE, LLMProvider

# Paraphrased from the CEFR self-assessment grid; three per band.
CAN_DO: dict[str, list[str]] = {
    "A1": [
        "I can greet people and introduce myself",
        "I can ask and answer simple questions about where I live and what I like",
        "I can order food or ask prices using simple phrases",
    ],
    "A2": [
        "I can describe my daily routine and my family in simple sentences",
        "I can talk about what I did last weekend",
        "I can handle simple exchanges in shops, on transport, and in restaurants",
    ],
    "B1": [
        "I can tell a story or describe an experience in some detail",
        "I can give my opinion and explain the reasons for it",
        "I can follow the main points of a clear conversation on familiar topics",
    ],
    "B2": [
        "I can talk spontaneously with native speakers without much strain on either side",
        "I can argue a point of view on a current topic",
        "I can understand most TV news and films in the standard language",
    ],
    "C1": [
        "I can express myself fluently without obviously searching for words",
        "I can use the language flexibly for work or study",
        "I can understand long, complex speech, including implied meaning",
    ],
}

PASS_THRESHOLD = 2  # of 3 statements per band

PROMPTS: dict[str, list[dict[str, str]]] = {
    "es": [
        {"prompt": "Preséntate: ¿cómo te llamas y de dónde eres?", "hint": "Introduce yourself"},
        {"prompt": "¿Qué hiciste el fin de semana pasado?", "hint": "What did you do last weekend?"},
        {
            "prompt": "¿Qué cambiarías de tu ciudad y por qué?",
            "hint": "What would you change about your city, and why?",
        },
    ],
    "ja": [
        {"prompt": "自己紹介をしてください。", "hint": "Introduce yourself"},
        {"prompt": "先週末は何をしましたか？", "hint": "What did you do last weekend?"},
        {
            "prompt": "あなたの町で変えたいことは何ですか？どうしてですか？",
            "hint": "What would you change about your town, and why?",
        },
    ],
}

GOALS = {
    "travel": "Travel",
    "work": "Work or career",
    "family": "Talk with family or a partner",
    "exam": "Pass an exam (DELE / JLPT)",
    "media": "Enjoy shows, music, games, or books",
    "fun": "Just for fun",
}

MAX_INTERESTS_CHARS = 200


def can_do_items() -> list[dict]:
    return [
        {"id": f"{level}.{i}", "level": level, "text": text}
        for level in LEVELS
        for i, text in enumerate(CAN_DO[level])
    ]


def level_from_can_do(checked_ids: list[str]) -> str:
    """Highest band in an unbroken run of passed bands, starting at A1.
    Gaps stop the climb: claiming C1 statements without A2 ones is noise."""
    checked = set(checked_ids)
    level = "A1"
    for band in LEVELS:
        passed = sum(f"{band}.{i}" in checked for i in range(len(CAN_DO[band])))
        if passed < PASS_THRESHOLD:
            break
        level = band
    return level


def combine_levels(can_do_level: str, sample_level: str | None) -> str:
    """Midpoint of the two signals, rounding down: starting slightly easy builds
    confidence, starting too hard raises the anxiety that stops people speaking."""
    if sample_level not in LEVELS:
        return can_do_level
    a, b = LEVELS.index(can_do_level), LEVELS.index(sample_level)
    return LEVELS[(a + b) // 2]


PLACEMENT_SYSTEM = (
    "You are a placement examiner for a language-learning app. "
    "Output STRICT JSON only - no prose, no markdown fences."
)

PLACEMENT_TEMPLATE = """\
A learner of {language} answered short placement prompts (speech-to-text, so ignore casing and punctuation):

{answers}

Estimate their CEFR level from the range of grammar and vocabulary they control and how well they communicate. Unanswered or very short answers suggest a lower level.
Return exactly: {{"level_estimate": "A1|A2|B1|B2|C1"}}"""

_LEVEL_RE = re.compile(r'"level_estimate"\s*:\s*"(A1|A2|B1|B2|C1)"')


async def estimate_from_samples(
    llm: LLMProvider, lang: LanguageConfig, prompts: list[str], answers: list[str]
) -> str | None:
    pairs = [(p, a.strip()) for p, a in zip(prompts, answers) if a and a.strip()]
    if not pairs:
        return None
    formatted = "\n".join(f"Q: {p}\nA: {a}" for p, a in pairs)
    try:
        raw = await llm.complete(
            [
                {"role": "system", "content": PLACEMENT_SYSTEM},
                {
                    "role": "user",
                    "content": PLACEMENT_TEMPLATE.format(
                        language=lang.name_en, answers=formatted
                    ),
                },
            ],
            json_mode=True,
            temperature=TEMP_PRECISE,
        )
    except Exception:
        return None
    try:
        level = json.loads(raw).get("level_estimate")
    except (json.JSONDecodeError, AttributeError):
        m = _LEVEL_RE.search(raw)
        level = m.group(1) if m else None
    return level if level in LEVELS else None


def seed_summary(goal: str | None, interests: str) -> str | None:
    parts = []
    if goal in GOALS:
        parts.append(f"Main goal: {GOALS[goal].lower()}.")
    interests = interests.strip()[:MAX_INTERESTS_CHARS]
    if interests:
        parts.append(f"Interests: {interests}.")
    return " ".join(parts) or None
