"""Bring your own standard: import, review, activate, scope, scan; private to the workspace; deleted with it."""

from __future__ import annotations

import base64
import io
import shutil
import uuid
import zipfile
from collections.abc import Callable
from pathlib import Path

import openpyxl
import psycopg
import pytest

from tests.conftest import PASSWORD, WsClient
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import REPO_ROOT, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.llm.select import provider_from_settings
from theauditflow.own_standards import packs_for
from theauditflow.packs.importer import ImportFailed, import_standard
from theauditflow.packs.loader import OwnRequirement, PackError, load_pack, load_packs
from theauditflow.store import DEMO_WORKSPACE, delete_workspace
from theauditflow.worker import queue
from theauditflow.worker.main import drain

NORM = REPO_ROOT / "eval/own-standard/nordkade-baseline-2.1.md"
FILES = REPO_ROOT / "eval/demo/documents/files"
MD = "text/markdown"


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def upload(c: WsClient, file: str = NORM.name, data: bytes | None = None, **kw: str) -> dict:  # type: ignore[type-arg]
    body = {"file_name": file, "content_type": MD, "data_base64": b64(data if data is not None else NORM.read_bytes())}
    r = c.post("/v1/standards", json={**body, **kw})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


# --- reading the norm document ---------------------------------------------------------------------


def test_markdown_norm_document_gives_numbered_requirements_under_their_sections() -> None:
    got = import_standard(NORM.name, MD, NORM.read_bytes())
    assert got.name == "Nordkade Information Security Baseline 2.1" and got.kind == "md"
    by = {r.clause: r for r in got.requirements}
    on = [r.clause for r in got.requirements if r.included]
    assert len(on) == 24 and on[0] == "4.1" and on[-1] == "11.3"
    assert {c for c, r in by.items() if not r.included} == {"1", "2", "3"}  # scope, references, terms
    assert by["8.1"].theme == "8 Operations" and by["8.1"].label == "Backup"
    assert by["8.1"].text.startswith("Backups of critical systems shall be made daily")
    assert by["8.1"].documented_information_required and not by["7.2"].documented_information_required
    assert any("table-of-contents" in n for n in got.notes)  # the contents list is not read as requirements
    assert import_standard(NORM.name, MD, NORM.read_bytes()) == got  # same bytes, same list


def _docx(paragraphs: list[tuple[str | None, str]], rows: list[list[str]]) -> bytes:
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def para(style: str | None, text: str) -> str:
        ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{ppr}<w:r><w:t>{text}</w:t></w:r></w:p>"

    cell = "<w:tc><w:p><w:r><w:t>{}</w:t></w:r></w:p></w:tc>"
    table = (
        "<w:tbl>" + "".join("<w:tr>" + "".join(cell.format(c) for c in row) + "</w:tr>" for row in rows) + "</w:tbl>"
    )
    body = "".join(para(s, t) for s, t in paragraphs) + table
    doc = f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{w}"><w:body>{body}</w:body></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types/>')
        z.writestr("word/document.xml", doc)
    return buf.getvalue()


def test_docx_headings_and_a_table_both_give_requirements() -> None:
    data = _docx(
        [
            ("Title", "Klanteisen Leverancier 2026"),
            (None, "Deze eisen gelden voor elke leverancier die gegevens van de klant verwerkt."),
            ("Heading1", "3 Beveiliging"),
            ("Heading2", "3.1 Toegang"),
            (None, "De leverancier legt vast wie toegang heeft tot de klantomgeving en controleert dit elk kwartaal."),
            ("Heading2", "3.2 Versleuteling"),
            (None, "Gegevens van de klant worden versleuteld opgeslagen en verzonden."),
        ],
        [
            ["Nummer", "Titel", "Eis"],
            ["KL-01", "Rapportage", "De leverancier rapporteert elk kwartaal over beschikbaarheid en incidenten."],
        ],
    )
    got = import_standard("klanteisen.docx", "", data)
    by = {r.clause: r for r in got.requirements}
    assert set(by) == {"3.1", "3.2", "KL-01"} and got.name == "Klanteisen Leverancier 2026"
    assert by["3.1"].theme == "3 Beveiliging" and by["3.1"].documented_information_required  # "legt vast"
    assert by["KL-01"].label == "Rapportage" and by["KL-01"].text.startswith("De leverancier rapporteert")


