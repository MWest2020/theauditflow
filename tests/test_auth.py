"""Sign-in: OIDC ID tokens verified by the API, and the local-development password (workspace-access spec)."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import ALLOWED, CLIENT_ID, ISSUER, PASSWORD, Issuer, WsClient
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import ConfigError, Settings
from theauditflow.db import Database


def test_v1_needs_session(client: TestClient) -> None:
    for path in ["/v1/overview", "/v1/me", "/v1/audits/x/export.xlsx"]:
        r = client.get(path)
        assert r.status_code == 401, path
        assert r.headers["content-type"].startswith("application/problem+json")
        assert r.json()["code"] == "unauthenticated"


def test_health_is_open(client: TestClient) -> None:
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_readyz_503_when_database_unreachable(make_settings: Callable[..., Settings]) -> None:
    c = TestClient(create_app(make_settings(database_url="postgresql://u:p@127.0.0.1:1/db")))
    assert c.get("/healthz").status_code == 200
    assert c.get("/readyz").status_code == 503


def test_api_needs_a_database(make_settings: Callable[..., Settings]) -> None:
    with pytest.raises(ConfigError):
        create_app(make_settings(database_url=None))


def test_login_sets_strict_cookie(client: TestClient) -> None:
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
    assert client.get("/v1/overview").status_code == 200
    me = client.get("/v1/me").json()
    assert me["email"] == "demo" and [w["role"] for w in me["workspaces"]] == ["owner"]


def test_tampered_session_is_refused(client: TestClient, settings: Settings) -> None:
    value = auth.make_session(settings, "demo")
    client.cookies.set("session", value.replace("demo", "admin"))
    assert client.get("/v1/overview").status_code == 401


def test_expired_session_is_refused(settings: Settings) -> None:
    value = auth.make_session(settings, "demo", now=0)
    assert auth.read_session(settings, value) is None


def test_wrong_passwords_are_throttled(client: TestClient) -> None:
    for _ in range(5):
        assert client.post("/v1/session", json={"password": "nope"}).status_code == 401
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0


def test_security_headers(signed_in: TestClient) -> None:
    r = signed_in.get("/v1/overview")
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-request-id"]


# --- OIDC -----------------------------------------------------------------------------------------


def test_oidc_settings_are_required(make_settings: Callable[..., Settings]) -> None:
    with pytest.raises(ConfigError, match="OIDC_ISSUER"):
        make_settings(auth_mode="oidc", allowed_users="a@example.org")
    with pytest.raises(ConfigError, match="ALLOWED_USERS"):
        make_settings(auth_mode="oidc", oidc_issuer=ISSUER, oidc_client_id=CLIENT_ID, oidc_jwks_url="file:///x")
    with pytest.raises(ConfigError, match="EVENT_RETENTION_DAYS"):
        make_settings(event_retention_days=364)


def test_user_comes_from_the_verified_token(as_user: Callable[..., WsClient], oidc_app: Any) -> None:
    owner = as_user("owner@example.org")
    me = owner.get("/v1/me").json()
    assert me["email"] == "owner@example.org" and me["sign_out"] == "/oauth2/sign_out"
    assert [w["role"] for w in me["workspaces"]] == ["owner"]  # listed in DEMO_WORKSPACE_OWNERS
    assert owner.get("/v1/overview").status_code == 200
    # The old proxy header alone names nobody.
    bare = TestClient(oidc_app, base_url="https://testserver")
    assert bare.get("/v1/me", headers={"X-Forwarded-Email": "owner@example.org"}).status_code == 401
    # Neither does a password.
    assert bare.post("/v1/session", json={"password": PASSWORD}).status_code == 409


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "another-client"},
        {"iss": "https://elsewhere.test/realms/test"},
        {"exp": 1000, "iat": 900},
    ],
    ids=["audience", "issuer", "expired"],
)
def test_wrong_tokens_are_refused(as_user: Callable[..., WsClient], claims: dict[str, Any]) -> None:
    assert as_user("owner@example.org", **claims).get("/v1/me").status_code == 401


def test_token_signed_by_another_key_is_refused(oidc_app: Any, tmp_path: Any) -> None:
    forger = Issuer(tmp_path)  # same kid, other key
    c = TestClient(oidc_app, base_url="https://testserver")
    r = c.get("/v1/me", headers={"Authorization": f"Bearer {forger.token('owner@example.org')}"})
    assert r.status_code == 401
    assert c.get("/v1/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_address_outside_the_dev_list(as_user: Callable[..., WsClient]) -> None:
    r = as_user("stranger@example.org").get("/v1/me")
    assert r.status_code == 401 and r.json()["code"] == "not_allowed"
    assert "stranger@example.org" not in ALLOWED


def test_added_member_is_linked_only_on_a_verified_address(as_user: Callable[..., WsClient], db: Database) -> None:
    owner = as_user("owner@example.org")
    owner.get("/v1/me")
    assert owner.post("/v1/members", json={"email": "viewer@example.org", "role": "viewer"}).status_code == 201
    unverified = as_user("viewer@example.org", email_verified=False)
    r = unverified.get("/v1/me")
    assert r.status_code == 401 and r.json()["code"] == "identity_conflict"
    verified = as_user("viewer@example.org")
    assert [w["role"] for w in verified.get("/v1/me").json()["workspaces"]] == ["viewer"]
    # Once linked, the address belongs to that subject: another subject with it is refused.
    assert as_user("viewer@example.org", sub="someone-else").get("/v1/me").status_code == 401
