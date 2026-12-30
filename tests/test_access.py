"""Roles, workspaces, row-level isolation and the audit log (workspace-access and event-log specs)."""

from __future__ import annotations

import base64
import uuid
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi.routing import APIRoute

from tests.conftest import WsClient
from theauditflow.api.permissions import RULES, USER_ROUTES
from theauditflow.db import GLOBAL_TABLES, Database
from theauditflow.identity import PERMISSIONS, Role
from theauditflow.store import DEMO_WORKSPACE
from theauditflow.worker import queue

KEY = "iso27001-2022:A.5.18"
NOTE = "Checked against the signed policy, page four."  # must never appear in the audit log
# A 1x1 PNG.
PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

OWN_NORM_B64 = base64.b64encode(b"# Own norm\n\n## 1.1 Backup\n\nBackups are made every day.\n").decode()
OWN_REQ = {"clause": "1.1", "theme": "Operations", "label": "Backup", "text": "Backups are made every day.",
           "documented_information_required": False}  # fmt: skip


def audit_id(c: WsClient) -> str:
    return str(c.get("/v1/overview").json()["audit_id"])


# --- the permission table -------------------------------------------------------------------------


def test_every_endpoint_has_a_permission_entry(oidc_app: Any) -> None:
    routes = {
        (method, r.path)
        for r in oidc_app.routes
        if isinstance(r, APIRoute) and r.path.startswith("/v1/")
        for method in r.methods
    }
    missing = routes - set(RULES) - USER_ROUTES
    assert not missing, f"endpoints without an entry in the permission table: {sorted(missing)}"
    assert not (set(RULES) - routes), "rules for routes that do not exist"