def test_xlsx_with_a_header_row_maps_its_columns() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["Domain", "ID", "Title", "Requirement"])
    ws.append(["Access", "AC-1", "Access reviews", "Access rights are reviewed every quarter and the review recorded."])
    ws.append(["Access", "AC-2", "MFA", "Remote access uses multi-factor authentication for every account."])
    ws.append(["", "", "", ""])
    buf = io.BytesIO()
    wb.save(buf)
    got = import_standard("controls.xlsx", "", buf.getvalue())
    assert [(r.clause, r.theme, r.label) for r in got.requirements] == [
        ("AC-1", "Access", "Access reviews"),
        ("AC-2", "Access", "MFA"),
    ]


def test_unsupported_empty_and_unnumbered_files_are_refused_with_a_reason() -> None:
    for name, data, code in [
        ("norm.exe", b"MZ", "unsupported_type"),
        ("norm.md", b"", "empty"),
        ("norm.md", b"# A policy\n\nWe protect information well and review it often.\n", "no_requirements"),
        ("norm.md", b"x" * (5 * 1024 * 1024 + 1), "too_large"),
    ]:
        with pytest.raises(ImportFailed) as exc:
            import_standard(name, "", data)
        assert exc.value.code == code


def test_the_model_sees_four_fields_of_an_own_requirement_and_disk_packs_cannot_take_the_prefix(
    tmp_path: Path,
) -> None:
    r = OwnRequirement(
        clause="8.1",
        theme="Operations",
        label="Backup",
        question="Backups are made daily.",
        documented_information_required=True,
    )
    assert set(r.for_model()) == {"clause", "label", "question", "documented_information_required"}
    assert r.question_heading.startswith("Requirement text")
    (tmp_path / "own-x").mkdir()
    src = (REPO_ROOT / "normpacks/demo-baseline-1/pack.yaml").read_text(encoding="utf-8")
    (tmp_path / "own-x" / "pack.yaml").write_text(src.replace("id: demo-baseline-1", "id: own-x"), "utf-8")
    with pytest.raises(PackError, match="own standards"):
        load_pack(tmp_path, "own-x")


# --- the API: import, review, activate, scope, scan ------------------------------------------------


@pytest.fixture
def scan_client(make_settings: Callable[..., Settings], db: Database, tmp_path: Path) -> tuple[WsClient, Settings]:
    shutil.copytree(FILES, tmp_path / "files")
    settings = make_settings(
        data_mode="scan",
        folder_source_enabled=True,
        folder_source_path=f"{tmp_path / 'files' / 'nextcloud'},{tmp_path / 'files' / 'drive'}",
    )
    auth.throttle.reset()
    c = WsClient(create_app(settings), base_url="https://testserver")
    assert c.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    return c, settings


