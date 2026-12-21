from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import Settings

PASSWORD = "correct horse battery"
TOKEN = "t" * 40


@pytest.fixture
def make_settings() -> Callable[..., Settings]:
    def make(**kw: Any) -> Settings:
        base: dict[str, Any] = {"demo_password": PASSWORD, "session_secret": "s" * 40, "api_token": TOKEN}
        base.update(kw)
        return Settings(**base)

    return make


@pytest.fixture
def settings(make_settings: Callable[..., Settings]) -> Settings:
    return make_settings()


@pytest.fixture
def client(settings: Settings) -> TestClient:
    auth.throttle.reset()
    return TestClient(create_app(settings), base_url="https://testserver")


@pytest.fixture
def signed_in(client: TestClient) -> TestClient:
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 200
    return client
