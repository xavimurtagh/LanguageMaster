"""Reviewing graded texts before a learner sees them: sense, grammar, quiz.

A graded reader that contains a mistake teaches the mistake. On real models an
A1 story said おいしいかったです (should be おいしかったです) and wrote its quiz in
Japanese although A1-A2 quizzes must be in English. Three layers, cheapest and
surest first:

1. Rules (Japanese): ja_grammar fixes i-adjective past-tense errors exactly.
2. LLM proofreader: returns a short list of fixes, not a rewrite, so it is cheap
   on a CPU and can't drift the story. Fixes are applied in code only if the
   "wrong" text really exists and the change is small.
3. Quiz language: at A1-A2 questions must be in English, so the question never
   blocks comprehension. Checked in code; a targeted call translates if needed.

Before all that, a sense check: Qwen3-8B also wrote grammatical nonsense ("the
fireworks were father, grandfather and grandmother"). Asked directly, it judged
that story fine; asked to translate it into English first and then judge, it
caught it 2/2 and passed sensible stories 4/4. A story that fails is rewritten
once with the problem as feedback.
"""

import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from app.languages import LanguageConfig
from app.providers.base import TEMP_PRECISE, LLMProvider
from app.tutor.ja_grammar import find_errors
from app.tutor.jsonparse import extract_json
from app.tutor.reading import Reading

MAX_FIXES = 8


@dataclass
class ProofreadReport:
    fixes: list[dict] = field(default_factory=list)  # {"original", "corrected", "why", "by"}
    questions_translated: bool = False
    rejected: int = 0  # proposed fixes the A-or-B check turned down
    sense_ok: bool | None = None  # None: the check itself failed to run
    sense_problem: str = ""
    rewrites: int = 0
    translation: str = ""  # rough English, from the sense check

    def to_dict(self) -> dict:
        return {
            "fixes": self.fixes,
            "questions_translated": self.questions_translated,
            "rejected": self.rejected,
            "sense_ok": self.sense_ok,
            "sense_problem": self.sense_problem,
            "rewrites": self.rewrites,
            "translation": self.translation,
        }


# --------------------------------------------------------------------------- text access


def _texts(reading: Reading) -> list[str]:
    out = [reading.title, *reading.paragraphs]
    for q in reading.questions:
        out.append(q.question)
        out.extend(q.options)
    out.extend(g.term for g in reading.glossary)
    return out


def _replace_everywhere(reading: Reading, original: str, corrected: str) -> Reading:
    def fix(s: str) -> str:
        return s.replace(original, corrected)

    reading.title = fix(reading.title)
    reading.paragraphs = [fix(p) for p in reading.paragraphs]
    for q in reading.questions:
        q.question = fix(q.question)
        q.options = [fix(o) for o in q.options]
    for g in reading.glossary:
        g.term = fix(g.term)
    return reading


def _occurs(reading: Reading, text: str) -> bool:
    return any(text in s for s in _texts(reading))


# --------------------------------------------------------------------------- 1. rules


def rule_fixes(reading: Reading, lang: LanguageConfig, report: ProofreadReport) -> Reading:
    if lang.code != "ja":
        return reading
    seen: set[str] = set()
    for s in _texts(reading):
        for fix in find_errors(s):
            if fix.original in seen:
                continue
            seen.add(fix.original)
            reading = _replace_everywhere(reading, fix.original, fix.corrected)
            report.fixes.append(
                {
                    "original": fix.original,
                    "corrected": fix.corrected,
                    "why": fix.explanation,
                    "by": "rule",
                }
            )
    return reading


# --------------------------------------------------------------------------- 2. LLM proofreader
#
# Measured on Qwen3-8B: shown a whole story and asked for "the mistakes", it fixed
# the most obvious one and stopped (missed 1 of 2 Spanish errors and the Japanese
# particle error in 3/3 runs), and it "fixed" correct text (いぬに あいました ->
# いぬと あいました) in 2/3 runs. So: (a) it must give a verdict on every numbered
# sentence, which stops it quitting early, and (b) each proposed fix is checked by
# a second, easier question - "which is correct, A or B?" - and kept only if the
# proposal wins. When both are fine, the original stays.

