"""FastAPI application. All business logic is here; the web page only renders `/v1` responses."""

from __future__ import annotations

import html
import socket
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from theauditflow.api import schemas as s
from theauditflow.api.auth import (
    DEMO_WORKSPACE_ID,
    SESSION_COOKIE,
    CurrentPrincipal,
    check_password,
    make_session,
    throttle,
)
from theauditflow.api.errors import ApiError, handle_api_error
from theauditflow.config import AuthMode, DataMode, LlmProviderKind, Settings, get_settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.decisions import DecisionLog
from theauditflow.export.xlsx import build_xlsx
from theauditflow.packs.loader import load_packs
from theauditflow.sample.overview import build_overview
from theauditflow.scan_overview import scan_overview
from theauditflow.store import ActiveScan, DbDecisionLog, latest_scan, scan_status, seed, start_scan

PROBLEM = {
    "model": s.Problem,
    "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}},
}
# An explicit description: the default reason phrase for 422 differs between Python versions.
INVALID = {**PROBLEM, "description": "The request is not valid"}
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

    # Sample mode: fixed answers. Scan mode: the latest finished scan in PostgreSQL. Either way decisions and
    # action changes go to an append-only log: PostgreSQL when DATABASE_URL is set, else process memory.
    # The overview is rebuilt (and its quotes verified again) when a scan finishes or a decision is added.
    db = Database(settings.database_url.get_secret_value()) if settings.database_url is not None else None
    scanning = settings.data_mode is DataMode.SCAN and db is not None
    log: DecisionLog = DbDecisionLog(db, uuid.UUID(DEMO_WORKSPACE_ID)) if db is not None else DecisionLog()
    provider_label = "fake" if settings.llm_provider is LlmProviderKind.FAKE else str(settings.llm_provider)
    caps = s.Capabilities(
        record_decisions=True,
        change_actions=True,
        start_scan=scanning,
        decisions_kept="database" if db is not None else "memory",
        scan_provider=provider_label if scanning else "",
    )
    sign_out = "/oauth2/sign_out" if settings.auth_mode is AuthMode.FORWARDED_USER else None
    sources = configured_sources(settings) if scanning else []

    seeded: list[bool] = []

    def rebuild() -> s.Overview:
        if db is not None and not seeded:  # the workspace and audit rows exist before anything reads them
            seed(db, settings, sources)
            seeded.append(True)
        current_log = log.load() if isinstance(log, DbDecisionLog) else log
        if scanning and db is not None:
            o = scan_overview(db, packs, settings.display_name, "", current_log, caps, provider_label)
        else:
            o = build_overview(settings.sample_dir, packs, settings.display_name, "", current_log, caps)
        return o.model_copy(update={"links": s.Links(export_xlsx=export_url(o.audit_id), sign_out=sign_out)})

    def version() -> tuple[Any, ...]:
        if db is None:
            return (len(log.rows),)
        scan = latest_scan(db) if scanning else None
        return (scan["id"] if scan else None, log.version() if isinstance(log, DbDecisionLog) else 0)

    state: dict[str, Any] = {"overview": None, "version": None}
    if db is None:
        state["overview"], state["version"] = rebuild(), version()

    def current() -> s.Overview:
        v = version()
        if state["overview"] is None or v != state["version"]:
            state["overview"], state["version"] = rebuild(), v
        overview: s.Overview = state["overview"]
        return overview

    def check_audit(audit_id: str) -> None:
        if audit_id != current().audit_id:
            raise ApiError(404, "audit_not_found", "No such audit.")

    allowed_origin = _origin(settings.base_url)

    @app.middleware("http")
    async def same_origin_writes(request: Request, call_next):  # type: ignore[no-untyped-def]
        # Writes from a browser must come from our own page. Scripts with the bearer token send no Origin.
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD", "OPTIONS") and origin is not None and origin != allowed_origin:
            return JSONResponse(
                {"type": "about:blank", "title": "Forbidden", "status": 403, "code": "cross_origin"},
                status_code=403,
                media_type="application/problem+json",
            )
        return await call_next(request)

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
        if db is not None and not db.ping():
            raise ApiError(503, "database_unreachable", "The database does not answer.")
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
        return current()

    @app.post(
        "/v1/audits/{audit_id}/requirements/{key}/decisions",
        tags=["decisions"],
        response_model=s.Requirement,
        responses={401: PROBLEM, 404: PROBLEM, 422: INVALID},
    )
    def decide_requirement(
        audit_id: str, key: str, body: s.RequirementDecisionRequest, who: CurrentPrincipal
    ) -> s.Requirement:
        check_audit(audit_id)
        if not any(r.key == key for r in current().triage.requirements):
            raise ApiError(404, "requirement_not_found", "No such requirement in this audit's scope.")
        if body.state == "not_applicable" and not body.note.strip():
            raise ApiError(422, "note_required", "Not applicable needs a note that says why.")
        if body.state is None and not body.note.strip():
            raise ApiError(422, "empty_decision", "Give a state, a note, or both.")
        log.add("requirement", key, "state", body.state, body.note.strip(), who.actor)
        return next(r for r in current().triage.requirements if r.key == key)

    @app.post(
        "/v1/contradictions/{contradiction_id}/decisions",
        tags=["decisions"],
        response_model=s.Contradiction,
        responses={401: PROBLEM, 404: PROBLEM, 422: INVALID},
    )
    def decide_contradiction(
        contradiction_id: str, body: s.ContradictionDecisionRequest, who: CurrentPrincipal
    ) -> s.Contradiction:
        if not any(c.id == contradiction_id for c in current().contradictions):
            raise ApiError(404, "contradiction_not_found", "No such contradiction.")
        if body.status == "dismissed" and not body.note.strip():
            raise ApiError(422, "note_required", "Dismissing a contradiction needs a note that says why.")
        if body.status is None and not body.note.strip():
            raise ApiError(422, "empty_decision", "Give a status, a note, or both.")
        log.add("contradiction", contradiction_id, "status", body.status, body.note.strip(), who.actor)
        return next(c for c in current().contradictions if c.id == contradiction_id)

    @app.post(
        "/v1/audits/{audit_id}/actions/{action_id}/changes",
        tags=["actions"],
        response_model=s.Action,
        responses={401: PROBLEM, 404: PROBLEM, 422: INVALID},
    )
    def change_action(audit_id: str, action_id: str, body: s.ActionChangeRequest, who: CurrentPrincipal) -> s.Action:
        check_audit(audit_id)
        if not any(a.id == action_id for a in current().preparation.actions):
            raise ApiError(404, "action_not_found", "No such action.")
        if body.text is None and body.status is None:
            raise ApiError(422, "empty_change", "Change the text, the status, or both.")
        if body.text is not None:
            log.add("action", action_id, "text", body.text.strip(), body.note.strip(), who.actor)
        if body.status is not None:
            log.add("action", action_id, "status", body.status, body.note.strip(), who.actor)
        return next(a for a in current().preparation.actions if a.id == action_id)

    @app.get(
        "/v1/audits/{audit_id}/export.xlsx",
        tags=["export"],
        responses={200: {"content": {XLSX: {}}}, 401: PROBLEM, 404: PROBLEM},
        response_class=Response,
    )
    def export(audit_id: str, _: CurrentPrincipal) -> Response:
        check_audit(audit_id)
        o = current()
        prefix = "sample-" if o.data_origin == "sample" else ""
        return Response(
            build_xlsx(o),
            media_type=XLSX,
            headers={"Content-Disposition": f'attachment; filename="{prefix}audit-preparation.xlsx"'},
        )

    @app.post(
        "/v1/scans",
        tags=["scans"],
        status_code=202,
        response_model=s.ScanStarted,
        responses={401: PROBLEM, 409: PROBLEM},
    )
    def post_scan(who: CurrentPrincipal) -> s.ScanStarted:
        if not scanning or db is None:
            raise ApiError(409, "scans_off", "This instance shows fixed sample answers; it does not scan.")
        audit = seed(db, settings, sources)
        try:
            scan_id = start_scan(db, settings, audit, sources, who.actor, provider_label)
        except ActiveScan as exc:
            raise ApiError(409, "scan_active", f"Scan {exc.scan_id} is still running.") from None
        return s.ScanStarted(id=str(scan_id), state="queued")

    @app.get("/v1/scans/latest", tags=["scans"], response_model=s.ScanStatus, responses={401: PROBLEM, 404: PROBLEM})
    def get_latest_scan(_: CurrentPrincipal) -> s.ScanStatus:
        row = latest_scan(db, finished_only=False) if scanning and db is not None else None
        if row is None:
            raise ApiError(404, "scan_not_found", "No scan has run yet.")
        return _scan_status(row["id"])

    @app.get("/v1/scans/{scan_id}", tags=["scans"], response_model=s.ScanStatus, responses={401: PROBLEM, 404: PROBLEM})
    def get_scan(scan_id: str, _: CurrentPrincipal) -> s.ScanStatus:
        try:
            sid = uuid.UUID(scan_id)
        except ValueError:
            raise ApiError(404, "scan_not_found", "No such scan.") from None
        return _scan_status(sid)

    def _scan_status(sid: uuid.UUID) -> s.ScanStatus:
        got = scan_status(db, sid) if scanning and db is not None else None
        if got is None:
            raise ApiError(404, "scan_not_found", "No such scan.")
        scan, usage = got["scan"], got["usage"]
        order = ["extract", "dedup", "claims", "landscape", "contradictions", "triage", "prepare"]
        prog = scan["progress"] or {}
        return s.ScanStatus(
            id=str(scan["id"]),
            state=scan["state"],
            step=scan["step"],
            reason=scan["reason"],
            started_at=scan["started_at"].strftime("%Y-%m-%dT%H:%M:%SZ"),
            finished_at=scan["finished_at"].strftime("%Y-%m-%dT%H:%M:%SZ") if scan["finished_at"] else None,
            started_by=scan["started_by"],
            provider=scan["provider"],
            steps=[s.ScanStep(step=k, done=prog[k]["done"], total=prog[k]["total"]) for k in order if k in prog],
            sources=[
                s.ScanSourceStatus(
                    id=r["source_id"],
                    kind=r["kind"],
                    label=r["label"],
                    state=r["state"],
                    check_ok=r["check_ok"],
                    stop_code=r["stop_code"],
                )
                for r in got["sources"]
            ],
            documents=[
                s.ScanDocumentStatus(
                    id=r["document_id"],
                    source_id=r["source_id"],
                    path="/" + r["path"],
                    name=r["name"],
                    status=r["status"],
                    skip_reason=r["skip_reason"],
                    detail=r["detail"],
                    primary=r["is_primary"],
                )
                for r in got["documents"]
            ],
            llm_calls=int(usage["calls"]),
            cached_calls=int(usage["cached"]),
            input_tokens=int(usage["tin"]),
            output_tokens=int(usage["tout"]),
            failed_calls=int(usage["failed"]),
            token_budget=int(scan["token_budget"]),
            model_ids={r["role"]: r["model_id"] for r in got["models"]},
        )

    _mount_web(app, settings)
    return app


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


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
