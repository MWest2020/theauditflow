"""Client factory and contract: allow-list, redirects, body caps, retries, no environment."""

from __future__ import annotations

import ast
import inspect
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest

from tests.connector_fakes import NC_HOST, NC_URL, Recorder, SleepLog
from theauditflow.config import REPO_ROOT
from theauditflow.connectors.base import (
    MAX_RETRIES,
    CheckResult,
    Entry,
    FetchFailed,
    RedirectRefused,
    RequestRefused,
    SkipReason,
    StopCode,
    Unreachable,
    client_factory,
    retry_delay,
)
from theauditflow.connectors.drive import API_HOST, TOKEN_HOST, DriveConnector
from theauditflow.connectors.folder import FolderConnector
from theauditflow.connectors.inventory import NOTHING_READ_WARNING, run_source
from theauditflow.connectors.nextcloud import NextcloudConnector

WRITE_VERBS = ["PUT", "POST", "DELETE", "PATCH", "MKCOL", "MOVE", "COPY", "PROPPATCH", "LOCK"]
NC_ALLOWED = {(NC_HOST, "PROPFIND"), (NC_HOST, "GET")}
DRIVE_ALLOWED = {(API_HOST, "GET"), (TOKEN_HOST, "POST")}


def ok(_: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=b"ok")


@pytest.mark.parametrize("verb", WRITE_VERBS)
def test_write_verb_is_refused_before_sending(verb: str) -> None:
    rec = Recorder(ok)
    nc = client_factory(NC_ALLOWED, transport=rec.transport())
    drive = client_factory(DRIVE_ALLOWED, transport=rec.transport())
    with pytest.raises(RequestRefused):
        nc.request(verb, f"{NC_URL}/remote.php/dav/files/u/x.txt")
    with pytest.raises(RequestRefused):
        nc.request(verb.lower(), f"{NC_URL}/remote.php/dav/files/u/x.txt")
    if verb != "POST":  # POST is allowed on the token host only
        with pytest.raises(RequestRefused):
            drive.request(verb, f"https://{TOKEN_HOST}/token")
    with pytest.raises(RequestRefused):
        drive.request(verb, f"https://{API_HOST}/drive/v3/files/abc")
    assert rec.requests == []


def test_other_host_and_scheme_are_refused() -> None:
    rec = Recorder(ok)
    client = client_factory(NC_ALLOWED, transport=rec.transport())
    for url in ("https://other.example.test/x", "ftp://cloud.example.test/x", f"https://{NC_HOST}.evil.test/x"):
        with pytest.raises(RequestRefused):
            client.request("GET", url)
    assert rec.requests == []


def test_guard_also_sits_inside_the_http_client() -> None:
    rec = Recorder(ok)
    client = client_factory(NC_ALLOWED, transport=rec.transport())
    with pytest.raises(RequestRefused):
        client._http.request("DELETE", f"{NC_URL}/x")  # bypassing the wrapper still hits the hook
    assert rec.requests == []


def test_client_ignores_environment_and_has_timeouts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:3128")
    client = client_factory(NC_ALLOWED, transport=Recorder(ok).transport())
    assert client._http.trust_env is False
    assert client._http.timeout.connect == 10.0
    assert client._http.timeout.read == 30.0
    assert client.request("GET", f"{NC_URL}/x").content == b"ok"


def test_connectors_have_no_write_operation() -> None:
    for cls in (NextcloudConnector, DriveConnector, FolderConnector):
        public = {n for n, v in inspect.getmembers(cls) if not n.startswith("_") and callable(v)}
        assert public == {"check", "list", "fetch"}, cls


def test_connectors_never_read_the_environment() -> None:
    forbidden_names = {"environ", "environb", "getenv", "getenvb", "putenv", "get_settings", "BaseSettings"}
    forbidden_modules = {"pydantic_settings", "dotenv"}
    for path in sorted((REPO_ROOT / "src/theauditflow/connectors").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Attribute):
                assert node.attr not in forbidden_names, f"{node.attr} in {path.name}"
            elif isinstance(node, ast.Name):
                assert node.id not in forbidden_names, f"{node.id} in {path.name}"
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] not in forbidden_modules, path.name
                assert not {a.name for a in node.names} & forbidden_names, path.name
            elif isinstance(node, ast.Import):
                assert not {a.name.split(".")[0] for a in node.names} & forbidden_modules, path.name


