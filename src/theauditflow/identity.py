"""Users, workspaces, memberships and roles (workspace-access spec).

One permission table in code (`PERMISSIONS`) says what each role may do; the API maps every endpoint
to one permission (`api.permissions.RULES`) and a test checks both tables against each other. Roles:

- `owner`: everything in the workspace, including members, the organisation's style and the audit log.
- `consultant`: reads, decides, changes actions, chooses primaries, starts scans, plans the audit, exports.
- `auditor`: reads, confirms or disputes decisions, exports, reads the audit log. Does not decide.
- `viewer`: reads and exports.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from theauditflow.db import Database, Tx


class Role(StrEnum):
    OWNER = "owner"
    CONSULTANT = "consultant"
    AUDITOR = "auditor"
    VIEWER = "viewer"


class Perm(StrEnum):
    READ = "read"  # overview, scan status
    EXPORT = "export"  # the xlsx export
    DECIDE = "decide"  # decisions, action changes, primary documents
    SCAN = "scan"  # start a scan
    CONFIRM = "confirm"  # an auditor's confirmation of a decision
    LOG = "log"  # read the audit log
    MANAGE = "manage"  # rename the workspace, members and roles, the organisation's style
    PLAN = "plan"  # the planned audit: date, auditor, scope


PERMISSIONS: dict[Role, frozenset[Perm]] = {
    Role.OWNER: frozenset({Perm.READ, Perm.EXPORT, Perm.DECIDE, Perm.SCAN, Perm.LOG, Perm.MANAGE, Perm.PLAN}),
    Role.CONSULTANT: frozenset({Perm.READ, Perm.EXPORT, Perm.DECIDE, Perm.SCAN, Perm.PLAN}),
    Role.AUDITOR: frozenset({Perm.READ, Perm.EXPORT, Perm.CONFIRM, Perm.LOG}),
    Role.VIEWER: frozenset({Perm.READ, Perm.EXPORT}),
}


class LastOwner(Exception):
    """The change would leave the workspace without an owner."""


class NotMember(Exception):
    pass


@dataclass(frozen=True)
class User:
    id: uuid.UUID
    email: str
    name: str


@dataclass(frozen=True)
class WorkspaceRef:
    id: uuid.UUID
    name: str
    role: Role


@dataclass(frozen=True)
class Member:
    user_id: uuid.UUID
    email: str
    name: str
    role: Role
    signed_in: bool  # has signed in at least once (an added e-mail address has not)


def _user(row: dict[str, object]) -> User:
    return User(row["id"], str(row["email"]), str(row["display_name"] or row["email"]))  # type: ignore[arg-type]


def user_from_claims(
    db: Database, issuer: str, subject: str, email: str, name: str, email_verified: bool
) -> User | None:
    """The user for a verified token: known by issuer and subject, else linked by verified e-mail to a
    user added before their first sign-in, else new (with an account). None: the address is taken by
    another identity, or unverified while a user with that address waits to be linked."""
    email = email.strip().lower()
    with db.global_tx() as conn:
        row = conn.execute("select * from app_user where issuer = %s and subject = %s", [issuer, subject]).fetchone()
        if row is not None:
            # One write per user per few minutes, not per request. The address is kept from the first
            # sign-in (it is display only; the identity is issuer and subject).
            conn.execute(
                "update app_user set last_seen_at = now(), display_name = %s where id = %s "
                "and (last_seen_at is null or last_seen_at < now() - interval '5 minutes' or display_name <> %s)",
                [name, row["id"], name],
            )
            return _user({**row, "display_name": name})
        waiting = conn.execute("select * from app_user where lower(email) = %s", [email]).fetchone()
        if waiting is not None:
            if waiting["subject"] is not None or not email_verified:
                return None
            row = conn.execute(
                "update app_user set issuer = %s, subject = %s, display_name = %s, last_seen_at = now() "
                "where id = %s returning *",
                [issuer, subject, name, waiting["id"]],
            ).fetchone()
            return _user(row) if row else None
        account = uuid.uuid4()
        conn.execute("insert into account (id, name) values (%s, %s)", [account, name or email])
        row = conn.execute(
            "insert into app_user (id, email, issuer, subject, display_name, account_id, last_seen_at) "
            "values (%s, %s, %s, %s, %s, %s, now()) returning *",
            [uuid.uuid4(), email, issuer, subject, name, account],
        ).fetchone()
        assert row is not None
        return _user(row)


def user_by_email(db: Database, email: str, create: bool = True) -> User | None:
    """A user by e-mail address; with `create`, one that waits for its first sign-in."""
    email = email.strip().lower()
    with db.global_tx() as conn:
        row = conn.execute("select * from app_user where lower(email) = %s", [email]).fetchone()
        if row is None and create:
            row = (
                conn.execute(
                    "insert into app_user (id, email) values (%s, %s) on conflict do nothing returning *",
                    [uuid.uuid4(), email],
                ).fetchone()
                or conn.execute("select * from app_user where lower(email) = %s", [email]).fetchone()
            )
    return _user(row) if row else None


def workspaces_of(db: Database, user_id: uuid.UUID) -> list[WorkspaceRef]:
    with db.user_tx(user_id) as conn:
        rows = conn.execute(
            "select w.id, w.name, m.role from membership m join workspace w on w.id = m.workspace_id "
            "where m.user_id = %s order by w.created_at, w.name",
            [user_id],
        ).fetchall()
    return [WorkspaceRef(r["id"], r["name"], Role(r["role"])) for r in rows]


def role_in(db: Database, workspace_id: uuid.UUID, user_id: uuid.UUID) -> Role | None:
    with db.tx(workspace_id, user_id) as tx:
        row = tx.one("select role from membership where workspace_id = %(ws)s and user_id = %(u)s", {"u": user_id})
    return Role(row["role"]) if row else None


def workspace_name(tx: Tx) -> str:
    row = tx.one("select name from workspace where id = %(ws)s")
    return str(row["name"]) if row else ""


def create_workspace(db: Database, name: str, owner: User, workspace_id: uuid.UUID | None = None) -> uuid.UUID:
    ws = workspace_id or uuid.uuid4()
    with db.global_tx() as conn:
        acc = conn.execute("select account_id from app_user where id = %s", [owner.id]).fetchone()
        conn.execute(
            "insert into workspace (id, name, account_id, created_by) values (%s, %s, %s, %s)",
            [ws, name, acc["account_id"] if acc else None, owner.id],
        )
    with db.tx(ws, owner.id) as tx:
        tx.execute(
            "insert into membership (workspace_id, user_id, role, added_by) values (%(ws)s, %(u)s, 'owner', %(u)s)",
            {"u": owner.id},
        )
    return ws


def rename_workspace(db: Database, workspace_id: uuid.UUID, name: str) -> None:
    with db.global_tx() as conn:
        conn.execute("update workspace set name = %s where id = %s", [name, workspace_id])


def members(tx: Tx) -> list[Member]:
    rows = tx.all(
        "select m.user_id, m.role, u.email, u.display_name, u.subject from membership m "
        "join app_user u on u.id = m.user_id where m.workspace_id = %(ws)s order by m.added_at, u.email"
    )
    return [
        Member(r["user_id"], r["email"], r["display_name"] or r["email"], Role(r["role"]), r["subject"] is not None)
        for r in rows
    ]


def set_member(tx: Tx, user_id: uuid.UUID, role: Role, by: uuid.UUID) -> bool:
    """Add a member or change their role. Returns True when the user was not a member before."""
    before = tx.one("select role from membership where workspace_id = %(ws)s and user_id = %(u)s", {"u": user_id})
    if before is not None and before["role"] == Role.OWNER and role is not Role.OWNER:
        _guard_last_owner(tx, user_id)
    tx.execute(
        "insert into membership (workspace_id, user_id, role, added_by) values (%(ws)s, %(u)s, %(r)s, %(by)s) "
        "on conflict (workspace_id, user_id) do update set role = excluded.role",
        {"u": user_id, "r": str(role), "by": by},
    )
    return before is None


def remove_member(tx: Tx, user_id: uuid.UUID) -> None:
    before = tx.one("select role from membership where workspace_id = %(ws)s and user_id = %(u)s", {"u": user_id})
    if before is None:
        raise NotMember(str(user_id))
    if before["role"] == Role.OWNER:
        _guard_last_owner(tx, user_id)
    tx.execute("delete from membership where workspace_id = %(ws)s and user_id = %(u)s", {"u": user_id})


def _guard_last_owner(tx: Tx, leaving: uuid.UUID) -> None:
    others = tx.one(
        "select count(*) as n from membership where workspace_id = %(ws)s and role = 'owner' and user_id <> %(u)s",
        {"u": leaving},
    )
    if not others or int(others["n"]) == 0:
        raise LastOwner()


def ensure_owners(db: Database, workspace_id: uuid.UUID, emails: Sequence[str]) -> None:
    """Make each listed address an owner of the workspace unless it already has a role there."""
    for email in emails:
        user = user_by_email(db, email)
        assert user is not None
        with db.tx(workspace_id, user.id) as tx:
            tx.execute(
                "insert into membership (workspace_id, user_id, role, added_by) "
                "values (%(ws)s, %(u)s, 'owner', null) on conflict (workspace_id, user_id) do nothing",
                {"u": user.id},
            )
