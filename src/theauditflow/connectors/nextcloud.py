"""Nextcloud over WebDAV: `PROPFIND` with depth 1 per folder and `GET`, on the configured host only.

Read-only rests on two things (ADR 0008): the customer uses a dedicated account that receives
read-only shares, and this client cannot send a write. `check` reads the root's `oc:permissions` and
warns when the account could write. A 401 stops the source at once: Nextcloud throttles repeated
failed logins, so there is no retry.
"""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET  # only ParseError and Element types; parsing uses defusedxml
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote, unquote, urlsplit

import httpx
from defusedxml import DefusedXmlException
from defusedxml.ElementTree import fromstring as safe_fromstring

from theauditflow.config import NextcloudSource
from theauditflow.connectors.base import (
    COULD_WRITE_WARNING,
    CheckResult,
    Entry,
    FetchFailed,
    SkipReason,
    SourceClient,
    SourceStopped,
    StopCode,
    Unreachable,
    client_factory,
)

DAV = "{DAV:}"
OC = "{http://owncloud.org/ns}"
LISTING_CAP = 8 * 1024 * 1024
# Nextcloud permission letters that allow a change: write, create file, create folder, delete,
# rename, move. Reading (G), sharing (R, S) and mounted (M) do not.
WRITE_FLAGS = frozenset("WCKDNV")
# On the top folder of a share received from someone else (flag S), D and N only remove or rename the
# share in the recipient's own view; the owner's files are untouched. They do not count as writing.
RECEIVED_SHARE_TOP_ONLY = frozenset("DN")


def root_can_write(permissions: str) -> bool:
    flags = WRITE_FLAGS & set(permissions)
    if "S" in permissions:
        flags -= RECEIVED_SHARE_TOP_ONLY
    return bool(flags)


FOLDER_TYPE = "inode/directory"

PROPFIND_BODY = (
    b'<?xml version="1.0" encoding="utf-8"?>'
    b'<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop>'
    b"<d:resourcetype/><d:getcontenttype/><d:getcontentlength/><d:getlastmodified/><d:getetag/>"
    b"<oc:fileid/><oc:permissions/><oc:owner-display-name/>"
    b"</d:prop></d:propfind>"
)


class _NotFound(FetchFailed):
    def __init__(self, detail: str) -> None:
        super().__init__(SkipReason.FETCH_ERROR, detail)


@dataclass(frozen=True)
class DavItem:
    path: str  # decoded absolute path on the server
    host: str | None  # set when the server answered with an absolute URL
    is_folder: bool
    media_type: str
    size: int | None
    modified: datetime | None
    etag: str | None
    file_id: str | None
    permissions: str
    owner: str | None


