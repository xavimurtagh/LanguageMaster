"""Accounts, sessions, fair use and the cross-site guards."""

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import auth
from app import main as main_module
from app.main import app
from tests.conftest import stranger, uid


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "auth_mode", "accounts")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "auth.db"))
    with TestClient(app) as c:
        yield c


def fresh(client):
    """A second browser on the same server (no cookies)."""
    other = TestClient(app)
    return other


def add_card(client, term="hola"):
    return client.post("/api/cards", json={"lang": "es", "term": term})


# --------------------------------------------------------------------------- guests


def test_first_visit_starts_a_guest_session_with_a_safe_cookie(client):
    resp = client.get("/api/auth/me")
    me = resp.json()
    assert me == {**me, "mode": "accounts", "is_guest": True, "username": None, "has_data": False}
    cookie = resp.headers["set-cookie"]
    assert cookie.startswith(f"{auth.COOKIE}=")
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/" in cookie
    assert "Secure" not in cookie  # dev over http; production sets cookie_secure
    again = client.get("/api/auth/me")
    assert "set-cookie" not in again.headers  # same guest, no new account


def test_secure_cookie_in_production(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "cookie_secure", True)
    assert "Secure" in client.get("/api/auth/me").headers["set-cookie"]


def test_session_token_is_stored_only_as_a_hash(client, tmp_path):
    client.get("/api/auth/me")
    token = client.cookies[auth.COOKIE]
    rows = sqlite3.connect(tmp_path / "auth.db").execute("SELECT token_hash FROM sessions").fetchall()
    assert rows == [(auth.token_hash(token),)] and token not in rows[0][0]


def test_api_requires_a_session(client):
    assert client.get("/api/review/due?lang=es").status_code == 401
    assert add_card(client).status_code == 401
    client.get("/api/auth/me")
    assert add_card(client).json()["added"] is True