def _calls(c: WsClient, target: str) -> list[tuple[str, str, str, dict[str, Any] | None]]:
    """One concrete request per rule: (method, rule path, url, body)."""
    a = audit_id(c)
    doc = c.get("/v1/overview").json()["documents"][0]["id"]
    ws = f"/v1/workspaces/{DEMO_WORKSPACE}"
    return [
        ("GET", "{W}/overview", f"{ws}/overview", None),
        ("GET", "{W}/scans/latest", f"{ws}/scans/latest", None),
        ("GET", "{W}/scans/{scan_id}", f"{ws}/scans/{uuid.uuid4()}", None),
        ("POST", "{W}/scans", f"{ws}/scans", None),
        ("POST", "{W}/scans/{scan_id}/model", f"{ws}/scans/{uuid.uuid4()}/model", {"masking": None}),
        ("GET", "{W}/audits/{audit_id}/export.xlsx", f"{ws}/audits/{a}/export.xlsx", None),
        (
            "POST",
            "{W}/audits/{audit_id}/requirements/{key}/decisions",
            f"{ws}/audits/{a}/requirements/{KEY}/decisions",
            {"state": None, "note": NOTE},
        ),
        (
            "POST",
            "{W}/audits/{audit_id}/requirements/{key}/confirmations",
            f"{ws}/audits/{a}/requirements/{KEY}/confirmations",
            {"verdict": "confirmed", "note": NOTE},
        ),
        (
            "POST",
            "{W}/contradictions/{contradiction_id}/decisions",
            f"{ws}/contradictions/C1/decisions",
            {"status": None, "note": NOTE},
        ),
        (
            "POST",
            "{W}/contradictions/{contradiction_id}/confirmations",
            f"{ws}/contradictions/C1/confirmations",
            {"verdict": "confirmed", "note": ""},
        ),
        (
            "POST",
            "{W}/audits/{audit_id}/actions/{action_id}/changes",
            f"{ws}/audits/{a}/actions/con-C2/changes",
            {"status": "open", "note": ""},
        ),
        ("POST", "{W}/documents/{document_id}/primary", f"{ws}/documents/{doc}/primary", {"note": ""}),
        ("GET", "{W}/events", f"{ws}/events", None),
        ("PATCH", "{W}", ws, {"name": "Noordwal Demo B.V."}),
        ("GET", "{W}/members", f"{ws}/members", None),
        ("POST", "{W}/members", f"{ws}/members", {"email": "outsider@example.org", "role": "viewer"}),
        ("PATCH", "{W}/members/{user_id}", f"{ws}/members/{target}", {"role": "viewer"}),
        ("DELETE", "{W}/members/{user_id}", f"{ws}/members/{target}", None),
        (
            "PUT",
            "{W}/audits/{audit_id}/plan",
            f"{ws}/audits/{a}/plan",
            {"planned_on": "2027-03-03", "auditor_name": "J. Jansen", "auditor_org": "Cert B.V.", "scope_note": ""},
        ),
        ("PUT", "{W}/style", f"{ws}/style", {"display_name": "Noordwal", "accent": "#175e59"}),
        ("POST", "{W}/style/check", f"{ws}/style/check", {"accent": "#175e59"}),
        ("PUT", "{W}/style/logo", f"{ws}/style/logo", {"content_type": "image/png", "data_base64": PNG_B64}),
        ("GET", "{W}/style/logo", f"{ws}/style/logo", None),
        ("DELETE", "{W}/style/logo", f"{ws}/style/logo", None),
        ("GET", "{W}/standards", f"{ws}/standards", None),
        ("POST", "{W}/standards", f"{ws}/standards", {"file_name": "n.md", "data_base64": OWN_NORM_B64}),
        ("GET", "{W}/standards/{standard_id}", f"{ws}/standards/own-none", None),
        (
            "PUT",
            "{W}/standards/{standard_id}",
            f"{ws}/standards/own-none",
            {"name": "Own norm", "short_name": "Own", "revision": 1, "requirements": [OWN_REQ]},
        ),
        (
            "POST",
            "{W}/standards/{standard_id}/activation",
            f"{ws}/standards/own-none/activation",
            {"licence_confirmed": True, "revision": 1},
        ),
        ("DELETE", "{W}/standards/{standard_id}", f"{ws}/standards/own-none", None),
        ("GET", "{W}/norm-text-access", f"{ws}/norm-text-access", None),
        ("PUT", "{W}/norm-text-access", f"{ws}/norm-text-access", {"readers": "editors"}),
        ("GET", "{W}/masking", f"{ws}/masking", None),
        ("PUT", "{W}/masking", f"{ws}/masking", {"enabled": False}),
        ("POST", "{W}/masking/entries", f"{ws}/masking/entries", {"list": "never_mask", "term": "CISO"}),
        ("DELETE", "{W}/masking/entries/{entry_id}", f"{ws}/masking/entries/999999", None),
        ("POST", "{W}/masking/test", f"{ws}/masking/test", {"text": "Mail jan@example.nl"}),
        ("GET", "{W}/scans/{scan_id}/masking", f"{ws}/scans/00000000-0000-0000-0000-000000000000/masking", None),
        ("GET", "{W}/scans/{scan_id}/chapters", f"{ws}/scans/00000000-0000-0000-0000-000000000000/chapters", None),
        ("GET", "{W}/requirements/{key}/model-view", f"{ws}/requirements/iso27001-2022:A.5.18/model-view", None),
        ("GET", "{W}/scope", f"{ws}/scope", None),
        ("PUT", "{W}/scope", f"{ws}/scope", {"items": [{"pack": "iso27001-2022", "clauses": ["A.5.18", "5.2"]}]}),
    ]


def test_every_endpoint_against_every_role(roles: dict[str, WsClient]) -> None:
    owner = roles["owner"]
    added = owner.post("/v1/members", json={"email": "outsider@example.org", "role": "viewer"}).json()
    calls = _calls(owner, added["user_id"])
    assert {(m, p.replace("{W}", "/v1/workspaces/{workspace_id}")) for m, p, _, _ in calls} == set(RULES)
    for name in ("viewer", "auditor", "consultant", "owner"):  # the owner last: it may delete the target
        role = Role(name)
        for method, path, url, body in calls:
            rule = RULES[(method, path.replace("{W}", "/v1/workspaces/{workspace_id}"))]
            r = roles[name].request(method, url, json=body)
            if rule.perm in PERMISSIONS[role]:
                assert r.status_code not in (401, 403), (name, method, path, r.status_code, r.text)
            else:
                assert r.status_code == 403, (name, method, path, r.status_code)
                assert r.json()["code"] == "forbidden"