def test_import_review_activate_scope_and_scan_end_to_end(scan_client: tuple[WsClient, Settings], db: Database) -> None:
    c, settings = scan_client
    draft = upload(c)
    sid = draft["id"]
    assert sid.startswith("own-nordkade-information-security-baseline") and draft["status"] == "draft"
    assert draft["requirements_total"] == 27 and draft["requirements_included"] == 24 and draft["notes"]

    # Review: switch one off, change a text. A save on an older revision is refused, not merged.
    reqs = draft["requirements"]
    for r in reqs:
        if r["clause"] == "7.4":
            r["included"] = False
        if r["clause"] == "8.1":
            r["text"] = "Backups of critical systems are made every day and kept for thirty days."
    body = {"name": draft["name"], "short_name": "Nordkade 2.1", "revision": 1, "requirements": reqs}
    saved = c.put(f"/v1/standards/{sid}", json=body)
    assert saved.status_code == 200 and saved.json()["revision"] == 2 and saved.json()["requirements_included"] == 23
    stale = c.put(f"/v1/standards/{sid}", json=body)
    assert stale.status_code == 409 and stale.json()["code"] == "stale_revision"

    # Not in the scope before it is active; active only with the licence confirmed.
    assert c.put("/v1/scope", json={"items": [{"pack": sid}]}).json()["code"] == "unknown_pack"
    old = c.post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": True, "revision": 1})
    assert old.status_code == 409 and old.json()["code"] == "stale_revision"  # confirm what you looked at
    refused = c.post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": False, "revision": 2})
    assert refused.status_code == 422 and refused.json()["code"] == "licence_not_confirmed"
    active = c.post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": True, "revision": 2}).json()
    assert active["status"] == "active" and active["licence_confirmed_by"]

    scope = c.put("/v1/scope", json={"items": [{"pack": sid}, {"pack": "iso27001-2022", "clauses": ["5.2"]}]})
    assert scope.status_code == 200, scope.text
    entries = {e["pack"]: e for e in scope.json()["items"]}
    assert len(entries[sid]["clauses"]) == 23 and "7.4" not in entries[sid]["clauses"] and entries[sid]["own"]
    bad = c.put("/v1/scope", json={"items": [{"pack": sid, "clauses": ["7.4"]}]})
    assert bad.status_code == 422 and bad.json()["code"] == "unknown_clause"  # switched off
    listed = c.get("/v1/standards").json()
    assert [s["in_scope"] for s in listed["own"]] == [23] and {p["id"] for p in listed["starter"]} >= {"ensia-bio2"}

    started = c.post("/v1/scans")
    assert started.status_code == 202, started.text
    scan_id = uuid.UUID(started.json()["id"])
    sources = configured_sources(settings)
    drain(db, settings, provider_from_settings(settings), load_packs(settings.normpack_dir), sources, "test")
    assert queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5) in ("succeeded", "partial")
    o = c.get("/v1/overview").json()
    reqs_o = {r["key"]: r for r in o["triage"]["requirements"]}
    assert f"{sid}:8.1" in reqs_o and "iso27001-2022:5.2" in reqs_o and f"{sid}:7.4" not in reqs_o
    assert reqs_o[f"{sid}:8.1"]["question"].startswith("Backups of critical systems are made every day")
    assert reqs_o[f"{sid}:8.1"]["standard_short"] == "Nordkade 2.1"

    # Deleting the standard takes it out of the scope; the overview of the finished scan still builds.
    assert c.delete(f"/v1/standards/{sid}").status_code == 204
    assert {e["pack"] for e in c.get("/v1/scope").json()["items"]} == {"iso27001-2022"}
    after = c.get("/v1/overview")
    assert after.status_code == 200
    assert not [k for k in (r["key"] for r in after.json()["triage"]["requirements"]) if k.startswith(sid)]
    events = {e["action"] for e in c.get("/v1/events").json()["events"]}
    assert {"standard.import", "standard.change", "standard.activate", "audit.scope", "standard.delete"} <= events


def test_an_upload_that_is_not_a_norm_document_is_refused_and_logged(scan_client: tuple[WsClient, Settings]) -> None:
    c, _ = scan_client
    r = c.post("/v1/standards", json={"file_name": "x.md", "content_type": MD, "data_base64": b64(b"no numbers here")})
    assert r.status_code == 422 and r.json()["code"] == "no_requirements"
    r = c.post("/v1/standards", json={"file_name": "x.md", "content_type": MD, "data_base64": "%%%%"})
    assert r.status_code == 422 and r.json()["code"] == "file_unreadable"
    outcomes = [(e["action"], e["outcome"]) for e in c.get("/v1/events").json()["events"]]
    assert ("standard.import", "refused") in outcomes


