from app.languages import LANGUAGES
from app.models import Correction
from app.tutor.prompts import build_analysis_messages, build_system_prompt


def test_system_prompt_carries_language_level_and_voice_rules():
    prompt = build_system_prompt(LANGUAGES["es"], "A1")
    assert "Español" in prompt
    assert "A1" in prompt
    assert "no markdown" in prompt
    assert "recast" in prompt.lower()


def test_japanese_prompt_has_script_guidance_and_no_romaji():
    prompt = build_system_prompt(LANGUAGES["ja"], "A1")
    assert "kana" in prompt
    assert "romaji" in prompt.lower()


def test_recent_corrections_reach_the_prompt():
    corr = [Correction(original="yo sabo", corrected="yo sé")]
    prompt = build_system_prompt(LANGUAGES["es"], "A2", recent_corrections=corr)
    assert "yo sabo" in prompt and "yo sé" in prompt


def test_analysis_messages_reference_utterance_and_schema():
    messages = build_analysis_messages(LANGUAGES["ja"], "B1", "こんにちは")
    assert messages[0]["role"] == "system"
    body = messages[1]["content"]
    assert "こんにちは" in body
    assert '"corrections"' in body and '"new_vocab"' in body