def test_viewer_cannot_decide_or_scan_and_the_refusal_is_logged(roles: dict[str, WsClient]) -> None:
    viewer, auditor = roles["viewer"], roles["auditor"]
    a = audit_id(viewer)
    r = viewer.post(f"/v1/audits/{a}/requirements/{KEY}/decisions", json={"state": "conform", "note": ""})
    assert r.status_code == 403
    assert viewer.post("/v1/scans").status_code == 403
    o = viewer.get("/v1/overview").json()
    assert next(x for x in o["triage"]["requirements"] if x["key"] == KEY)["decided"] is False
    caps = o["capabilities"]
    assert caps["role"] == "viewer" and not caps["record_decisions"] and not caps["confirm"]
    denied = auditor.get("/v1/events", params={"actor": "viewer@example.org"}).json()["events"]
    assert {(e["action"], e["outcome"]) for e in denied} >= {("decision.state", "denied"), ("scan.start", "denied")}


def test_last_owner_stays(roles: dict[str, WsClient]) -> None:
    owner = roles["owner"]
    me = next(m for m in owner.get("/v1/members").json() if m["email"] == "owner@example.org")
    r = owner.patch(f"/v1/members/{me['user_id']}", json={"role": "viewer"})
    assert r.status_code == 409 and r.json()["code"] == "last_owner"
    assert owner.delete(f"/v1/members/{me['user_id']}").status_code == 409
    second = owner.get("/v1/members").json()
    consultant = next(m for m in second if m["email"] == "consultant@example.org")
    assert owner.patch(f"/v1/members/{consultant['user_id']}", json={"role": "owner"}).status_code == 200
    assert owner.patch(f"/v1/members/{me['user_id']}", json={"role": "viewer"}).status_code == 200


# --- auditor confirmations, decisions by name -----------------------------------------------------


def test_auditor_confirms_and_a_later_decision_outdates_it(roles: dict[str, WsClient]) -> None:
    consultant, auditor = roles["consultant"], roles["auditor"]
    a = audit_id(auditor)
    url = f"/v1/audits/{a}/requirements/{KEY}"
    assert auditor.post(f"{url}/decisions", json={"state": "conform", "note": ""}).status_code == 403
    assert consultant.post(f"{url}/confirmations", json={"verdict": "confirmed"}).status_code == 403
    assert auditor.post(f"{url}/confirmations", json={"verdict": "disputed", "note": " "}).status_code == 422
    body = auditor.post(f"{url}/confirmations", json={"verdict": "confirmed", "note": NOTE}).json()
    assert body["confirmation"]["state"] == "confirmed"
    assert body["confirmation"]["records"][-1]["actor"] == "auditor@example.org"
    assert body["decisions"] == []  # a confirmation is not a decision
    body = consultant.post(f"{url}/decisions", json={"state": "conform", "note": "Updated."}).json()
    assert body["decisions"][-1]["actor"] == "consultant@example.org"
    assert body["confirmation"]["state"] == "outdated"  # it confirmed "minor", the decision is now "conform"
    body = auditor.post(f"{url}/confirmations", json={"verdict": "disputed", "note": "Evidence is a draft."}).json()
    assert body["confirmation"]["state"] == "disputed"
    c = auditor.post("/v1/contradictions/C1/confirmations", json={"verdict": "confirmed"}).json()
    assert c["confirmation"]["state"] == "confirmed" and c["decisions"] == []


def test_evidence_changed_since_decision(roles: dict[str, WsClient], db: Database) -> None:
    consultant = roles["consultant"]
    a = audit_id(consultant)
    body = consultant.post(
        f"/v1/audits/{a}/requirements/{KEY}/decisions", json={"state": "conform", "note": "Fine."}
    ).json()
    assert body["evidence_changed"] is False
    # A decision made on an earlier scan's evidence: its fingerprint differs from today's proposal.
    with db.tx(DEMO_WORKSPACE) as tx:
        tx.execute(
            "insert into decision (workspace_id, target_type, target_key, field, value, note, actor, basis) "
            "values (%(ws)s, 'requirement', 'iso27001-2022:A.8.13', 'state', 'conform', '', 'earlier', 'old')"
        )
    req = next(
        r for r in consultant.get("/v1/overview").json()["triage"]["requirements"] if r["key"] == "iso27001-2022:A.8.13"
    )
    assert req["decided"] and req["evidence_changed"] is True