# --- redirects ------------------------------------------------------------------------------------


def test_cross_host_redirect_is_refused() -> None:
    rec = Recorder(lambda r: httpx.Response(302, headers={"location": "https://evil.example.test/steal"}))
    client = client_factory(NC_ALLOWED, transport=rec.transport())
    with pytest.raises(RedirectRefused):
        client.request("GET", f"{NC_URL}/a")
    assert [(s.method, s.host) for s in rec.requests] == [("GET", NC_HOST)]


def test_redirect_to_plain_http_is_refused() -> None:
    rec = Recorder(lambda r: httpx.Response(301, headers={"location": f"http://{NC_HOST}/a"}))
    with pytest.raises(RedirectRefused):
        client_factory(NC_ALLOWED, transport=rec.transport()).request("GET", f"{NC_URL}/a")
    assert len(rec.requests) == 1


def test_same_host_redirects_are_followed_at_most_three_times() -> None:
    def hop(request: httpx.Request) -> httpx.Response:
        n = int(request.url.path.strip("/") or 0)
        if n == 3:
            return httpx.Response(200, content=b"done")
        return httpx.Response(307, headers={"location": f"/{n + 1}"})

    rec = Recorder(hop)
    assert client_factory(NC_ALLOWED, transport=rec.transport()).request("GET", f"{NC_URL}/0").content == b"done"
    assert len(rec.requests) == 4

    rec = Recorder(lambda r: httpx.Response(302, headers={"location": "/again"}))
    with pytest.raises(RedirectRefused):
        client_factory(NC_ALLOWED, transport=rec.transport()).request("GET", f"{NC_URL}/x")
    assert len(rec.requests) == 4


def test_redirect_hop_is_rechecked_against_the_allow_list() -> None:
    # A 303 turns the method into GET; a client allowed only PROPFIND must not follow it.
    rec = Recorder(lambda r: httpx.Response(303, headers={"location": "/elsewhere"}))
    client = client_factory({(NC_HOST, "PROPFIND")}, transport=rec.transport())
    with pytest.raises(RequestRefused):
        client.request("PROPFIND", f"{NC_URL}/x", headers={"Depth": "1"})
    assert len(rec.requests) == 1


# --- body caps and failures -----------------------------------------------------------------------


def test_declared_body_over_cap_is_refused() -> None:
    rec = Recorder(lambda r: httpx.Response(200, headers={"content-length": "999999"}, content=b"x"))
    with pytest.raises(FetchFailed) as exc:
        client_factory(NC_ALLOWED, transport=rec.transport()).request("GET", f"{NC_URL}/x", max_bytes=1000)
    assert exc.value.reason is SkipReason.TOO_LARGE


def test_streamed_body_over_cap_is_aborted() -> None:
    chunks_sent: list[int] = []

    def stream() -> Iterator[bytes]:
        for i in range(1000):
            chunks_sent.append(i)
            yield b"y" * 1024

    rec = Recorder(lambda r: httpx.Response(200, content=stream()))
    with pytest.raises(FetchFailed) as exc:
        client_factory(NC_ALLOWED, transport=rec.transport()).request("GET", f"{NC_URL}/x", max_bytes=10 * 1024)
    assert exc.value.reason is SkipReason.TOO_LARGE
    assert len(chunks_sent) < 20


def test_connection_failure_is_unreachable() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(Unreachable):
        client_factory(NC_ALLOWED, transport=Recorder(fail).transport()).request("GET", f"{NC_URL}/x")


# --- retries --------------------------------------------------------------------------------------


def scripted(responses: list[httpx.Response]) -> Recorder:
    return Recorder(lambda r: responses.pop(0))


def test_429_with_retry_after_is_retried_then_succeeds() -> None:
    rec = scripted([httpx.Response(429, headers={"retry-after": "7"})] * 3 + [httpx.Response(200, content=b"ok")])
    sleep = SleepLog()
    resp = client_factory(NC_ALLOWED, transport=rec.transport(), sleep=sleep).request("GET", f"{NC_URL}/x")
    assert resp.content == b"ok"
    assert sleep.calls == [7.0, 7.0, 7.0]
    assert len(rec.requests) == 4


