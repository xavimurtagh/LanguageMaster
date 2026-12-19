import asyncio

import pytest

from app.languages import LANGUAGES
from app.providers.mock import MockLLM
from app.store import Store
from app.tutor.memory import update_profile_summary


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "mem.db"))


def test_summary_written_after_conversation(store):
    store.upsert_profile("u1", "es", "A2")
    store.add_turn("u1", "es", "me gusta viajar", "¡Qué bueno! ¿Adónde?", [])
    asyncio.run(update_profile_summary(MockLLM(), store, LANGUAGES["es"], "u1"))
    profile = store.get_profile("u1", "es")
    assert profile["summary"] == MockLLM.PROFILE_SUMMARY
    assert profile["level"] == "A2"


def test_no_turns_means_no_summary(store):
    store.upsert_profile("u1", "es", "A2")
    asyncio.run(update_profile_summary(MockLLM(), store, LANGUAGES["es"], "u1"))
    assert store.get_profile("u1", "es")["summary"] is None


def test_llm_failure_is_swallowed(store):
    class BoomLLM(MockLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            raise RuntimeError("down")

    store.upsert_profile("u1", "es", "A2")
    store.add_turn("u1", "es", "hola", "¡Hola!", [])
    asyncio.run(update_profile_summary(BoomLLM(), store, LANGUAGES["es"], "u1"))
    assert store.get_profile("u1", "es")["summary"] is None


from app.tutor.memory import drop_invented_numbers  # noqa: E402


def test_drops_an_age_the_learner_never_gave():
    convo = "Learner: Hola, me llamo Marta y soy enfermera en Sevilla."
    assert drop_invented_numbers("Marta, 25, nurse in Sevilla.", convo) == "Marta, nurse in Sevilla."
    assert drop_invented_numbers("Marta, 25 years old, nurse.", convo) == "Marta, nurse."


def test_keeps_numbers_that_were_said():
    convo = "Learner: Tengo 3 gatos y trabajo 40 horas."
    assert drop_invented_numbers("Has 3 cats; works 40 hours.", convo) == "Has 3 cats; works 40 hours."
