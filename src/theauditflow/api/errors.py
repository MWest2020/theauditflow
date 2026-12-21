"""Errors as application/problem+json with a stable code."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(
        self, status: int, code: str, title: str, detail: str | None = None, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(title)
        self.status, self.code, self.title, self.detail = status, code, title, detail
        self.headers = headers or {}


async def handle_api_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    body = {"type": "about:blank", "title": exc.title, "status": exc.status, "code": exc.code}
    if exc.detail:
        body["detail"] = exc.detail
    return JSONResponse(body, status_code=exc.status, media_type="application/problem+json", headers=exc.headers)
