"""Plans: free units, Plus per course, and Paddle webhooks."""

import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app import billing
from app.course import content
from app.main import app
from tests.conftest import stranger, uid

SECRET = "pdl_ntfset_test_secret"
PRICES = {"es/year": "pri_es_y", "es/month": "pri_es_m", "ja/year": "pri_ja_y",
          "ja/month": "pri_ja_m", "both/year": "pri_both_y", "both/month": "pri_both_m"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    s = main_module.settings
    monkeypatch.setattr(s, "providers", "mock")
    monkeypatch.setattr(s, "db_path", str(tmp_path / "billing.db"))
    monkeypatch.setattr(s, "audio_cache_dir", str(tmp_path / "audio"))
    monkeypatch.setattr(s, "paywall", True)
    monkeypatch.setattr(s, "paddle_client_token", "test_client_token")
    monkeypatch.setattr(s, "paddle_webhook_secret", SECRET)
    monkeypatch.setattr(s, "paddle_prices", dict(PRICES))
    with TestClient(app) as c:
        c.get("/api/auth/me")
        yield c


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _sub(user: str, price: str, status: str = "active", ends: datetime | None = None,
         updated: datetime | None = None, sub_id: str = "sub_1") -> dict:
    now = datetime.now(timezone.utc)
    ends = ends or now + timedelta(days=30)
    return {
        "id": sub_id, "status": status, "custom_data": {"user_id": user},
        "items": [{"price": {"id": price}, "quantity": 1}],
        "current_billing_period": None if status == "canceled"
        else {"starts_at": _iso(now), "ends_at": _iso(ends)},
        "updated_at": _iso(updated or now),
    }


def _send(client, data: dict, kind: str = "subscription.created", event_id: str = "evt_1",
          secret: str = SECRET, ts: int | None = None):
    body = json.dumps({"event_id": event_id, "event_type": kind,
                       "occurred_at": _iso(datetime.now(timezone.utc)), "data": data}).encode()
    ts = ts or int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}:".encode() + body, hashlib.sha256).hexdigest()
    return client.post("/api/billing/paddle", content=body,
                       headers={"Paddle-Signature": f"ts={ts};h1={sig}", "Content-Type": "application/json"})


def _locked(client, lang: str) -> list[str]:
    path = client.get("/api/learn/course", params={"lang": lang}).json()["path"]
    return [n["id"] for n in path if n.get("locked")]


def test_the_first_five_units_and_the_kana_are_free(client):
    for lang in ("es", "ja"):
        units = [u.id for u in content.units(lang)]
        assert _locked(client, lang) == units[5:]
        data = client.get("/api/learn/course", params={"lang": lang}).json()
        assert data["plan"] == "free"
        assert not any(n.get("locked") for n in data["path"] if n["type"] == "kana")


def test_a_locked_unit_answers_402_and_cannot_be_completed(client):
    sixth = content.units("es")[5].id
    r = client.get(f"/api/learn/lesson/{sixth}/words1")
    assert r.status_code == 402 and r.json()["detail"]["code"] == "plus_required"
    r = client.post("/api/learn/complete", json={"item": f"{sixth}/words1", "correct": 1, "total": 1})
    assert r.status_code == 402
    assert client.get(f"/api/learn/unit/{sixth}").json()["locked"] is True
    assert client.get(f"/api/learn/lesson/{content.units('es')[4].id}/words1").status_code == 200


def test_the_next_step_can_be_a_locked_unit(client):
    for u in content.units("es")[:5]:
        for lesson in ("words1", "words2", "grammar", "phrases", "dialogue"):
            client.post("/api/learn/complete", json={"item": f"{u.id}/{lesson}", "correct": 1, "total": 1})
    rec = client.get("/api/learn/course", params={"lang": "es"}).json()["recommended"]
    assert rec["id"] == content.units("es")[5].id and rec["locked"] is True


def test_an_open_step_comes_before_a_locked_unit_even_later_in_the_path(client):
    from app.course.api import _recommended

    locked = {"type": "unit", "id": "ja-06", "title": "t", "done": 0, "total": 5, "locked": True, "known": False,
              "lessons": [{"id": "words1", "title": "New words", "done": False}]}
    kana_set = {"type": "kana", "id": "k9", "title": "ら", "done": 0, "total": 1, "known": False}
    assert _recommended([locked, kana_set])["id"] == "k9"
    assert _recommended([locked])["locked"] is True
    assert _recommended([]) is None


def test_a_paid_subscription_unlocks_its_course_only(client):
    assert _send(client, _sub(uid(client), "pri_es_y")).status_code == 200
    assert _locked(client, "es") == []
    assert _locked(client, "ja") != []
    assert client.get("/api/billing/offer", params={"lang": "es"}).json()["plan"] == "plus"


def test_the_bundle_unlocks_both_courses(client):
    _send(client, _sub(uid(client), "pri_both_m"))
    assert _locked(client, "es") == [] and _locked(client, "ja") == []


