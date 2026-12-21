from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, TOKEN
from theauditflow.api import auth
from theauditflow.api.app import create_app


def test_v1_needs_session(client: TestClient) -> None:
    for path in ["/v1/overview", "/v1/session", "/v1/audits/x/export.xlsx"]:
        r = client.get(path)
        assert r.status_code == 401, path
        assert r.headers["content-type"].startswith("application/problem+json")
        assert r.json()["code"] == "unauthenticated"


def test_health_is_open(client: TestClient) -> None:
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_readyz_503_when_database_unreachable(make_settings) -> None:  # type: ignore[no-untyped-def]
    c = TestClient(create_app(make_settings(database_url="postgresql://u:p@127.0.0.1:1/db")))
    assert c.get("/healthz").status_code == 200
    assert c.get("/readyz").status_code == 503


def test_login_sets_strict_cookie(client: TestClient) -> None:
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
    assert client.get("/v1/overview").status_code == 200


def test_tampered_session_is_refused(client: TestClient, settings) -> None:  # type: ignore[no-untyped-def]
    value = auth.make_session(settings, "demo")
    client.cookies.set("session", value.replace("demo", "admin"))
    assert client.get("/v1/overview").status_code == 401


def test_expired_session_is_refused(settings) -> None:  # type: ignore[no-untyped-def]
    value = auth.make_session(settings, "demo", now=0)
    assert auth.read_session(settings, value) is None


def test_wrong_passwords_are_throttled(client: TestClient) -> None:
    for _ in range(5):
        assert client.post("/v1/session", json={"password": "nope"}).status_code == 401
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0


def test_bearer_token(client: TestClient) -> None:
    assert client.get("/v1/overview", headers={"Authorization": f"Bearer {TOKEN}"}).status_code == 200
    assert client.get("/v1/overview", headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_forwarded_user_mode(make_settings) -> None:  # type: ignore[no-untyped-def]
    s = make_settings(
        auth_mode="forwarded_user",
        allowed_users="a@example.org, B@example.org",
        demo_password=None,
        session_secret=None,
    )
    c = TestClient(create_app(s))
    assert c.get("/v1/overview").status_code == 401
    r = c.get("/v1/overview", headers={"X-Forwarded-Email": "x@example.org"})
    assert r.status_code == 401 and r.json()["code"] == "not_allowed"
    r = c.get("/v1/session", headers={"X-Forwarded-Email": "b@example.org"})
    assert r.status_code == 200 and r.json()["actor"] == "b@example.org"
    o = c.get("/v1/overview", headers={"X-Forwarded-Email": "a@example.org"}).json()
    assert o["links"]["sign_out"] == "/oauth2/sign_out"
    assert c.post("/v1/session", json={"password": "x"}).status_code == 409


def test_security_headers(signed_in: TestClient) -> None:
    r = signed_in.get("/v1/overview")
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"
