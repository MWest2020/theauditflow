"""Drive connector against the recording fake Drive API and token endpoint."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

from tests.connector_fakes import DRIVE_ROOT_ID, FakeDrive, SleepLog, b64decode, service_key
from theauditflow.config import ConfigError, DriveSource
from theauditflow.connectors.base import COULD_WRITE_WARNING, FetchFailed, SkipReason, SourceStopped, StopCode
from theauditflow.connectors.drive import (
    API_HOST,
    DOCX,
    SCOPE,
    TOKEN_HOST,
    TOKEN_URL,
    XLSX,
    DriveConnector,
    ServiceAccountKey,
    load_service_account,
)
from theauditflow.connectors.inventory import run_source

USER = {"displayName": "Quality Office", "emailAddress": "quality@example.test"}


def item(id_: str, name: str, mime: str, parent: str = DRIVE_ROOT_ID, **kw: Any) -> dict[str, Any]:
    base = {
        "id": id_,
        "name": name,
        "mimeType": mime,
        "parents": [parent],
        "modifiedTime": "2026-12-20T09:30:00.000Z",
        "lastModifyingUser": USER,
        "version": "42",
        "capabilities": {"canEdit": False},
    }
    base.update(kw)
    return base


ITEMS = [
    item("doc000001", "Informatiebeveiligingsbeleid", "application/vnd.google-apps.document"),
    item("pdf000001", "Back-upprocedure.pdf", "application/pdf", size="2048", md5Checksum="abc"),
    item("form00001", "Medewerkerstevredenheid", "application/vnd.google-apps.form"),
    item("short0001", "Snelkoppeling", "application/vnd.google-apps.shortcut"),
    item("sub000001", "Registers", "application/vnd.google-apps.folder"),
    item("sheet0001", "Risicoregister", "application/vnd.google-apps.spreadsheet", parent="sub000001"),
    item("txt000001", "Notitie.txt", "text/plain", parent="sub000001", size="5"),
]
CONTENTS = {"pdf000001": b"%PDF-1.7 backup", "txt000001": b"notes"}
EXPORTS = {("doc000001", DOCX): b"PK docx bytes", ("sheet0001", XLSX): b"PK xlsx bytes"}


def make(fake: FakeDrive, sleep: SleepLog | None = None, **kw: Any) -> DriveConnector:
    key, _ = service_key()
    s = DriveSource(service_account_file=Path("/nonexistent.json"), folder_id=DRIVE_ROOT_ID, **kw)
    clock = lambda: 1_800_000_000.0  # noqa: E731
    return DriveConnector(s, key=key, transport=fake.transport(), sleep=sleep or SleepLog(), clock=clock)


def full_fake(**kw: Any) -> FakeDrive:
    return FakeDrive(ITEMS, contents=CONTENTS, exports=EXPORTS, **kw)


def test_folder_with_doc_pdf_form_shortcut_and_subfolder() -> None:
    fake = full_fake()
    drive = make(fake)
    entries = {e.path: e for e in drive.list()}
    assert set(entries) == {
        "Informatiebeveiligingsbeleid",
        "Back-upprocedure.pdf",
        "Medewerkerstevredenheid",
        "Snelkoppeling",
        "Registers/Risicoregister",
        "Registers/Notitie.txt",
    }
    doc, pdf = entries["Informatiebeveiligingsbeleid"], entries["Back-upprocedure.pdf"]
    for e in (doc, pdf):
        assert e.modified is not None and e.modified.year == 2026
        assert e.author == "Quality Office"
        assert e.revision == "42"
        assert e.skip is None
    assert doc.media_type == DOCX and doc.size is None
    assert pdf.media_type == "application/pdf" and pdf.size == 2048
    assert entries["Registers/Risicoregister"].media_type == XLSX
    assert entries["Medewerkerstevredenheid"].skip is SkipReason.UNSUPPORTED_TYPE
    assert entries["Snelkoppeling"].skip is SkipReason.UNSUPPORTED_TYPE

    assert drive.fetch(doc) == b"PK docx bytes"
    assert drive.fetch(pdf) == b"%PDF-1.7 backup"
    report = run_source(make(full_fake()))
    assert (report.seen, report.read) == (6, 4)
    assert report.skipped == {SkipReason.UNSUPPORTED_TYPE: 2}


def test_listing_parameters_and_pagination() -> None:
    fake = full_fake(page_size=2)
    list(make(fake).list())
    root_pages = [p for p in fake.list_params if p["q"] == f"'{DRIVE_ROOT_ID}' in parents and trashed=false"]
    assert len(root_pages) == 3  # five children, two per page
    assert [p.get("pageToken") for p in root_pages] == [None, "2", "4"]
    for p in fake.list_params:
        assert p["supportsAllDrives"] == "true" and p["includeItemsFromAllDrives"] == "true"
        for f in ("id", "name", "mimeType", "size", "modifiedTime", "lastModifyingUser", "version", "md5Checksum"):
            assert f in p["fields"]
        assert "capabilities" in p["fields"]


def test_binary_by_alt_media_and_google_types_by_export() -> None:
    fake = full_fake()
    run_source(make(fake))
    gets = {(r.path, r.method) for r in fake.requests if r.host == API_HOST}
    assert ("/drive/v3/files/doc000001/export", "GET") in gets
    assert ("/drive/v3/files/sheet0001/export", "GET") in gets
    assert ("/drive/v3/files/pdf000001", "GET") in gets
    assert not any("form00001" in r.path or "short0001" in r.path for r in fake.requests)


def test_requested_scope_is_exactly_drive_readonly_and_signed() -> None:
    fake = full_fake()
    run_source(make(fake))
    assert len(fake.assertions) == 1  # one token for the whole run
    header_b64, claims_b64, sig_b64 = fake.assertions[0].split(".")
    header, claims = json.loads(b64decode(header_b64)), json.loads(b64decode(claims_b64))
    assert header == {"alg": "RS256", "typ": "JWT", "kid": "kid-0001"}
    assert claims["scope"] == SCOPE == "https://www.googleapis.com/auth/drive.readonly"
    assert claims["aud"] == TOKEN_URL
    assert claims["iss"] == "reader@demo-project.iam.gserviceaccount.com"
    assert claims["exp"] - claims["iat"] == 3600
    _, public = service_key()
    public.verify(b64decode(sig_b64), f"{header_b64}.{claims_b64}".encode(), padding.PKCS1v15(), hashes.SHA256())
    token_calls = [r for r in fake.requests if r.host == TOKEN_HOST]
    assert [(r.method, r.path) for r in token_calls] == [("POST", "/token")]


def test_check_reads_only_and_warns_when_the_account_could_edit() -> None:
    result = make(full_fake()).check()
    assert result.ok and result.can_write is False and result.warnings == ()
    result = make(full_fake(root_can_edit=True)).check()
    assert result.ok and result.can_write is True
    assert result.warnings == (COULD_WRITE_WARNING,)


def test_token_refused_stops_with_auth_failed() -> None:
    fake = full_fake(token_status=400)
    assert make(fake).check().error is StopCode.AUTH_FAILED
    assert [(r.method, r.host) for r in fake.requests] == [("POST", TOKEN_HOST)]
    with pytest.raises(SourceStopped) as exc:
        list(make(full_fake(token_status=401)).list())
    assert exc.value.code is StopCode.AUTH_FAILED


def test_api_401_stops_with_auth_failed() -> None:
    fake = full_fake()
    fake.queue = [httpx.Response(200, json={"access_token": "other", "expires_in": 3600})]
    report = run_source(make(fake))
    assert report.stopped is StopCode.AUTH_FAILED


def test_missing_folder_is_root_not_visible() -> None:
    key, _ = service_key()
    s = DriveSource(service_account_file=Path("/x"), folder_id="missingFolder01")
    d = DriveConnector(s, key=key, transport=full_fake().transport(), sleep=SleepLog())
    assert d.check().error is StopCode.ROOT_NOT_VISIBLE


def test_429_on_listing_is_retried_with_retry_after() -> None:
    fake = full_fake()
    sleep = SleepLog()
    drive = make(fake, sleep=sleep)
    drive.check()  # token fetched
    fake.queue = [httpx.Response(429, headers={"retry-after": "3"})] * 2
    entries = list(drive.list())
    assert len(entries) == 6
    assert sleep.calls == [3.0, 3.0]


def test_rate_limited_file_counts_as_rate_limited() -> None:
    fake = full_fake()
    sleep = SleepLog()
    drive = make(fake, sleep=sleep)
    pdf = next(e for e in drive.list() if e.name == "Back-upprocedure.pdf")
    fake.queue = [httpx.Response(429, headers={"retry-after": "1"})] * 4
    with pytest.raises(FetchFailed) as exc:
        drive.fetch(pdf)
    assert exc.value.reason is SkipReason.RATE_LIMITED
    assert sleep.calls == [1.0, 1.0, 1.0]


def test_rate_limited_root_stops_the_source() -> None:
    fake = full_fake()
    drive = make(fake)
    drive.check()
    fake.queue = [httpx.Response(503, headers={"retry-after": "1"})] * 4
    with pytest.raises(SourceStopped) as exc:
        list(drive.list())
    assert exc.value.code is StopCode.RATE_LIMITED


def test_size_and_depth_caps() -> None:
    report = run_source(make(full_fake(), max_file_bytes=1000))
    assert report.skipped[SkipReason.TOO_LARGE] == 1  # the 2048-byte PDF
    entries = list(make(full_fake(), max_depth=0).list())
    assert ("Registers", SkipReason.TOO_LARGE) in [(e.path, e.skip) for e in entries]
    assert not any(e.path.startswith("Registers/") for e in entries)


def test_folder_cycle_is_walked_once() -> None:
    items = [*ITEMS, item("sub000001", "Registers", "application/vnd.google-apps.folder", parent="sub000001")]
    fake = FakeDrive(items, contents=CONTENTS, exports=EXPORTS)
    entries = list(make(fake).list())
    assert len([e for e in entries if e.name == "Notitie.txt"]) == 1


def test_service_account_file(tmp_path: Path) -> None:
    key, _ = service_key()
    good = {
        "type": "service_account",
        "client_email": key.client_email,
        "private_key_id": key.private_key_id,
        "private_key": key.private_key.get_secret_value(),
        "token_uri": TOKEN_URL,
    }
    path = tmp_path / "sa.json"
    path.write_text(json.dumps(good))
    loaded = load_service_account(path)
    assert loaded.client_email == key.client_email
    assert "PRIVATE KEY" not in repr(loaded)
    for bad in ({**good, "token_uri": "https://evil.example.test/token"}, {**good, "type": "user"}, {"type": "x"}):
        path.write_text(json.dumps(bad))
        with pytest.raises(ConfigError):
            load_service_account(path)
    with pytest.raises(ConfigError):
        ServiceAccountKey.from_json(b"not json")
    with pytest.raises(ConfigError):
        load_service_account(tmp_path / "missing.json")
