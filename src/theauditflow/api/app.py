"""FastAPI application. All business logic is here; the web page only renders `/v1` responses.

Every workspace route goes through `permissions.member` (role in that workspace, one permission per
route) and reads and writes only through `Database.tx(workspace_id)` (forced row-level security).
"""

from __future__ import annotations

import base64
import binascii
import html
import socket
import threading
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from theauditflow.api import schemas as s
from theauditflow.api.auth import (
    DEMO_USER,
    SESSION_COOKIE,
    CurrentPrincipal,
    OidcVerifier,
    check_password,
    make_session,
    throttle,
)
from theauditflow.api.errors import ApiError, handle_api_error
from theauditflow.api.permissions import CurrentMember, Membership, new_seen
from theauditflow.config import AuthMode, ConfigError, DataClass, DataMode, LlmProviderKind, Settings, get_settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.decisions import CONFIRMATION, PRIMARY, evidence_fingerprint
from theauditflow.export.xlsx import build_xlsx
from theauditflow.identity import (
    PERMISSIONS,
    LastOwner,
    NotMember,
    Perm,
    Role,
    create_workspace,
    members,
    remove_member,
    rename_workspace,
    set_member,
    user_by_email,
    workspace_name,
    workspaces_of,
)
from theauditflow.own_standards import (
    OwnStandard,
    OwnStandardError,
    activate,
    create_draft,
    delete_standard,
    get_standard,
    list_standards,
    packs_for,
    save_standard,
    sees_text,
    set_text_readers,
    text_readers,
)
from theauditflow.own_standards import version as own_version
from theauditflow.packs.importer import DraftRequirement, ImportFailed, import_isolated
from theauditflow.packs.loader import OWN_PREFIX, load_packs
from theauditflow.sample.overview import build_overview
from theauditflow.scan_overview import scan_overview
from theauditflow.store import (
    DEMO_WORKSPACE,
    ActiveScan,
    AllowanceExhausted,
    DbDecisionLog,
    ScanRefused,
    event,
    get_audit,
    latest_scan,
    prepare_workspace,
    record,
    request_model_step,
    scan_chapters,
    scan_status,
    seed,
    set_scope,
    start_scan,
)
from theauditflow.style import Checked, StyleError, check, check_logo, ink_for
from theauditflow.workspace_profile import get_logo, get_plan, get_style, set_logo, set_plan, set_style

PROBLEM = {
    "model": s.Problem,
    "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}},
}
# An explicit description: the default reason phrase for 422 differs between Python versions.
INVALID = {**PROBLEM, "description": "The request is not valid"}
# Every workspace route can answer these: not signed in, role lacks the permission, no such workspace.
WS_ERRORS: dict[int | str, dict[str, Any]] = {401: PROBLEM, 403: PROBLEM, 404: PROBLEM}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
W = "/v1/workspaces/{workspace_id}"

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self'; "
    "script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


