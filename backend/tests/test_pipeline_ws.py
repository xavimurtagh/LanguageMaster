import json

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "ws.db"))
    with TestClient(app) as c:
        yield c


def recv(ws):
    message = ws.receive()
    if message.get("text") is not None:
        return ("json", json.loads(message["text"]))
    return ("bytes", message["bytes"])


def read_until(ws, stop_type):
    """Collect a message sequence; audio chunks can interleave anywhere."""
    seen = {"audio": [], "reply_deltas": []}
    while True:
        kind, payload = recv(ws)
        if kind == "bytes":
            seen["audio"].append(payload)
            continue
        if payload["type"] == "reply_delta":
            seen["reply_deltas"].append(payload["text"])
            continue
        seen[payload["type"]] = payload
        if payload["type"] == stop_type:
            return seen


def test_health_reports_mock_mode(client):
    data = client.get("/api/health").json()
    assert data["mode"] == "mock"
    assert set(data["languages"]) == {"es", "ja"}


def test_text_turn_full_flow(client):
    with client.websocket_connect("/ws?lang=es&level=A2&user=t1") as ws:
        opening = read_until(ws, "ready")
        assert opening["greeting"]["text"].startswith("¡Hola!")
        assert len(opening["audio"]) >= 2  # greeting spoken sentence-by-sentence
        assert all(a[:4] == b"RIFF" for a in opening["audio"])

        ws.send_text(json.dumps({"type": "user_text", "text": "yo sabo hablar"}))
        seen = read_until(ws, "analysis")

        assert seen["reply"]["text"].startswith("¡Qué bien!")
        assert "".join(seen["reply_deltas"]) == seen["reply"]["text"]
        assert len(seen["audio"]) == 3  # three sentences -> three audio chunks
        assert "first_token_ms" in seen["timing"] and "total_ms" in seen["timing"]
        assert seen["analysis"]["corrections"][0]["corrected"] == "yo sé"
        assert seen["analysis"]["cards_added"] == ["saber"]
        assert seen["analysis"]["suggested_level"] is None  # not enough samples yet

    due = client.get("/api/review/due?user=t1&lang=es").json()["cards"]
    assert [c["term"] for c in due] == ["saber"]
    graded = client.post(
        "/api/review/grade", json={"card_id": due[0]["id"], "rating": 3}
    ).json()
    assert graded["ok"]
    assert client.get("/api/review/due?user=t1&lang=es").json()["cards"] == []


def test_audio_turn_and_japanese_ruby(client):
    with client.websocket_connect("/ws?lang=ja&level=A1&user=t2") as ws:
        opening = read_until(ws, "ready")
        assert any(seg["t"] == "元気" for seg in opening["greeting"]["ruby"])

        ws.send_bytes(b"\x00" * 2000)
        seen = read_until(ws, "analysis")
        assert "日本語" in seen["stt"]["text"]
        assert "stt_ms" in seen["timing"]
        ruby = seen["reply"]["ruby"]
        assert "".join(seg["t"] for seg in ruby) == seen["reply"]["text"]
        assert any(seg["furi"] for seg in ruby)
        assert seen["analysis"]["new_vocab"][0]["reading"] == "べんきょう"


def test_disconnect_updates_profile_summary_and_level_flow(client):
    with client.websocket_connect("/ws?lang=es&level=A2&user=t3") as ws:
        read_until(ws, "ready")
        ws.send_text(json.dumps({"type": "user_text", "text": "hola"}))
        read_until(ws, "analysis")
    profile = client.get("/api/profile?user=t3&lang=es").json()
    assert profile["summary"] == "Practices daily; interested in travel; struggles with irregular verbs."

    ok = client.post(
        "/api/profile/level", json={"user": "t3", "lang": "es", "level": "B1"}
    ).json()
    assert ok["ok"]
    assert client.get("/api/profile?user=t3&lang=es").json()["level"] == "B1"


