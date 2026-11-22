import asyncio

from app.languages import LANGUAGES, LEVELS
from app.providers.mock import MockLLM
from app.tutor.analysis import run_analysis
from app.tutor.prompts import build_analysis_messages, build_system_prompt
from app.tutor.scenarios import SCENARIOS


def test_every_scenario_is_well_formed_for_every_language():
    for s in SCENARIOS.values():
        assert s.min_level in LEVELS
        assert len(s.goals) == 3
        for code in LANGUAGES:
            assert s.setting_for(code)
            api = s.to_api(code)
            assert api["goals"] == list(s.goals)


def test_roleplay_block_in_system_prompt_only_when_scenario():
    cafe = SCENARIOS["cafe"]
    plain = build_system_prompt(LANGUAGES["es"], "A1")
    role = build_system_prompt(LANGUAGES["ja"], "A1", scenario=cafe)
    assert "ROLEPLAY" not in plain
    assert "ROLEPLAY" in role
    assert cafe.kai_role in role and "Order a drink" in role
    assert "Shibuya" in role  # Japanese setting chosen
    assert "いらっしゃいませ" in role  # model-only register notes reach the prompt


def test_register_notes_never_reach_the_learner_ui():
    for s in SCENARIOS.values():
        for code in LANGUAGES:
            api = s.to_api(code)
            notes = s.notes_for(code)
            assert "kai_notes" not in api
            if notes:
                assert notes not in api["setting"]


def test_analysis_goals_addendum():
    goals = SCENARIOS["cafe"].goals
    msgs = build_analysis_messages(LANGUAGES["es"], "A1", "un café, por favor", goals)
    body = msgs[1]["content"]
    assert "goals_met" in body and "0. Order a drink" in body
    assert "communication, not accuracy" in body
    plain = build_analysis_messages(LANGUAGES["es"], "A1", "hola")
    assert "goals_met" not in plain[1]["content"]


def test_goals_met_sanitized_and_cleared_in_free_chat():
    goals = SCENARIOS["cafe"].goals
    with_goals = asyncio.run(run_analysis(MockLLM(), LANGUAGES["es"], "A1", "un café", goals))
    assert with_goals.goals_met == [0]  # mock's out-of-range 7 dropped
    free = asyncio.run(run_analysis(MockLLM(), LANGUAGES["es"], "A1", "un café"))
    assert free.goals_met == []
