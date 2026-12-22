"""Per-workspace profile: the planned audit (date, auditor, scope) and the organisation's style.

Both are read per request (one small row each) and written through `Database.tx`, so row-level
security keeps them inside their workspace. The API checks permissions and logs the change.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from theauditflow.db import Tx


@dataclass(frozen=True)
class Plan:
    planned_on: date | None
    auditor_name: str
    auditor_org: str
    scope_note: str
    updated_at: datetime | None
    updated_by: str | None


def get_plan(tx: Tx, audit_id: Any) -> Plan:
    row = tx.one(
        "select planned_on, auditor_name, auditor_org, plan_scope, plan_updated_at, plan_updated_by from audit "
        "where workspace_id = %(ws)s and id = %(a)s",
        {"a": audit_id},
    )
    if row is None:
        return Plan(None, "", "", "", None, None)
    return Plan(
        row["planned_on"],
        row["auditor_name"],
        row["auditor_org"],
        row["plan_scope"],
        row["plan_updated_at"],
        row["plan_updated_by"],
    )


def set_plan(
    tx: Tx, audit_id: Any, planned_on: date | None, auditor_name: str, auditor_org: str, scope: str, by: str
) -> None:
    tx.execute(
        "update audit set planned_on = %(d)s, auditor_name = %(n)s, auditor_org = %(o)s, plan_scope = %(s)s, "
        "plan_updated_at = now(), plan_updated_by = %(by)s where workspace_id = %(ws)s and id = %(a)s",
        {"a": audit_id, "d": planned_on, "n": auditor_name, "o": auditor_org, "s": scope, "by": by},
    )


@dataclass(frozen=True)
class Style:
    display_name: str
    accent: str | None
    accent_dark: str | None
    accent_dark_derived: bool
    logo_type: str | None
    logo_sha256: str | None
    updated_at: datetime | None
    updated_by: str | None


NO_STYLE = Style("", None, None, True, None, None, None, None)


def get_style(tx: Tx) -> Style:
    row = tx.one(
        "select display_name, accent, accent_dark, accent_dark_derived, logo_type, logo_sha256, updated_at, "
        "updated_by from workspace_style where workspace_id = %(ws)s"
    )
    if row is None:
        return NO_STYLE
    return Style(
        row["display_name"],
        row["accent"],
        row["accent_dark"],
        row["accent_dark_derived"],
        row["logo_type"],
        row["logo_sha256"],
        row["updated_at"],
        row["updated_by"],
    )


def set_style(tx: Tx, display_name: str, accent: str | None, accent_dark: str | None, derived: bool, by: str) -> None:
    tx.execute(
        "insert into workspace_style (workspace_id, display_name, accent, accent_dark, accent_dark_derived, "
        "updated_by) values (%(ws)s, %(n)s, %(a)s, %(d)s, %(dd)s, %(by)s) on conflict (workspace_id) do update set "
        "display_name = excluded.display_name, accent = excluded.accent, accent_dark = excluded.accent_dark, "
        "accent_dark_derived = excluded.accent_dark_derived, updated_at = now(), updated_by = excluded.updated_by",
        {"n": display_name, "a": accent, "d": accent_dark, "dd": derived, "by": by},
    )


def set_logo(tx: Tx, content_type: str | None, data: bytes | None, by: str) -> None:
    digest = hashlib.sha256(data).hexdigest() if data is not None else None
    tx.execute(
        "insert into workspace_style (workspace_id, logo, logo_type, logo_sha256, updated_by) "
        "values (%(ws)s, %(l)s, %(t)s, %(h)s, %(by)s) on conflict (workspace_id) do update set "
        "logo = excluded.logo, logo_type = excluded.logo_type, logo_sha256 = excluded.logo_sha256, "
        "updated_at = now(), updated_by = excluded.updated_by",
        {"l": data, "t": content_type, "h": digest, "by": by},
    )


def get_logo(tx: Tx) -> tuple[str, bytes, str] | None:
    row = tx.one("select logo, logo_type, logo_sha256 from workspace_style where workspace_id = %(ws)s")
    if row is None or row["logo"] is None:
        return None
    return row["logo_type"], bytes(row["logo"]), row["logo_sha256"]