# --- private to the workspace -----------------------------------------------------------------------


def test_an_own_standard_is_never_visible_from_another_workspace(
    roles: dict[str, WsClient], as_user: Callable[..., WsClient], db: Database
) -> None:
    owner_a = roles["owner"]
    sid = upload(owner_a)["id"]
    owner_a.post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": True, "revision": 1})
    b = roles["consultant"].post("/v1/workspaces", json={"name": "Second client B.V."}).json()["id"]
    in_b = as_user("consultant@example.org")
    in_b.ws = b

    assert in_b.get("/v1/standards").json()["own"] == []
    assert in_b.get(f"/v1/standards/{sid}").status_code == 404
    assert in_b.put("/v1/scope", json={"items": [{"pack": sid}]}).json()["code"] == "unknown_pack"
    assert in_b.delete(f"/v1/standards/{sid}").status_code == 404
    # Someone outside A guessing it: the same 404 as for a workspace that does not exist.
    outsider = as_user("outsider@example.org")
    guess = outsider.get(f"/v1/workspaces/{DEMO_WORKSPACE}/standards/{sid}")
    none = outsider.get(f"/v1/workspaces/{uuid.uuid4()}/standards/{sid}")
    assert guess.status_code == none.status_code == 404 and guess.json() == none.json()

    # The database itself: no rows without the workspace context or from another one, and no writes across.
    bws = uuid.UUID(b)
    with db.global_tx() as conn:
        assert conn.execute("select count(*) as n from own_requirement").fetchone() == {"n": 0}
    with db.tx(bws) as tx:
        assert tx.one("select count(*) as n from own_standard") == {"n": 0}
        assert tx.one("select count(*) as n from own_requirement") == {"n": 0}
    assert sid not in packs_for(db, bws, {})
    assert sid in packs_for(db, DEMO_WORKSPACE, {})
    with pytest.raises(psycopg.errors.InsufficientPrivilege), db.tx(bws) as tx:
        tx.execute(
            "insert into own_requirement (workspace_id, standard_id, position, clause, theme, label, text) "
            f"values ('{DEMO_WORKSPACE}', '{sid}', 99, 'X.1', 'Theme', 'Label', 'Ten characters at least.')"
        )


def test_own_standards_are_deleted_with_their_workspace_and_only_that_one(
    roles: dict[str, WsClient], as_user: Callable[..., WsClient], db: Database, admin: Database
) -> None:
    upload(roles["owner"])
    b = roles["consultant"].post("/v1/workspaces", json={"name": "Second client B.V."}).json()["id"]
    in_b = as_user("consultant@example.org")
    in_b.ws = b
    upload(in_b)
    counted = delete_workspace(db, DEMO_WORKSPACE, really=False)
    assert counted["own_standard"] == 1 and counted["own_requirement"] == 27
    delete_workspace(db, DEMO_WORKSPACE, really=True)
    with admin.connect() as conn:
        for table in ("own_standard", "own_requirement"):
            mine = conn.execute(f"select count(*) as n from {table} where workspace_id = %s", [DEMO_WORKSPACE])
            theirs = conn.execute(f"select count(*) as n from {table} where workspace_id = %s", [uuid.UUID(b)])
            assert mine.fetchone()["n"] == 0 and theirs.fetchone()["n"] > 0, table


# --- hostile or odd input ---------------------------------------------------------------------------


def test_adversarial_lines_are_read_quickly_and_in_a_child_process() -> None:
    import time

    from theauditflow.packs.importer import import_isolated

    many = "\n".join(f"A{n}.{m} Requirement text number {n} {m}" for n in range(1, 120) for m in range(1, 40))
    dots = "5.1 Title " + "." * 50_000 + "x\n# a" + " " * 50_000 + "b\n## 1.1 Real\n\nA real requirement text here.\n"
    for data, codes in [(many.encode(), {"too_many"}), (dots.encode(), set())]:
        started = time.monotonic()
        try:
            got = import_isolated("hostile.md", MD, data)
            assert not codes and [r.clause for r in got.requirements][-1] == "1.1"
        except ImportFailed as exc:
            assert exc.code in codes
        assert time.monotonic() - started < 15


