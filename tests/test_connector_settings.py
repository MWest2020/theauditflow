"""Source settings, the preflight command, and the rule that no API request carries a source."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests.connector_fakes import NC_PASSWORD, NC_ROOT, NC_URL, NC_USER, FakeNextcloud, SleepLog
from theauditflow import cli
from theauditflow.config import REPO_ROOT, ConfigError, FolderSource, Settings, SourceSettings
from theauditflow.connectors import build_connectors
from theauditflow.connectors.nextcloud import NextcloudConnector
from theauditflow.connectors.preflight import preflight

NC_ENV = {
    "nextcloud_url": NC_URL,
    "nextcloud_username": NC_USER,
    "nextcloud_app_password": NC_PASSWORD,
    "nextcloud_root": NC_ROOT,
}


def test_nothing_configured_means_no_sources() -> None:
    assert build_connectors(SourceSettings()) == []


def test_half_configured_nextcloud_refuses_start() -> None:
    with pytest.raises(ConfigError, match="NEXTCLOUD_APP_PASSWORD"):
        SourceSettings(**{**NC_ENV, "nextcloud_app_password": None})
    with pytest.raises(ConfigError, match="half-configured"):
        Settings(demo_password="p" * 12, session_secret="s" * 32, nextcloud_url=NC_URL)


@pytest.mark.parametrize(
    ("url", "ok"),
    [
        ("https://cloud.example.test", True),
        ("https://cloud.example.test/nextcloud", True),
        ("http://localhost:8080", True),
        ("http://127.0.0.1", True),
        ("http://nextcloud.svc.cluster.local.example.test", False),
        ("http://cloud.example.test", False),
        ("https://user:pw@cloud.example.test", False),
        ("https://cloud.example.test/?x=1", False),
        ("ftp://cloud.example.test", False),
    ],
)
def test_nextcloud_url_must_be_https_except_localhost(url: str, ok: bool) -> None:
    if ok:
        assert SourceSettings(**{**NC_ENV, "nextcloud_url": url}).nextcloud_source() is not None
    else:
        with pytest.raises(ConfigError, match="NEXTCLOUD_URL"):
            SourceSettings(**{**NC_ENV, "nextcloud_url": url})


def test_drive_settings(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="DRIVE_SERVICE_ACCOUNT_FILE"):
        SourceSettings(drive_folder_id="abcdefghij0123")
    with pytest.raises(ConfigError, match="readable file"):
        SourceSettings(drive_folder_id="abcdefghij0123", drive_service_account_file=tmp_path / "none.json")
    key = tmp_path / "sa.json"
    key.write_text("{}")
    with pytest.raises(ConfigError, match="folder id"):
        SourceSettings(drive_folder_id="x' or name='y", drive_service_account_file=key)
    assert SourceSettings(drive_folder_id="abcdefghij0123", drive_service_account_file=key).drive_source()


def test_folder_source_is_off_by_default(tmp_path: Path) -> None:
    assert SourceSettings(folder_source_path=tmp_path).folder_source() is None
    assert SourceSettings(folder_source_path=tmp_path, folder_source_enabled=True).folder_source() is not None
    with pytest.raises(ConfigError, match="FOLDER_SOURCE_PATH"):
        SourceSettings(folder_source_enabled=True)


def test_secret_not_in_settings_repr() -> None:
    s = SourceSettings(**NC_ENV)
    assert NC_PASSWORD not in repr(s)
    assert NC_PASSWORD not in repr(s.nextcloud_source())


def nc(fake: FakeNextcloud, **kw: Any) -> NextcloudConnector:
    src = SourceSettings(**NC_ENV).nextcloud_source()
    assert src is not None
    return NextcloudConnector(src.model_copy(update=kw), transport=fake.transport(), sleep=SleepLog())


def test_preflight_lists_without_reading() -> None:
    fake = FakeNextcloud({"a.txt": b"a", "b/c.pdf": b"c", "d.png": b"x" * 50}, root_permissions="RGDNV")
    out = io.StringIO()
    assert preflight([nc(fake, max_file_bytes=10)], out=out) == 0
    text = out.getvalue()
    assert "nextcloud cloud.example.test /Audit: ok; account could write (this client cannot)" in text
    assert "seen 3, readable 2, read 0, skipped 1 (too_large 1)" in text
    assert "warning: account could write; this client cannot" in text
    assert "b/c.pdf  application/pdf  1 B" in text
    assert {r.method for r in fake.requests} == {"PROPFIND"}
    assert NC_PASSWORD not in text


def test_preflight_fetch_sample_reads_one_document() -> None:
    fake = FakeNextcloud({"a.txt": b"a", "b.txt": b"b"})
    out = io.StringIO()
    assert preflight([nc(fake)], fetch_sample=True, out=out) == 0
    assert [r.method for r in fake.requests].count("GET") == 1
    assert "sample read: a.txt (1 bytes" in out.getvalue()


def test_preflight_fails_when_a_source_fails() -> None:
    out = io.StringIO()
    assert preflight([nc(FakeNextcloud({}, password="other-0004"))], out=out) == 1
    assert "FAILED (auth_failed)" in out.getvalue()
    assert preflight([], out=io.StringIO()) == 1


def test_preflight_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "x.md").write_text("# x\n")
    monkeypatch.setenv("FOLDER_SOURCE_ENABLED", "true")
    monkeypatch.setenv("FOLDER_SOURCE_PATH", str(tmp_path))
    assert cli.main(["preflight"]) == 0
    assert "folder" in capsys.readouterr().out
    monkeypatch.setenv("NEXTCLOUD_URL", "http://cloud.example.test")
    assert cli.main(["preflight"]) == 2


# --- no endpoint accepts a source -----------------------------------------------------------------

SOURCE_WORDS = re.compile(
    r"url|uri|host|endpoint|server|webdav|dav|nextcloud|drive|folder|path|username|password|secret|token|"
    r"credential|private_key|client_email|service_account|api_key",
    re.I,
)


def _request_schemas(doc: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    schemas = doc.get("components", {}).get("schemas", {})
    found: list[tuple[str, dict[str, Any]]] = []
    seen: set[str] = set()

    def walk(node: Any, owner: str) -> None:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                name = ref.rsplit("/", 1)[-1]
                if name not in seen:
                    seen.add(name)
                    found.append((name, schemas[name]))
                    walk(schemas[name], name)
            for value in node.values():
                walk(value, owner)
        elif isinstance(node, list):
            for value in node:
                walk(value, owner)

    for path, ops in doc["paths"].items():
        for method, op in ops.items():
            if "requestBody" in op:
                walk(op["requestBody"], f"{method} {path}")
            for param in op.get("parameters", []):
                assert not SOURCE_WORDS.search(param["name"]), f"{method} {path} takes parameter {param['name']}"
    return found


def test_no_request_schema_carries_a_source_host_url_or_credential() -> None:
    doc = json.loads((REPO_ROOT / "openapi/openapi.json").read_text(encoding="utf-8"))
    schemas = _request_schemas(doc)
    assert schemas, "expected request bodies (login, decisions, actions)"
    for name, schema in schemas:
        for prop in schema.get("properties", {}):
            if name == "SessionRequest" and prop == "password":
                continue  # the shared demo login, not a source credential
            assert not SOURCE_WORDS.search(prop), f"{name}.{prop} looks like a source host, URL or credential"
        assert schema.get("additionalProperties") in (None, False), name


@pytest.mark.parametrize("allow", [True, False])
def test_http_to_a_cluster_service_only_when_allowed(allow: bool) -> None:
    from theauditflow.config import _nextcloud_url_problems

    problems = _nextcloud_url_problems("http://nextcloud.nextcloud.svc.cluster.local:8080", allow)
    assert (problems == []) is allow
    assert _nextcloud_url_problems("http://cloud.example.test", True) != []


def test_preflight_against_the_expected_files(tmp_path: Path) -> None:
    from theauditflow.connectors.folder import FolderConnector
    from theauditflow.connectors.preflight import expected_files

    expected = expected_files(REPO_ROOT / "eval/demo/expected.yaml")
    assert len(expected["nextcloud"]) == 11 and len(expected["drive"]) == 7
    files = REPO_ROOT / "eval/demo/documents/files"
    good = [
        FolderConnector(FolderSource(path=files / "drive")),
        FolderConnector(FolderSource(path=files / "nextcloud")),
    ]
    out = io.StringIO()
    assert preflight(good, out=out, expected=expected) == 0, out.getvalue()
    assert "expected files (drive): all 7 present, nothing else" in out.getvalue()
    # A drive folder with one file missing and one extra: both named, exit non-zero.
    partial = tmp_path / "drive"
    partial.mkdir()
    for f in (files / "drive").iterdir():
        if f.name != "Risicoregister.xlsx":
            (partial / f.name).write_bytes(f.read_bytes())
    (partial / "notes.txt").write_text("x")
    out = io.StringIO()
    bad = [FolderConnector(FolderSource(path=partial)), good[1]]
    assert preflight(bad, out=out, expected=expected) == 1
    assert "missing: Risicoregister.xlsx" in out.getvalue() and "unexpected: notes.txt" in out.getvalue()
    # A source without a list, or a list without a source, fails too.
    out = io.StringIO()
    assert preflight(good[:1], out=out, expected=expected) == 1
    assert "no source answers to the expected list 'nextcloud'" in out.getvalue()