def create_app(settings: Settings | None = None, *, schema_only: bool = False) -> FastAPI:
    """`schema_only`: build the routes for the OpenAPI document without a database."""
    settings = settings or get_settings()
    if settings.database_url is None and not schema_only:
        raise ConfigError("the API needs DATABASE_URL (users, workspaces and decisions live in PostgreSQL)")
    packs = load_packs(settings.normpack_dir)
    app = FastAPI(title="Audit preparation API", version="0.2.0", docs_url=None, redoc_url=None)
    app.add_exception_handler(ApiError, handle_api_error)
    app.dependency_overrides[get_settings] = lambda: settings

    db = Database(settings.database_url.get_secret_value()) if settings.database_url is not None else None
    app.state.settings, app.state.db = settings, db
    app.state.seen = new_seen()
    app.state.verifier = (
        OidcVerifier(settings.oidc_issuer, settings.oidc_client_id, settings.oidc_jwks_url)
        if settings.auth_mode is AuthMode.OIDC
        and settings.oidc_issuer
        and settings.oidc_client_id
        and settings.oidc_jwks_url
        else None
    )
    scanning = settings.data_mode is DataMode.SCAN
    provider_label = "fake" if settings.llm_provider is LlmProviderKind.FAKE else str(settings.llm_provider)
    sign_out = settings.oidc_sign_out_url if settings.auth_mode is AuthMode.OIDC else None
    sources = configured_sources(settings) if scanning else []
    # Operator-configured sources serve every workspace on a synthetic-data instance; with customer data a
    # workspace gets only the sources it connects itself (add-source-onboarding).
    new_workspace_sources = sources if settings.data_class is DataClass.SYNTHETIC else []

    def database() -> Database:
        assert db is not None
        return db

    if not scanning:  # sample mode: every fixed quote is verified at start; a missing one stops the process
        build_overview(settings.sample_dir, packs, settings.display_name, "")

    seeded = threading.Event()

    def ensure_seeded() -> None:
        # Lazily, so the API starts while the database is still coming up; the migrate job seeds as well.
        if not seeded.is_set():
            seed(database(), settings, sources)
            seeded.set()

    # One overview per workspace, rebuilt (and its quotes verified again) when a scan finishes or a row is
    # added to the decision log. Role-dependent parts (capabilities, links) are set per request.
    cache: dict[uuid.UUID, tuple[Any, s.Overview]] = {}
    cache_lock = threading.Lock()

    def version(ws: uuid.UUID) -> tuple[Any, ...]:
        scan = latest_scan(database(), ws) if scanning else None
        with database().tx(ws) as tx:
            own = own_version(tx)
        return (scan["id"] if scan else None, DbDecisionLog(database(), ws).version(), own)

    def rebuild(ws: uuid.UUID) -> s.Overview:
        log = DbDecisionLog(database(), ws).load()
        caps = s.read_only_capabilities("database")
        if scanning:
            mine = packs_for(database(), ws, packs)
            return scan_overview(database(), ws, mine, settings.display_name, "", log, caps, provider_label)
        with database().tx(ws) as tx:
            name = workspace_name(tx)
        return build_overview(
            settings.sample_dir, packs, settings.display_name, "", log, caps, workspace_id=str(ws), workspace_name=name
        )

    def current(ws: uuid.UUID) -> s.Overview:
        v = version(ws)
        with cache_lock:
            hit = cache.get(ws)
        if hit is not None and hit[0] == v:
            return hit[1]
        o = rebuild(ws)
        with cache_lock:
            cache[ws] = (v, o)
        return o

    def capabilities(role: Role, ws: uuid.UUID | None = None) -> s.Capabilities:
        from theauditflow.masking import store as masking_store
        from theauditflow.masking.apply import available

        can = PERMISSIONS[role]
        return s.Capabilities(
            role=role.value,
            record_decisions=Perm.DECIDE in can,
            change_actions=Perm.DECIDE in can,
            start_scan=scanning and Perm.SCAN in can,
            confirm=Perm.CONFIRM in can,
            choose_primary=scanning and Perm.DECIDE in can,
            read_log=Perm.LOG in can,
            manage_members=Perm.MANAGE in can,
            plan_audit=Perm.PLAN in can,
            manage_style=Perm.MANAGE in can,
            decisions_kept="database",
            scan_provider=provider_label if scanning else "",
            scan_location=settings.provider_location if scanning else "",
            masking_available=scanning and available(settings),
            masking_on=scanning and ws is not None and masking_store.is_enabled(database(), ws),
        )

    def plan_of(m: Membership, audit_id: str) -> s.AuditPlan:
        with database().tx(m.workspace_id) as tx:
            p = get_plan(tx, uuid.UUID(audit_id))
        return s.AuditPlan(
            planned_on=p.planned_on.isoformat() if p.planned_on else None,
            days_to_go=(p.planned_on - date.today()).days if p.planned_on else None,
            auditor_name=p.auditor_name,
            auditor_org=p.auditor_org,
            scope_note=p.scope_note,
            updated_at=_iso(p.updated_at),
            updated_by=p.updated_by,
        )

    def style_of(m: Membership, workspace: str) -> s.OrgStyle:
        with database().tx(m.workspace_id) as tx:
            st = get_style(tx)
        accent, dark = st.accent, st.accent_dark
        return s.OrgStyle(
            display_name=st.display_name or workspace,
            accent=accent,
            accent_ink=ink_for(accent, "light") if accent else None,
            accent_dark=dark,
            accent_ink_dark=ink_for(dark, "dark") if dark else None,
            accent_dark_derived=st.accent_dark_derived,
            logo_url=f"/v1/workspaces/{m.workspace_id}/style/logo?v={st.logo_sha256[:12]}" if st.logo_sha256 else None,
            logo_type=st.logo_type,
            updated_at=_iso(st.updated_at),
            updated_by=st.updated_by,
        )

    def may_read_text(m: Membership) -> bool:
        """Whether the caller's role may read the full text of this workspace's own standards: the owner's
        choice (docs/reference/own-standards.md). Checked on every answer that would carry that text."""
        with database().tx(m.workspace_id) as tx:
            return sees_text(m.role, text_readers(tx))

    def requirement_for(m: Membership, r: s.Requirement, allowed: bool | None = None) -> s.Requirement:
        """A requirement as this caller may see it: an own standard's text only when the owner allows it."""
        if not r.pack_id.startswith(OWN_PREFIX):
            return r
        if allowed is None:
            allowed = may_read_text(m)
        if allowed:
            return r
        return r.model_copy(update={"question": "", "question_hidden": True})

    def view(m: Membership) -> s.Overview:
        o = current(m.workspace_id)
        links = s.Links(
            export_xlsx=f"/v1/workspaces/{m.workspace_id}/audits/{o.audit_id}/export.xlsx", sign_out=sign_out
        )
        update: dict[str, Any] = {
            "capabilities": capabilities(m.role, m.workspace_id),
            "links": links,
            "audit_plan": plan_of(m, o.audit_id),
            "style": style_of(m, o.workspace_name),
        }
        if any(r.pack_id.startswith(OWN_PREFIX) for r in o.triage.requirements) and not may_read_text(m):
            reqs = [requirement_for(m, r, False) for r in o.triage.requirements]
            update["triage"] = o.triage.model_copy(update={"requirements": reqs})
        return o.model_copy(update=update)

    def check_audit(m: Membership, audit_id: str) -> s.Overview:
        o = current(m.workspace_id)
        if audit_id != o.audit_id:
            raise ApiError(404, "audit_not_found", "No such audit.")
        return o

    def log_of(m: Membership) -> DbDecisionLog:
        return DbDecisionLog(database(), m.workspace_id)

    allowed_origin = _origin(settings.base_url)

    @app.middleware("http")
    async def same_origin_writes(request: Request, call_next):  # type: ignore[no-untyped-def]
        # Writes from a browser must come from our own page. Scripts send no Origin.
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
        request.state.request_id = uuid.uuid4().hex[:16]
        response = await call_next(request)
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        if request.url.path.startswith("/v1/"):
            response.headers.setdefault("Cache-Control", "no-store")
            response.headers.setdefault("X-Request-Id", request.state.request_id)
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

    # --- session and user -------------------------------------------------------------------------

    @app.post(
        "/v1/session",
        tags=["session"],
        response_model=s.SessionInfo,
        responses={401: PROBLEM, 409: PROBLEM, 429: PROBLEM},
    )
    def login(body: s.SessionRequest, response: Response) -> s.SessionInfo:
        if settings.auth_mode is not AuthMode.PASSWORD:
            raise ApiError(409, "login_elsewhere", "Sign-in is handled by the identity provider.")
        wait = throttle.retry_after()
        if wait:
            raise ApiError(
                429, "too_many_attempts", "Too many wrong passwords; wait a moment.", headers={"Retry-After": str(wait)}
            )
        if not check_password(settings, body.password):
            throttle.failed()
            raise ApiError(401, "wrong_password", "That password is not right.")
        ensure_seeded()
        response.set_cookie(
            SESSION_COOKIE,
            make_session(settings, DEMO_USER),
            httponly=True,
            secure=settings.cookie_secure,
            samesite="lax",
            max_age=settings.session_max_age_seconds,
            path="/",
        )
        return s.SessionInfo(actor=DEMO_USER, display_name=settings.display_name)

    @app.delete("/v1/session", tags=["session"], status_code=204)
    def logout(response: Response) -> Response:
        response.delete_cookie(SESSION_COOKIE, path="/")
        response.status_code = 204
        return response

    @app.get("/v1/me", tags=["session"], response_model=s.Me, responses={401: PROBLEM})
    def me(who: CurrentPrincipal) -> s.Me:
        ensure_seeded()
        return s.Me(
            email=who.user.email,
            name=who.user.name,
            display_name=settings.display_name,
            workspaces=[
                s.WorkspaceInfo(id=str(w.id), name=w.name, role=w.role.value)
                for w in workspaces_of(database(), who.user.id)
            ],
            can_create_workspace=settings.allow_workspace_creation,
            sign_out=sign_out,
        )

    # --- workspaces and members -------------------------------------------------------------------

    @app.post(
        "/v1/workspaces",
        tags=["workspaces"],
        status_code=201,
        response_model=s.WorkspaceInfo,
        responses={401: PROBLEM, 403: PROBLEM, 422: INVALID},
    )
    def post_workspace(body: s.WorkspaceRequest, request: Request, who: CurrentPrincipal) -> s.WorkspaceInfo:
        if not settings.allow_workspace_creation:
            raise ApiError(403, "forbidden", "Workspaces are created by the operator on this instance.")
        name = body.name.strip()
        if not name:
            raise ApiError(422, "name_required", "Give the workspace a name.")
        ws = create_workspace(database(), name, who.user)
        prepare_workspace(database(), ws, settings, new_workspace_sources)
        record(
            database(),
            ws,
            who.actor,
            "workspace.create",
            "workspace",
            str(ws),
            actor_id=who.user.id,
            request_id=request.state.request_id,
        )
        return s.WorkspaceInfo(id=str(ws), name=name, role="owner")

    @app.patch(W, tags=["workspaces"], response_model=s.WorkspaceInfo, responses={**WS_ERRORS, 422: INVALID})
    def patch_workspace(body: s.WorkspaceRequest, m: CurrentMember) -> s.WorkspaceInfo:
        name = body.name.strip()
        if not name:
            raise ApiError(422, "name_required", "Give the workspace a name.")
        rename_workspace(database(), m.workspace_id, name)
        _log(m, "workspace.rename", "workspace", str(m.workspace_id))
        with cache_lock:
            cache.pop(m.workspace_id, None)
        return s.WorkspaceInfo(id=str(m.workspace_id), name=name, role=m.role.value)

    def _member_info(x: Any) -> s.MemberInfo:
        return s.MemberInfo(
            user_id=str(x.user_id), email=x.email, name=x.name, role=x.role.value, signed_in=x.signed_in
        )

    def _members(m: Membership) -> list[s.MemberInfo]:
        with database().tx(m.workspace_id) as tx:
            return [_member_info(x) for x in members(tx)]

    @app.get(f"{W}/members", tags=["workspaces"], response_model=list[s.MemberInfo], responses=WS_ERRORS)
    def get_members(m: CurrentMember) -> list[s.MemberInfo]:
        return _members(m)

    @app.post(
        f"{W}/members",
        tags=["workspaces"],
        status_code=201,
        response_model=s.MemberInfo,
        responses={**WS_ERRORS, 409: PROBLEM, 422: INVALID},
    )
    def post_member(body: s.MemberRequest, m: CurrentMember) -> s.MemberInfo:
        user = user_by_email(database(), body.email)
        assert user is not None
        try:
            with database().tx(m.workspace_id) as tx:
                set_member(tx, user.id, Role(body.role), m.who.user.id)
        except LastOwner:
            raise ApiError(409, "last_owner", "A workspace keeps at least one owner.") from None
        _log(m, "member.add", "user", str(user.id))
        return next(x for x in _members(m) if x.user_id == str(user.id))

    def _user_id(user_id: str) -> uuid.UUID:
        try:
            return uuid.UUID(user_id)
        except ValueError:
            raise ApiError(404, "member_not_found", "No such member.") from None

    @app.patch(
        f"{W}/members/{{user_id}}",
        tags=["workspaces"],
        response_model=s.MemberInfo,
        responses={**WS_ERRORS, 409: PROBLEM, 422: INVALID},
    )
    def patch_member(user_id: str, body: s.RoleRequest, m: CurrentMember) -> s.MemberInfo:
        uid = _user_id(user_id)
        if not any(x.user_id == str(uid) for x in _members(m)):
            raise ApiError(404, "member_not_found", "No such member.")
        try:
            with database().tx(m.workspace_id) as tx:
                set_member(tx, uid, Role(body.role), m.who.user.id)
        except LastOwner:
            raise ApiError(409, "last_owner", "A workspace keeps at least one owner.") from None
        _log(m, "member.role", "user", str(uid))
        return next(x for x in _members(m) if x.user_id == str(uid))

    @app.delete(f"{W}/members/{{user_id}}", tags=["workspaces"], status_code=204, responses={**WS_ERRORS, 409: PROBLEM})
    def delete_member(user_id: str, m: CurrentMember) -> Response:
        uid = _user_id(user_id)
        try:
            with database().tx(m.workspace_id) as tx:
                remove_member(tx, uid)
        except NotMember:
            raise ApiError(404, "member_not_found", "No such member.") from None
        except LastOwner:
            raise ApiError(409, "last_owner", "A workspace keeps at least one owner.") from None
        _log(m, "member.remove", "user", str(uid))
        return Response(status_code=204)

    @app.get(f"{W}/events", tags=["workspaces"], response_model=s.EventPage, responses={**WS_ERRORS, 422: INVALID})
    def get_events(
        m: CurrentMember,
        action: str | None = Query(None, max_length=60),
        actor: str | None = Query(None, max_length=254),
        since: datetime | None = None,
        until: datetime | None = None,
        before: int | None = Query(None, ge=1),
        limit: int = Query(50, ge=1, le=200),
    ) -> s.EventPage:
        where = ["workspace_id = %(ws)s"]
        params: dict[str, Any] = {"limit": limit + 1}
        for clause, key, value in (
            ("action = %(action)s", "action", action),
            ("lower(actor) = lower(%(actor)s)", "actor", actor),
            ("at >= %(since)s", "since", since),
            ("at < %(until)s", "until", until),
            ("id < %(before)s", "before", before),
        ):
            if value is not None:
                where.append(clause)
                params[key] = value
        with database().tx(m.workspace_id) as tx:
            rows = tx.all(
                "select id, at, actor, action, object_type, object_id, outcome from event "  # noqa: S608
                f"where {' and '.join(where)} order by id desc limit %(limit)s",
                params,
            )
        page = rows[:limit]
        return s.EventPage(
            events=[
                s.Event(
                    id=int(r["id"]),
                    at=r["at"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    actor=r["actor"],
                    action=r["action"],
                    object_type=r["object_type"],
                    object_id=r["object_id"],
                    outcome=r["outcome"],
                )
                for r in page
            ],
            next_before=int(page[-1]["id"]) if len(rows) > limit else None,
        )

    def _log(m: Membership, action: str, object_type: str, object_id: str) -> None:
        with database().tx(m.workspace_id) as tx:
            event(tx, m.who.actor, action, object_type, object_id, actor_id=m.who.user.id, request_id=m.request_id)

    # --- overview, decisions, confirmations -------------------------------------------------------

    @app.get(f"{W}/overview", tags=["overview"], response_model=s.Overview, responses=WS_ERRORS)
    def get_overview(m: CurrentMember) -> s.Overview:
        return view(m)

    @app.post(
        f"{W}/audits/{{audit_id}}/requirements/{{key}}/decisions",
        tags=["decisions"],
        response_model=s.Requirement,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def decide_requirement(
        audit_id: str, key: str, body: s.RequirementDecisionRequest, m: CurrentMember
    ) -> s.Requirement:
        o = check_audit(m, audit_id)
        req = next((r for r in o.triage.requirements if r.key == key), None)
        if req is None:
            raise ApiError(404, "requirement_not_found", "No such requirement in this audit's scope.")
        if body.state == "not_applicable" and not body.note.strip():
            raise ApiError(422, "note_required", "Not applicable needs a note that says why.")
        if body.state is None and not body.note.strip():
            raise ApiError(422, "empty_decision", "Give a state, a note, or both.")
        basis = evidence_fingerprint(str(req.proposed_state), [(q.document_id, q.text) for q in req.quotes])
        log_of(m).add(
            "requirement", key, "state", body.state, body.note.strip(), m.who.actor, basis=basis, actor_id=m.who.user.id
        )
        return requirement_for(m, next(r for r in current(m.workspace_id).triage.requirements if r.key == key))

    @app.post(
        f"{W}/audits/{{audit_id}}/requirements/{{key}}/confirmations",
        tags=["decisions"],
        response_model=s.Requirement,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def confirm_requirement(audit_id: str, key: str, body: s.ConfirmationRequest, m: CurrentMember) -> s.Requirement:
        o = check_audit(m, audit_id)
        req = next((r for r in o.triage.requirements if r.key == key), None)
        if req is None:
            raise ApiError(404, "requirement_not_found", "No such requirement in this audit's scope.")
        if body.verdict == "disputed" and not body.note.strip():
            raise ApiError(422, "note_required", "Disputing a decision needs a note that says why.")
        log_of(m).add(
            "requirement",
            key,
            CONFIRMATION,
            body.verdict,
            body.note.strip(),
            m.who.actor,
            basis=str(req.effective_state),
            actor_id=m.who.user.id,
        )
        return requirement_for(m, next(r for r in current(m.workspace_id).triage.requirements if r.key == key))

    @app.post(
        f"{W}/contradictions/{{contradiction_id}}/decisions",
        tags=["decisions"],
        response_model=s.Contradiction,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def decide_contradiction(
        contradiction_id: str, body: s.ContradictionDecisionRequest, m: CurrentMember
    ) -> s.Contradiction:
        if not any(c.id == contradiction_id for c in current(m.workspace_id).contradictions):
            raise ApiError(404, "contradiction_not_found", "No such contradiction.")
        if body.status == "dismissed" and not body.note.strip():
            raise ApiError(422, "note_required", "Dismissing a contradiction needs a note that says why.")
        if body.status is None and not body.note.strip():
            raise ApiError(422, "empty_decision", "Give a status, a note, or both.")
        log_of(m).add(
            "contradiction",
            contradiction_id,
            "status",
            body.status,
            body.note.strip(),
            m.who.actor,
            actor_id=m.who.user.id,
        )
        return next(c for c in current(m.workspace_id).contradictions if c.id == contradiction_id)

    @app.post(
        f"{W}/contradictions/{{contradiction_id}}/confirmations",
        tags=["decisions"],
        response_model=s.Contradiction,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def confirm_contradiction(contradiction_id: str, body: s.ConfirmationRequest, m: CurrentMember) -> s.Contradiction:
        c = next((c for c in current(m.workspace_id).contradictions if c.id == contradiction_id), None)
        if c is None:
            raise ApiError(404, "contradiction_not_found", "No such contradiction.")
        if body.verdict == "disputed" and not body.note.strip():
            raise ApiError(422, "note_required", "Disputing a decision needs a note that says why.")
        log_of(m).add(
            "contradiction",
            contradiction_id,
            CONFIRMATION,
            body.verdict,
            body.note.strip(),
            m.who.actor,
            basis=c.status,
            actor_id=m.who.user.id,
        )
        return next(c for c in current(m.workspace_id).contradictions if c.id == contradiction_id)

    @app.post(
        f"{W}/audits/{{audit_id}}/actions/{{action_id}}/changes",
        tags=["actions"],
        response_model=s.Action,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def change_action(audit_id: str, action_id: str, body: s.ActionChangeRequest, m: CurrentMember) -> s.Action:
        o = check_audit(m, audit_id)
        if not any(a.id == action_id for a in o.preparation.actions):
            raise ApiError(404, "action_not_found", "No such action.")
        if body.text is None and body.status is None:
            raise ApiError(422, "empty_change", "Change the text, the status, or both.")
        log = log_of(m)
        if body.text is not None:
            log.add(
                "action", action_id, "text", body.text.strip(), body.note.strip(), m.who.actor, actor_id=m.who.user.id
            )
        if body.status is not None:
            log.add("action", action_id, "status", body.status, body.note.strip(), m.who.actor, actor_id=m.who.user.id)
        return next(a for a in current(m.workspace_id).preparation.actions if a.id == action_id)

    @app.post(
        f"{W}/documents/{{document_id}}/primary",
        tags=["decisions"],
        response_model=s.DuplicateGroup,
        responses={**WS_ERRORS, 409: PROBLEM, 422: INVALID},
    )
    def choose_primary(document_id: str, body: s.PrimaryRequest, m: CurrentMember) -> s.DuplicateGroup:
        if not scanning:
            raise ApiError(
                409, "scans_off", "This instance shows fixed sample answers; a primary takes effect at a scan."
            )
        o = current(m.workspace_id)
        group = next((g for g in o.duplicate_groups if document_id in g.document_ids), None)
        if group is None:
            if any(d.id == document_id for d in o.documents):
                raise ApiError(422, "not_in_group", "This document has no copies or versions to choose between.")
            raise ApiError(404, "document_not_found", "No such document.")
        log_of(m).add(
            "document", document_id, PRIMARY, "primary", body.note.strip(), m.who.actor, actor_id=m.who.user.id
        )
        return next(g for g in current(m.workspace_id).duplicate_groups if g.id == group.id)

    @app.get(
        f"{W}/audits/{{audit_id}}/export.xlsx",
        tags=["export"],
        responses={200: {"content": {XLSX: {}}}, **WS_ERRORS},
        response_class=Response,
    )
    def export(audit_id: str, m: CurrentMember) -> Response:
        check_audit(m, audit_id)
        o = view(m)
        _log(m, "export.download", "audit", audit_id)
        prefix = "sample-" if o.data_origin == "sample" else ""
        with database().tx(m.workspace_id) as tx:
            got = get_logo(tx)
        return Response(
            build_xlsx(o, (got[0], got[1]) if got else None),
            media_type=XLSX,
            headers={"Content-Disposition": f'attachment; filename="{prefix}audit-preparation.xlsx"'},
        )

    # --- the planned audit and the organisation's style -------------------------------------------

    @app.put(
        f"{W}/audits/{{audit_id}}/plan",
        tags=["audit"],
        response_model=s.AuditPlan,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def put_plan(audit_id: str, body: s.AuditPlanRequest, m: CurrentMember) -> s.AuditPlan:
        check_audit(m, audit_id)
        with database().tx(m.workspace_id) as tx:
            set_plan(
                tx,
                uuid.UUID(audit_id),
                body.planned_on,
                body.auditor_name.strip(),
                body.auditor_org.strip(),
                body.scope_note.strip(),
                m.who.actor,
            )
        _log(m, "audit.plan", "audit", audit_id)
        return plan_of(m, audit_id)

    def _contrast(checked: Checked) -> s.ContrastReport:
        return s.ContrastReport(
            ok=checked.ok,
            accent=checked.accent,
            accent_dark=checked.accent_dark,
            pairs=[
                s.ContrastPair(
                    theme=p.theme,
                    pair=p.pair,
                    foreground=p.foreground,
                    background=p.background,
                    ratio=round(p.ratio, 2),
                    ok=p.ok,
                )
                for p in checked.pairs
            ],
        )

    def _checked(accent: str | None, accent_dark: str | None) -> Checked:
        try:
            return check(accent, accent_dark if accent else None)
        except StyleError as exc:
            raise ApiError(422, exc.code, "The colour cannot be used.", exc.detail) from None

    @app.post(
        f"{W}/style/check", tags=["style"], response_model=s.ContrastReport, responses={**WS_ERRORS, 422: INVALID}
    )
    def check_style(body: s.OrgStyleRequest, m: CurrentMember) -> s.ContrastReport:
        """The contrast of a primary colour in both themes, without saving it."""
        return _contrast(_checked(body.accent, body.accent_dark))

    @app.put(f"{W}/style", tags=["style"], response_model=s.OrgStyle, responses={**WS_ERRORS, 422: INVALID})
    def put_style(body: s.OrgStyleRequest, m: CurrentMember) -> s.OrgStyle:
        checked = _checked(body.accent, body.accent_dark)
        if not checked.ok:
            record(
                database(), m.workspace_id, m.who.actor, "style.change", "workspace", str(m.workspace_id),
                outcome="refused", actor_id=m.who.user.id, request_id=m.request_id,
            )  # fmt: skip
            raise ApiError(422, "contrast_too_low", "The colour cannot be used.", checked.failure())
        with database().tx(m.workspace_id) as tx:
            set_style(
                tx, body.display_name.strip(), checked.accent, checked.accent_dark, checked.dark_derived, m.who.actor
            )
            name = workspace_name(tx)
        _log(m, "style.change", "workspace", str(m.workspace_id))
        return style_of(m, name)

    @app.put(f"{W}/style/logo", tags=["style"], response_model=s.OrgStyle, responses={**WS_ERRORS, 422: INVALID})
    def put_logo(body: s.LogoRequest, m: CurrentMember) -> s.OrgStyle:
        try:
            raw = base64.b64decode(body.data_base64, validate=True)
        except (binascii.Error, ValueError):
            raise ApiError(
                422, "logo_unreadable", "The logo cannot be used.", "The upload is not valid base64."
            ) from None
        try:
            data = check_logo(body.content_type, raw)
        except StyleError as exc:
            record(
                database(), m.workspace_id, m.who.actor, "style.logo", "workspace", str(m.workspace_id),
                outcome="refused", actor_id=m.who.user.id, request_id=m.request_id,
            )  # fmt: skip
            raise ApiError(422, exc.code, "The logo cannot be used.", exc.detail) from None
        with database().tx(m.workspace_id) as tx:
            set_logo(tx, body.content_type, data, m.who.actor)
            name = workspace_name(tx)
        _log(m, "style.logo", "workspace", str(m.workspace_id))
        return style_of(m, name)

    @app.delete(f"{W}/style/logo", tags=["style"], response_model=s.OrgStyle, responses=WS_ERRORS)
    def delete_logo(m: CurrentMember) -> s.OrgStyle:
        with database().tx(m.workspace_id) as tx:
            set_logo(tx, None, None, m.who.actor)
            name = workspace_name(tx)
        _log(m, "style.logo_remove", "workspace", str(m.workspace_id))
        return style_of(m, name)

    @app.get(
        f"{W}/style/logo",
        tags=["style"],
        response_class=Response,
        responses={200: {"content": {"image/png": {}, "image/jpeg": {}, "image/svg+xml": {}}}, **WS_ERRORS},
    )
    def get_logo_file(m: CurrentMember) -> Response:
        with database().tx(m.workspace_id) as tx:
            got = get_logo(tx)
        if got is None:
            raise ApiError(404, "logo_not_found", "This organisation has no logo.")
        media, data, digest = got
        return Response(
            data,
            media_type=media,
            headers={
                # An image only: nothing in it may run, load or be framed, even when opened directly.
                "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
                "Cache-Control": "private, max-age=86400",
                "ETag": f'"{digest[:32]}"',
                "Content-Disposition": "inline",
            },
        )

    # --- own standards (bring your own standard) and the audit scope -----------------------------

    def _scope_counts(tx: Any) -> dict[str, int]:
        return {k: len(v) for k, v in get_audit(tx).scope.items()}

    def _own_info(st: OwnStandard, in_scope: int) -> s.OwnStandardInfo:
        return s.OwnStandardInfo(
            id=st.id,
            name=st.name,
            short_name=st.short_name,
            status=st.status,
            revision=st.revision,
            source_name=st.source_name,
            requirements_total=len(st.requirements),
            requirements_included=sum(1 for r in st.requirements if r.included),
            in_scope=in_scope,
            licence_confirmed_by=st.licence_confirmed_by,
            licence_confirmed_at=_iso(st.licence_confirmed_at),
            updated_by=st.updated_by,
            updated_at=_iso(st.updated_at) or "",
        )

    def _own_detail(
        st: OwnStandard, in_scope: int, notes: tuple[str, ...] = (), *, with_text: bool
    ) -> s.OwnStandardDetail:
        """`with_text` is False for a role the owner has not opened the text to: number and title only."""
        return s.OwnStandardDetail(
            **_own_info(st, in_scope).model_dump(),
            requirements=[
                s.OwnRequirementView(
                    clause=r.clause,
                    theme=r.theme,
                    label=r.label,
                    text=r.text if with_text else "",
                    documented_information_required=r.documented_information_required,
                    included=r.included,
                )
                for r in st.requirements
            ],
            text_hidden=not with_text,
            notes=list(notes),
        )

    def _own_error(exc: OwnStandardError) -> ApiError:
        status = (
            404
            if exc.code == "standard_not_found"
            else 409
            if exc.code in ("stale_revision", "too_many_standards")
            else 422
        )
        return ApiError(status, exc.code, "The standard cannot be saved." if status != 404 else exc.detail, exc.detail)

    @app.get(f"{W}/standards", tags=["standards"], response_model=s.StandardsList, responses=WS_ERRORS)
    def get_standards(m: CurrentMember) -> s.StandardsList:
        with database().tx(m.workspace_id) as tx:
            counts = _scope_counts(tx)
            own = list_standards(tx)
        return s.StandardsList(
            own=[_own_info(st, counts.get(st.id, 0)) for st in own],
            starter=[
                s.StarterPack(
                    id=p.id,
                    standard=p.standard,
                    short_name=p.short_name,
                    requirements_total=len(p.requirements),
                    in_scope=counts.get(p.id, 0),
                )
                for p in packs.values()
            ],
        )

    @app.post(
        f"{W}/standards",
        tags=["standards"],
        status_code=201,
        response_model=s.OwnStandardDetail,
        responses={**WS_ERRORS, 409: PROBLEM, 422: INVALID},
    )
    def post_standard(body: s.OwnStandardImportRequest, m: CurrentMember) -> s.OwnStandardDetail:
        try:
            raw = base64.b64decode(body.data_base64, validate=True)
        except (binascii.Error, ValueError):
            raise ApiError(
                422, "file_unreadable", "The file cannot be read.", "The upload is not valid base64."
            ) from None
        try:
            result = import_isolated(body.file_name, body.content_type, raw)
            with database().tx(m.workspace_id) as tx:
                st = create_draft(tx, result, body.name, m.who.actor, body.file_name)
        except ImportFailed as exc:
            record(
                database(), m.workspace_id, m.who.actor, "standard.import", "workspace", str(m.workspace_id),
                outcome="refused", actor_id=m.who.user.id, request_id=m.request_id,
            )  # fmt: skip
            raise ApiError(422, exc.code, "No requirements could be read from this file.", exc.detail) from None
        except OwnStandardError as exc:
            raise _own_error(exc) from None
        _log(m, "standard.import", "standard", st.id)
        return _own_detail(st, 0, result.notes, with_text=may_read_text(m))

    @app.get(
        f"{W}/standards/{{standard_id}}", tags=["standards"], response_model=s.OwnStandardDetail, responses=WS_ERRORS
    )
    def get_standard_detail(standard_id: str, m: CurrentMember) -> s.OwnStandardDetail:
        with database().tx(m.workspace_id) as tx:
            st = get_standard(tx, standard_id)
            counts = _scope_counts(tx)
            allowed = sees_text(m.role, text_readers(tx))
        if st is None:
            raise ApiError(404, "standard_not_found", "No such standard in this workspace.")
        return _own_detail(st, counts.get(st.id, 0), with_text=allowed)

    @app.put(
        f"{W}/standards/{{standard_id}}",
        tags=["standards"],
        response_model=s.OwnStandardDetail,
        responses={**WS_ERRORS, 409: PROBLEM, 422: INVALID},
    )
    def put_standard(standard_id: str, body: s.OwnStandardSaveRequest, m: CurrentMember) -> s.OwnStandardDetail:
        reqs = [
            DraftRequirement(r.clause, r.theme, r.label, r.text, r.documented_information_required, r.included)
            for r in body.requirements
        ]
        try:
            with database().tx(m.workspace_id) as tx:
                st = save_standard(tx, standard_id, body.name, body.short_name, reqs, m.who.actor, body.revision)
                counts = _scope_counts(tx)
        except OwnStandardError as exc:
            raise _own_error(exc) from None
        _log(m, "standard.change", "standard", st.id)
        return _own_detail(st, counts.get(st.id, 0), with_text=may_read_text(m))

    @app.post(
        f"{W}/standards/{{standard_id}}/activation",
        tags=["standards"],
        response_model=s.OwnStandardDetail,
        responses={**WS_ERRORS, 409: PROBLEM, 422: INVALID},
    )
    def activate_standard(
        standard_id: str, body: s.OwnStandardActivateRequest, m: CurrentMember
    ) -> s.OwnStandardDetail:
        try:
            with database().tx(m.workspace_id) as tx:
                st = activate(tx, standard_id, m.who.actor, body.licence_confirmed, body.revision)
                counts = _scope_counts(tx)
        except OwnStandardError as exc:
            raise _own_error(exc) from None
        _log(m, "standard.activate", "standard", st.id)
        return _own_detail(st, counts.get(st.id, 0), with_text=may_read_text(m))

    @app.delete(f"{W}/standards/{{standard_id}}", tags=["standards"], status_code=204, responses=WS_ERRORS)
    def delete_own_standard(standard_id: str, m: CurrentMember) -> Response:
        try:
            with database().tx(m.workspace_id) as tx:
                delete_standard(tx, standard_id)
        except OwnStandardError as exc:
            raise _own_error(exc) from None
        _log(m, "standard.delete", "standard", standard_id)
        return Response(status_code=204)

    @app.get(f"{W}/norm-text-access", tags=["standards"], response_model=s.NormTextAccess, responses=WS_ERRORS)
    def get_norm_text_access(m: CurrentMember) -> s.NormTextAccess:
        with database().tx(m.workspace_id) as tx:
            readers = text_readers(tx)
        return s.NormTextAccess(readers=readers, you_see_text=sees_text(m.role, readers))

    @app.put(
        f"{W}/norm-text-access",
        tags=["standards"],
        response_model=s.NormTextAccess,
        responses={**WS_ERRORS, 422: INVALID},
    )
    def put_norm_text_access(body: s.NormTextAccessRequest, m: CurrentMember) -> s.NormTextAccess:
        # Owner only (Perm.MANAGE): whether the licence lets the read-only roles read the text is the customer's.
        set_text_readers(database(), m.workspace_id, body.readers)
        _log(m, "standard.text_access", "norm_text_access", body.readers)
        return s.NormTextAccess(readers=body.readers, you_see_text=sees_text(m.role, body.readers))

    def _scope_info(tx: Any, mine: dict[str, Any]) -> s.ScopeInfo:
        audit = get_audit(tx)
        return s.ScopeInfo(
            audit_id=str(audit.id),
            items=[
                s.ScopeEntry(
                    pack=pid,
                    standard=mine[pid].standard if pid in mine else pid,
                    short_name=mine[pid].short_name if pid in mine else pid,
                    own=pid.startswith(OWN_PREFIX),
                    clauses=clauses,
                    total=len(mine[pid].requirements) if pid in mine else 0,
                )
                for pid, clauses in audit.scope.items()
            ],
        )

    @app.get(f"{W}/scope", tags=["standards"], response_model=s.ScopeInfo, responses=WS_ERRORS)
    def get_scope(m: CurrentMember) -> s.ScopeInfo:
        mine = packs_for(database(), m.workspace_id, packs)
        with database().tx(m.workspace_id) as tx:
            return _scope_info(tx, mine)

    @app.put(f"{W}/scope", tags=["standards"], response_model=s.ScopeInfo, responses={**WS_ERRORS, 422: INVALID})
    def put_scope(body: s.ScopeRequest, m: CurrentMember) -> s.ScopeInfo:
        mine = packs_for(database(), m.workspace_id, packs)
        scope: dict[str, list[str]] = {}
        for item in body.items:
            pack = mine.get(item.pack)
            if pack is None:
                raise ApiError(
                    422, "unknown_pack", "The scope names a standard this workspace does not have.", item.pack
                )
            order = [r.clause for r in pack.requirements]
            wanted = set(order) if item.clauses is None else {c.strip() for c in item.clauses}
            unknown = sorted(wanted - set(order))
            if unknown:
                raise ApiError(
                    422, "unknown_clause", "The scope names requirements the standard does not have.",
                    f"{pack.id}: {', '.join(unknown[:10])}",
                )  # fmt: skip
            prev = set(scope.get(pack.id, []))
            scope[pack.id] = [c for c in order if c in wanted | prev]
        scope = {k: v for k, v in scope.items() if v}
        if not scope:
            raise ApiError(422, "empty_scope", "Choose at least one requirement.")
        with database().tx(m.workspace_id) as tx:
            set_scope(tx, scope, settings.sample_dir)
            info = _scope_info(tx, mine)
        with cache_lock:  # the overview lists the scope's requirements
            cache.pop(m.workspace_id, None)
        _log(m, "audit.scope", "audit", info.audit_id)
        return info

    # --- scans ------------------------------------------------------------------------------------

    @app.post(
        f"{W}/scans",
        tags=["scans"],
        status_code=202,
        response_model=s.ScanStarted,
        responses={**WS_ERRORS, 409: PROBLEM},
    )
    def post_scan(m: CurrentMember, body: s.StartScanRequest | None = None) -> s.ScanStarted:
        if not scanning:
            raise ApiError(409, "scans_off", "This instance shows fixed sample answers; it does not scan.")
        req = body or s.StartScanRequest()
        with database().tx(m.workspace_id) as tx:
            audit = get_audit(tx)
        srcs = sources if m.workspace_id == DEMO_WORKSPACE else new_workspace_sources
        try:
            scan_id = start_scan(
                database(),
                m.workspace_id,
                settings,
                audit,
                srcs,
                m.who.actor,
                provider_label,
                m.who.user.id,
                mode=req.mode,
                masking_choice=req.masking,
            )
        except ActiveScan as exc:
            raise ApiError(409, "scan_active", f"Scan {exc.scan_id} is still running.") from None
        except ScanRefused as exc:
            raise ApiError(409, exc.code, exc.detail) from None
        except AllowanceExhausted:
            raise ApiError(
                409,
                "allowance_exhausted",
                "The token allowance is used up; a top-up or next month's allowance is needed.",
            ) from None
        return s.ScanStarted(id=str(scan_id), state="queued")

    @app.post(
        f"{W}/scans/{{scan_id}}/model",
        tags=["scans"],
        status_code=202,
        response_model=s.ScanStarted,
        responses={**WS_ERRORS, 409: PROBLEM},
    )
    def post_model_step(scan_id: str, m: CurrentMember, body: s.ModelStepRequest | None = None) -> s.ScanStarted:
        """The model step of an ingested scan: the model roles run on what the ingest read."""
        if not scanning:
            raise ApiError(409, "scans_off", "This instance shows fixed sample answers; it does not scan.")
        try:
            sid = uuid.UUID(scan_id)
        except ValueError:
            raise ApiError(404, "scan_not_found", "No such scan.") from None
        req = body or s.ModelStepRequest()
        try:
            request_model_step(database(), m.workspace_id, settings, sid, m.who.actor, req.masking, m.who.user.id)
        except LookupError:
            raise ApiError(404, "scan_not_found", "No such scan.") from None
        except ActiveScan as exc:
            raise ApiError(409, "scan_active", f"Scan {exc.scan_id} is still running.") from None
        except ScanRefused as exc:
            raise ApiError(409, exc.code, exc.detail) from None
        except AllowanceExhausted:
            raise ApiError(
                409,
                "allowance_exhausted",
                "The token allowance is used up; a top-up or next month's allowance is needed.",
            ) from None
        return s.ScanStarted(id=str(sid), state="queued")

    @app.get(f"{W}/scans/latest", tags=["scans"], response_model=s.ScanStatus, responses=WS_ERRORS)
    def get_latest_scan(m: CurrentMember) -> s.ScanStatus:
        row = latest_scan(database(), m.workspace_id, finished_only=False) if scanning else None
        if row is None:
            raise ApiError(404, "scan_not_found", "No scan has run yet.")
        return _scan_status(m.workspace_id, row["id"])

    @app.get(f"{W}/scans/{{scan_id}}", tags=["scans"], response_model=s.ScanStatus, responses=WS_ERRORS)
    def get_scan(scan_id: str, m: CurrentMember) -> s.ScanStatus:
        try:
            sid = uuid.UUID(scan_id)
        except ValueError:
            raise ApiError(404, "scan_not_found", "No such scan.") from None
        return _scan_status(m.workspace_id, sid)

    @app.get(f"{W}/scans/{{scan_id}}/chapters", tags=["scans"], response_model=s.ScanChapters, responses=WS_ERRORS)
    def get_scan_chapters(scan_id: str, m: CurrentMember) -> s.ScanChapters:
        """Findings per chapter while the scan runs. An own standard's text is never in here: number and
        title only."""
        try:
            sid = uuid.UUID(scan_id)
        except ValueError:
            raise ApiError(404, "scan_not_found", "No such scan.") from None
        got = scan_chapters(database(), m.workspace_id, sid) if scanning else None
        if got is None:
            raise ApiError(404, "scan_not_found", "No such scan.")
        mine = packs_for(database(), m.workspace_id, packs)
        labels = {f"{p.id}:{r.clause}": r.label for p in mine.values() for r in p.requirements}
        return s.ScanChapters(
            scan_id=str(sid),
            state=got["state"],
            provisional=got["state"] not in ("succeeded", "partial"),
            chapters=[
                s.ScanChapter(
                    pack_id=c["pack"],
                    standard_short=c["standard"],
                    chapter=c["chapter"],
                    requirements=len(c["keys"]),
                    ready=c["ready"],
                    findings=[
                        s.ChapterFinding(
                            key=f["requirement_key"],
                            clause=f["requirement_key"].split(":", 1)[1],
                            label=labels.get(f["requirement_key"], ""),
                            state=f["state"],
                            reason_code=f["reason_code"],
                            basis=f["basis"],
                            rationale=f["rationale"],
                            quotes=[
                                s.Quote(
                                    document_id=q["document_id"],
                                    document_name=q["document_name"],
                                    anchor=q["anchor"],
                                    text=q["text"],
                                )
                                for q in f["quotes"]
                            ],
                        )
                        for f in c["findings"]
                    ],
                )
                for c in got["chapters"]
            ],
        )

    def _scan_status(ws: uuid.UUID, sid: uuid.UUID) -> s.ScanStatus:
        from theauditflow.api.masking_routes import report_of

        got = scan_status(database(), ws, sid) if scanning else None
        if got is None:
            raise ApiError(404, "scan_not_found", "No such scan.")
        scan, usage = got["scan"], got["usage"]
        order = ["extract", "dedup", "mask", "claims", "landscape", "contradictions", "triage", "prepare"]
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
            mode=scan["mode"],
            model_requested_by=scan["model_requested_by"],
            model_requested_at=_iso(scan["model_requested_at"]),
            masking_choice=scan["masking_choice"],
            estimate_tokens=scan["estimate_tokens"],
            cost_usd=float(usage["usd"]),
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
                    duplicate_group=r["duplicate_group"],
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
            masking=report_of(scan["id"], scan["masking"]) if scan.get("masking") else None,
            chapters_ready=got["chapters_ready"],
            chapters_total=len(scan["chapters"] or []),
        )

    from theauditflow.api.masking_routes import add_masking_routes

    add_masking_routes(app, settings, database, _log)
    _mount_web(app, settings)
    _mount_site(app, settings)
    return app


def _iso(at: datetime | None) -> str | None:
    return at.strftime("%Y-%m-%dT%H:%M:%SZ") if at else None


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


def site_pages(site: Path) -> dict[str, Path]:
    """Every page of the site: `index.html` in the root and in each folder, keyed by its path ("", "prijs/")."""
    return {
        ("" if f.parent == site else f.parent.relative_to(site).as_posix() + "/"): f
        for f in sorted(site.rglob("index.html"))
    }


# The only asset types the site serves: its stylesheet, icons, self-hosted fonts and app screenshots.
SITE_MEDIA = {".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".webp": "image/webp"}


def _mount_site(app: FastAPI, settings: Settings) -> None:
    """The product site: static pages (Dutch, and English under en/) and their assets under /site/. No
    cookies, no scripts. In the cluster the login proxy sits in front of every path, so the site is not
    public until it moves. The pages are built from site-src/ by scripts/build_site.py."""
    site: Path = settings.site_dir
    if not (site / "index.html").exists():
        return
    fill = {
        "{{DISPLAY_NAME}}": html.escape(settings.display_name),
        "{{CONTACT_EMAIL}}": html.escape(settings.site_contact_email),
        "{{SOURCE_REPO}}": html.escape(settings.site_source_repo),
        "{{DOCS_URL}}": html.escape(f"https://{settings.site_source_repo}/blob/main/docs"),
    }

    def filled(f: Path) -> str:
        text = f.read_text(encoding="utf-8")
        for key, value in fill.items():
            text = text.replace(key, value)
        return text

    pages = {k: filled(f) for k, f in site_pages(site).items()}

    @app.get("/site", include_in_schema=False)
    def site_root() -> RedirectResponse:
        return RedirectResponse("/site/", status_code=308)

    @app.get("/site/{page:path}", include_in_schema=False, response_class=HTMLResponse)
    def site_page(page: str) -> Response:
        if page in pages:
            return HTMLResponse(pages[page], headers={"Cache-Control": "no-cache"})
        if page + "/" in pages:  # /site/prijs -> /site/prijs/, so relative links resolve
            return RedirectResponse(f"/site/{page}/", status_code=308)
        target = (site / page).resolve()
        media = SITE_MEDIA.get(target.suffix)
        if media and target.is_file() and target.is_relative_to(site.resolve()):
            return Response(target.read_bytes(), media_type=media, headers={"Cache-Control": "public, max-age=300"})
        raise ApiError(404, "not_found", "No such page.")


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
