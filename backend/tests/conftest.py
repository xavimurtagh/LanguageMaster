import os

import pytest

os.environ.setdefault("LM_KAI", "true")  # Kai is off unless asked for; most tests are about Kai

from app import auth


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    """Fair-use counters live in process memory; every test starts clean."""
    auth.limiter.reset()
    yield
    auth.limiter.reset()


def uid(client) -> str:
    """The user id behind a test client's session cookie."""
    from app.main import app

    return app.state.store.session_user(auth.token_hash(client.cookies[auth.COOKIE]))


class stranger:
    """Within `with stranger(client):` the client is a different, brand-new
    learner (a fresh guest session); afterwards it is itself again."""

    def __init__(self, client) -> None:
        self.client = client

    def __enter__(self):
        self.saved = dict(self.client.cookies)
        self.client.cookies.clear()
        self.client.get("/api/auth/me")
        return self.client

    def __exit__(self, *exc) -> None:
        self.client.cookies.clear()
        self.client.cookies.update(self.saved)
