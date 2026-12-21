"""FastAPI application. All business logic is here; the web page only renders `/v1` responses."""

from __future__ import annotations

import html
import socket
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from theauditflow.api import schemas as s
from theauditflow.api.auth import (
    SESSION_COOKIE,
    CurrentPrincipal,
    check_password,
    make_session,
    throttle,
)
from theauditflow.api.errors import ApiError, handle_api_error
from theauditflow.config import AuthMode, Settings, get_settings
from theauditflow.export.xlsx import build_xlsx
from theauditflow.packs.loader import load_packs
from theauditflow.sample.overview import build_overview

PROBLEM = {
    "model": s.Problem,
    "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}},
}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self'; "
    "script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    packs = load_packs(settings.normpack_dir)
    app = FastAPI(title="Audit preparation API", version="0.1.0", docs_url=None, redoc_url=None)
    app.add_exception_handler(ApiError, handle_api_error)
    app.dependency_overrides[get_settings] = lambda: settings

    def export_url(audit_id: str) -> str:
        return f"/v1/audits/{audit_id}/export.xlsx"

    # Sample mode: answers are fixed, so the overview is built (and its quotes verified) once, at start.
    first = build_overview(settings.sample_dir, packs, settings.display_name, "")
    sign_out = "/oauth2/sign_out" if settings.auth_mode is AuthMode.FORWARDED_USER else None
    overview = first.model_copy(update={"links": s.Links(export_xlsx=export_url(first.audit_id), sign_out=sign_out)})

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        if request.url.path.startswith("/v1/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.get("/healthz", tags=["health"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["health"], responses={503: PROBLEM})
    def readyz() -> dict[str, str]:
        if settings.database_url is not None and not _reachable(settings.database_url.get_secret_value()):
            raise ApiError(503, "database_unreachable", "The database cannot be reached.")
        return {"status": "ready"}

    @app.post(
        "/v1/session",
        tags=["session"],
        response_model=s.SessionInfo,
        responses={401: PROBLEM, 409: PROBLEM, 429: PROBLEM},
    )
    def login(body: s.SessionRequest, response: Response) -> s.SessionInfo:
        if settings.auth_mode is not AuthMode.PASSWORD:
            raise ApiError(409, "login_elsewhere", "Sign-in is handled by the login proxy.")
        wait = throttle.retry_after()
        if wait:
            raise ApiError(
                429, "too_many_attempts", "Too many wrong passwords; wait a moment.", headers={"Retry-After": str(wait)}
            )
        if not check_password(settings, body.password):
            throttle.failed()
            raise ApiError(401, "wrong_password", "That password is not right.")
        response.set_cookie(
            SESSION_COOKIE,
            make_session(settings, "demo"),
            httponly=True,
            secure=settings.cookie_secure,
            samesite="lax",
            max_age=settings.session_max_age_seconds,
            path="/",
        )
        return s.SessionInfo(actor="demo", display_name=settings.display_name)

    @app.get("/v1/session", tags=["session"], response_model=s.SessionInfo, responses={401: PROBLEM})
    def whoami(who: CurrentPrincipal) -> s.SessionInfo:
        return s.SessionInfo(actor=who.actor, display_name=settings.display_name)

    @app.delete("/v1/session", tags=["session"], status_code=204)
    def logout(response: Response) -> Response:
        response.delete_cookie(SESSION_COOKIE, path="/")
        response.status_code = 204
        return response

    @app.get("/v1/overview", tags=["overview"], response_model=s.Overview, responses={401: PROBLEM})
    def get_overview(_: CurrentPrincipal) -> s.Overview:
        return overview

    @app.get(
        "/v1/audits/{audit_id}/export.xlsx",
        tags=["export"],
        responses={200: {"content": {XLSX: {}}}, 401: PROBLEM, 404: PROBLEM},
        response_class=Response,
    )
    def export(audit_id: str, _: CurrentPrincipal) -> Response:
        if audit_id != overview.audit_id:
            raise ApiError(404, "audit_not_found", "No such audit.")
        prefix = "sample-" if overview.data_origin == "sample" else ""
        return Response(
            build_xlsx(overview),
            media_type=XLSX,
            headers={"Content-Disposition": f'attachment; filename="{prefix}audit-preparation.xlsx"'},
        )

    _mount_web(app, settings)
    return app


def _reachable(url: str) -> bool:
    parts = urlsplit(url)
    try:
        with socket.create_connection((parts.hostname or "localhost", parts.port or 5432), timeout=1):
            return True
    except OSError:
        return False


def _mount_web(app: FastAPI, settings: Settings) -> None:
    web: Path = settings.web_dir
    index = web / "index.html"
    if not index.exists():

        @app.get("/", include_in_schema=False)
        def no_web() -> JSONResponse:
            return JSONResponse({"detail": "web/ is not built; run `npm run build` in web/"}, status_code=503)

        return
    page = index.read_text(encoding="utf-8").replace("{{DISPLAY_NAME}}", html.escape(settings.display_name))

    @app.get("/", include_in_schema=False, response_class=HTMLResponse)
    def root() -> HTMLResponse:
        return HTMLResponse(page, headers={"Cache-Control": "no-cache"})

    if (web / "assets").exists():
        app.mount("/assets", StaticFiles(directory=web / "assets"), name="assets")