def parse_multistatus(body: bytes) -> list[DavItem]:
    """Parse a PROPFIND answer. DTDs, entities and external references are refused, in any encoding."""
    try:
        root = safe_fromstring(body, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (DefusedXmlException, ET.ParseError, ValueError) as exc:
        raise FetchFailed(SkipReason.FETCH_ERROR, f"listing refused ({type(exc).__name__})") from None
    if root.tag != f"{DAV}multistatus":
        raise FetchFailed(SkipReason.FETCH_ERROR, "listing is not a multistatus")
    items: list[DavItem] = []
    for response in root.findall(f"{DAV}response"):
        href = (response.findtext(f"{DAV}href") or "").strip()
        if not href:
            continue
        parts = urlsplit(href)
        path = unquote(parts.path)
        prop = _ok_prop(response)
        if prop is None:
            continue
        rtype = prop.find(f"{DAV}resourcetype")
        is_folder = rtype is not None and rtype.find(f"{DAV}collection") is not None
        media_type = (prop.findtext(f"{DAV}getcontenttype") or "").split(";")[0].strip()
        items.append(
            DavItem(
                path=path,
                host=(parts.hostname or "").lower() or None,
                is_folder=is_folder,
                media_type=FOLDER_TYPE if is_folder else (media_type or "application/octet-stream"),
                size=_int(prop.findtext(f"{DAV}getcontentlength")),
                modified=_date(prop.findtext(f"{DAV}getlastmodified")),
                etag=(prop.findtext(f"{DAV}getetag") or "").strip().strip('"') or None,
                file_id=(prop.findtext(f"{OC}fileid") or "").strip() or None,
                permissions=(prop.findtext(f"{OC}permissions") or "").strip(),
                owner=(prop.findtext(f"{OC}owner-display-name") or "").strip() or None,
            )
        )
    return items


def _ok_prop(response: ET.Element) -> ET.Element | None:
    for propstat in response.findall(f"{DAV}propstat"):
        status = propstat.findtext(f"{DAV}status") or ""
        if " 200 " in f"{status} ":
            return propstat.find(f"{DAV}prop")
    return None


def _int(text: str | None) -> int | None:
    text = (text or "").strip()
    return int(text) if text.isdigit() else None


def _date(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        return parsedate_to_datetime(text.strip())
    except (TypeError, ValueError):
        return None


class NextcloudConnector:
    kind = "nextcloud"

    def __init__(
        self,
        settings: NextcloudSource,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._settings = settings
        base = httpx.URL(settings.base_url.rstrip("/"))
        self.host = base.host
        self._origin = f"{base.scheme}://{base.netloc.decode('ascii')}"
        root = settings.root.strip("/")
        self._root = f"{unquote(base.path).rstrip('/')}/remote.php/dav/files/{settings.username}" + (
            f"/{root}" if root else ""
        )
        # A cluster-internal host name means nothing to the people reading the screens; the folder does.
        internal = self.host.endswith((".svc", ".svc.cluster.local"))
        self.label = f"/{root}" if internal else f"{self.host} /{root}"
        self._client: SourceClient = client_factory(
            {(self.host, "PROPFIND"), (self.host, "GET")},
            transport=transport,
            auth=(settings.username, settings.app_password.get_secret_value()),
            max_body=settings.max_file_bytes,
            sleep=sleep,
        )

    def _url(self, path: str, folder: bool = False) -> str:
        return self._origin + quote(path, safe="/") + ("/" if folder and not path.endswith("/") else "")

    def _relative(self, path: str) -> str | None:
        """Path below the root, or None when the server names something outside it."""
        path = path.rstrip("/")
        if path == self._root:
            return ""
        if not path.startswith(self._root + "/"):
            return None
        rel = path[len(self._root) + 1 :]
        if any(part in ("", ".", "..") for part in rel.split("/")):
            return None
        return rel

    def _item_rel(self, item: DavItem) -> str | None:
        if item.host is not None and item.host != self.host.lower():
            return None
        return self._relative(item.path)

    def _propfind(self, rel: str, *, is_root: bool) -> Sequence[DavItem]:
        path = self._root + (f"/{rel}" if rel else "")
        try:
            resp = self._client.request(
                "PROPFIND",
                self._url(path, folder=True),
                headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
                content=PROPFIND_BODY,
                max_bytes=LISTING_CAP,
            )
        except FetchFailed as exc:
            if is_root and isinstance(exc, Unreachable):
                raise SourceStopped(StopCode.UNREACHABLE, exc.detail) from None
            if is_root and exc.reason is SkipReason.RATE_LIMITED:
                raise SourceStopped(StopCode.RATE_LIMITED, exc.detail) from None
            if exc.reason is SkipReason.TOO_LARGE:
                raise FetchFailed(SkipReason.FETCH_ERROR, "listing over the size cap") from None
            raise
        if resp.status == 401:
            raise SourceStopped(StopCode.AUTH_FAILED, "Nextcloud answered 401")
        if resp.status in (403, 404):
            if is_root:
                raise SourceStopped(StopCode.ROOT_NOT_VISIBLE, f"PROPFIND answered {resp.status}")
            raise _NotFound(f"PROPFIND answered {resp.status}")
        if resp.status != 207:
            raise FetchFailed(SkipReason.FETCH_ERROR, f"PROPFIND answered {resp.status}")
        return parse_multistatus(resp.content)

    def check(self) -> CheckResult:
        try:
            items = self._propfind("", is_root=True)
        except SourceStopped as stop:
            return CheckResult(
                reachable=stop.code is not StopCode.UNREACHABLE, root_visible=False, can_write=False, error=stop.code
            )
        except FetchFailed as exc:
            return CheckResult(
                reachable=True,
                root_visible=False,
                can_write=False,
                warnings=(f"root listing refused: {exc.detail}",),
                error=StopCode.ROOT_NOT_VISIBLE,
            )
        me = next((i for i in items if self._item_rel(i) == ""), None)
        if me is None or not me.is_folder:
            return CheckResult(reachable=True, root_visible=False, can_write=False, error=StopCode.ROOT_NOT_VISIBLE)
        can_write = root_can_write(me.permissions)
        return CheckResult(
            reachable=True,
            root_visible=True,
            can_write=can_write,
            warnings=(COULD_WRITE_WARNING,) if can_write else (),
        )

    def fetch(self, entry: Entry) -> bytes:
        if entry.skip is not None:
            raise FetchFailed(entry.skip, "entry was skipped when listed")
        if any(part in ("", ".", "..") for part in entry.path.split("/")):
            raise FetchFailed(SkipReason.FETCH_ERROR, "path outside the root")
        resp = self._client.request(
            "GET", self._url(f"{self._root}/{entry.path}"), max_bytes=self._settings.max_file_bytes
        )
        if resp.status == 401:
            raise SourceStopped(StopCode.AUTH_FAILED, "Nextcloud answered 401")
        if resp.status != 200:
            raise FetchFailed(SkipReason.FETCH_ERROR, f"GET answered {resp.status}")
        return resp.content

    def list(self) -> Iterator[Entry]:
        s = self._settings
        seen = 0
        stack: list[tuple[str, int]] = [("", 0)]
        while stack:
            rel_dir, depth = stack.pop()
            try:
                items = self._propfind(rel_dir, is_root=rel_dir == "")
            except FetchFailed as exc:
                if rel_dir == "":
                    yield _folder_entry("", exc.reason)
                    return
                yield _folder_entry(rel_dir, exc.reason)
                continue
            children: list[tuple[str, DavItem]] = []
            for item in items:
                rel = self._item_rel(item)
                if rel is None or rel == rel_dir:
                    continue
                parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
                if parent != rel_dir:
                    continue  # depth 1 answers name only direct children
                children.append((rel, item))
            subfolders: list[tuple[str, int]] = []
            for rel, item in sorted(children, key=lambda c: c[0]):
                if seen >= s.max_entries:
                    yield _folder_entry(rel_dir, SkipReason.TOO_LARGE, name="(entry cap reached)")
                    return
                seen += 1
                if item.is_folder:
                    if depth + 1 > s.max_depth:
                        yield _folder_entry(rel, SkipReason.TOO_LARGE)
                    else:
                        subfolders.append((rel, depth + 1))
                    continue
                too_large = item.size is not None and item.size > s.max_file_bytes
                yield Entry(
                    native_id=item.file_id or rel,
                    path=rel,
                    name=rel.rsplit("/", 1)[-1],
                    media_type=item.media_type,
                    size=item.size,
                    modified=item.modified,
                    author=item.owner,
                    revision=item.etag,
                    skip=SkipReason.TOO_LARGE if too_large else None,
                )
            stack.extend(reversed(subfolders))


def _folder_entry(rel: str, reason: SkipReason, name: str | None = None) -> Entry:
    return Entry(
        native_id=rel or "/",
        path=rel,
        name=name or (rel.rsplit("/", 1)[-1] if rel else "/"),
        media_type=FOLDER_TYPE,
        skip=reason,
    )
