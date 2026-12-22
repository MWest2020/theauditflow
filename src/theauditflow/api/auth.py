"""Authentication: one dependency returning (workspace_id, actor). Endpoints never know how."""

from __future__ import annotations

import base64
import hashlib
import hmac
import threading
import time
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from theauditflow.api.errors import ApiError
from theauditflow.config import AuthMode, Settings, get_settings
from theauditflow.store import DEMO_WORKSPACE

SESSION_COOKIE = "session"
DEMO_WORKSPACE_ID = str(DEMO_WORKSPACE)


@dataclass(frozen=True)
class Principal:
    workspace_id: str
    actor: str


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


def principal(request: Request, settings: Annotated[Settings, Depends(get_settings)]) -> Principal:
    header = request.headers.get("authorization", "")
    if settings.api_token is not None and header.lower().startswith("bearer "):
        if hmac.compare_digest(header[7:].strip().encode(), settings.api_token.get_secret_value().encode()):
            return Principal(DEMO_WORKSPACE_ID, "operator-token")
        raise ApiError(401, "unauthenticated", "Sign in first.")
    if settings.auth_mode is AuthMode.FORWARDED_USER:
        user = request.headers.get(settings.forwarded_user_header, "").strip().lower()
        allowed = settings.allowed_user_set()
        if user and (not allowed or user in allowed):
            return Principal(DEMO_WORKSPACE_ID, user)
        if user:
            raise ApiError(401, "not_allowed", "This account has no access to this instance.", detail=user)
        raise ApiError(401, "unauthenticated", "Sign in first.")
    cookie = request.cookies.get(SESSION_COOKIE)
    actor = read_session(settings, cookie) if cookie else None
    if actor is None:
        raise ApiError(401, "unauthenticated", "Sign in first.")
    return Principal(DEMO_WORKSPACE_ID, actor)


CurrentPrincipal = Annotated[Principal, Depends(principal)]
