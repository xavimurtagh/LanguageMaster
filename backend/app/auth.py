"""Accounts, sessions and fair use.

Design (privacy-first, free for everyone):
- Every visitor gets a guest account on first use: no signup wall before learning.
- A guest can add a username + password to keep their progress and use other
  devices. Recovery is a one-time recovery code, so there is no email service to
  pay for and no email address to hold. Usernames, never emails.
- The session lives in an HttpOnly, SameSite=Lax cookie; the database stores only
  a SHA-256 of the token. The server decides who you are; clients can no longer
  pass `user=`.
- "single" mode (LM_AUTH_MODE=single) keeps a personal install login-free: every
  request is the one local learner.
"""

import hashlib
import re
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, HTTPException, Request, Response, WebSocket
from pydantic import BaseModel

from app.config import settings

COOKIE = "lm_session"
SESSION_DAYS = 90
SINGLE_USER = "default"
USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,29}$")
_RECOVERY_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # no 0/o, 1/l/i

_hasher = PasswordHasher()  # Argon2id, library defaults
_DUMMY_HASH = _hasher.hash("timing-equalizer")

router = APIRouter(prefix="/api/auth")


# --------------------------------------------------------------------------- helpers


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_recovery_code() -> str:
    raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(16))  # ~79 bits
    return "-".join(raw[i : i + 4] for i in range(0, 16, 4))


def _norm_recovery(code: str) -> str:
    return re.sub(r"[^a-z0-9]", "", code.lower())


def _verify(hash_: str | None, secret: str) -> bool:
    try:
        return _hasher.verify(hash_ or _DUMMY_HASH, secret) and hash_ is not None
    except (VerificationError, InvalidHashError):
        return False


def client_ip(request: Request | WebSocket) -> str:
    if settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _store(request: Request | WebSocket):
    return request.app.state.store


