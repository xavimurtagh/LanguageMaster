import json

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.main import app
from app.providers.mock import MockLLM
from tests.conftest import stranger, uid


class SpyLLM(MockLLM):
    """Records every prompt so tests can assert on what Kai actually receives."""

    def __init__(self, goals_met=None):
        self.calls: list[list[dict]] = []
        self.goals_met = goals_met

    async def stream_chat(self, messages):
        self.calls.append(messages)
        async for chunk in super().stream_chat(messages):
            yield chunk

    async def complete(self, messages, json_mode=False, temperature=None):
        self.calls.append(messages)
        raw = await super().complete(messages, json_mode)
        if json_mode and self.goals_met is not None and "goals_met" in messages[-1]["content"]:
            data = json.loads(raw)
            data["goals_met"] = self.goals_met
            return json.dumps(data)
        return raw


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "api.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")  # a browser's first visit: starts a guest session
        yield c


def use_spy(spy):
    stt, _llm, tts = app.state.providers
    app.state.providers = (stt, spy, tts)
    return spy


def recv(ws):
    m = ws.receive()
    return ("json", json.loads(m["text"])) if m.get("text") is not None else ("bytes", m["bytes"])


def read_until(ws, stop_type):
    seen = {}
    while True:
        kind, payload = recv(ws)
        if kind == "json":
            seen[payload["type"]] = payload
            if payload["type"] == stop_type:
                return seen


def story(client, lang="es", **extra):
    body = {"lang": lang, "level": "A2", **extra}
    return client.post("/api/reading/story", json=body)


def test_story_endpoint_spanish(client):
    data = story(client, topic="the market").json()
    assert data["title"] == "Un día en el mercado"
    assert data["kind"] == "story" and data["topic"] == "the market"
    assert len(data["paragraphs"]) == 3 and data["ruby"] is None
    assert len(data["questions"]) == 1  # broken question removed server-side


def test_story_endpoint_japanese_has_furigana(client):
    data = story(client, lang="ja").json()
    assert data["ruby"] and len(data["ruby"]) == len(data["paragraphs"])
    first = data["ruby"][0]
    assert "".join(s["t"] for s in first) == data["paragraphs"][0]
    assert any(s["t"] == "市場" and s["furi"] == "いちば" for s in first)


def test_story_defaults_to_daily_topic_and_reuses_deck_words(client):
    spy = use_spy(SpyLLM())
    client.post("/api/cards", json={"lang": "es", "term": "mercado"})
    data = story(client).json()
    daily = client.get("/api/topics").json()["daily"]
    assert data["topic"] == daily
    writer = next(c for c in spy.calls if "graded-reader author" in c[0]["content"])
    prompt = writer[1]["content"]
    assert "mercado" in prompt and daily in prompt