def test_websocket_requires_a_session(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/ws?lang=es&level=A2") as ws:
            ws.receive_json()


# --------------------------------------------------------------------------- named accounts


def test_register_keeps_the_guests_data_and_shows_a_recovery_code_once(client):
    client.get("/api/auth/me")
    add_card(client, "saber")
    me = client.post("/api/auth/register", json={"username": "Ana_99", "password": "correct horse"}).json()
    assert me["username"] == "ana_99" and me["is_guest"] is False and me["has_data"] is True
    code = me["recovery_code"]
    assert len(code) == 19 and code.count("-") == 3
    assert "recovery_code" not in client.get("/api/auth/me").json()
    assert client.get("/api/review/due?lang=es").json()["cards"][0]["term"] == "saber"
    again = client.post("/api/auth/register", json={"username": "ana_2", "password": "correct horse"})
    assert again.status_code == 400


@pytest.mark.parametrize(
    "username, password, status",
    [("ab", "longenough", 400), ("bad name", "longenough", 400), ("ana", "short", 400)],
)
def test_register_validates(client, username, password, status):
    client.get("/api/auth/me")
    r = client.post("/api/auth/register", json={"username": username, "password": password})
    assert r.status_code == status


def test_usernames_are_unique(client):
    client.get("/api/auth/me")
    client.post("/api/auth/register", json={"username": "ana", "password": "correct horse"})
    with stranger(client):
        r = client.post("/api/auth/register", json={"username": "ANA", "password": "other pass"})
        assert r.status_code == 409


def test_login_on_another_device_sees_the_same_learning(client):
    client.get("/api/auth/me")
    add_card(client, "saber")
    client.post("/api/auth/register", json={"username": "ana", "password": "correct horse"})
    phone = fresh(client)
    phone.get("/api/auth/me")  # a guest at first
    me = phone.post("/api/auth/login", json={"username": "Ana", "password": "correct horse"}).json()
    assert me["username"] == "ana"
    assert phone.get("/api/review/due?lang=es").json()["cards"][0]["term"] == "saber"


def test_wrong_password_and_unknown_user_look_the_same(client):
    client.get("/api/auth/me")
    client.post("/api/auth/register", json={"username": "ana", "password": "correct horse"})
    phone = fresh(client)
    wrong = phone.post("/api/auth/login", json={"username": "ana", "password": "nope nope"})
    unknown = phone.post("/api/auth/login", json={"username": "nobody", "password": "nope nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_recovery_code_resets_the_password_and_signs_out_other_devices(client):
    client.get("/api/auth/me")
    code = client.post(
        "/api/auth/register", json={"username": "ana", "password": "correct horse"}
    ).json()["recovery_code"]
    laptop = fresh(client)
    laptop.post("/api/auth/login", json={"username": "ana", "password": "correct horse"})

    phone = fresh(client)
    bad = phone.post("/api/auth/recover", json={"username": "ana", "recovery_code": "aaaa-bbbb-cccc-dddd", "password": "new password"})
    assert bad.status_code == 401
    ok = phone.post(
        "/api/auth/recover",
        json={"username": "ana", "recovery_code": code.upper().replace("-", " "), "password": "new password"},
    ).json()
    assert ok["username"] == "ana" and ok["recovery_code"] != code
    assert laptop.get("/api/review/due?lang=es").status_code == 401  # signed out
    assert client.get("/api/review/due?lang=es").status_code == 401
    assert fresh(client).post("/api/auth/login", json={"username": "ana", "password": "new password"}).status_code == 200
    reuse = fresh(client).post("/api/auth/recover", json={"username": "ana", "recovery_code": code, "password": "x" * 10})
    assert reuse.status_code == 401  # the old code is spent


def test_logout_and_logout_others(client):
    client.get("/api/auth/me")
    client.post("/api/auth/register", json={"username": "ana", "password": "correct horse"})
    phone = fresh(client)
    phone.post("/api/auth/login", json={"username": "ana", "password": "correct horse"})
    assert client.post("/api/auth/logout-others").json()["ended"] == 1
    assert phone.get("/api/review/due?lang=es").status_code == 401
    assert client.get("/api/review/due?lang=es").status_code == 200
    client.post("/api/auth/logout")
    assert client.get("/api/review/due?lang=es").status_code == 401


# --------------------------------------------------------------------------- fair use


def test_login_attempts_are_throttled(client):
    phone = fresh(client)
    codes = [
        phone.post("/api/auth/login", json={"username": "ana", "password": f"guess{i:04d}"}).status_code
        for i in range(12)
    ]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]


def test_daily_fair_use_limit(client, monkeypatch):
    monkeypatch.setitem(auth.LIMITS, "speak", (2, 86400))
    client.get("/api/auth/me")
    body = {"text": "Hola", "lang": "es"}
    assert [client.post("/api/speak", json=body).status_code for _ in range(3)] == [200, 200, 429]
    assert "fair-use" in client.post("/api/speak", json=body).json()["detail"]
    with stranger(client):  # per learner, not global
        assert client.post("/api/speak", json=body).status_code == 200


def test_conversation_turns_have_a_fair_use_limit(client, monkeypatch):
    monkeypatch.setitem(auth.LIMITS, "turn", (1, 86400))
    client.get("/api/auth/me")
    with client.websocket_connect("/ws?lang=es&level=A2") as ws:
        while True:
            m = ws.receive()
            if m.get("text") and '"ready"' in m["text"]:
                break
        ws.send_json({"type": "user_text", "text": "hola"})
        ws.send_json({"type": "user_text", "text": "otra vez"})
        seen = []
        while not any("fair-use" in s for s in seen):
            m = ws.receive()
            if m.get("text"):
                seen.append(m["text"])


# --------------------------------------------------------------------------- cross-site guards


def test_cross_site_writes_are_refused(client):
    client.get("/api/auth/me")
    evil = add_card_with_origin(client, "https://evil.example")
    assert evil.status_code == 403
    assert add_card_with_origin(client, "http://localhost:3000").status_code == 200  # dev UI
    assert add_card_with_origin(client, "http://testserver").status_code == 200  # same origin


def add_card_with_origin(client, origin):
    return client.post("/api/cards", json={"lang": "es", "term": origin}, headers={"Origin": origin})


def test_cross_site_websocket_is_refused(client):
    client.get("/api/auth/me")
    with pytest.raises(Exception):
        with client.websocket_connect("/ws?lang=es&level=A2", headers={"Origin": "https://evil.example"}) as ws:
            ws.receive_json()


def test_security_headers(client):
    h = client.get("/api/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"
    assert "microphone=(self)" in h["permissions-policy"]


# --------------------------------------------------------------------------- housekeeping


def test_stale_guests_are_purged_but_named_accounts_kept(client):
    store = app.state.store
    client.get("/api/auth/me")
    add_card(client)
    guest = uid(client)
    named = store.create_user()
    store.set_credentials(named, "keeper", "h", "r")
    old = (datetime.now(timezone.utc) - timedelta(days=400)).date().isoformat()
    with store._conn() as conn:
        conn.execute("UPDATE users SET last_seen=?", (old,))
    assert store.purge_stale_guests(180) == 1
    assert store.get_user(guest) is None and store.recent_cards(guest, "es") == []
    assert store.get_user(named) is not None


def test_single_user_mode_needs_no_login(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "auth_mode", "single")
    assert add_card(client).json()["added"] is True  # no cookie needed
    assert client.get("/api/auth/me").json()["mode"] == "single"
    r = client.post("/api/auth/register", json={"username": "ana", "password": "correct horse"})
    assert r.status_code == 400
