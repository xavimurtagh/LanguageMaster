"""Plans: which units are free, who has Plus, and Paddle Billing webhooks.

The server alone decides what is locked (docs/BUSINESS_MODEL.md, section 7): a
locked unit's lessons answer 402, and the course map marks the unit `locked`.
"""

import hashlib
import hmac
import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import current_user
from app.config import settings
from app.course import content
from app.languages import LANGUAGES

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/billing")
User = Annotated[str, Depends(current_user)]

FREE_UNITS = 5  # units 1-5 of each course: the survival basics
GRACE = timedelta(days=3)  # a failed renewal keeps Plus while Paddle retries the card
MAX_SKEW_S = 300  # webhook signatures older than this are replays
ENTITLED = {"active", "trialing", "past_due"}


def paywall_on() -> bool:
    return settings.paywall and settings.auth_mode == "accounts"


def free_unit_ids(lang: str) -> frozenset[str]:
    return frozenset(u.id for u in content.units(lang)[:FREE_UNITS])


def plan(request: Request, user: str, lang: str) -> str:
    """"plus" or "free". Everything counts as Plus when there is no paywall."""
    if not paywall_on():
        return "plus"
    return request.app.state.store.plan(user, lang)


@dataclass(frozen=True)
class Access:
    """What a learner can open in one course."""

    plan: str = "plus"
    gift: str | None = None  # one more free unit; see `access`
    gift_used: bool = False

    def locked(self, unit_id: str, lang: str) -> bool:
        return self.plan != "plus" and unit_id != self.gift and unit_id not in free_unit_ids(lang)


def access(request: Request, user: str, lang: str) -> Access:
    """A learner placed past the free units gets the unit they start at free, so they can
    try the course before paying. There is one per course: it follows the placement until
    a lesson in it is finished, and stays there from then on (`use_gift`)."""
    p = plan(request, user, lang)
    if p == "plus":
        return Access(p)
    store = request.app.state.store
    used = store.used_gift(user, lang)
    if used:
        return Access(p, used, True)
    known = store.known_items(user, lang)
    if not free_unit_ids(lang) <= known:
        return Access(p)
    return Access(p, next((u.id for u in content.units(lang) if u.id not in known), None))


def use_gift(request: Request, user: str, unit_id: str, lang: str) -> None:
    """Call it once something in the unit is finished."""
    a = access(request, user, lang)
    if a.gift == unit_id and not a.gift_used:
        request.app.state.store.use_gift(user, lang, unit_id)


PLUS_REQUIRED = {
    "code": "plus_required",
    "message": "This unit is part of Plus. Units 1-5 and the kana stay free.",
}


def require_unlocked(request: Request, user: str, unit_id: str, lang: str) -> None:
    if access(request, user, lang).locked(unit_id, lang):
        raise HTTPException(402, PLUS_REQUIRED)


# -- Paddle ------------------------------------------------------------------------


def _price_courses() -> dict[str, list[str]]:
    """Paddle price id -> the courses it unlocks."""
    out: dict[str, list[str]] = {}
    for key, price_id in settings.paddle_prices.items():
        which = key.split("/")[0]
        out[price_id] = sorted(LANGUAGES) if which == "both" else [which]
    return out


def payments_on(lang: str) -> bool:
    return bool(
        paywall_on() and settings.paddle_client_token and settings.paddle_webhook_secret
        and settings.paddle_prices.get(f"{lang}/year") and settings.paddle_prices.get(f"{lang}/month")
    )


@router.get("/offer")
def offer(request: Request, user: User, lang: str = "es") -> dict:
    """What the paywall needs: the learner's plan and, when payments are on, the
    Paddle checkout settings. Guests must name their account first, so a
    purchase can't be lost with a cleared cookie."""
    if lang not in LANGUAGES:
        raise HTTPException(400, "No course for that language.")
    record = request.app.state.store.get_user(user) or {}
    a = access(request, user, lang)
    out = {
        "lang": lang,
        "plan": a.plan,
        "free_units": FREE_UNITS,
        "gift_unit": next((u.order for u in content.units(lang) if u.id == a.gift), None),
        "total_units": len(content.units(lang)),
        "guest": settings.auth_mode == "accounts" and record.get("username") is None,
        "payments": payments_on(lang),
    }
    if out["payments"]:
        prices = settings.paddle_prices
        out["paddle"] = {
            "environment": settings.paddle_environment,
            "client_token": settings.paddle_client_token,
            "prices": {
                "one": {"year": prices[f"{lang}/year"], "month": prices[f"{lang}/month"]},
                **({"both": {"year": prices["both/year"], "month": prices["both/month"]}}
                   if prices.get("both/year") and prices.get("both/month") else {}),
            },
            "custom_data": {"user_id": user},
        }
    return out


def verify_signature(header: str, body: bytes, secret: str, now: float | None = None) -> bool:
    """Paddle-Signature: "ts=<unix>;h1=<hex>" (several h1 while a secret rotates);
    h1 is HMAC-SHA256 of "<ts>:<raw body>"."""
    parts: dict[str, list[str]] = {}
    for piece in header.split(";"):
        k, _, v = piece.strip().partition("=")
        parts.setdefault(k, []).append(v)
    try:
        ts = int(parts["ts"][0])
    except (KeyError, ValueError):
        return False
    if abs((now or time.time()) - ts) > MAX_SKEW_S:
        return False
    expected = hmac.new(secret.encode(), f"{ts}:".encode() + body, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, h) for h in parts.get("h1", []))


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def apply_subscription(store, data: dict, occurred_at: str) -> int:
    """Write the plan a subscription gives. Returns how many courses changed."""
    user = (data.get("custom_data") or {}).get("user_id")
    if not isinstance(user, str) or not user:
        log.warning("Paddle subscription %s has no user_id", data.get("id"))
        return 0
    period = data.get("current_billing_period") or {}
    if data.get("status") in ENTITLED and period.get("ends_at"):
        expires = _parse_time(period["ends_at"]) + GRACE
    else:  # canceled, paused, or no period: Plus ends now
        expires = _parse_time(occurred_at)
    source_at = data.get("updated_at") or occurred_at
    courses = {c for item in data.get("items") or []
               for c in _price_courses().get(((item.get("price") or {}).get("id")) or "", [])}
    changed = 0
    for course in sorted(courses):
        changed += store.set_entitlement(
            user, course, "plus", expires.astimezone(timezone.utc).isoformat(),
            str(data.get("id")), _parse_time(source_at).astimezone(timezone.utc).isoformat(),
        )
    return changed


@router.post("/paddle")
async def paddle_webhook(request: Request) -> dict:
    secret = settings.paddle_webhook_secret
    if not secret:
        raise HTTPException(404, "Payments are not set up.")
    body = await request.body()
    if not verify_signature(request.headers.get("paddle-signature", ""), body, secret):
        raise HTTPException(401, "Bad signature.")
    try:
        event = json.loads(body)
        event_id, kind, data = event["event_id"], event["event_type"], event["data"]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(400, "Not a Paddle event.")
    store = request.app.state.store
    if store.billing_event_seen(event_id):
        return {"ok": True, "repeat": True}
    if kind.startswith("subscription.") and isinstance(data, dict):
        try:
            apply_subscription(store, data, event.get("occurred_at") or datetime.now(timezone.utc).isoformat())
        except (ValueError, TypeError, AttributeError):
            log.exception("Unreadable Paddle event %s", event_id)
            raise HTTPException(400, "Unreadable subscription.")
    store.mark_billing_event(event_id)
    return {"ok": True}
