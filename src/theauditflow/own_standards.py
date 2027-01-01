"""A workspace's own standards: the organisation's own criteria (docs/reference/own-standards.md, ADR 0015).

The customer uploads a document with their own criteria (policies, procedures, internal controls, a
customer's requirements, or a framework whose licence allows AI processing; never the text of an ISO or
NEN standard without a separate AI licence). `packs.importer` reads its requirement
structure into a draft; the customer reviews and edits the list (number, theme, title, text, whether
the standard asks for documented information, whether the requirement is in use), confirms that the text
is their own or its licence allows this use, and activates it. From then on it is a pack of that
workspace only: the scan, the scope and the overview of that workspace see it next to the starter packs
on disk; no other workspace can read it (forced row-level security on both tables), and it is deleted
with the workspace.

The uploaded file is not kept (ADR 0004); only the reviewed list and a hash of the upload.

Who reads the text is the customer's choice: by default only the
roles that edit the workspace (owner and consultant) see a requirement's full text; the owner can open it
to every member (`set_text_readers`). The other roles get number and title, in every answer of the API
(`sees_text` is checked where the text leaves the server).
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from theauditflow.db import Database, Tx, jsonb
from theauditflow.identity import PERMISSIONS, Perm, Role
from theauditflow.packs.importer import (
    MAX_CLAUSE,
    MAX_LABEL,
    MAX_REQUIREMENTS,
    MAX_TEXT,
    MAX_THEME,
    DraftRequirement,
    ImportResult,
)
from theauditflow.packs.loader import OWN_PREFIX, OwnRequirement, Pack, Reviewer

LICENCE = "The organisation's own criteria, kept in this workspace only"


# Who may read the full text of the workspace's own standards: the editing roles only (the default), or
# every member. Stored in workspace.norm_text_readers (migration 0009).
TEXT_READERS = ("editors", "all_members")
# The editing roles are the ones that may change standards and the scope (Perm.PLAN: owner, consultant).
TEXT_EDITORS = frozenset(role for role, perms in PERMISSIONS.items() if Perm.PLAN in perms)


def text_readers(tx: Tx) -> str:
    row = tx.one("select norm_text_readers from workspace where id = %(ws)s")
    value = str(row["norm_text_readers"]) if row else "editors"
    return value if value in TEXT_READERS else "editors"


def set_text_readers(db: Database, ws: uuid.UUID, readers: str) -> None:
    if readers not in TEXT_READERS:
        raise ValueError(f"unknown readers setting: {readers}")
    with db.global_tx() as conn:
        conn.execute("update workspace set norm_text_readers = %s where id = %s", [readers, ws])


def sees_text(role: Role, readers: str) -> bool:
    """Whether this role may read the full text of the workspace's own standards."""
    return role in TEXT_EDITORS or readers == "all_members"


class OwnStandardError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code, self.detail = code, detail


@dataclass(frozen=True)
class OwnStandard:
    id: str
    name: str
    short_name: str
    status: str  # draft, active
    revision: int
    source_name: str
    source_sha256: str
    licence_confirmed_by: str | None
    licence_confirmed_at: datetime | None
    created_by: str
    created_at: datetime
    updated_by: str
    updated_at: datetime
    requirements: tuple[DraftRequirement, ...]


MAX_STANDARDS = 50  # own standards per workspace, drafts included


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-")
    return s if len(s) >= 2 else "standard"


def short_name_for(name: str) -> str:
    """A short name for tight places: the name itself when it fits, else its initials and edition."""
    name = name.strip()
    if 3 <= len(name) <= 20:
        return name
    words = re.findall(r"[A-Za-z0-9][\w.]*", name)
    edition = next((w for w in reversed(words) if re.fullmatch(r"\d[\d.]*", w)), "")
    initials = "".join(w[0].upper() for w in words if not re.fullmatch(r"\d[\d.]*", w))[:10]
    short = f"{initials} {edition}".strip()[:20].strip()
    return short if len(short) >= 3 else (name[:19] + "…" if len(name) > 20 else "Own standard")


