"""The permission table: every workspace endpoint names one permission (workspace-access spec).

`member` is the only way into a workspace route. It reads the route's rule from `RULES`, finds the
caller's role in that workspace and answers 404 when there is none (the same answer as for a
workspace that does not exist), 403 with an audit-log event when the role lacks the permission. A
route without a rule is a programming error: the test suite fails on it, and at run time it is 500.
"""

from __future__ import annotations

import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from theauditflow.api.auth import CurrentPrincipal, Principal
from theauditflow.api.errors import ApiError
from theauditflow.db import Database
from theauditflow.identity import PERMISSIONS, Perm, Role, role_in
from theauditflow.store import record

W = "/v1/workspaces/{workspace_id}"


@dataclass(frozen=True)
class Rule:
    perm: Perm
    # The audit-log action of this endpoint: logged with outcome `denied` when the role lacks the
    # permission (the handler logs the `ok` event itself). None for reads that are not logged.
    action: str | None = None


RULES: dict[tuple[str, str], Rule] = {
    ("GET", f"{W}/overview"): Rule(Perm.READ),
    ("GET", f"{W}/scans/latest"): Rule(Perm.READ),
    ("GET", f"{W}/scans/{{scan_id}}"): Rule(Perm.READ),
    ("POST", f"{W}/scans"): Rule(Perm.SCAN, "scan.start"),
    ("POST", f"{W}/scans/{{scan_id}}/model"): Rule(Perm.SCAN, "scan.model_step"),
    ("GET", f"{W}/audits/{{audit_id}}/export.xlsx"): Rule(Perm.EXPORT, "export.download"),
    ("POST", f"{W}/audits/{{audit_id}}/requirements/{{key}}/decisions"): Rule(Perm.DECIDE, "decision.state"),
    ("POST", f"{W}/audits/{{audit_id}}/requirements/{{key}}/confirmations"): Rule(
        Perm.CONFIRM, "confirmation.requirement"
    ),
    ("POST", f"{W}/contradictions/{{contradiction_id}}/decisions"): Rule(Perm.DECIDE, "decision.status"),
    ("POST", f"{W}/contradictions/{{contradiction_id}}/confirmations"): Rule(
        Perm.CONFIRM, "confirmation.contradiction"
    ),
    ("POST", f"{W}/audits/{{audit_id}}/actions/{{action_id}}/changes"): Rule(Perm.DECIDE, "decision.text"),
    ("POST", f"{W}/documents/{{document_id}}/primary"): Rule(Perm.DECIDE, "document.primary"),
    ("GET", f"{W}/events"): Rule(Perm.LOG),
    ("PATCH", W): Rule(Perm.MANAGE, "workspace.rename"),
    ("GET", f"{W}/members"): Rule(Perm.MANAGE),
    ("POST", f"{W}/members"): Rule(Perm.MANAGE, "member.add"),
    ("PATCH", f"{W}/members/{{user_id}}"): Rule(Perm.MANAGE, "member.role"),
    ("DELETE", f"{W}/members/{{user_id}}"): Rule(Perm.MANAGE, "member.remove"),
    ("PUT", f"{W}/audits/{{audit_id}}/plan"): Rule(Perm.PLAN, "audit.plan"),
    ("PUT", f"{W}/style"): Rule(Perm.MANAGE, "style.change"),
    ("POST", f"{W}/style/check"): Rule(Perm.MANAGE, "style.check"),
    ("GET", f"{W}/style/logo"): Rule(Perm.READ),
    ("PUT", f"{W}/style/logo"): Rule(Perm.MANAGE, "style.logo"),
    ("DELETE", f"{W}/style/logo"): Rule(Perm.MANAGE, "style.logo_remove"),
    # The workspace's own standards (bring your own standard) and the audit scope.
    ("GET", f"{W}/standards"): Rule(Perm.READ),
    ("POST", f"{W}/standards"): Rule(Perm.PLAN, "standard.import"),
    ("GET", f"{W}/standards/{{standard_id}}"): Rule(Perm.READ),
    ("PUT", f"{W}/standards/{{standard_id}}"): Rule(Perm.PLAN, "standard.change"),
    # The licence statement is the owner's: a consultant may prepare the list, not confirm the licence.
    ("POST", f"{W}/standards/{{standard_id}}/activation"): Rule(Perm.MANAGE, "standard.activate"),
    ("DELETE", f"{W}/standards/{{standard_id}}"): Rule(Perm.PLAN, "standard.delete"),
    # Who reads an own standard's full text: everyone may see the setting, only the owner changes it.
    ("GET", f"{W}/norm-text-access"): Rule(Perm.READ),
    ("PUT", f"{W}/norm-text-access"): Rule(Perm.MANAGE, "standard.text_access"),
    # Masking before the model (ADR 0014): only the owner switches it; owner and consultant keep the lists
    # (they may hold names); everyone sees a scan's report (counts) and what the model saw for a finding.
    ("GET", f"{W}/masking"): Rule(Perm.READ),
    ("PUT", f"{W}/masking"): Rule(Perm.MANAGE, "masking.setting"),
    ("POST", f"{W}/masking/entries"): Rule(Perm.PLAN, "masking.entry_add"),
    ("DELETE", f"{W}/masking/entries/{{entry_id}}"): Rule(Perm.PLAN, "masking.entry_remove"),
    ("POST", f"{W}/masking/test"): Rule(Perm.PLAN, "masking.test"),
    ("GET", f"{W}/scans/{{scan_id}}/masking"): Rule(Perm.READ),
    ("GET", f"{W}/scans/{{scan_id}}/chapters"): Rule(Perm.READ),
    ("GET", f"{W}/requirements/{{key}}/model-view"): Rule(Perm.READ),
    ("GET", f"{W}/scope"): Rule(Perm.READ),
    ("PUT", f"{W}/scope"): Rule(Perm.PLAN, "audit.scope"),
}

