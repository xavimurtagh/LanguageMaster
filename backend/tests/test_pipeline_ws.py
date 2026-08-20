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


def collect_turn(ws):
    """Read messages until the analysis arrives; return them keyed by type."""
    seen = {"reply_deltas": [], "audio": None}
    while True:
        kind, payload = recv(ws)
        if kind == "bytes":
            seen["audio"] = payload
            continue
        if payload["type"] == "reply_delta":
            seen["reply_deltas"].append(payload["text"])
        else:
            seen[payload["type"]] = payload
            if payload["type"] == "analysis":
                return seen


def test_health_reports_mock_mode(client):
    data = client.get("/api/health").json()
    assert data["mode"] == "mock"
    assert set(data["languages"]) == {"es", "ja"}


def test_text_turn_produces_reply_audio_analysis_and_cards(client):
    with client.websocket_connect("/ws?lang=es&level=A2&user=t1") as ws:
        kind, greeting = recv(ws)
        assert kind == "json" and greeting["type"] == "greeting" and greeting["text"]
        kind, audio = recv(ws)
        assert kind == "bytes" and audio[:4] == b"RIFF"

        ws.send_text(json.dumps({"type": "user_text", "text": "yo sabo hablar"}))
        seen = collect_turn(ws)

        assert seen["reply"]["text"].startswith("¡Qué bien!")
        assert "".join(seen["reply_deltas"]) == seen["reply"]["text"]
        assert seen["audio"][:4] == b"RIFF"
        assert seen["analysis"]["corrections"][0]["corrected"] == "yo sé"
        assert seen["analysis"]["cards_added"] == ["saber"]

    due = client.get("/api/review/due?user=t1&lang=es").json()["cards"]
    assert [c["term"] for c in due] == ["saber"]

    graded = client.post(
        "/api/review/grade", json={"card_id": due[0]["id"], "rating": 3}
    ).json()
    assert graded["ok"]
    assert client.get("/api/review/due?user=t1&lang=es").json()["cards"] == []


def test_audio_turn_goes_through_stt(client):
    with client.websocket_connect("/ws?lang=ja&level=A1&user=t2") as ws:
        recv(ws)  # greeting json
        recv(ws)  # greeting audio
        ws.send_bytes(b"\x00" * 2000)
        kind, stt = recv(ws)
        assert kind == "json" and stt["type"] == "stt"
        assert "日本語" in stt["text"]
        seen = collect_turn(ws)
        assert seen["reply"]["text"]


def test_second_connection_gets_history_aware_greeting(client):
    with client.websocket_connect("/ws?lang=es&level=A2&user=t3") as ws:
        recv(ws), recv(ws)
        ws.send_text(json.dumps({"type": "user_text", "text": "hola"}))
        collect_turn(ws)
    # Reconnect: greeting flow must still work with stored history present.
    with client.websocket_connect("/ws?lang=es&level=A2&user=t3") as ws:
        kind, greeting = recv(ws)
        assert greeting["type"] == "greeting"


def test_rejects_unknown_language(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/ws?lang=xx&level=A2") as ws:
            ws.receive()