def check_requirements(reqs: Sequence[DraftRequirement]) -> list[str]:
    """What the database would refuse, said per requirement, before anything is written."""
    out: list[str] = []
    if not reqs:
        out.append("the list is empty")
    if len(reqs) > MAX_REQUIREMENTS:
        out.append(f"more than {MAX_REQUIREMENTS} requirements")
    seen: set[str] = set()
    for r in reqs:
        c = r.clause.strip()
        if not 1 <= len(c) <= MAX_CLAUSE:
            out.append(f"{c or '(empty)'}: the number must be 1 to {MAX_CLAUSE} characters")
        if c in seen:
            out.append(f"{c}: the number is used twice")
        seen.add(c)
        if not 3 <= len(r.theme.strip()) <= MAX_THEME:
            out.append(f"{c}: the section must be 3 to {MAX_THEME} characters")
        if not 3 <= len(r.label.strip()) <= MAX_LABEL:
            out.append(f"{c}: the title must be 3 to {MAX_LABEL} characters")
        if not 10 <= len(r.text.strip()) <= MAX_TEXT:
            out.append(f"{c}: the text must be 10 to {MAX_TEXT} characters")
    if reqs and not any(r.included for r in reqs):
        out.append("no requirement is switched on")
    return out


def create_draft(tx: Tx, result: ImportResult, name: str, by: str, source_name: str) -> OwnStandard:
    given = name.strip()
    if given and len(given) < 3:
        raise OwnStandardError("name_required", "Give the standard a name of at least three characters.")
    # Without a name: the document's title, else "Own standard" (a title such as "X" is too short to use).
    name = (given or (result.name.strip() if len(result.name.strip()) >= 3 else "Own standard"))[:120]
    problems = check_requirements(result.requirements)
    if problems and problems != ["no requirement is switched on"]:
        raise OwnStandardError("invalid_requirements", "; ".join(problems[:5]))
    # One import at a time per workspace, so two uploads with the same name cannot pick the same id.
    tx.execute("select pg_advisory_xact_lock(hashtext('own_standard:' || %(ws)s::text))")
    taken = {r["id"] for r in tx.all("select id from own_standard where workspace_id = %(ws)s")}
    if len(taken) >= MAX_STANDARDS:
        raise OwnStandardError("too_many_standards", f"At most {MAX_STANDARDS} standards per workspace; delete one.")
    base = OWN_PREFIX + _slug(name)
    sid, n = base, 2
    while sid in taken:
        sid, n = f"{base}-{n}", n + 1
    tx.execute(
        "insert into own_standard (workspace_id, id, name, short_name, source_name, source_sha256, created_by, "
        "updated_by) values (%(ws)s, %(id)s, %(name)s, %(short)s, %(src)s, %(sha)s, %(by)s, %(by)s)",
        {
            "id": sid,
            "name": name,
            "short": short_name_for(name),
            "src": source_name[:200],
            "sha": result.sha256,
            "by": by,
        },
    )
    _write_requirements(tx, sid, result.requirements)
    got = get_standard(tx, sid)
    assert got is not None
    return got


def _write_requirements(tx: Tx, sid: str, reqs: Sequence[DraftRequirement]) -> None:
    tx.execute("delete from own_requirement where workspace_id = %(ws)s and standard_id = %(id)s", {"id": sid})
    tx.many(
        "insert into own_requirement (workspace_id, standard_id, position, clause, theme, label, text, "
        "documented_information_required, included) values (%(ws)s, %(id)s, %(pos)s, %(clause)s, %(theme)s, "
        "%(label)s, %(text)s, %(doc)s, %(inc)s)",
        [
            {
                "id": sid,
                "pos": i,
                "clause": r.clause.strip(),
                "theme": r.theme.strip(),
                "label": r.label.strip(),
                "text": r.text.strip(),
                "doc": r.documented_information_required,
                "inc": r.included,
            }
            for i, r in enumerate(reqs)
        ],
    )