# --- workspaces and isolation ---------------------------------------------------------------------


def test_second_workspace_is_isolated(roles: dict[str, WsClient], as_user: Callable[..., WsClient]) -> None:
    owner_a, consultant = roles["owner"], roles["consultant"]
    r = consultant.post("/v1/workspaces", json={"name": "Second client B.V."})
    assert r.status_code == 201 and r.json()["role"] == "owner"
    b = r.json()["id"]
    mine = {w["id"]: w["role"] for w in consultant.get("/v1/me").json()["workspaces"]}
    assert mine == {str(DEMO_WORKSPACE): "consultant", b: "owner"}
    assert {w["id"] for w in owner_a.get("/v1/me").json()["workspaces"]} == {str(DEMO_WORKSPACE)}

    in_b = as_user("consultant@example.org")
    in_b.ws = b
    ob = in_b.get("/v1/overview").json()
    assert ob["workspace_name"] == "Second client B.V." and ob["workspace_id"] == b
    a_audit = audit_id(owner_a)
    assert ob["audit_id"] != a_audit or ob["data_origin"] == "sample"

    # A decision in A is not in B; B's log does not show A's events.
    owner_a.post(f"/v1/audits/{a_audit}/requirements/{KEY}/decisions", json={"state": "major", "note": NOTE})
    assert not next(x for x in in_b.get("/v1/overview").json()["triage"]["requirements"] if x["key"] == KEY)["decided"]
    assert {e["action"] for e in in_b.get("/v1/events").json()["events"]} == {"workspace.create", "workspace.open"}

    # The owner of A guesses B: the same answer as for a workspace that does not exist.
    guess = owner_a.get(f"/v1/workspaces/{b}/overview")
    none = owner_a.get(f"/v1/workspaces/{uuid.uuid4()}/overview")
    assert guess.status_code == none.status_code == 404 and guess.json() == none.json()
    for method, path in [("POST", "scans"), ("GET", "members"), ("GET", "events"), ("PATCH", "")]:
        r = owner_a.request(method, f"/v1/workspaces/{b}/{path}".rstrip("/"), json={"name": "x"})
        assert r.status_code == 404, (method, path)
    assert owner_a.get("/v1/workspaces/not-a-uuid/overview").status_code == 404


def test_row_level_security_without_and_across_context(roles: dict[str, WsClient], db: Database) -> None:
    owner = roles["owner"]
    owner.post(f"/v1/audits/{audit_id(owner)}/requirements/{KEY}/decisions", json={"state": "major", "note": NOTE})
    other = uuid.uuid4()
    with db.global_tx() as conn:
        conn.execute("insert into workspace (id, name) values (%s, 'other')", [other])
        assert conn.execute("select count(*) as n from decision").fetchone() == {"n": 0}
        assert conn.execute("select count(*) as n from event").fetchone() == {"n": 0}
    with db.tx(other) as tx:
        assert tx.one("select count(*) as n from decision") == {"n": 0}  # no WHERE: the policy alone
    with db.tx(DEMO_WORKSPACE) as tx:
        n = tx.one("select count(*) as n from decision")
        assert n is not None and n["n"] >= 1
    # Writing into another workspace from this one, or with no workspace at all, is refused.
    with pytest.raises(psycopg.errors.InsufficientPrivilege), db.tx(other) as tx:
        tx.execute(
            "insert into decision (workspace_id, target_type, target_key, field, value, note, actor) "
            f"values ('{DEMO_WORKSPACE}', 'requirement', 'k', 'state', 'conform', '', 'x')"
        )
    with pytest.raises(psycopg.errors.InsufficientPrivilege), db.global_tx() as conn:
        conn.execute(
            "insert into event (workspace_id, actor, action, object_type, object_id, outcome) "
            "values (%s, 'x', 'x', 'x', 'x', 'ok')",
            [DEMO_WORKSPACE],
        )


