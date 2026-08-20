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
        async def complete(self, messages, json_mode=False):
            raise RuntimeError("down")

    store.upsert_profile("u1", "es", "A2")
    store.add_turn("u1", "es", "hola", "¡Hola!", [])
    asyncio.run(update_profile_summary(BoomLLM(), store, LANGUAGES["es"], "u1"))
    assert store.get_profile("u1", "es")["summary"] is None
