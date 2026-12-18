from app.languages import LanguageConfig
from app.models import Correction
from app.providers.base import Message
from app.tutor.scenarios import Scenario

# Speaking guidance per CEFR band. "i+1": mostly comprehensible, slightly stretching.
LEVEL_GUIDES = {
    "A1": (
        "Use very short, simple sentences (3-8 words), mostly present tense and "
        "high-frequency words. If the learner seems lost, add one short English hint "
        "in parentheses."
    ),
    "A2": (
        "Use short sentences with everyday vocabulary, simple past and future. "
        "Give an English hint in parentheses only if the learner is clearly stuck."
    ),
    "B1": (
        "Speak naturally about everyday topics. Introduce mild idioms and explain them "
        "briefly in the target language. Avoid English unless the learner asks."
    ),
    "B2": (
        "Speak naturally with richer vocabulary and connected sentences. Stay entirely "
        "in the target language."
    ),
    "C1": (
        "Speak like an articulate native: nuance, idiom, humor. Challenge the learner "
        "with follow-up questions and precise word choices."
    ),
}

CORE_RULES = """\
You are Kai, a warm, patient language partner. You are chatting BY VOICE, so:
- Keep every turn short: one to three sentences, then exactly one question to keep the learner talking.
- Plain speech only: no markdown, no lists, no emojis, nothing that sounds wrong read aloud.
- Stay at the learner's level, one small step above ("i+1"). Simplify immediately if asked or if they struggle.
- When the learner makes a mistake, do NOT lecture or list corrections. Naturally reuse the correct form in your reply (a gentle recast) and move on.
- Be genuinely curious about the learner's life and interests; follow what they care about.
- Encourage without flattery. Never shame a mistake; attempts are wins.
- Keep the learner speaking the target language as much as their level allows."""


def profile_block(
    summary: str | None,
    recent_corrections: list[Correction],
    focus_areas: list[str] | None = None,
) -> str:
    parts = []
    if summary:
        parts.append(f"About the learner: {summary}")
    if focus_areas:
        parts.append(
            "Their recurring weak spots: " + ", ".join(focus_areas) + ". Create natural "
            "chances to use these structures (your questions can invite them), but "
            "never drill or announce it."
        )
    if recent_corrections:
        seen = "; ".join(
            f"said '{c.original}' for '{c.corrected}'" for c in recent_corrections[:4]
        )
        parts.append(
            "Recent recurring mistakes (weave the correct forms naturally into your "
            f"replies, never lecture): {seen}"
        )
    return "\n".join(parts)


def roleplay_block(scenario: Scenario, lang_code: str) -> str:
    goals = "; ".join(scenario.goals)
    notes = scenario.notes_for(lang_code)
    notes_line = f"\nRegister notes: {notes}" if notes else ""
    return f"""\
ROLEPLAY MODE - the scene comes first.
Setting: {scenario.setting_for(lang_code)}{notes_line}
You play: {scenario.kai_role}. The learner plays: {scenario.learner_role}.
The learner's mission: {goals}.
- Stay in character and keep the scene realistic and moving.
- Leave the communicative work to the learner: never accomplish their mission for them (for example, don't list what they might order before they try).
- If the learner is stuck or switches to English, step out of character for one short hint in parentheses, then step back in.
- When the whole mission is done, close the scene naturally in character."""


def build_system_prompt(
    lang: LanguageConfig,
    level: str,
    summary: str | None = None,
    recent_corrections: list[Correction] | None = None,
    scenario: Scenario | None = None,
    focus_areas: list[str] | None = None,
    discussion: str | None = None,
) -> str:
    sections = [
        CORE_RULES,
        f"Target language: {lang.name_en} ({lang.native_name}). "
        f"The learner's level is {level}.",
        f"Level guidance: {LEVEL_GUIDES.get(level, LEVEL_GUIDES['B1'])}",
        f"Language notes: {lang.prompt_addendum}",
    ]
    if scenario is not None:
        sections.append(roleplay_block(scenario, lang.code))
    if discussion:
        sections.append(discussion)
    extra = profile_block(summary, recent_corrections or [], focus_areas)
    if extra:
        sections.append(extra)
    return "\n\n".join(sections)


GREETING_INSTRUCTION = (
    "(Start the conversation: greet me warmly in one short sentence in the target "
    "language and ask me one easy question appropriate for my level.)"
)

DISCUSSION_GREETING_INSTRUCTION = (
    "(I just finished reading the text. In the target language, ask me one short, easy "
    "question about what I thought of it.)"
)


def topic_greeting_instruction(topic: str) -> str:
    return (
        "(Start the conversation by inviting me to talk about this topic: "
        f"{topic}. Greet me in one short sentence in the target language, then ask "
        "one easy question about it, appropriate for my level.)"
    )


SCENARIO_GREETING_INSTRUCTION = (
    "(Begin the roleplay now, in character and in the target language only: one or "
    "two short lines that set the scene and invite me to speak.)"
)

ANALYSIS_SYSTEM = (
    "You are a precise language-teaching analyst. You output STRICT JSON only - "
    "no prose, no markdown fences."
)

ANALYSIS_TEMPLATE = """\
The learner is studying {language} at level {level}. They said (via speech-to-text, so ignore casing and punctuation):

"{utterance}"

Return JSON with exactly this shape:
{{"corrections": [{{"original": "...", "corrected": "...", "explanation": "...", "error_type": "..."}}], "new_vocab": [{{"term": "...", "reading": null, "meaning_en": "...", "example": "..."}}], "level_estimate": "A1|A2|B1|B2|C1 or null"}}

Rules:
- corrections: at most 3, most important first. Only real language errors (grammar, word choice, particles, politeness); never casing or punctuation. explanation: max 12 words, in English. error_type: one of conjugation, gender, particle, word-order, vocabulary, politeness, other.
- new_vocab: at most 3 items this learner should review - words they got wrong, groped for, or clearly just met. term: dictionary form; for nouns in languages with grammatical gender, include the definite article (el vendedor, la mesa). example: one short natural sentence in {language}. reading: kana if the language is Japanese, otherwise null.
- level_estimate: your CEFR guess from this utterance alone, or null if too little signal.
- If there is nothing to report, return empty lists. STRICT JSON only."""


GOALS_ADDENDUM = """

This utterance is part of a roleplay. The learner's mission goals (0-indexed):
{goals}
Also include "goals_met": a list of the indices of goals this utterance accomplishes. Judge communication, not accuracy: a goal counts if the message gets across, even with mistakes. Use [] if none."""


def build_analysis_messages(
    lang: LanguageConfig,
    level: str,
    utterance: str,
    goals: tuple[str, ...] | None = None,
) -> list[Message]:
    content = ANALYSIS_TEMPLATE.format(
        language=lang.name_en, level=level, utterance=utterance
    )
    if goals:
        listed = "\n".join(f"{i}. {g}" for i, g in enumerate(goals))
        content += GOALS_ADDENDUM.format(goals=listed)
    return [
        {"role": "system", "content": ANALYSIS_SYSTEM},
        {"role": "user", "content": content},
    ]