# Routes that act on the signed-in user, not on a workspace: no rule, any signed-in user.
USER_ROUTES = frozenset(
    {
        ("GET", "/v1/me"),
        ("POST", "/v1/workspaces"),
        ("POST", "/v1/session"),
        ("DELETE", "/v1/session"),
    }
)


@dataclass(frozen=True)
class Membership:
    workspace_id: uuid.UUID
    role: Role
    who: Principal
    request_id: str

    def can(self, perm: Perm) -> bool:
        return perm in PERMISSIONS[self.role]


class _Seen:
    """(session, workspace) pairs already logged as `workspace.open`; bounded, per process."""

    def __init__(self, size: int = 4096) -> None:
        self._d: OrderedDict[tuple[str, uuid.UUID], None] = OrderedDict()
        self._lock = threading.Lock()
        self.size = size

    def first(self, key: tuple[str, uuid.UUID]) -> bool:
        with self._lock:
            if key in self._d:
                self._d.move_to_end(key)
                return False
            self._d[key] = None
            if len(self._d) > self.size:
                self._d.popitem(last=False)
            return True


def new_seen() -> _Seen:
    return _Seen()


def not_found() -> ApiError:
    return ApiError(404, "workspace_not_found", "No such workspace.")


def member(request: Request, workspace_id: str, who: CurrentPrincipal) -> Membership:
    route = request.scope.get("route")
    rule = RULES.get((request.method, getattr(route, "path", "")))
    if rule is None:
        raise RuntimeError(f"no permission rule for {request.method} {getattr(route, 'path', '?')}")
    try:
        ws = uuid.UUID(workspace_id)
    except ValueError:
        raise not_found() from None
    db: Database = request.app.state.db
    role = role_in(db, ws, who.user.id)
    if role is None:
        raise not_found()
    rid: str = getattr(request.state, "request_id", "")
    if who.session and request.app.state.seen.first((who.session, ws)):
        record(db, ws, who.actor, "workspace.open", "workspace", str(ws), actor_id=who.user.id, request_id=rid)
    if rule.perm not in PERMISSIONS[role]:
        action = rule.action or f"{rule.perm}.read"
        record(db, ws, who.actor, action, "workspace", str(ws), outcome="denied", actor_id=who.user.id, request_id=rid)
        raise ApiError(403, "forbidden", f"The role {role} may not do this here.")
    return Membership(ws, role, who, rid)


CurrentMember = Annotated[Membership, Depends(member)]
