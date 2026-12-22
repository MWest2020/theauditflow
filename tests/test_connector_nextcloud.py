"""Nextcloud connector against the recording fake WebDAV server."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from pydantic import SecretStr

from tests.connector_fakes import NC_HOST, NC_PASSWORD, NC_ROOT, NC_URL, NC_USER, FakeNextcloud, SleepLog
from theauditflow.config import NextcloudSource
from theauditflow.connectors.base import COULD_WRITE_WARNING, FetchFailed, SkipReason, SourceStopped, StopCode
from theauditflow.connectors.inventory import run_source
from theauditflow.connectors.nextcloud import LISTING_CAP, NextcloudConnector

FILES = {
    "Beleid/Informatiebeveiligingsbeleid.pdf": b"%PDF-1.7 policy",
    "Beleid/Toegang/Toegangsbeheer.md": b"# Toegang\nReview elk kwartaal.",
    "Procedures/Back-up.txt": b"Back-ups 14 dagen bewaard.",
    "Leesmij.txt": b"readme",
}


def settings(**kw: Any) -> NextcloudSource:
    base: dict[str, Any] = {
        "base_url": NC_URL,
        "username": NC_USER,
        "app_password": SecretStr(NC_PASSWORD),
        "root": NC_ROOT,
    }
    base.update(kw)
    return NextcloudSource(**base)


def connector(fake: FakeNextcloud, sleep: SleepLog | None = None, **kw: Any) -> NextcloudConnector:
    return NextcloudConnector(settings(**kw), transport=fake.transport(), sleep=sleep or SleepLog())


def test_read_only_share() -> None:
    fake = FakeNextcloud(FILES, root_permissions="SRGM")
    result = connector(fake).check()
    assert result.reachable and result.root_visible and result.ok
    assert result.can_write is False
    assert result.warnings == ()
    assert [(r.method, r.headers["depth"]) for r in fake.requests] == [("PROPFIND", "1")]


def test_received_share_top_folder_delete_and_rename_are_not_writing() -> None:
    # What the demo share reports: S (received share), G (read), D and N (unshare or rename in my view).
    check = connector(FakeNextcloud(FILES, root_permissions="SGDN")).check()
    assert check.ok and check.can_write is False and check.warnings == ()


@pytest.mark.parametrize("perms", ["SGDNW", "SGDNCK", "SGV", "RGDN"])
def test_real_write_permissions_still_warn(perms: str) -> None:
    check = connector(FakeNextcloud(FILES, root_permissions=perms)).check()
    assert check.can_write and check.warnings == (COULD_WRITE_WARNING,)


@pytest.mark.parametrize("flag", list("WCKDNV"))
def test_account_could_write_warns_and_scan_continues(flag: str) -> None:
    fake = FakeNextcloud(FILES, root_permissions=f"RG{flag}")
    check = connector(fake).check()
    assert check.ok and check.can_write
    assert check.warnings == (COULD_WRITE_WARNING,)
    report = run_source(connector(fake))
    assert not report.failed
    assert report.read == len(FILES)
    assert COULD_WRITE_WARNING in report.warnings


def test_walk_lists_metadata_and_reads_with_depth_one_only() -> None:
    fake = FakeNextcloud(FILES)
    nc = connector(fake)
    entries = list(nc.list())
    assert [e.path for e in entries] == [
        "Leesmij.txt",
        "Beleid/Informatiebeveiligingsbeleid.pdf",
        "Beleid/Toegang/Toegangsbeheer.md",
        "Procedures/Back-up.txt",
    ]
    pdf = entries[1]
    assert pdf.name == "Informatiebeveiligingsbeleid.pdf"
    assert pdf.media_type == "application/pdf"
    assert pdf.size == len(FILES[pdf.path])
    assert pdf.revision == f"etag-{len(FILES[pdf.path])}"
    assert pdf.author == "Quality Office"
    assert pdf.modified is not None and pdf.modified.year == 2026
    assert all(nc.fetch(e) == FILES[e.path] for e in entries)
    propfinds = [r for r in fake.requests if r.method == "PROPFIND"]
    assert len(propfinds) == 4  # root, Beleid, Beleid/Toegang, Procedures
    assert {r.headers["depth"] for r in propfinds} == {"1"}
    assert {r.method for r in fake.requests} == {"PROPFIND", "GET"}
    assert {r.host for r in fake.requests} == {NC_HOST}


def test_wrong_password_stops_at_once_with_one_request() -> None:
    fake = FakeNextcloud(FILES, password="the-real-one-0002")
    assert connector(fake).check().error is StopCode.AUTH_FAILED
    assert len(fake.requests) == 1

    fake = FakeNextcloud(FILES, password="the-real-one-0002")
    with pytest.raises(SourceStopped) as exc:
        list(connector(fake).list())
    assert exc.value.code is StopCode.AUTH_FAILED
    assert len(fake.requests) == 1

    fake = FakeNextcloud(FILES, password="the-real-one-0002")
    report = run_source(connector(fake))
    assert report.stopped is StopCode.AUTH_FAILED
    assert len(fake.requests) == 1


def test_401_during_fetch_stops_the_source() -> None:
    fake = FakeNextcloud(FILES)
    nc = connector(fake)
    entries = list(nc.list())
    fake.password = "rotated-0003"
    with pytest.raises(SourceStopped) as exc:
        nc.fetch(entries[0])
    assert exc.value.code is StopCode.AUTH_FAILED


DTD = b'<?xml version="1.0"?><!DOCTYPE d:multistatus [<!ELEMENT a ANY>]><d:multistatus xmlns:d="DAV:"/>'
BILLION_LAUGHS = (
    b'<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol">'
    b'<!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">'
    b'<!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">]>'
    b'<d:multistatus xmlns:d="DAV:"><d:response><d:href>&lol3;</d:href></d:response></d:multistatus>'
)
EXTERNAL = (
    b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
    b'<d:multistatus xmlns:d="DAV:"><d:response><d:href>&xxe;</d:href></d:response></d:multistatus>'
)
# A UTF-16 body hides "<!DOCTYPE" from a byte search; the parser must still see and refuse it.
UTF16_DOCTYPE = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE m [<!ENTITY e "x">]><d:multistatus xmlns:d="DAV:"/>'
OVERSIZE = b'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">' + b" " * (LISTING_CAP + 1) + b"</d:multistatus>"


@pytest.mark.parametrize(
    "body",
    [DTD, BILLION_LAUGHS, EXTERNAL, UTF16_DOCTYPE.encode("utf-16"), OVERSIZE, b"<not-xml", b"<other/>"],
    ids=["dtd", "entity-expansion", "external-entity", "utf16-doctype", "oversize", "broken", "not-multistatus"],
)
def test_hostile_folder_listing_is_skipped_as_fetch_error(body: bytes) -> None:
    assert b"DOCTYPE" not in UTF16_DOCTYPE.encode("utf-16")  # the naive search would miss it
    fake = FakeNextcloud(FILES, hostile={"Beleid": body})
    report = run_source(connector(fake))
    assert not report.failed
    assert report.skipped == {SkipReason.FETCH_ERROR: 1}
    assert report.read == 2  # Leesmij.txt and Procedures/Back-up.txt; nothing under Beleid
    assert not any("Toegang" in r.path for r in fake.requests)


def test_hostile_root_listing() -> None:
    fake = FakeNextcloud(FILES, hostile={"": DTD})
    check = connector(fake).check()
    assert check.error is StopCode.ROOT_NOT_VISIBLE
    assert check.reachable and not check.root_visible
    entries = list(connector(fake).list())
    assert [(e.path, e.skip) for e in entries] == [("", SkipReason.FETCH_ERROR)]


def test_root_missing_is_root_not_visible() -> None:
    fake = FakeNextcloud(FILES)
    assert connector(fake, root="Elders").check().error is StopCode.ROOT_NOT_VISIBLE


def test_hrefs_outside_the_root_are_ignored() -> None:
    fake = FakeNextcloud(
        {"a.txt": b"a"},
        extra_hrefs=[
            f"/remote.php/dav/files/{NC_USER}/Other/secret.txt",
            f"/remote.php/dav/files/{NC_USER}/{NC_ROOT}/../Other/secret.txt",
            f"https://evil.example.test/remote.php/dav/files/{NC_USER}/{NC_ROOT}/b.txt",
        ],
    )
    paths = [e.path for e in connector(fake).list()]
    assert paths == ["a.txt"]


def test_depth_cap_gives_one_too_large_entry() -> None:
    fake = FakeNextcloud({"a/b/c/deep.txt": b"x", "a/top.txt": b"y"})
    entries = list(connector(fake, max_depth=1).list())
    assert [(e.path, e.skip) for e in entries] == [("a/b", SkipReason.TOO_LARGE), ("a/top.txt", None)]


def test_entry_cap_gives_one_too_large_entry() -> None:
    fake = FakeNextcloud({f"f{i}.txt": b"x" for i in range(5)})
    entries = list(connector(fake, max_entries=2).list())
    assert [e.skip for e in entries] == [None, None, SkipReason.TOO_LARGE]


def test_per_file_size_cap() -> None:
    fake = FakeNextcloud({"big.pdf": b"x" * 100, "small.txt": b"y"})
    report = run_source(connector(fake, max_file_bytes=50))
    assert report.skipped == {SkipReason.TOO_LARGE: 1}
    assert report.read == 1
    # A listing that understates the size is caught while streaming.
    fake = FakeNextcloud({"big.pdf": b"x" * 100}, lie_about_size=True)
    nc = connector(fake, max_file_bytes=50)
    (entry,) = list(nc.list())
    with pytest.raises(FetchFailed) as exc:
        nc.fetch(entry)
    assert exc.value.reason is SkipReason.TOO_LARGE


def test_rate_limited_file_is_counted_after_three_retries() -> None:
    fake = FakeNextcloud({"a.txt": b"a"})
    nc = connector(fake, sleep=SleepLog())
    (entry,) = list(nc.list())
    fake.queue = [httpx.Response(429, headers={"retry-after": "1"})] * 4
    with pytest.raises(FetchFailed) as exc:
        nc.fetch(entry)
    assert exc.value.reason is SkipReason.RATE_LIMITED
    assert [r.method for r in fake.requests[-4:]] == ["GET"] * 4


def test_names_with_spaces_and_symbols() -> None:
    fake = FakeNextcloud({"Beleid & procedures/Plan 2026 (v2).txt": b"p"})
    entries = list(connector(fake).list())
    assert [e.path for e in entries] == ["Beleid & procedures/Plan 2026 (v2).txt"]
    assert connector(fake).fetch(entries[0]) == b"p"


def test_password_never_in_repr() -> None:
    nc = connector(FakeNextcloud({}))
    assert NC_PASSWORD not in repr(settings())
    assert NC_PASSWORD not in repr(vars(nc))