def test_names_and_text_the_database_would_refuse_are_handled(scan_client: tuple[WsClient, Settings]) -> None:
    c, _ = scan_client
    short = upload(c, file="n.md", data=b"# X\n\n## 1.1 One\n\nThe first requirement text.\n", name="Z!!")
    assert short["id"] == "own-standard"
    long = upload(
        c, file="n.md", data=b"# X\n\n## 1.1 One\n\nThe first requirement text.\n", name="My norm 12345678901234567890"
    )
    assert 3 <= len(long["short_name"]) <= 20
    nul = upload(c, file="n.md", data=b"# X\n\n## 1.1 On\x00e\n\nThe first\x00 requirement text.\n")
    assert "\x00" not in nul["requirements"][0]["text"]
    body = {
        "name": "Own",
        "short_name": "Own norm",
        "revision": 1,
        "requirements": [{**nul["requirements"][0], "text": "Bad\u0000 text here."}],
    }
    assert c.put(f"/v1/standards/{nul['id']}", json=body).status_code == 422


def test_two_saves_on_the_same_revision_cannot_both_win(scan_client: tuple[WsClient, Settings], db: Database) -> None:
    from theauditflow.own_standards import OwnStandardError, get_standard, save_standard

    c, _ = scan_client
    sid = upload(c)["id"]
    with db.tx(DEMO_WORKSPACE) as tx:
        st = get_standard(tx, sid)
    assert st is not None
    reqs = list(st.requirements)
    with db.tx(DEMO_WORKSPACE) as tx:
        save_standard(tx, sid, st.name, "NISB", reqs, "a", 1)
    with pytest.raises(OwnStandardError, match="saved this standard"), db.tx(DEMO_WORKSPACE) as tx:
        save_standard(tx, sid, st.name, "NISB", reqs, "b", 1)


def test_only_the_owner_confirms_the_licence(roles: dict[str, WsClient]) -> None:
    sid = upload(roles["consultant"])["id"]
    r = roles["consultant"].post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": True, "revision": 1})
    assert r.status_code == 403
    r = roles["owner"].post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": True, "revision": 1})
    assert r.status_code == 200 and r.json()["licence_confirmed_by"] == "owner@example.org"


# --- who reads the full text: the owner's choice ------------------------------------------------------

TEXT = "Backups of critical systems shall be made daily"


def _active(owner: WsClient) -> str:
    sid = upload(owner)["id"]
    r = owner.post(f"/v1/standards/{sid}/activation", json={"licence_confirmed": True, "revision": 1})
    assert r.status_code == 200, r.text
    return sid


def _text_of(detail: dict, clause: str) -> str:  # type: ignore[type-arg]
    return next(str(r["text"]) for r in detail["requirements"] if r["clause"] == clause)


