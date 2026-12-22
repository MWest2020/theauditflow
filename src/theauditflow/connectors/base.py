"""Connector contract and the one HTTP client every connector must use.

The contract has three operations, `check`, `list` and `fetch`; there is no write operation to call.
Every source request goes through `client_factory`, which refuses any (host, method) pair outside the
connector's allow-list before the request leaves the process (ADR 0008). Connectors never read the
environment: their settings arrive as typed objects.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from enum import StrEnum
from typing import Protocol

import httpx


class SkipReason(StrEnum):
    """Why an entry was seen but not read. A fixed list: coverage is counted per reason."""

    UNSUPPORTED_TYPE = "unsupported_type"
    TOO_LARGE = "too_large"
    NO_TEXT_LAYER = "no_text_layer"
    EMPTY = "empty"
    ENCRYPTED = "encrypted"
    PARSE_ERROR = "parse_error"
    FETCH_ERROR = "fetch_error"
    RATE_LIMITED = "rate_limited"
    DUPLICATE_EXACT = "duplicate_exact"


class StopCode(StrEnum):
    """Why a whole source stopped. Not a skip reason: nothing behind it was seen."""

    AUTH_FAILED = "auth_failed"
    UNREACHABLE = "unreachable"
    ROOT_NOT_VISIBLE = "root_not_visible"
    RATE_LIMITED = "rate_limited"


class ConnectorError(Exception):
    """Base for everything a connector raises on purpose."""


class RequestRefused(ConnectorError):
    """A request outside the allow-list. Raised before anything is sent; a defect, never a skip."""


class FetchFailed(ConnectorError):
    """One entry (file or folder) could not be read; the source goes on."""

    def __init__(self, reason: SkipReason, detail: str = "") -> None:
        super().__init__(f"{reason}: {detail}" if detail else str(reason))
        self.reason = reason
        self.detail = detail


class Unreachable(FetchFailed):
    """Connection, TLS or timeout failure."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(SkipReason.FETCH_ERROR, detail)


