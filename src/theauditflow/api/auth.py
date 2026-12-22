"""Authentication: who is calling. Workspace membership and roles are in `api.permissions`.

- `AUTH_MODE=oidc`: the login proxy (oauth2-proxy) does the authorization code flow with PKCE and
  passes the ID token as `Authorization: Bearer <jwt>`. The API verifies signature, issuer, audience
  and expiry against the issuer's keys and takes the user from `iss` + `sub`; e-mail and name are
  display only. No header other than the verified token names the user.
- `AUTH_MODE=password`: local development; one shared password, a signed session cookie, user "demo".
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import threading
import time
from dataclasses import dataclass
from typing import Annotated, Any

import jwt
from fastapi import Depends, Request

from theauditflow.api.errors import ApiError
from theauditflow.config import AuthMode, Settings
from theauditflow.db import Database
from theauditflow.identity import User, user_from_claims

SESSION_COOKIE = "session"
LOCAL_ISSUER = "local"
DEMO_USER = "demo"


@dataclass(frozen=True)
class Principal:
    user: User
    # The identity provider's session id (`sid`), so the first request of a session can be logged once.
    session: str | None = None

    @property
    def actor(self) -> str:
        return self.user.email


class OidcVerifier:
    """Verifies ID tokens; keys come from the JWKS URL and are cached (refetched for an unknown `kid`)."""

    def __init__(self, issuer: str, client_id: str, jwks_url: str) -> None:
        self.issuer, self.client_id = issuer, client_id
        self.jwks = jwt.PyJWKClient(
            jwks_url, cache_keys=True, lifespan=600, timeout=5, headers={"User-Agent": "audit-prep-api"}
        )

    def verify(self, token: str) -> dict[str, Any]:
        key = self.jwks.get_signing_key_from_jwt(token)
        claims: dict[str, Any] = jwt.decode(
            token,
            key.key,
            algorithms=["RS256", "ES256", "PS256"],
            audience=self.client_id,
            issuer=self.issuer,
            leeway=30,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
        return claims


def _sign(secret: bytes, payload: str) -> str:
    mac = hmac.new(secret, payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).decode().rstrip("=")


def make_session(settings: Settings, actor: str, now: float | None = None) -> str:
    assert settings.session_secret is not None
    expires = int((time.time() if now is None else now) + settings.session_max_age_seconds)
    payload = f"{actor}|{expires}"
    return f"{payload}|{_sign(settings.session_secret.get_secret_value().encode(), payload)}"


def read_session(settings: Settings, value: str, now: float | None = None) -> str | None:
    if settings.session_secret is None:
        return None
    try:
        actor, expires, mac = value.rsplit("|", 2)
    except ValueError:
        return None
    expected = _sign(settings.session_secret.get_secret_value().encode(), f"{actor}|{expires}")
    if not hmac.compare_digest(mac, expected):
        return None
    if not expires.isdigit() or int(expires) < (time.time() if now is None else now):
        return None
    return actor


class LoginThrottle:
    """Five wrong passwords within a minute delay further attempts (demo-runtime spec)."""

    def __init__(self, limit: int = 5, window: float = 60.0) -> None:
        self.limit, self.window = limit, window
        self._failures: list[float] = []
        self._lock = threading.Lock()

    def retry_after(self, now: float | None = None) -> int:
        now = time.time() if now is None else now
        with self._lock:
            self._failures = [t for t in self._failures if now - t < self.window]
            if len(self._failures) >= self.limit:
                return max(1, int(self.window - (now - self._failures[0])) + 1)
            return 0

    def failed(self, now: float | None = None) -> None:
        with self._lock:
            self._failures.append(time.time() if now is None else now)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()


throttle = LoginThrottle()


def check_password(settings: Settings, password: str) -> bool:
    if settings.demo_password is None:
        return False
    return hmac.compare_digest(password.encode(), settings.demo_password.get_secret_value().encode())


def _unauthenticated() -> ApiError:
    return ApiError(401, "unauthenticated", "Sign in first.")


def principal(request: Request) -> Principal:
    settings: Settings = request.app.state.settings
    db: Database = request.app.state.db
    if settings.auth_mode is AuthMode.OIDC:
        header = request.headers.get("authorization", "")
        if not header.lower().startswith("bearer "):
            raise _unauthenticated()
        verifier: OidcVerifier = request.app.state.verifier
        try:
            claims = verifier.verify(header[7:].strip())
        except (jwt.PyJWTError, OSError):
            raise _unauthenticated() from None
        email = str(claims.get("email") or "").strip().lower()
        allowed = settings.allowed_user_set()
        if not email or (allowed and email not in allowed):
            raise ApiError(401, "not_allowed", "This account has no access to this instance.", detail=email or None)
        name = str(claims.get("name") or claims.get("preferred_username") or email)
        user = user_from_claims(
            db, str(claims["iss"]), str(claims["sub"]), email, name, bool(claims.get("email_verified"))
        )
        if user is None:
            raise ApiError(
                401, "identity_conflict", "This e-mail address belongs to another sign-in.", detail=email or None
            )
        sid = claims.get("sid")
        return Principal(user, str(sid) if sid else None)
    cookie = request.cookies.get(SESSION_COOKIE)
    actor = read_session(settings, cookie) if cookie else None
    if actor is None:
        raise _unauthenticated()
    user = user_from_claims(db, LOCAL_ISSUER, actor, actor, actor, True)
    if user is None:
        raise _unauthenticated()
    return Principal(user, cookie[-16:] if cookie else None)


CurrentPrincipal = Annotated[Principal, Depends(principal)]
