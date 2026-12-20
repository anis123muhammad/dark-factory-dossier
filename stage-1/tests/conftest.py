from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from starlette.testclient import TestClient

from app.main import create_app
from app.service import BuildContext, BuildOutcome
from app.store import empty_fields

FIXTURE: dict[str, Any] = {
    "now": "2026-03-01T09:00:00+00:00",
    "users": [
        {"id": "u_ada", "email": "ada@example.com", "password": "correct horse", "display_name": "Ada"},
        {"id": "u_bob", "email": "bob@example.com", "password": "correct horse", "display_name": "Bob"},
    ],
}


class FakeEngine:
    """Build engine stand-in: records builds, can be held open, returns a configurable outcome."""

    def __init__(self) -> None:
        self.builds: list[str] = []
        self.hold = False
        self.charge_per_build = 0
        self.outcome: Callable[[BuildContext], BuildOutcome] = lambda ctx: BuildOutcome(True, empty_fields())

    async def run(self, ctx: BuildContext) -> BuildOutcome:
        self.builds.append(ctx.domain)
        if self.charge_per_build:
            ctx.charge(self.charge_per_build)
        while self.hold:
            await asyncio.sleep(0.005)
        return self.outcome(ctx)


class Api:
    def __init__(self, client: TestClient, engine: FakeEngine) -> None:
        self.client = client
        self.engine = engine
        self.service = client.app.state.service  # type: ignore[attr-defined]

    def reset(self, fixture: dict[str, Any] | None = None) -> None:
        r = self.client.post("/_test/reset", json=fixture or FIXTURE)
        assert r.status_code == 204, r.text

    def token(self, email: str = "ada@example.com", password: str = "correct horse") -> str:
        r = self.client.post("/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, r.text
        return r.json()["token"]

    def headers(self, token: str, key: str | None = None) -> dict[str, str]:
        h = {"Authorization": f"Bearer {token}"}
        if key is not None:
            h["Idempotency-Key"] = key
        return h

    def wait_builds(self) -> None:
        self.client.portal.call(self.service.wait_for_builds)  # type: ignore[union-attr]


@pytest.fixture
def api() -> Iterator[Api]:
    engine = FakeEngine()
    app = create_app(engine, live_mode=False)
    with TestClient(app) as client:
        a = Api(client, engine)
        a.reset()
        yield a