def test_level_suggestion_appears_after_enough_estimates(client):
    with client.websocket_connect("/ws?lang=ja&level=B1&user=t4") as ws:
        read_until(ws, "ready")
        last = None
        for _ in range(5):  # mock ja analysis always estimates A1
            ws.send_text(json.dumps({"type": "user_text", "text": "こんにちは"}))
            last = read_until(ws, "analysis")
        assert last["analysis"]["suggested_level"] == "A2"


def test_no_summary_written_for_turnless_session(client):
    with client.websocket_connect("/ws?lang=es&level=A2&user=t5") as ws:
        read_until(ws, "ready")
    assert client.get("/api/profile?user=t5&lang=es").json()["summary"] is None


def test_onboarding_flow_sets_level_summary_and_flag(client):
    info = client.get("/api/onboarding?lang=ja").json()
    assert len(info["prompts"]) == 3 and "travel" in info["goals"]
    assert client.get("/api/profile?user=o1&lang=ja").json()["onboarded"] is False

    can_do = [i["id"] for i in info["can_do"] if i["level"] in ("A1", "A2")]
    result = client.post(
        "/api/onboarding",
        json={
            "user": "o1",
            "lang": "ja",
            "can_do": can_do,
            "answers": ["私はアナです", "", ""],
            "goal": "media",
            "interests": "anime, cooking",
        },
    ).json()
    # can-do says A2, mock sample estimate says B1 -> midpoint rounds down to A2
    assert result == {
        "ok": True,
        "level": "A2",
        "can_do_level": "A2",
        "sample_level": "B1",
        "summary": "Main goal: enjoy shows, music, games, or books. Interests: anime, cooking.",
    }
    profile = client.get("/api/profile?user=o1&lang=ja").json()
    assert profile["onboarded"] is True and profile["level"] == "A2"
    assert "anime" in profile["summary"]


def test_transcribe_endpoint(client):
    ok = client.post("/api/transcribe?lang=es", content=b"\x00" * 3000).json()
    assert ok["ok"] and "español" in ok["text"]
    assert client.post("/api/transcribe?lang=es", content=b"").json()["ok"] is False


def test_scenarios_endpoint_localizes_setting(client):
    es = {s["id"]: s for s in client.get("/api/scenarios?lang=es").json()["scenarios"]}
    ja = {s["id"]: s for s in client.get("/api/scenarios?lang=ja").json()["scenarios"]}
    assert "Mexico City" in es["cafe"]["setting"]
    assert "Shibuya" in ja["cafe"]["setting"]


def test_scenario_session_tracks_mission_and_stays_out_of_memory(client):
    with client.websocket_connect("/ws?lang=es&level=A1&user=s1&scenario=cafe") as ws:
        read_until(ws, "ready")
        ws.send_text(json.dumps({"type": "user_text", "text": "un café, por favor"}))
        read_until(ws, "analysis")
        kind, progress = recv(ws)
        assert progress == {
            "type": "scenario_progress",
            "goals_met": [0],
            "total": 3,
            "complete": False,
        }
    # Roleplay must not rewrite the learner profile...
    assert client.get("/api/profile?user=s1&lang=es").json()["summary"] is None
    # ...but vocab learned in a scene still lands in the review deck.
    assert client.get("/api/review/due?user=s1&lang=es").json()["cards"]


def test_free_chat_history_excludes_roleplay_turns(client):
    from app.main import app as the_app

    with client.websocket_connect("/ws?lang=es&level=A1&user=s2&scenario=hotel") as ws:
        read_until(ws, "ready")
        ws.send_text(json.dumps({"type": "user_text", "text": "tengo una reserva"}))
        read_until(ws, "scenario_progress")
    store = the_app.state.store
    assert store.recent_turns("s2", "es", free_chat_only=True) == []
    assert len(store.recent_turns("s2", "es")) == 1


def test_rejects_unknown_scenario(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/ws?lang=es&level=A2&scenario=moon") as ws:
            ws.receive()


def test_rejects_unknown_language(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/ws?lang=xx&level=A2") as ws:
            ws.receive()
