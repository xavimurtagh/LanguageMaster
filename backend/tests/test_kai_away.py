"""Without a language model the app says Kai is away. It used to tell people to try again."""

import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import KAI_AWAY, app
from app.providers.llm_openai_compat import OpenAICompatLLM


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.main.settings.db_path", str(tmp_path / "t.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


@pytest.fixture
def away(client):
    async def no() -> bool:
        return False

    client.app.state.providers[1].available = no
    return client


def test_says_when_kai_is_there(client):
    assert client.get("/api/kai").json() == {"available": True, "later": False}


def test_story_and_talk_say_kai_is_away(away):
    assert away.get("/api/kai").json() == {"available": False, "later": False}
    r = away.post("/api/reading/story", json={"lang": "es", "level": "A1", "topic": "music"})
    assert (r.status_code, r.json()["detail"]) == (503, KAI_AWAY)
    with away.websocket_connect("/ws?lang=es&level=A1") as ws:
        assert ws.receive_json() == {"type": "error", "message": KAI_AWAY}
        assert ws.receive()["type"] == "websocket.close"


@pytest.mark.parametrize("answer, up", [(200, True), (401, True), (502, False), (None, False), ("busy", True)])
def test_looks_for_a_model_server_and_remembers(answer, up):
    asked = []

    def server(request):
        asked.append(request.url.path)
        if answer is None:
            raise httpx.ConnectError("nobody there")
        if answer == "busy":
            raise httpx.ReadTimeout("still thinking")
        return httpx.Response(answer)

    llm = OpenAICompatLLM(Settings())
    llm._client = httpx.AsyncClient(transport=httpx.MockTransport(server))

    async def twice():
        return await llm.available(), await llm.available()

    assert asyncio.run(twice()) == (up, up)
    assert asked == ["/v1/models"]
