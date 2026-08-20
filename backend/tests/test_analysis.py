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
        "corrections": [{"original": str(i), "corrected": str(i)} for i in range(10)],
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
