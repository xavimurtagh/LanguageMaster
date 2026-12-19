import asyncio

from app.languages import LANGUAGES, LEVELS
from app.providers.mock import MockLLM
from app.tutor import onboarding


def ids(*bands_and_counts):
    out = []
    for band, n in bands_and_counts:
        out += [f"{band}.{i}" for i in range(n)]
    return out


def test_can_do_items_cover_every_level():
    items = onboarding.can_do_items()
    assert {i["level"] for i in items} == set(LEVELS)
    assert len({i["id"] for i in items}) == len(items)


def test_nothing_checked_means_a1():
    assert onboarding.level_from_can_do([]) == "A1"


def test_climbs_through_passed_bands():
    assert onboarding.level_from_can_do(ids(("A1", 3), ("A2", 2))) == "A2"
    assert onboarding.level_from_can_do(ids(("A1", 3), ("A2", 3), ("B1", 2))) == "B1"


def test_gap_stops_the_climb():
    # Claims C1 but not A2: noise above the gap is ignored.
    assert onboarding.level_from_can_do(ids(("A1", 3), ("A2", 1), ("C1", 3))) == "A1"


def test_combine_rounds_down_and_handles_missing_sample():
    assert onboarding.combine_levels("B1", None) == "B1"
    assert onboarding.combine_levels("B2", "A2") == "B1"
    assert onboarding.combine_levels("A2", "B1") == "A2"  # midpoint 1.5 -> down
    assert onboarding.combine_levels("A2", "junk") == "A2"


def test_estimate_from_samples_uses_llm_and_skips_empty():
    prompts = [p["prompt"] for p in onboarding.PROMPTS["es"]]
    level = asyncio.run(
        onboarding.estimate_from_samples(MockLLM(), LANGUAGES["es"], prompts, ["Me llamo Ana"])
    )
    assert level == "B1"
    none = asyncio.run(
        onboarding.estimate_from_samples(MockLLM(), LANGUAGES["es"], prompts, ["", "  "])
    )
    assert none is None


def test_estimate_tolerates_prose_wrapped_json():
    class ChattyLLM(MockLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            return 'Sure: {"level_estimate": "A2"} hope it helps'

    level = asyncio.run(
        onboarding.estimate_from_samples(ChattyLLM(), LANGUAGES["ja"], ["Q"], ["こんにちは"])
    )
    assert level == "A2"


def test_seed_summary():
    assert onboarding.seed_summary(None, "") is None
    s = onboarding.seed_summary("travel", "cooking, football")
    assert "travel" in s and "cooking" in s
    assert onboarding.seed_summary("bogus", "anime") == "Interests: anime."


def test_prompts_exist_for_every_language():
    assert set(onboarding.PROMPTS) == set(LANGUAGES)
    assert all(len(p) == 3 for p in onboarding.PROMPTS.values())