def test_rate_limit_after_three_retries_is_rate_limited() -> None:
    rec = scripted([httpx.Response(503, headers={"retry-after": "2"})] * 10)
    sleep = SleepLog()
    with pytest.raises(FetchFailed) as exc:
        client_factory(NC_ALLOWED, transport=rec.transport(), sleep=sleep).request("GET", f"{NC_URL}/x")
    assert exc.value.reason is SkipReason.RATE_LIMITED
    assert len(rec.requests) == 1 + MAX_RETRIES
    assert sleep.calls == [2.0] * MAX_RETRIES


def test_retry_after_forms() -> None:
    now = datetime(2026, 12, 22, 12, 0, tzinfo=UTC)
    date = format_datetime(now + timedelta(seconds=20), usegmt=True)
    assert retry_delay(date, 1, now=lambda: now.timestamp()) == pytest.approx(20.0)
    assert retry_delay("5", 1) == 5.0
    assert retry_delay("100000", 1) == 60.0  # capped
    assert retry_delay(None, 1) == 1.0
    assert retry_delay("garbage", 3) == 4.0
    assert retry_delay(format_datetime(now - timedelta(days=1), usegmt=True), 1, now=lambda: now.timestamp()) == 0.0


def test_401_is_never_retried() -> None:
    rec = scripted([httpx.Response(401)] * 5)
    assert client_factory(NC_ALLOWED, transport=rec.transport()).request("GET", f"{NC_URL}/x").status == 401
    assert len(rec.requests) == 1


# --- contract: a fourth connector needs nothing else ----------------------------------------------


class MemoryConnector:
    """A connector this repository does not ship; the counting code must take it as is."""

    kind = "memory"

    def __init__(self, docs: dict[str, bytes], broken: tuple[str, ...] = ()) -> None:
        self.docs = docs
        self.broken = broken

    def check(self) -> CheckResult:
        return CheckResult(reachable=True, root_visible=True, can_write=False)

    def list(self) -> Iterator[Entry]:
        for name in sorted(self.docs):
            yield Entry(native_id=name, path=name, name=name, media_type="text/plain", size=len(self.docs[name]))
        yield Entry(native_id="form", path="form", name="form", media_type="x/form", skip=SkipReason.UNSUPPORTED_TYPE)

    def fetch(self, entry: Entry) -> bytes:
        if entry.name in self.broken:
            raise FetchFailed(SkipReason.FETCH_ERROR)
        return self.docs[entry.name]


def test_fourth_connector_is_read_through_the_contract() -> None:
    got: dict[str, bytes] = {}
    report = run_source(
        MemoryConnector({"a.txt": b"A", "b.txt": b"B", "c.txt": b"C"}, broken=("c.txt",)),
        on_document=lambda e, b: got.__setitem__(e.path, b),
    )
    assert got == {"a.txt": b"A", "b.txt": b"B"}
    assert (report.seen, report.read, report.skipped_total) == (4, 2, 2)
    assert report.skipped == {SkipReason.UNSUPPORTED_TYPE: 1, SkipReason.FETCH_ERROR: 1}
    assert report.seen == report.read + report.skipped_total + report.not_fetched
    assert report.warnings == []


def test_nothing_read_is_a_warning_not_a_success() -> None:
    report = run_source(MemoryConnector({}))
    assert not report.failed
    assert report.read == 0
    assert NOTHING_READ_WARNING in report.warnings


def test_metadata_only_run_fetches_nothing() -> None:
    class Spy(MemoryConnector):
        def fetch(self, entry: Entry) -> bytes:
            raise AssertionError("no fetch in a metadata-only run")

    report = run_source(Spy({"a.txt": b"A"}), fetch_limit=0)
    assert (report.seen, report.not_fetched, report.read) == (2, 1, 0)
    assert NOTHING_READ_WARNING not in report.warnings


def test_skip_reasons_and_stop_codes_are_the_fixed_lists() -> None:
    assert [r.value for r in SkipReason] == [
        "unsupported_type",
        "too_large",
        "no_text_layer",
        "empty",
        "encrypted",
        "parse_error",
        "fetch_error",
        "rate_limited",
        "duplicate_exact",
    ]
    assert {c.value for c in StopCode} == {"auth_failed", "unreachable", "root_not_visible", "rate_limited"}