def test_catalog_every_tenant_table_has_forced_rls_and_the_policy(db: Database) -> None:
    with db.connect() as conn:
        rows = conn.execute(
            "select c.relname, c.relrowsecurity, c.relforcerowsecurity, "
            "exists (select 1 from information_schema.columns k where k.table_schema = 'public' "
            "  and k.table_name = c.relname and k.column_name = 'workspace_id') as has_ws, "
            "exists (select 1 from pg_policy p where p.polrelid = c.oid and p.polname = 'workspace_isolation') "
            "  as has_policy "
            "from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'public' and c.relkind = 'r'"
        ).fetchall()
        bypass = conn.execute(
            "select rolsuper or rolbypassrls as b from pg_roles where rolname = current_user"
        ).fetchone()
    assert bypass == {"b": False}
    bad = [
        r["relname"]
        for r in rows
        if r["relname"] not in GLOBAL_TABLES
        and not (r["has_ws"] and r["relrowsecurity"] and r["relforcerowsecurity"] and r["has_policy"])
    ]
    assert not bad, f"tenant tables without workspace_id, forced RLS and the policy: {bad}"


# --- audit log ------------------------------------------------------------------------------------


def test_audit_log_lists_filters_and_pages(roles: dict[str, WsClient], admin: Database) -> None:
    owner, consultant, auditor = roles["owner"], roles["consultant"], roles["auditor"]
    a = audit_id(consultant)
    consultant.post(f"/v1/audits/{a}/requirements/{KEY}/decisions", json={"state": "conform", "note": NOTE})
    consultant.get(f"/v1/audits/{a}/export.xlsx")
    auditor.post(f"/v1/audits/{a}/requirements/{KEY}/confirmations", json={"verdict": "confirmed", "note": NOTE})
    for c in (roles["viewer"], consultant):
        assert c.get("/v1/events").status_code == 403
    page = auditor.get("/v1/events", params={"action": "export.download"}).json()
    assert [(e["actor"], e["object_type"]) for e in page["events"]] == [("consultant@example.org", "audit")]
    everything = owner.get("/v1/events").json()["events"]
    actions = {e["action"] for e in everything}
    assert {"member.add", "decision.state", "export.download", "confirmation.requirement", "workspace.open"} <= actions
    assert [e["id"] for e in everything] == sorted((e["id"] for e in everything), reverse=True)
    first = owner.get("/v1/events", params={"limit": 2}).json()
    assert len(first["events"]) == 2 and first["next_before"] == first["events"][-1]["id"]
    second = owner.get("/v1/events", params={"limit": 2, "before": first["next_before"]}).json()
    assert second["events"][0]["id"] < first["next_before"]
    # Events hold codes and ids, never content.
    with admin.connect() as conn:
        for row in conn.execute("select * from event").fetchall():
            assert NOTE not in " ".join(str(v) for v in row.values())


def test_retention_removes_only_old_events_and_the_floor_holds(db: Database, admin: Database) -> None:
    with admin.connect() as conn:
        conn.execute("insert into workspace (id, name) values (%s, 'demo')", [DEMO_WORKSPACE])
        for days in (500, 300, 1):
            conn.execute(
                "insert into event (workspace_id, at, actor, action, object_type, object_id, outcome) "
                "values (%s, now() - make_interval(days => %s), 'x', 'scan.start', 'scan', %s, 'ok')",
                [DEMO_WORKSPACE, days, str(days)],
            )
    assert queue.purge_events(db, 400) == 1
    assert queue.purge_events(db, 100) == 0  # below the 365-day floor nothing more goes
    with db.tx(DEMO_WORKSPACE) as tx:
        left = {r["object_id"] for r in tx.all("select object_id from event")}
        assert left == {"300", "1"}
    with pytest.raises(psycopg.errors.RaiseException), db.tx(DEMO_WORKSPACE) as tx:
        tx.execute("select set_config('app.event_retention', 'on', true)")
        tx.execute("delete from event where object_id = '300'")