PROOFREAD_SYSTEM = (
    "You are a meticulous proofreader of graded readers for language learners. "
    "Output STRICT JSON only - no prose, no markdown fences."
)

PROOFREAD_TEMPLATE = """These sentences come from a {level} graded reader in {language}. Learners copy what they read, so a mistake here teaches the mistake.

{numbered}

Check EVERY sentence, one by one, for real mistakes: grammar (agreement, conjugation, particles, articles), spelling, or a clearly wrong word. Correct sentences stay as they are - do not change style, word choice or difficulty.
Return one entry per sentence, in order:
{{"sentences": [{{"n": 1, "ok": true}}, {{"n": 2, "ok": false, "fixed": "<the whole sentence, corrected>", "why": "<max 8 words, English>"}}]}}

Example:
{example}"""

# Worked examples, not rules (see docs/REAL_MODELS.md). Deliberately unlike the
# harness's seeded errors.
PROOFREAD_EXAMPLES = {
    "es": (
        "1. La niña estaba muy contento.\n2. Después comió una manzana.\n3. Los perros corre en el jardín.\n"
        '{"sentences": [{"n": 1, "ok": false, "fixed": "La niña estaba muy contenta.", '
        '"why": "adjective agrees with niña"}, {"n": 2, "ok": true}, {"n": 3, "ok": false, '
        '"fixed": "Los perros corren en el jardín.", "why": "plural subject needs corren"}]}'
    ),
    "ja": (
        "1. あさ、でんしゃが のりました。\n2. かいしゃへ いきました。\n3. ひるごはんに パンを たべました。\n"
        '{"sentences": [{"n": 1, "ok": false, "fixed": "あさ、でんしゃに のりました。", '
        '"why": "のる takes に"}, {"n": 2, "ok": true}, {"n": 3, "ok": true}]}'
    ),
}

MAX_SENTENCES = 40


def _sentences(reading: Reading) -> list[str]:
    from app.tutor.chunking import split_sentences

    out: list[str] = []
    for text in [reading.title, *reading.paragraphs, *(q.question for q in reading.questions)]:
        for sentence in split_sentences(text):
            if sentence.strip() and sentence not in out:
                out.append(sentence)
    return out[:MAX_SENTENCES]


def build_proofread_messages(lang: LanguageConfig, level: str, sentences: list[str]) -> list[dict]:
    numbered = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(sentences))
    return [
        {"role": "system", "content": PROOFREAD_SYSTEM},
        {
            "role": "user",
            "content": PROOFREAD_TEMPLATE.format(
                level=level,
                language=lang.name_en,
                numbered=numbered,
                example=PROOFREAD_EXAMPLES.get(lang.code, PROOFREAD_EXAMPLES["es"]),
            ),
        },
    ]


VERIFY_SYSTEM = (
    "You are a careful native-speaker grammar judge. "
    "Output STRICT JSON only - no prose, no markdown fences."
)


def build_verify_messages(lang: LanguageConfig, original: str, corrected: str) -> list[dict]:
    return [
        {"role": "system", "content": VERIFY_SYSTEM},
        {
            "role": "user",
            "content": (
                f"Two versions of a {lang.name_en} sentence:\n"
                f"A: {original}\nB: {corrected}\n"
                "Is A grammatically wrong, so that B is needed? If A is already correct "
                "(even if B is also fine), answer A. If A has a real mistake that B fixes, "
                "answer B. If both are wrong, answer neither.\n"
                'Return exactly: {"answer": "A" | "B" | "neither"}'
            ),
        },
    ]


_IGNORED = re.compile(r"[\W_]+", re.UNICODE)


def _norm(s: str) -> str:
    return _IGNORED.sub("", s.casefold())