def start_session(request: Request, response: Response, user_id: str) -> None:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
    _store(request).create_session(user_id, token_hash(token), expires.isoformat(timespec="seconds"))
    response.set_cookie(
        COOKIE,
        token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def _session_token(request: Request | WebSocket) -> str | None:
    return request.cookies.get(COOKIE)


def session_user(request: Request | WebSocket) -> str | None:
    if settings.auth_mode == "single":
        return SINGLE_USER
    token = _session_token(request)
    return _store(request).session_user(token_hash(token)) if token else None


def current_user(request: Request) -> str:
    """FastAPI dependency: the signed-in learner, or 401."""
    user = session_user(request)
    if user is None:
        raise HTTPException(401, "Your session has ended - reload the page to continue.")
    return user


# --------------------------------------------------------------------------- fair use


class RateLimiter:
    """Sliding-window counters in memory. Good for one server process; a
    multi-process deployment would move this to Redis."""

    def __init__(self) -> None:
        self._hits: dict[tuple[str, str], deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, bucket: str, key: str, limit: int, window: float) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits.setdefault((bucket, key), deque())
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()

DAY = 86400
# (limit, window seconds). Generous for real learning; there to keep
# the service affordable and to stop abuse.
LIMITS = {
    "guest": (30, 3600),  # new guest accounts per IP per hour
    "login": (10, 900),  # sign-in / recovery attempts per IP and per username
    "register": (10, 3600),
    "text": (30, DAY),  # stories and adapted texts per learner per day
    "gloss": (400, DAY),
    "turn": (600, DAY),  # conversation turns
    "assess": (400, DAY),  # pronunciation attempts
    "speak": (800, DAY),
    "import": (10, DAY),  # Anki decks uploaded per learner, and
    "import_ip": (20, 3600),  # per network and hour, as a new guest costs nothing
}

_MESSAGES = {
    "guest": "Too many new sessions from your network - try again in a while.",
    "login": "Too many attempts - wait 15 minutes and try again.",
    "register": "Too many attempts - try again in a while.",
}


def fair_use(bucket: str, key: str) -> None:
    """Raise 429 if `key` used `bucket` too often. Off in single-user mode."""
    if not settings.fair_use or settings.auth_mode == "single":
        return
    limit, window = LIMITS[bucket]
    if not limiter.allow(bucket, key, limit, window):
        raise HTTPException(
            429,
            _MESSAGES.get(
                bucket,
                "You've reached today's fair-use limit for this - it resets tomorrow.",
            ),
        )


# --------------------------------------------------------------------------- endpoints


class Credentials(BaseModel):
    username: str
    password: str


class RecoverIn(BaseModel):
    username: str
    recovery_code: str
    password: str


def _check_username(name: str) -> str:
    name = name.strip().lower()
    if not USERNAME_RE.match(name):
        raise HTTPException(
            400, "Usernames are 3-30 characters: letters, numbers, dots, dashes or underscores."
        )
    return name


def _check_password(password: str) -> str:
    if not 8 <= len(password) <= 128:
        raise HTTPException(400, "Passwords need at least 8 characters.")
    return password


def _me(request: Request, user_id: str) -> dict:
    if settings.auth_mode == "single":
        return {"mode": "single", "username": None, "is_guest": False, "has_data": True, "key": SINGLE_USER}
    user = _store(request).get_user(user_id) or {}
    return {
        "mode": "accounts",
        "username": user.get("username"),
        "is_guest": user.get("username") is None,
        "has_data": _store(request).has_learning_data(user_id),
        "created_at": user.get("created_at"),
        "key": token_hash(user_id)[:16],  # tells accounts apart in a browser that keeps lessons for several
    }


def _accounts_only() -> None:
    if settings.auth_mode == "single":
        raise HTTPException(400, "Accounts are switched off on this server (single-user mode).")


@router.get("/me")
def me(request: Request, response: Response) -> dict:
    """Who am I? Starts a guest account on first visit."""
    user = session_user(request)
    if user is None:
        fair_use("guest", client_ip(request))
        user = _store(request).create_user()
        start_session(request, response, user)
    return _me(request, user)


@router.post("/register")
def register(body: Credentials, request: Request) -> dict:
    """Name the current guest account; its learning data stays. Returns the
    recovery code - the only time it is ever shown."""
    _accounts_only()
    user = current_user(request)
    fair_use("register", client_ip(request))
    if _store(request).get_user(user)["username"] is not None:
        raise HTTPException(400, "This account already has a username.")
    username = _check_username(body.username)
    password = _check_password(body.password)
    code = new_recovery_code()
    if not _store(request).set_credentials(
        user, username, _hasher.hash(password), _hasher.hash(_norm_recovery(code))
    ):
        raise HTTPException(409, "That username is taken - try another.")
    return {**_me(request, user), "recovery_code": code}


@router.post("/login")
def login(body: Credentials, request: Request, response: Response) -> dict:
    _accounts_only()
    username = body.username.strip().lower()
    fair_use("login", client_ip(request))
    fair_use("login", f"user:{username}")
    account = _store(request).user_by_username(username)
    if not _verify(account and account["password_hash"], body.password):
        raise HTTPException(401, "That username and password don't match.")
    old = _session_token(request)
    if old:
        _store(request).delete_session(token_hash(old))
    start_session(request, response, account["id"])
    return _me(request, account["id"])


@router.post("/recover")
def recover(body: RecoverIn, request: Request, response: Response) -> dict:
    """Forgotten password: the recovery code sets a new one, signs out every other
    device, and is replaced by a new code."""
    _accounts_only()
    username = body.username.strip().lower()
    fair_use("login", client_ip(request))
    fair_use("login", f"user:{username}")
    account = _store(request).user_by_username(username)
    if not _verify(account and account["recovery_hash"], _norm_recovery(body.recovery_code)):
        raise HTTPException(401, "That username and recovery code don't match.")
    password = _check_password(body.password)
    code = new_recovery_code()
    store = _store(request)
    store.set_password(account["id"], _hasher.hash(password), _hasher.hash(_norm_recovery(code)))
    store.delete_sessions(account["id"])
    start_session(request, response, account["id"])
    return {**_me(request, account["id"]), "recovery_code": code}


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    token = _session_token(request)
    if token:
        _store(request).delete_session(token_hash(token))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.post("/logout-others")
def logout_others(request: Request) -> dict:
    """Sign out every other device."""
    _accounts_only()
    user = current_user(request)
    token = _session_token(request)
    ended = _store(request).delete_sessions(user, keep=token_hash(token) if token else None)
    return {"ok": True, "ended": ended}
