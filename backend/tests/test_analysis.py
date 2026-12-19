import asyncio
import json

from app.languages import LANGUAGES
from app.providers.mock import MockLLM
from app.tutor.analysis import parse_analysis_json, run_analysis

VALID = json.dumps(
    {
        "corrections": [
            {"original": "yo sabo", "corrected": "yo sé", "explanation": "irregular verb"}
        ],
        "new_vocab": [{"term": "saber", "meaning_en": "to know"}],
        "level_estimate": "A2",
    }
)


def test_parses_plain_json():
    a = parse_analysis_json(VALID)
    assert a.corrections[0].corrected == "yo sé"
    assert a.new_vocab[0].term == "saber"
    assert a.level_estimate == "A2"


def test_parses_fenced_json():
    a = parse_analysis_json(f"Sure! Here you go:\n```json\n{VALID}\n```")
    assert a.corrections and a.new_vocab


def test_parses_json_embedded_in_prose():
    a = parse_analysis_json(f"The analysis is {VALID} - hope that helps!")
    assert a.corrections[0].original == "yo sabo"


def test_garbage_degrades_to_empty():
    a = parse_analysis_json("I am sorry, I cannot do that.")
    assert a.corrections == [] and a.new_vocab == [] and a.level_estimate is None


def test_caps_list_lengths():
    data = {
        "corrections": [{"original": str(i), "corrected": f"{i}x"} for i in range(10)],
        "new_vocab": [{"term": str(i)} for i in range(10)],
    }
    a = parse_analysis_json(json.dumps(data))
    assert len(a.corrections) == 3 and len(a.new_vocab) == 3


def test_run_analysis_with_mock_llm():
    a = asyncio.run(run_analysis(MockLLM(), LANGUAGES["es"], "A2", "yo sabo hablar"))
    assert a.corrections[0].corrected == "yo sé"


def test_run_analysis_skips_empty_utterance():
    a = asyncio.run(run_analysis(MockLLM(), LANGUAGES["es"], "A2", "   "))
    assert a.corrections == []


def test_drops_no_op_corrections():
    """Small models "correct" phrases into themselves ("fui -> fui", "no error")."""
    data = {
        "corrections": [
            {"original": "fui", "corrected": "fui", "explanation": "no error"},
            {"original": "Mi casa es grande.", "corrected": "mi casa es grande"},
            {"original": "la problema", "corrected": "el problema", "error_type": "gender"},
            {"original": "", "corrected": "algo"},
        ]
    }
    a = parse_analysis_json(json.dumps(data))
    assert [c.corrected for c in a.corrections] == ["el problema"]


def test_japanese_vocab_readings_come_from_the_furigana_engine():
    """The model may read 市場 as しじょう; the text shows いちば. Cards must match."""

    class LLM:
        async def complete(self, messages, json_mode=False, temperature=None):
            return json.dumps(
                {
                    "corrections": [],
                    "new_vocab": [
                        {"term": "市場", "reading": "しじょう", "meaning_en": "market"},
                        {"term": "ﾃｽﾄXYZ", "reading": "てすと", "meaning_en": "test"},
                    ],
                }
            )

    a = asyncio.run(run_analysis(LLM(), LANGUAGES["ja"], "A1", "いちばへいきます"))
    assert a.new_vocab[0].reading == "いちば"
    assert a.new_vocab[1].reading == "てすと"  # unreadable by the engine: keep the model's


def test_analysis_uses_low_temperature():
    seen = {}

    class LLM:
        async def complete(self, messages, json_mode=False, temperature=None):
            seen["t"] = temperature
            return "{}"

    asyncio.run(run_analysis(LLM(), LANGUAGES["es"], "A2", "hola"))
    assert seen["t"] is not None and seen["t"] <= 0.3


def test_drops_whole_sentence_duplicate_of_specific_corrections():
    data = {
        "corrections": [
            {"original": "sabo", "corrected": "sé", "error_type": "conjugation"},
            {"original": "la problema", "corrected": "el problema", "error_type": "gender"},
            {
                "original": "Yo sabo que la problema es difícil",
                "corrected": "Yo sé que el problema es difícil",
                "error_type": "other",
            },
        ]
    }
    a = parse_analysis_json(json.dumps(data))
    assert [c.original for c in a.corrections] == ["sabo", "la problema"]


def test_vocab_used_correctly_is_not_a_review_card():
    from app.tutor.analysis import drop_correctly_used_vocab

    a = parse_analysis_json(
        json.dumps(
            {
                "corrections": [{"original": "la problema", "corrected": "el problema"}],
                "new_vocab": [
                    {"term": "la casa"},  # used correctly -> drop
                    {"term": "el problema"},  # part of a correction -> keep
                    {"term": "la biblioteca"},  # not said (groped for) -> keep
                ],
            }
        )
    )
    a = drop_correctly_used_vocab(a, "Mi casa es grande pero la problema es el ruido")
    assert [v.term for v in a.new_vocab] == ["el problema", "la biblioteca"]


def test_japanese_correctly_used_vocab_dropped_despite_spacing():
    from app.tutor.analysis import drop_correctly_used_vocab

    a = parse_analysis_json(json.dumps({"corrections": [], "new_vocab": [{"term": "えいが"}]}))
    assert drop_correctly_used_vocab(a, "きのう、ともだちと えいがを みました。").new_vocab == []


def test_analysis_prompt_carries_language_examples():
    from app.tutor.prompts import build_analysis_messages

    es = build_analysis_messages(LANGUAGES["es"], "A2", "hola")[1]["content"]
    ja = build_analysis_messages(LANGUAGES["ja"], "A1", "こんにちは")[1]["content"]
    assert "la comida fue muy bueno" in es and '"new_vocab": []' in es
    assert "ほんが よみました" in ja


def test_keeps_broad_correction_that_fixes_more_than_the_specific_ones():
    data = {
        "corrections": [
            {"original": "la problema", "corrected": "el problema", "error_type": "gender"},
            {
                "original": "Yo sabo que la problema es difícil",
                "corrected": "Yo sé que el problema es difícil",
                "error_type": "other",
            },
        ]
    }
    a = parse_analysis_json(json.dumps(data))
    assert len(a.corrections) == 2  # the sentence-level one also carries sabo -> sé


def test_rule_checker_adds_japanese_errors_the_model_missed():
    class LLM:
        async def complete(self, messages, json_mode=False, temperature=None):
            return '{"corrections": [], "new_vocab": []}'

    a = asyncio.run(
        run_analysis(LLM(), LANGUAGES["ja"], "A1", "えいがを みました。とても たのしいでした。")
    )
    assert [(c.original, c.corrected) for c in a.corrections] == [("たのしいでした", "たのしかったです")]
    assert a.corrections[0].error_type == "conjugation"


def test_rule_checker_does_not_duplicate_a_model_correction():
    class LLM:
        async def complete(self, messages, json_mode=False, temperature=None):
            return json.dumps(
                {"corrections": [{"original": "とても たのしいでした", "corrected": "とても たのしかったです"}]},
                ensure_ascii=False,
            )

    a = asyncio.run(run_analysis(LLM(), LANGUAGES["ja"], "A1", "とても たのしいでした。"))
    assert len(a.corrections) == 1
