import asyncio
import json

from app.languages import LANGUAGES
from app.tutor.proofread import (
    acceptable_fix,
    in_english,
    proofread,
    quiz_needs_english,
)
from app.tutor.reading import Reading

ES, JA = LANGUAGES["es"], LANGUAGES["ja"]


def es_story(**over) -> Reading:
    data = {
        "title": "El mercado",
        "paragraphs": ["La vendedora es muy simpático.", "Ana compra pan y fruta."],
        "glossary": [{"term": "la vendedora", "meaning_en": "seller"}],
        "questions": [
            {"question": "What does Ana buy?", "options": ["Bread and fruit", "Fish", "Milk"], "answer": 0}
        ],
    }
    data.update(over)
    return Reading.model_validate(data)


def ja_story() -> Reading:
    # The real A1 story from docs/REAL_MODELS.md, error and Japanese quiz included.
    return Reading.model_validate(
        {
            "title": "きのうのできごと",
            "paragraphs": ["ともだちとおかしとみかんを買いました。", "みかんは、おいしいかったです。"],
            "glossary": [],
            "questions": [
                {"question": "みかんはどんな味でしたか？", "options": ["まずい", "おいしい", "苦い"], "answer": 1}
            ],
        }
    )


class FakeLLM:
    """proposals: {sentence substring: corrected sentence}; verdict: the A/B answer."""

    def __init__(self, proposals=None, verdict="B", translation=None):
        self.proposals = proposals or {}
        self.verdict = verdict
        self.translation = translation
        self.systems: list[str] = []

    async def complete(self, messages, json_mode=False, temperature=None):
        system = messages[0]["content"]
        self.systems.append(system)
        assert temperature is not None and temperature <= 0.3
        if "proofreader" in system:
            lines = [l for l in messages[1]["content"].splitlines() if l[:1].isdigit() and ". " in l]
            # only the numbered sentences of the story, not the worked example
            story = lines[: len(lines) - 3]
            out = []
            for line in story:
                n, sentence = line.split(". ", 1)
                fixed = next((v for k, v in self.proposals.items() if k in sentence), None)
                out.append({"n": int(n), "ok": True} if fixed is None else {"n": int(n), "ok": False, "fixed": fixed, "why": "agreement"})
            return json.dumps({"sentences": out}, ensure_ascii=False)
        if "grammar judge" in system:
            return json.dumps({"answer": self.verdict})
        return json.dumps(self.translation or {}, ensure_ascii=False)


# --------------------------------------------------------------------------- guards


def test_accepts_a_small_real_fix():
    assert acceptable_fix(es_story(), "La vendedora es muy simpático.", "La vendedora es muy simpática.")


def test_rejects_fixes_that_are_not_in_the_text_or_are_no_ops():
    story = es_story()
    assert not acceptable_fix(story, "El perro es alto.", "El perro es alta.")  # not in the text
    assert not acceptable_fix(story, "La vendedora es muy simpático.", "la vendedora es muy simpático")  # no-op
    assert not acceptable_fix(story, "", "algo")


def test_rejects_rewrites_disguised_as_fixes():
    story = es_story()
    assert not acceptable_fix(
        story, "Ana compra pan y fruta.", "Ana va al mercado todos los sábados y compra muchas cosas."
    )


# --------------------------------------------------------------------------- pipeline


def test_rules_fix_japanese_story_without_trusting_the_model():
    llm = FakeLLM(translation={"questions": [{"question": "How did the oranges taste?", "options": ["Bad", "Delicious", "Bitter"]}]})
    fixed, report = asyncio.run(proofread(llm, JA, "A1", ja_story()))
    assert "おいしかったです" in fixed.paragraphs[1]
    assert report.fixes[0] == {
        "original": "おいしいかった",
        "corrected": "おいしかった",
        "why": "past of an i-adjective: drop い, add かった",
        "by": "rule",
    }


def test_a1_quiz_in_japanese_is_translated_and_answer_kept():
    llm = FakeLLM(
        translation={"questions": [{"question": "How did the oranges taste?", "options": ["Bad", "Delicious", "Bitter"]}]}
    )
    fixed, report = asyncio.run(proofread(llm, JA, "A1", ja_story()))
    q = fixed.questions[0]
    assert q.question == "How did the oranges taste?" and q.options[1] == "Delicious"
    assert q.answer == 1 and report.questions_translated


def test_bad_translation_keeps_the_original_quiz():
    llm = FakeLLM(translation={"questions": [{"question": "Taste?", "options": ["Bad"]}]})  # lost options
    fixed, report = asyncio.run(proofread(llm, JA, "A1", ja_story()))
    assert fixed.questions[0].question == "みかんはどんな味でしたか？"
    assert not report.questions_translated


def test_verified_fix_is_applied_and_reported():
    llm = FakeLLM(proposals={"simpático": "La vendedora es muy simpática."})
    fixed, report = asyncio.run(proofread(llm, ES, "A2", es_story()))
    assert fixed.paragraphs[0] == "La vendedora es muy simpática."
    assert report.fixes == [
        {
            "original": "La vendedora es muy simpático.",
            "corrected": "La vendedora es muy simpática.",
            "why": "agreement",
            "by": "proofreader",
        }
    ]
    assert any("grammar judge" in s for s in llm.systems)
    assert not any("quizzes" in s for s in llm.systems)  # English quiz: no translation call