def test_a_trial_and_a_failed_renewal_keep_plus_a_cancellation_ends_it(client):
    me = uid(client)
    _send(client, _sub(me, "pri_es_y", "trialing"), event_id="e1")
    assert _locked(client, "es") == []
    later = datetime.now(timezone.utc) + timedelta(seconds=5)
    _send(client, _sub(me, "pri_es_y", "past_due", updated=later), "subscription.past_due", "e2")
    assert _locked(client, "es") == []
    _send(client, _sub(me, "pri_es_y", "canceled", updated=later + timedelta(seconds=5)),
          "subscription.canceled", "e3")
    assert _locked(client, "es") != []


def test_plus_lasts_a_few_days_past_the_period_then_ends(client):
    me = uid(client)
    ends = datetime.now(timezone.utc) + timedelta(days=1)
    _send(client, _sub(me, "pri_es_m", ends=ends))
    store = app.state.store
    assert store.plan(me, "es", now=ends + billing.GRACE - timedelta(minutes=1)) == "plus"
    assert store.plan(me, "es", now=ends + billing.GRACE + timedelta(minutes=1)) == "free"


def test_an_older_event_arriving_late_changes_nothing(client):
    me = uid(client)
    now = datetime.now(timezone.utc)
    _send(client, _sub(me, "pri_es_y", "active", updated=now), event_id="new")
    _send(client, _sub(me, "pri_es_y", "canceled", updated=now - timedelta(minutes=5)),
          "subscription.canceled", "old")
    assert _locked(client, "es") == []


def test_a_late_event_for_an_old_subscription_cannot_cut_a_new_one_short(client):
    me = uid(client)
    now = datetime.now(timezone.utc)
    _send(client, _sub(me, "pri_es_y", sub_id="sub_new", updated=now), event_id="a")
    _send(client, _sub(me, "pri_es_m", "canceled", sub_id="sub_old", updated=now + timedelta(seconds=1)),
          "subscription.canceled", "b")
    assert _locked(client, "es") == []


def test_a_repeated_delivery_is_handled_once(client):
    me = uid(client)
    assert _send(client, _sub(me, "pri_es_y"), event_id="same").json() == {"ok": True}
    assert _send(client, _sub(me, "pri_es_y"), event_id="same").json() == {"ok": True, "repeat": True}


@pytest.mark.parametrize("bad", ["wrong-secret", "old", "no-header"])
def test_unsigned_or_replayed_webhooks_are_refused(client, bad):
    data = _sub(uid(client), "pri_es_y")
    if bad == "no-header":
        r = client.post("/api/billing/paddle", json={"event_id": "x", "event_type": "subscription.created", "data": data})
    else:
        r = _send(client, data, secret="other" if bad == "wrong-secret" else SECRET,
                  ts=int(time.time()) - 3600 if bad == "old" else None)
    assert r.status_code == 401
    assert _locked(client, "es") != []


def test_events_without_a_user_or_with_unknown_prices_unlock_nothing(client):
    data = _sub(uid(client), "pri_unknown")
    assert _send(client, data, event_id="u1").status_code == 200
    data = _sub("", "pri_es_y")
    assert _send(client, data, event_id="u2").status_code == 200
    assert _locked(client, "es") != []


def test_a_signature_from_a_rotated_secret_is_accepted():
    body = b'{"a":1}'
    ts = int(time.time())
    good = hmac.new(b"s2", f"{ts}:".encode() + body, hashlib.sha256).hexdigest()
    assert billing.verify_signature(f"ts={ts};h1=deadbeef;h1={good}", body, "s2")
    assert not billing.verify_signature(f"ts=abc;h1={good}", body, "s2")
    assert not billing.verify_signature("", body, "s2")


def test_the_offer_asks_guests_to_save_their_progress_first(client):
    offer = client.get("/api/billing/offer", params={"lang": "es"}).json()
    assert offer["guest"] is True and offer["payments"] is True and offer["free_units"] == 5 and offer["total_units"] == len(content.units("es"))
    assert offer["paddle"]["prices"] == {"one": {"year": "pri_es_y", "month": "pri_es_m"},
                                         "both": {"year": "pri_both_y", "month": "pri_both_m"}}
    assert offer["paddle"]["custom_data"] == {"user_id": uid(client)}
    assert client.get("/api/billing/offer", params={"lang": "xx"}).status_code == 400


def test_payments_are_off_until_configured(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paddle_webhook_secret", "")
    offer = client.get("/api/billing/offer", params={"lang": "es"}).json()
    assert offer["payments"] is False and "paddle" not in offer
    assert client.post("/api/billing/paddle", content=b"{}").status_code == 404


def test_without_the_paywall_everything_is_open(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "paywall", False)
    assert _locked(client, "es") == []
    assert client.get("/api/learn/course", params={"lang": "es"}).json()["plan"] == "plus"


def test_plans_belong_to_one_learner_and_go_with_the_account(client):
    me = uid(client)
    _send(client, _sub(me, "pri_es_y"))
    with stranger(client):
        assert _locked(client, "es") != []
    store = app.state.store
    store.delete_user(me)  # "delete my learning data" keeps the subscription
    assert store.plan(me, "es") == "plus"
    store.delete_account(me)
    assert store.plan(me, "es") == "free"
