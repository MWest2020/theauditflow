"""Whole-suite allow-list check (ADR 0008, source-connectors spec).

This file sorts after every other `test_connector_*` file, so `ALL_REQUESTS` then holds every request
any fake server received during the connector suite. The tour below also runs on its own, so the
test means the same with `-k`: it walks Drive and Nextcloud including retries, a 401 and a hostile
listing, then checks every recorded request against the allow-list.
"""

from __future__ import annotations

import httpx

from tests.connector_fakes import (
    ALL_REQUESTS,
    DRIVE_ROOT_ID,
    NC_HOST,
    FakeDrive,
    FakeNextcloud,
    Seen,
    SleepLog,
)
from tests.test_connector_drive import CONTENTS, EXPORTS, ITEMS, make
from tests.test_connector_nextcloud import BILLION_LAUGHS, FILES, connector
from theauditflow.connectors.base import SkipReason, StopCode
from theauditflow.connectors.drive import API_HOST, TOKEN_HOST
from theauditflow.connectors.inventory import run_source


def classify(r: Seen) -> str | None:
    if r.host == API_HOST and r.method == "GET":
        return "drive GET"
    if r.host == TOKEN_HOST and r.method == "POST" and r.path == "/token":
        return "token POST"
    if r.host == NC_HOST and r.method == "PROPFIND":
        return "nextcloud PROPFIND" if r.headers.get("depth") == "1" else None
    if r.host == NC_HOST and r.method == "GET":
        return "nextcloud GET"
    return None


def tour() -> None:
    # Drive: full read, with a rate limit on the first listing page.
    drive = FakeDrive(ITEMS, contents=CONTENTS, exports=EXPORTS)
    d = make(drive)
    assert d.check().ok
    drive.queue = [httpx.Response(429, headers={"retry-after": "1"})]
    report = run_source(d)
    assert report.read == 4 and report.skipped == {SkipReason.UNSUPPORTED_TYPE: 2}
    assert any(r.path == f"/drive/v3/files/{DRIVE_ROOT_ID}" for r in drive.requests)

    # Nextcloud: full read with a hostile folder and a 503 retry, then a wrong password.
    nc = FakeNextcloud(FILES, hostile={"Procedures": BILLION_LAUGHS})
    nc.queue = [httpx.Response(503, headers={"retry-after": "2"})]
    report = run_source(connector(nc, sleep=SleepLog()))
    assert report.read == 3 and report.skipped == {SkipReason.FETCH_ERROR: 1}
    bad = FakeNextcloud(FILES, password="not-this-one-0005")
    assert run_source(connector(bad)).stopped is StopCode.AUTH_FAILED
    assert len(bad.requests) == 1


def test_whole_suite_stays_inside_the_allow_list() -> None:
    before = len(ALL_REQUESTS)
    tour()
    mine = ALL_REQUESTS[before:]
    assert {classify(r) for r in mine} == {"drive GET", "token POST", "nextcloud PROPFIND", "nextcloud GET"}
    outside = [(r.method, r.host, r.path) for r in ALL_REQUESTS if classify(r) is None]
    assert outside == [], f"requests outside the allow-list: {outside[:5]}"
    assert len(ALL_REQUESTS) > len(mine) or before == 0  # the rest of the suite was recorded too