def _standard(row: dict[str, Any], reqs: list[dict[str, Any]]) -> OwnStandard:
    return OwnStandard(
        id=row["id"],
        name=row["name"],
        short_name=row["short_name"],
        status=row["status"],
        revision=row["revision"],
        source_name=row["source_name"],
        source_sha256=row["source_sha256"],
        licence_confirmed_by=row["licence_confirmed_by"],
        licence_confirmed_at=row["licence_confirmed_at"],
        created_by=row["created_by"],
        created_at=row["created_at"],
        updated_by=row["updated_by"],
        updated_at=row["updated_at"],
        requirements=tuple(
            DraftRequirement(
                r["clause"], r["theme"], r["label"], r["text"], r["documented_information_required"], r["included"]
            )
            for r in reqs
        ),
    )


def list_standards(tx: Tx) -> list[OwnStandard]:
    rows = tx.all("select * from own_standard where workspace_id = %(ws)s order by created_at, id")
    reqs = tx.all("select * from own_requirement where workspace_id = %(ws)s order by standard_id, position")
    by: dict[str, list[dict[str, Any]]] = {}
    for r in reqs:
        by.setdefault(r["standard_id"], []).append(r)
    return [_standard(r, by.get(r["id"], [])) for r in rows]


def get_standard(tx: Tx, sid: str) -> OwnStandard | None:
    row = tx.one("select * from own_standard where workspace_id = %(ws)s and id = %(id)s", {"id": sid})
    if row is None:
        return None
    reqs = tx.all(
        "select * from own_requirement where workspace_id = %(ws)s and standard_id = %(id)s order by position",
        {"id": sid},
    )
    return _standard(row, reqs)


def _require(tx: Tx, sid: str) -> OwnStandard:
    got = get_standard(tx, sid)
    if got is None:
        raise OwnStandardError("standard_not_found", "No such standard in this workspace.")
    return got


def save_standard(
    tx: Tx,
    sid: str,
    name: str,
    short_name: str,
    reqs: Sequence[DraftRequirement],
    by: str,
    revision: int,
) -> OwnStandard:
    """The reviewed list replaces the stored one. `revision` is the one the editor started from: a save on
    top of someone else's newer save is refused, not merged. An active standard stays active; requirements
    switched off or removed leave the audit scope."""
    cur = _require(tx, sid)
    if revision != cur.revision:
        raise OwnStandardError("stale_revision", "Someone saved this standard after you opened it; reload it.")
    name, short_name = name.strip(), short_name.strip()
    if not 3 <= len(name) <= 120:
        raise OwnStandardError("name_required", "The name must be 3 to 120 characters.")
    if not 3 <= len(short_name) <= 20:
        raise OwnStandardError("short_name_invalid", "The short name must be 3 to 20 characters.")
    problems = check_requirements(reqs)
    if problems:
        raise OwnStandardError("invalid_requirements", "; ".join(problems[:5]))
    # The revision check is in the update itself: of two saves on the same revision, one wins and the other
    # is refused, also when they run at the same moment.
    n = tx.execute(
        "update own_standard set name = %(name)s, short_name = %(short)s, revision = revision + 1, "
        "updated_by = %(by)s, updated_at = clock_timestamp() "
        "where workspace_id = %(ws)s and id = %(id)s and revision = %(rev)s",
        {"id": sid, "name": name, "short": short_name, "by": by, "rev": revision},
    )
    if n != 1:
        raise OwnStandardError("stale_revision", "Someone saved this standard after you opened it; reload it.")
    _write_requirements(tx, sid, reqs)
    _prune_scope(tx, sid, {r.clause.strip() for r in reqs if r.included})
    return _require(tx, sid)