def test_read_only_roles_see_number_and_title_until_the_owner_opens_the_text(
    roles: dict[str, WsClient], as_user: Callable[..., WsClient]
) -> None:
    sid = _active(roles["owner"])
    for who in ("owner", "consultant"):
        got = roles[who].get(f"/v1/standards/{sid}").json()
        assert not got["text_hidden"] and _text_of(got, "8.1").startswith(TEXT), who
    for who in ("auditor", "viewer"):
        got = roles[who].get(f"/v1/standards/{sid}").json()
        assert got["text_hidden"] and {r["text"] for r in got["requirements"]} == {""}, who
        assert next(r for r in got["requirements"] if r["clause"] == "8.1")["label"] == "Backup"
        assert TEXT not in roles[who].get(f"/v1/standards/{sid}").text
        access = roles[who].get("/v1/norm-text-access").json()
        assert access == {"readers": "editors", "you_see_text": False}, who

    # Only the owner changes it; a refused change is logged.
    for who in ("consultant", "auditor", "viewer"):
        r = roles[who].put("/v1/norm-text-access", json={"readers": "all_members"})
        assert r.status_code == 403, who
    assert roles["viewer"].get(f"/v1/standards/{sid}").json()["text_hidden"]
    bad = roles["owner"].put("/v1/norm-text-access", json={"readers": "everyone"})
    assert bad.status_code == 422
    ok = roles["owner"].put("/v1/norm-text-access", json={"readers": "all_members"})
    assert ok.status_code == 200 and ok.json() == {"readers": "all_members", "you_see_text": True}
    for who in ("auditor", "viewer"):
        got = roles[who].get(f"/v1/standards/{sid}").json()
        assert not got["text_hidden"] and _text_of(got, "8.1").startswith(TEXT), who
    events = roles["owner"].get("/v1/events", params={"action": "standard.text_access"}).json()["events"]
    assert {e["outcome"] for e in events} == {"ok", "denied"}

    # The setting is this workspace's only: A opened to everyone, B keeps the default.
    b = roles["consultant"].post("/v1/workspaces", json={"name": "Second client B.V."}).json()["id"]
    in_b = as_user("consultant@example.org")
    in_b.ws = b
    sid_b = upload(in_b)["id"]
    # The consultant created B, so is its owner; the auditor of A is an auditor in B too.
    assert in_b.post("/v1/members", json={"email": "auditor@example.org", "role": "auditor"}).status_code == 201
    in_b.post(f"/v1/standards/{sid_b}/activation", json={"licence_confirmed": True, "revision": 1})
    auditor_b = as_user("auditor@example.org")
    auditor_b.ws = b
    assert roles["owner"].get("/v1/norm-text-access").json()["readers"] == "all_members"
    assert in_b.get("/v1/norm-text-access").json() == {"readers": "editors", "you_see_text": True}
    assert auditor_b.get("/v1/norm-text-access").json() == {"readers": "editors", "you_see_text": False}
    assert auditor_b.get(f"/v1/standards/{sid_b}").json()["text_hidden"]
    assert not roles["auditor"].get(f"/v1/standards/{sid}").json()["text_hidden"]  # A still open

    # Back to the default in A; an outsider gets the 404 of a workspace that does not exist.
    roles["owner"].put("/v1/norm-text-access", json={"readers": "editors"})
    assert roles["auditor"].get(f"/v1/standards/{sid}").json()["text_hidden"]
    outsider = as_user("outsider@example.org")
    assert outsider.get(f"/v1/workspaces/{DEMO_WORKSPACE}/norm-text-access").status_code == 404
    assert (
        outsider.put(f"/v1/workspaces/{DEMO_WORKSPACE}/norm-text-access", json={"readers": "editors"}).status_code
        == 404
    )


def test_the_roles_that_always_read_the_text_are_the_editing_roles() -> None:
    from theauditflow.identity import PERMISSIONS, Perm, Role
    from theauditflow.own_standards import TEXT_EDITORS, sees_text

    assert TEXT_EDITORS == {r for r, p in PERMISSIONS.items() if Perm.PLAN in p} == {Role.OWNER, Role.CONSULTANT}
    assert not sees_text(Role.AUDITOR, "editors") and sees_text(Role.VIEWER, "all_members")