def test_fix_rejected_by_the_check_leaves_correct_text_alone():
    """Qwen3-8B changed correct いぬに あいました to いぬと あいました; the A-or-B
    check keeps the original when A is already correct."""
    llm = FakeLLM(proposals={"compra pan": "Ana compra el pan y fruta."}, verdict="A")
    fixed, report = asyncio.run(proofread(llm, ES, "A2", es_story()))
    assert fixed.paragraphs == es_story().paragraphs
    assert report.fixes == [] and report.rejected == 1


def test_every_sentence_gets_a_verdict_request():
    llm = FakeLLM()
    asyncio.run(proofread(llm, ES, "A2", es_story()))
    prompt_systems = [s for s in llm.systems if "proofreader" in s]
    assert len(prompt_systems) == 1


def test_hallucinated_or_oversized_fixes_are_ignored():
    llm = FakeLLM(
        proposals={
            "compra pan": "Ana va al mercado central todos los sábados y compra muchísimas cosas.",
        }
    )
    fixed, report = asyncio.run(proofread(llm, ES, "A2", es_story()))
    assert fixed.paragraphs == es_story().paragraphs and report.fixes == []
    assert not any("grammar judge" in s for s in llm.systems)  # never reached the check


def test_broken_proofreader_output_changes_nothing():
    class Broken:
        async def complete(self, messages, json_mode=False, temperature=None):
            return "sorry, I can't"

    fixed, report = asyncio.run(proofread(Broken(), ES, "A2", es_story()))
    assert fixed == es_story() and report.fixes == []


# --------------------------------------------------------------------------- quiz language


def test_quiz_language_detection():
    assert in_english("What does Ana buy?", ES)
    assert not in_english("¿Qué compra Ana?", ES)
    assert not in_english("¿Dónde está el perro?", ES)
    assert in_english("Where is the dog?", JA)
    assert not in_english("犬はどこですか？", JA)


def test_quiz_must_be_english_only_at_a_levels():
    spanish_quiz = es_story(
        questions=[{"question": "¿Qué compra Ana?", "options": ["Pan", "Pescado"], "answer": 0}]
    )
    assert quiz_needs_english(spanish_quiz, ES, "A2")
    assert not quiz_needs_english(spanish_quiz, ES, "B1")  # target-language quiz is input from B1
    assert not quiz_needs_english(es_story(), ES, "A1")


# --------------------------------------------------------------------------- sense check

from app.tutor.proofread import review  # noqa: E402


class SenseLLM(FakeLLM):
    """Judges stories by a marker word; everything else as FakeLLM."""

    def __init__(self, nonsense_marker="bicicleta abuela", **kw):
        super().__init__(**kw)
        self.marker = nonsense_marker
        self.sense_calls = 0

    async def complete(self, messages, json_mode=False, temperature=None):
        if "editor of graded readers" in messages[0]["content"]:
            self.sense_calls += 1
            bad = self.marker in messages[1]["content"]
            return json.dumps(
                {"english": "Ana buys bread.", "makes_sense": not bad, "problem": "a grandmother is a bicycle" if bad else ""}
            )
        return await super().complete(messages, json_mode, temperature)


def nonsense_story() -> Reading:
    return es_story(paragraphs=["Su bicicleta abuela come pan.", "Ana compra pan y fruta."])


def test_nonsense_is_rewritten_once_with_the_problem_as_feedback():
    llm = SenseLLM()
    seen = []

    async def rewrite(problem):
        seen.append(problem)
        return es_story(paragraphs=["Ana compra pan y fruta.", "Después vuelve a casa."])

    fixed, report = asyncio.run(review(llm, ES, "A2", nonsense_story(), rewrite))
    assert seen == ["a grandmother is a bicycle"]
    assert fixed.paragraphs[1] == "Después vuelve a casa."
    assert report.rewrites == 1 and report.sense_ok is True
    assert report.translation == "Ana buys bread."


def test_sensible_story_is_not_rewritten():
    calls = []

    async def rewrite(problem):
        calls.append(problem)
        return None

    fixed, report = asyncio.run(review(SenseLLM(), ES, "A2", es_story(), rewrite))
    assert calls == [] and report.rewrites == 0 and report.sense_ok is True


def test_still_nonsense_after_rewrite_is_flagged_honestly():
    async def rewrite(problem):
        return nonsense_story()

    fixed, report = asyncio.run(review(SenseLLM(), ES, "A2", nonsense_story(), rewrite))
    assert report.sense_ok is False and report.sense_problem == "a grandmother is a bicycle"
    assert report.translation == ""  # don't present a translation of nonsense


def test_failed_sense_check_does_not_block_the_text():
    class NoJudge(FakeLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            if "editor of graded readers" in messages[0]["content"]:
                return "I cannot"
            return await super().complete(messages, json_mode, temperature)

    fixed, report = asyncio.run(review(NoJudge(), ES, "A2", es_story(), None))
    assert report.sense_ok is None and fixed.paragraphs == es_story().paragraphs