def test_story_is_proofread_before_it_is_saved(client):
    """A fix from the proofreader reaches the saved text, with a report."""

    class Proofing(SpyLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            system = messages[0]["content"]
            if "proofreader" in system:
                self.calls.append(messages)
                numbered = messages[1]["content"].splitlines()
                n = next(int(line.split(".")[0]) for line in numbered if line[:1].isdigit() and "simpático" in line)
                return json.dumps(
                    {"sentences": [{"n": n, "ok": False, "fixed": "El vendedor es muy simpático y amable.", "why": "test"}]}
                )
            if "grammar judge" in system:
                return '{"answer": "B"}'
            return await super().complete(messages, json_mode, temperature)

    spy = use_spy(Proofing())
    data = story(client).json()
    assert any("proofreader" in c[0]["content"] for c in spy.calls)
    assert "simpático y amable" in " ".join(data["paragraphs"])
    assert data["proofread"]["fixes"][0]["by"] == "proofreader"
    reopened = client.get(f"/api/reading/{data['id']}").json()
    assert "simpático y amable" in " ".join(reopened["paragraphs"])


def test_proofreading_can_be_switched_off(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "proofread_texts", False)
    spy = use_spy(SpyLLM())
    data = story(client).json()
    assert not any("proofreader" in c[0]["content"] for c in spy.calls)
    assert "proofread" not in data


def test_story_generation_failure_is_502(client):
    class Broken(MockLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            return "nope"

    use_spy(Broken())
    resp = story(client)
    assert resp.status_code == 502 and "try again" in resp.json()["detail"]


def test_adapt_endpoint(client):
    short = client.post(
        "/api/reading/adapt", json={"lang": "es", "level": "B1", "text": "hi"}
    )
    assert short.status_code == 400
    ok = client.post(
        "/api/reading/adapt",
        json={"lang": "es", "level": "B1", "text": "A long article " * 5},
    ).json()
    assert ok["kind"] == "adapted" and ok["topic"] is None


def test_list_get_scoping_and_audio(client):
    text_id = story(client).json()["id"]
    assert client.get("/api/reading?lang=es").json()["texts"][0]["id"] == text_id
    assert client.get(f"/api/reading/{text_id}").json()["id"] == text_id
    with stranger(client):
        assert client.get(f"/api/reading/{text_id}").status_code == 404
        assert client.get(f"/api/reading/{text_id}/audio?p=1").status_code == 404
        assert client.get("/api/reading?lang=es").json()["texts"] == []

    audio = client.get(f"/api/reading/{text_id}/audio?p=1")
    assert audio.status_code == 200 and audio.headers["content-type"] == "audio/wav"
    assert audio.content[:4] == b"RIFF"
    assert client.get(f"/api/reading/{text_id}/audio?p=9").status_code == 404


def test_gloss_and_add_card(client):
    g = client.post(
        "/api/gloss",
        json={"lang": "es", "level": "A2", "word": "vendedor", "sentence": "El vendedor es simpático."},
    ).json()
    assert g["term"] == "vendedor" and g["note"]
    assert client.post("/api/gloss", json={"lang": "es", "word": " "}).status_code == 400
    assert client.post("/api/gloss", json={"lang": "xx", "word": "a"}).status_code == 400

    card = {"lang": "es", "term": g["term"], "meaning_en": g["meaning_en"]}
    assert client.post("/api/cards", json=card).json() == {"ok": True, "added": True}
    assert client.post("/api/cards", json=card).json() == {"ok": True, "added": False}
    due = client.get("/api/review/due?lang=es").json()["cards"]
    assert [c["term"] for c in due] == ["vendedor"]


def test_discussion_session_carries_the_text(client):
    spy = use_spy(SpyLLM())
    text = story(client).json()
    with client.websocket_connect(f"/ws?lang=es&level=A2&text_id={text['id']}") as ws:
        read_until(ws, "ready")
        greeting_call = spy.calls[-1]
        assert "DISCUSSION MODE" in greeting_call[0]["content"]
        assert text["paragraphs"][0] in greeting_call[0]["content"]
        assert "what I thought of it" in greeting_call[-1]["content"]
        ws.send_text(json.dumps({"type": "user_text", "text": "me gustó"}))
        read_until(ws, "analysis")
    reply_call = next(c for c in spy.calls if c[-1]["content"] == "me gustó")
    assert "DISCUSSION MODE" in reply_call[0]["content"]  # persists past the greeting


def test_discussion_rejects_foreign_or_unknown_texts(client):
    ja_id = story(client, lang="ja").json()["id"]
    for url in (
        f"/ws?lang=es&level=A2&text_id={ja_id}",  # wrong language
        "/ws?lang=es&level=A2&text_id=999",  # unknown
    ):
        with pytest.raises(Exception):
            with client.websocket_connect(url) as ws:
                ws.receive()
    with stranger(client):  # someone else's text
        with pytest.raises(Exception):
            with client.websocket_connect(f"/ws?lang=ja&level=A2&text_id={ja_id}") as ws:
                ws.receive()


def test_topic_session_opens_on_the_topic(client):
    spy = use_spy(SpyLLM())
    with client.websocket_connect("/ws?lang=es&level=A2&topic=your%20morning%20routine") as ws:
        read_until(ws, "ready")
    assert "your morning routine" in spy.calls[-1][-1]["content"]


def test_mission_recorded_once_and_visible_in_progress(client):
    use_spy(SpyLLM(goals_met=[0, 1, 2]))
    with client.websocket_connect("/ws?lang=es&level=A1&scenario=cafe") as ws:
        read_until(ws, "ready")
        for _ in range(2):  # completing twice in one session must not double-count
            ws.send_text(json.dumps({"type": "user_text", "text": "un café y una tostada"}))
            progress = read_until(ws, "scenario_progress")["scenario_progress"]
            assert progress["complete"] is True
    p = client.get("/api/progress?lang=es").json()
    assert p["totals"]["missions"] == 1 and len(p["missions"]) == 1


def test_recurring_errors_become_focus_areas_in_kais_prompt(client):
    spy = use_spy(SpyLLM())
    with client.websocket_connect("/ws?lang=es&level=A2") as ws:
        read_until(ws, "ready")
        for text in ("yo sabo", "yo sabo mucho", "otra vez"):
            ws.send_text(json.dumps({"type": "user_text", "text": text}))
            read_until(ws, "analysis")
    first = next(c for c in spy.calls if c[-1]["content"] == "yo sabo")
    third = next(c for c in spy.calls if c[-1]["content"] == "otra vez")
    assert "weak spots" not in first[0]["content"]  # one slip is not a pattern
    assert "weak spots: conjugation" in third[0]["content"]  # two are


def test_malformed_frames_do_not_kill_the_session(client):
    with client.websocket_connect("/ws?lang=es&level=A2") as ws:
        read_until(ws, "ready")
        ws.send_text("this is not json")
        ws.send_text(json.dumps(["not", "a", "dict"]))
        ws.send_text(json.dumps({"type": "user_text", "text": "hola"}))
        assert read_until(ws, "analysis")["analysis"]


def test_progress_endpoint_after_conversation(client):
    with client.websocket_connect("/ws?lang=es&level=A2") as ws:
        read_until(ws, "ready")
        ws.send_text(json.dumps({"type": "user_text", "text": "yo sabo"}))
        read_until(ws, "analysis")
    p = client.get("/api/progress?lang=es&tz=60").json()
    assert p["totals"]["turns"] == 1 and p["totals"]["sessions"] == 1
    assert p["days_active_7"] == 1 and p["activity"][-1]["turns"] == 1
    assert p["focus"][0]["error_type"] == "conjugation"
    assert p["level_history"][0]["level"] == "A2"
    assert client.get("/api/progress?lang=es&tz=9999").status_code == 400


def test_delete_account_endpoint(client):
    client.post("/api/cards", json={"lang": "es", "term": "hola"})
    story(client)
    with stranger(client):  # someone else's data must survive
        client.post("/api/cards", json={"lang": "es", "term": "adiós"})
        other = uid(client)
    resp = client.delete("/api/account").json()
    assert resp["ok"] and resp["deleted"]["cards"] == 1 and resp["deleted"]["texts"] == 1
    assert resp["deleted"]["users"] == 1 and resp["deleted"]["sessions"] == 1
    assert client.get("/api/reading?lang=es").status_code == 401  # signed out
    assert client.get("/api/auth/me").json()["has_data"] is False  # a fresh guest
    from app.main import app as the_app

    assert the_app.state.store.recent_cards(other, "es")[0]["term"] == "adiós"


def test_suggested_level_acceptance_is_logged_as_suggestion(client):
    client.post("/api/profile/level", json={"lang": "es", "level": "A2"})
    client.post(
        "/api/profile/level",
        json={"lang": "es", "level": "B1", "source": "suggestion"},
    )
    history = client.get("/api/progress?lang=es").json()["level_history"]
    assert [h["source"] for h in history] == ["manual", "suggestion"]


def test_nonsense_story_is_rewritten_through_the_api(client):
    class Judge(SpyLLM):
        def __init__(self):
            super().__init__()
            self.drafts = 0

        async def complete(self, messages, json_mode=False, temperature=None):
            system = messages[0]["content"]
            if "graded-reader author" in system:
                self.drafts += 1
                self.calls.append(messages)
            if "editor of graded readers" in system:
                first = self.drafts == 1
                return json.dumps({"english": "x", "makes_sense": not first, "problem": "nonsense" if first else ""})
            return await super().complete(messages, json_mode, temperature)

    spy = use_spy(Judge())
    data = story(client).json()
    assert spy.drafts == 2
    retry_prompt = [c for c in spy.calls if "graded-reader author" in c[0]["content"]][-1][-1]["content"]
    assert "rejected because: nonsense" in retry_prompt
    assert data["proofread"]["rewrites"] == 1 and data["proofread"]["sense_ok"] is True


def test_text_that_stays_nonsense_is_never_saved(client):
    class AlwaysNonsense(SpyLLM):
        async def complete(self, messages, json_mode=False, temperature=None):
            if "editor of graded readers" in messages[0]["content"]:
                return json.dumps({"english": "x", "makes_sense": False, "problem": "the sea rained"})
            return await super().complete(messages, json_mode, temperature)

    use_spy(AlwaysNonsense())
    resp = story(client)
    assert resp.status_code == 502 and "makes sense" in resp.json()["detail"]
    assert client.get("/api/reading?lang=es").json()["texts"] == []