@pytest.fixture
def scan_roles(
    make_settings: Callable[..., Settings], issuer: object, tmp_path: Path, db: Database
) -> tuple[dict[str, WsClient], Settings]:
    """The four roles signed in to an instance that scans the demo files (OIDC, as in `roles`)."""
    from tests.conftest import ALLOWED, CLIENT_ID, ISSUER

    shutil.copytree(FILES, tmp_path / "files")
    settings = make_settings(
        data_mode="scan",
        folder_source_enabled=True,
        folder_source_path=f"{tmp_path / 'files' / 'nextcloud'},{tmp_path / 'files' / 'drive'}",
        auth_mode="oidc",
        oidc_issuer=ISSUER,
        oidc_client_id=CLIENT_ID,
        oidc_jwks_url=issuer.jwks_url,  # type: ignore[attr-defined]
        allowed_users=ALLOWED,
        demo_workspace_owners="owner@example.org",
        demo_password=None,
        session_secret=None,
    )
    app = create_app(settings)

    def make(email: str) -> WsClient:
        c = WsClient(app, base_url="https://testserver")
        c.headers["Authorization"] = f"Bearer {issuer.token(email)}"  # type: ignore[attr-defined]
        return c

    owner = make("owner@example.org")
    assert owner.get("/v1/me").status_code == 200
    for role in ("consultant", "auditor", "viewer"):
        assert owner.post("/v1/members", json={"email": f"{role}@example.org", "role": role}).status_code == 201
    return {r: make(f"{r}@example.org") for r in ("owner", "consultant", "auditor", "viewer")}, settings


def test_overview_export_and_confirmations_hide_the_text_from_read_only_roles(
    scan_roles: tuple[dict[str, WsClient], Settings], db: Database
) -> None:
    roles, settings = scan_roles
    owner = roles["owner"]
    sid = _active(owner)
    assert owner.put("/v1/scope", json={"items": [{"pack": sid}, {"pack": "iso27001-2022"}]}).status_code == 200
    scan_id = uuid.UUID(owner.post("/v1/scans").json()["id"])
    drain(
        db,
        settings,
        provider_from_settings(settings),
        load_packs(settings.normpack_dir),
        configured_sources(settings),
        "test",
    )
    assert queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5) in ("succeeded", "partial")
    key = f"{sid}:8.1"

    def reqs(who: str) -> dict[str, dict]:  # type: ignore[type-arg]
        return {r["key"]: r for r in roles[who].get("/v1/overview").json()["triage"]["requirements"]}

    def workbook_text(who: str) -> str:
        o = roles[who].get("/v1/overview").json()
        r = roles[who].get(f"/v1/audits/{o['audit_id']}/export.xlsx")
        assert r.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(r.content))
        return "\n".join(str(c) for ws in wb.worksheets for row in ws.iter_rows(values_only=True) for c in row if c)

    for who in ("owner", "consultant"):
        got = reqs(who)[key]
        assert got["question"].startswith(TEXT) and not got["question_hidden"], who
    assert TEXT in workbook_text("consultant")
    for who in ("auditor", "viewer"):
        got = reqs(who)
        assert got[key]["question"] == "" and got[key]["question_hidden"] and got[key]["label"] == "Backup", who
        assert got["iso27001-2022:5.2"]["question"] and not got["iso27001-2022:5.2"]["question_hidden"]  # our own
        assert TEXT not in roles[who].get("/v1/overview").text, who
        assert TEXT not in workbook_text(who), who

    # An auditor's confirmation answers with the requirement: also without the text.
    o = owner.get("/v1/overview").json()
    owner.post(f"/v1/audits/{o['audit_id']}/requirements/{key}/decisions", json={"state": "minor", "note": "Checked."})
    r = roles["auditor"].post(
        f"/v1/audits/{o['audit_id']}/requirements/{key}/confirmations", json={"verdict": "confirmed", "note": ""}
    )
    assert r.status_code == 200, r.text
    assert r.json()["question"] == "" and r.json()["question_hidden"]
    d = owner.post(
        f"/v1/audits/{o['audit_id']}/requirements/{key}/decisions", json={"state": "minor", "note": "Again."}
    )
    assert d.status_code == 200, d.text
    assert d.json()["question"].startswith(TEXT)

    # The owner opens it: the read-only roles see it too, in the overview and the export.
    owner.put("/v1/norm-text-access", json={"readers": "all_members"})
    assert reqs("viewer")[key]["question"].startswith(TEXT) and TEXT in workbook_text("auditor")