def acceptable_fix(reading: Reading, original: str, corrected: str) -> bool:
    """Guards against a proofreader that rewrites instead of fixing: the original
    must exist, and the correction must be a small edit of it."""
    import difflib

    original, corrected = original.strip(), corrected.strip()
    if not original or not corrected or _norm(original) == _norm(corrected):
        return False
    if len(original) > 300 or not _occurs(reading, original):
        return False
    if abs(len(corrected) - len(original)) > max(6, len(original) // 3):
        return False
    return difflib.SequenceMatcher(None, original, corrected).ratio() >= 0.75


async def _verified(llm: LLMProvider, lang: LanguageConfig, original: str, corrected: str) -> bool:
    try:
        raw = await llm.complete(
            build_verify_messages(lang, original, corrected),
            json_mode=True,
            temperature=TEMP_PRECISE,
        )
    except Exception:
        return False
    data = extract_json(raw)
    return isinstance(data, dict) and str(data.get("answer", "")).strip().upper() == "B"


async def llm_fixes(
    llm: LLMProvider,
    lang: LanguageConfig,
    level: str,
    reading: Reading,
    report: ProofreadReport,
) -> Reading:
    sentences = _sentences(reading)
    if not sentences:
        return reading
    try:
        raw = await llm.complete(
            build_proofread_messages(lang, level, sentences),
            json_mode=True,
            temperature=TEMP_PRECISE,
        )
    except Exception:
        return reading
    data = extract_json(raw)
    verdicts = data.get("sentences") if isinstance(data, dict) else None
    if not isinstance(verdicts, list):
        return reading
    proposals: list[tuple[str, str, str]] = []
    for v in verdicts:
        if not isinstance(v, dict) or v.get("ok") is not False:
            continue
        try:
            original = sentences[int(v.get("n")) - 1]
        except (TypeError, ValueError, IndexError):
            continue
        corrected = str(v.get("fixed") or "").strip()
        if acceptable_fix(reading, original, corrected):
            proposals.append((original, corrected, str(v.get("why") or "")[:80]))
    for original, corrected, why in proposals[:MAX_FIXES]:
        if not await _verified(llm, lang, original, corrected):
            report.rejected += 1
            continue
        reading = _replace_everywhere(reading, original, corrected)
        report.fixes.append(
            {"original": original, "corrected": corrected, "why": why, "by": "proofreader"}
        )
    return reading


# --------------------------------------------------------------------------- 3. quiz language

_JA_SCRIPT = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
_ES_MARKERS = re.compile(
    r"[¿¡ñ]|\b(qué|que|dónde|donde|cuándo|cuando|quién|quien|por qué|cómo|cuál|"
    r"el|la|los|las|del|es|está|son|en|de|un|una|y)\b",
    re.I,
)
_EN_MARKERS = re.compile(
    r"\b(what|where|when|who|why|how|which|does|did|do|is|are|was|the|a|an|of|to|in)\b",
    re.I,
)


def in_english(text: str, lang: LanguageConfig) -> bool:
    if lang.code == "ja":
        return not _JA_SCRIPT.search(text)
    return len(_EN_MARKERS.findall(text)) >= len(_ES_MARKERS.findall(text))


def quiz_needs_english(reading: Reading, lang: LanguageConfig, level: str) -> bool:
    if level not in ("A1", "A2") or not reading.questions:
        return False
    return not all(in_english(q.question, lang) for q in reading.questions)


TRANSLATE_SYSTEM = (
    "You translate reading-comprehension quizzes into English. "
    "Output STRICT JSON only - no prose, no markdown fences."
)


async def translate_quiz(
    llm: LLMProvider, lang: LanguageConfig, reading: Reading, report: ProofreadReport
) -> Reading:
    quiz = [{"question": q.question, "options": q.options} for q in reading.questions]
    content = (
        f"Translate these {lang.name_en} comprehension questions and their options into "
        "simple English. Keep the same order and the same number of options; names "
        "stay as they are.\n"
        f"{json.dumps(quiz, ensure_ascii=False)}\n"
        'Return exactly: {"questions": [{"question": "...", "options": ["...", "..."]}]}'
    )
    try:
        raw = await llm.complete(
            [{"role": "system", "content": TRANSLATE_SYSTEM}, {"role": "user", "content": content}],
            json_mode=True,
            temperature=TEMP_PRECISE,
        )
    except Exception:
        return reading
    data = extract_json(raw)
    out = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(out, list) or len(out) != len(reading.questions):
        return reading
    for q, t in zip(reading.questions, out):
        if not isinstance(t, dict):
            return reading
        options = t.get("options")
        if not isinstance(options, list) or len(options) != len(q.options):
            return reading
        if not str(t.get("question") or "").strip():
            return reading
    for q, t in zip(reading.questions, out):
        q.question = str(t["question"]).strip()
        q.options = [str(o).strip() for o in t["options"]]
    report.questions_translated = True
    return reading


# --------------------------------------------------------------------------- 0. sense check

SENSE_SYSTEM = (
    "You are an editor of graded readers for language learners. "
    "Output STRICT JSON only - no prose, no markdown fences."
)


@dataclass
class SenseVerdict:
    ok: bool
    problem: str
    english: str


def build_sense_messages(reading: Reading) -> list[dict]:
    body = "\n".join(reading.paragraphs)
    return [
        {"role": "system", "content": SENSE_SYSTEM},
        {
            "role": "user",
            "content": (
                f"A learner will read this short text:\n<<<\n{body}\n>>>\n"
                "First translate it into plain English, sentence by sentence, exactly "
                "as written (do not repair it). Then judge the English: do the events "
                "follow logically, with no absurd or impossible statements (things "
                "acting as people when they cannot, contradictions, sentences that mean "
                "nothing)? Simple and plain is fine.\n"
                'Return exactly: {"english": "...", "makes_sense": true|false, '
                '"problem": "<the worst problem in max 12 words, or empty>"}'
            ),
        },
    ]


async def sense_check(llm: LLMProvider, reading: Reading) -> SenseVerdict | None:
    try:
        raw = await llm.complete(
            build_sense_messages(reading), json_mode=True, temperature=TEMP_PRECISE
        )
    except Exception:
        return None
    data = extract_json(raw)
    if not isinstance(data, dict) or not isinstance(data.get("makes_sense"), bool):
        return None
    return SenseVerdict(
        ok=data["makes_sense"],
        problem=str(data.get("problem") or "")[:120],
        english=str(data.get("english") or "")[:4000],
    )


# --------------------------------------------------------------------------- pipeline

Rewrite = Callable[[str], Awaitable[Reading | None]]


async def review(
    llm: LLMProvider,
    lang: LanguageConfig,
    level: str,
    reading: Reading,
    rewrite: Rewrite | None = None,
) -> tuple[Reading, ProofreadReport]:
    """Sense check (rewrite once if it fails), then proofread."""
    report = ProofreadReport()
    verdict = await sense_check(llm, reading)
    if verdict is not None and not verdict.ok and rewrite is not None:
        retry = await rewrite(verdict.problem)
        if retry is not None:
            report.rewrites = 1
            retry_verdict = await sense_check(llm, retry)
            reading = retry
            verdict = retry_verdict or SenseVerdict(False, verdict.problem, "")
    if verdict is not None:
        report.sense_ok = verdict.ok
        report.sense_problem = "" if verdict.ok else verdict.problem
        report.translation = verdict.english if verdict.ok else ""
    return await proofread(llm, lang, level, reading, report)


async def proofread(
    llm: LLMProvider,
    lang: LanguageConfig,
    level: str,
    reading: Reading,
    report: ProofreadReport | None = None,
) -> tuple[Reading, ProofreadReport]:
    report = report or ProofreadReport()
    reading = rule_fixes(reading, lang, report)
    reading = await llm_fixes(llm, lang, level, reading, report)
    reading = rule_fixes(reading, lang, report)  # in case a proofreader fix introduced one
    if quiz_needs_english(reading, lang, level):
        reading = await translate_quiz(llm, lang, reading, report)
    return reading, report