def activate(tx: Tx, sid: str, by: str, licence_confirmed: bool, revision: int) -> OwnStandard:
    """Draft to active. Needs the customer's statement that their licence allows this use, including
    processing of the text by the model provider during a scan, for the revision they looked at."""
    cur = _require(tx, sid)
    if revision != cur.revision:
        raise OwnStandardError("stale_revision", "The standard changed after you opened it; check it again.")
    if not licence_confirmed:
        raise OwnStandardError(
            "licence_not_confirmed",
            "Confirm that this text is your organisation's own, or that its licence allows processing by an AI "
            "model during a scan. The text of an ISO or NEN standard needs a separate AI licence from ISO or NEN.",
        )
    problems = check_requirements(cur.requirements)
    if problems:
        raise OwnStandardError("invalid_requirements", "; ".join(problems[:5]))
    tx.execute(
        "update own_standard set status = 'active', licence_confirmed_by = %(by)s, licence_confirmed_at = now(), "
        "updated_by = %(by)s, updated_at = clock_timestamp() "
        "where workspace_id = %(ws)s and id = %(id)s and revision = %(rev)s",
        {"id": sid, "by": by, "rev": revision},
    )
    return _require(tx, sid)


def delete_standard(tx: Tx, sid: str) -> None:
    """The standard and its requirements, and its place in the audit scope. Earlier scans keep their
    results; the overview no longer lists a standard that is gone."""
    _require(tx, sid)
    _prune_scope(tx, sid, set())
    tx.execute("delete from own_standard where workspace_id = %(ws)s and id = %(id)s", {"id": sid})


def _prune_scope(tx: Tx, sid: str, keep: set[str]) -> None:
    for a in tx.all("select id, scope from audit where workspace_id = %(ws)s"):
        scope: dict[str, list[str]] = dict(a["scope"] or {})
        if sid not in scope:
            continue
        clauses = [c for c in scope[sid] if c in keep]
        if clauses:
            scope[sid] = clauses
        else:
            del scope[sid]
        tx.execute(
            "update audit set scope = %(scope)s, scope_custom = true where workspace_id = %(ws)s and id = %(id)s",
            {"scope": jsonb(scope), "id": a["id"]},
        )


def as_pack(st: OwnStandard) -> Pack | None:
    """An active standard as a pack of this workspace: only the requirements switched on."""
    reqs = [
        OwnRequirement(
            clause=r.clause,
            theme=r.theme,
            label=r.label,
            question=r.text,
            documented_information_required=r.documented_information_required,
            search_terms=[r.label, r.text],
        )
        for r in st.requirements
        if r.included
    ]
    if st.status != "active" or not reqs:
        return None
    return Pack(
        id=st.id,
        version=str(st.revision),
        standard=st.name,
        short_name=st.short_name,
        licence=LICENCE,
        reviewer=Reviewer(name=st.updated_by, checked_against_licensed_copy=True, note="reviewed by the organisation"),
        requirements=reqs,
    )


def own_packs(tx: Tx) -> dict[str, Pack]:
    out: dict[str, Pack] = {}
    for st in list_standards(tx):
        p = as_pack(st)
        if p is not None:
            out[p.id] = p
    return out


def packs_for(db: Database, ws: uuid.UUID, base: dict[str, Pack]) -> dict[str, Pack]:
    """The starter packs on disk plus this workspace's own active standards, read inside its transaction."""
    with db.tx(ws) as tx:
        mine = own_packs(tx)
    return {**base, **{k: v for k, v in mine.items() if k not in base}}


def version(tx: Tx) -> tuple[int, str]:
    """Changes when any own standard of the workspace changes (the overview cache key)."""
    row = tx.one(
        "select count(*) as n, coalesce(sum(revision), 0) as r, coalesce(max(updated_at)::text, '') as at "
        "from own_standard where workspace_id = %(ws)s"
    )
    return (int(row["n"]), f"{row['r']}|{row['at']}") if row else (0, "")