class RedirectRefused(FetchFailed):
    """A redirect to another host, scheme or port, or too many hops."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(SkipReason.FETCH_ERROR, detail)


class SourceStopped(ConnectorError):
    """The source stops at once; nothing more is requested from it in this run."""

    def __init__(self, code: StopCode, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else str(code))
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class Entry:
    """One file (or a folder that could not be listed), metadata only."""

    native_id: str
    path: str
    name: str
    media_type: str
    size: int | None = None
    modified: datetime | None = None
    author: str | None = None
    revision: str | None = None  # etag or Drive version: changes when the content changes
    native_type: str | None = None  # the source's own type when it differs from media_type (Drive exports)
    skip: SkipReason | None = None  # set when the entry is counted as skipped without a fetch


@dataclass(frozen=True)
class CheckResult:
    reachable: bool
    root_visible: bool
    can_write: bool
    warnings: tuple[str, ...] = ()
    error: StopCode | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.reachable and self.root_visible


COULD_WRITE_WARNING = "account could write; this client cannot"


class Connector(Protocol):
    kind: str

    def check(self) -> CheckResult: ...

    def list(self) -> Iterator[Entry]: ...

    def fetch(self, entry: Entry) -> bytes: ...


# --- the client factory -------------------------------------------------------------------------

DEFAULT_TIMEOUT = httpx.Timeout(30.0, connect=10.0)
DEFAULT_MAX_BODY = 64 * 1024 * 1024
MAX_REDIRECTS = 3
MAX_RETRIES = 3
MAX_RETRY_DELAY = 60.0
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
RETRY_STATUSES = frozenset({429, 503})


@dataclass(frozen=True)
class Response:
    status: int
    headers: httpx.Headers
    content: bytes
    url: httpx.URL = field(repr=False)


def retry_delay(value: str | None, attempt: int, now: Callable[[], float] = time.time) -> float:
    """Seconds to wait from a Retry-After header (seconds or HTTP date); exponential when absent."""
    delay = float(2 ** (attempt - 1))
    if value:
        value = value.strip()
        if value.isdigit():
            delay = float(value)
        else:
            try:
                when = parsedate_to_datetime(value)
            except (TypeError, ValueError):
                pass
            else:
                if when.tzinfo is None:
                    when = when.replace(tzinfo=UTC)
                delay = when.timestamp() - now()
    return max(0.0, min(delay, MAX_RETRY_DELAY))


class SourceClient:
    """HTTP client bound to an allow-list of (host, METHOD) pairs.

    Refuses before sending; follows at most three same-host redirects, re-checking each hop; caps
    response bodies while streaming; retries 429 and 503 at most three times, honouring Retry-After.
    Never reads proxy or certificate settings from the environment (`trust_env=False`).
    """

    def __init__(
        self,
        allowed: Iterable[tuple[str, str]],
        *,
        transport: httpx.BaseTransport | None = None,
        auth: httpx.Auth | tuple[str, str] | None = None,
        timeout: httpx.Timeout = DEFAULT_TIMEOUT,
        max_body: int = DEFAULT_MAX_BODY,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.allowed = frozenset((host.lower(), method.upper()) for host, method in allowed)
        if not self.allowed:
            raise ValueError("an empty allow-list allows nothing")
        self._max_body = max_body
        self._sleep = sleep
        self._http = httpx.Client(
            transport=transport,
            auth=auth,
            timeout=timeout,
            trust_env=False,
            follow_redirects=False,
            event_hooks={"request": [self._hook]},
        )

    def allows(self, method: str, url: httpx.URL) -> bool:
        return url.scheme in ("https", "http") and ((url.host or "").lower(), method.upper()) in self.allowed

    def _require(self, method: str, url: httpx.URL) -> None:
        if not self.allows(method, url):
            raise RequestRefused(f"{method.upper()} on {url.scheme}://{url.host} is outside the allow-list")

    def _hook(self, request: httpx.Request) -> None:
        # Second line of defence: also runs for anything that reaches the underlying client.
        self._require(request.method, request.url)

    def close(self) -> None:
        self._http.close()

    def request(
        self,
        method: str,
        url: str | httpx.URL,
        *,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        content: bytes | None = None,
        max_bytes: int | None = None,
    ) -> Response:
        method = method.upper()
        target = httpx.URL(url, params=params) if params else httpx.URL(url)
        self._require(method, target)
        cap = max_bytes if max_bytes is not None else self._max_body
        retries = 0
        hops = 0
        while True:
            resp = self._send_once(method, target, headers, content, cap)
            if resp.status in REDIRECT_STATUSES and "location" in resp.headers:
                nxt = target.join(resp.headers["location"])
                if (nxt.scheme, nxt.host, nxt.port) != (target.scheme, target.host, target.port):
                    raise RedirectRefused(f"redirect from {target.host} to another host or scheme")
                hops += 1
                if hops > MAX_REDIRECTS:
                    raise RedirectRefused(f"more than {MAX_REDIRECTS} redirects")
                if resp.status == 303 or (resp.status in (301, 302) and method == "POST"):
                    method, content = "GET", None
                self._require(method, nxt)
                target = nxt
                continue
            if resp.status in RETRY_STATUSES:
                if retries >= MAX_RETRIES:
                    raise FetchFailed(SkipReason.RATE_LIMITED, f"{resp.status} after {MAX_RETRIES} retries")
                retries += 1
                self._sleep(retry_delay(resp.headers.get("retry-after"), retries))
                continue
            return resp

    def _send_once(
        self, method: str, url: httpx.URL, headers: dict[str, str] | None, content: bytes | None, cap: int
    ) -> Response:
        request = self._http.build_request(method, url, headers=headers, content=content)
        try:
            resp = self._http.send(request, stream=True)
        except httpx.TransportError as exc:
            raise Unreachable(type(exc).__name__) from None
        try:
            declared = resp.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > cap:
                raise FetchFailed(SkipReason.TOO_LARGE, f"declared {declared} bytes, cap {cap}")
            body = bytearray()
            for chunk in resp.iter_bytes():
                body += chunk
                if len(body) > cap:
                    raise FetchFailed(SkipReason.TOO_LARGE, f"body over cap {cap}")
        except httpx.TransportError as exc:
            raise Unreachable(type(exc).__name__) from None
        finally:
            resp.close()
        return Response(status=resp.status_code, headers=resp.headers, content=bytes(body), url=url)


def client_factory(
    allowed: Iterable[tuple[str, str]],
    *,
    transport: httpx.BaseTransport | None = None,
    auth: httpx.Auth | tuple[str, str] | None = None,
    max_body: int = DEFAULT_MAX_BODY,
    sleep: Callable[[float], None] = time.sleep,
) -> SourceClient:
    """The only way a connector gets an HTTP client. The later outbound (SSRF) guard goes here."""
    return SourceClient(allowed, transport=transport, auth=auth, max_body=max_body, sleep=sleep)
