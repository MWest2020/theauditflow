"""Recording fake servers for the connector tests (httpx.MockTransport; no network).

Every request any fake receives is appended to `ALL_REQUESTS`, so the allow-list test can check the
whole connector suite, not only its own tour.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import cache
from typing import Any
from urllib.parse import parse_qs, quote, unquote

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from theauditflow.connectors.drive import API_HOST, TOKEN_HOST, ServiceAccountKey

NC_HOST = "cloud.example.test"
NC_URL = f"https://{NC_HOST}"
NC_USER = "audit-reader"
NC_PASSWORD = "fake-app-password-0001"
NC_ROOT = "Audit"

DRIVE_ROOT_ID = "rootFolder0001"
DRIVE_TOKEN = "fake-access-token"


@dataclass(frozen=True)
class Seen:
    method: str
    host: str
    path: str
    headers: dict[str, str]
    body: bytes


ALL_REQUESTS: list[Seen] = []


def record(request: httpx.Request, into: list[Seen]) -> Seen:
    seen = Seen(
        method=request.method,
        host=request.url.host,
        path=request.url.path,
        headers={k.lower(): v for k, v in request.headers.items()},
        body=request.read(),
    )
    into.append(seen)
    ALL_REQUESTS.append(seen)
    return seen


@dataclass
class Recorder:
    """A transport that records and answers with a plain handler (used by the client tests)."""

    handler: Callable[[httpx.Request], httpx.Response]
    requests: list[Seen] = field(default_factory=list)

    def transport(self) -> httpx.MockTransport:
        def handle(request: httpx.Request) -> httpx.Response:
            record(request, self.requests)
            return self.handler(request)

        return httpx.MockTransport(handle)


class SleepLog:
    def __init__(self) -> None:
        self.calls: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.calls.append(seconds)


# --- Nextcloud ------------------------------------------------------------------------------------

MEDIA = {".pdf": "application/pdf", ".md": "text/markdown", ".txt": "text/plain", ".png": "image/png"}


def _media(name: str) -> str:
    return next((v for k, v in MEDIA.items() if name.endswith(k)), "application/octet-stream")


class FakeNextcloud:
    def __init__(
        self,
        files: dict[str, bytes],
        *,
        root_permissions: str = "SRGM",
        hostile: dict[str, bytes] | None = None,
        extra_hrefs: Iterable[str] = (),
        password: str = NC_PASSWORD,
        lie_about_size: bool = False,
    ) -> None:
        self.files = files
        self.root_permissions = root_permissions
        self.hostile = hostile or {}
        self.extra_hrefs = list(extra_hrefs)
        self.password = password
        self.lie_about_size = lie_about_size
        self.queue: list[httpx.Response] = []
        self.requests: list[Seen] = []
        self.folders = {""}
        for path in files:
            parts = path.split("/")[:-1]
            for i in range(1, len(parts) + 1):
                self.folders.add("/".join(parts[:i]))

    @property
    def prefix(self) -> str:
        return f"/remote.php/dav/files/{NC_USER}/{NC_ROOT}"

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        record(request, self.requests)
        if self.queue:
            return self.queue.pop(0)
        expected = "Basic " + base64.b64encode(f"{NC_USER}:{self.password}".encode()).decode()
        if request.headers.get("authorization") != expected:
            return httpx.Response(401)
        path = unquote(request.url.path)
        if not path.startswith(self.prefix):
            return httpx.Response(404)
        rel = path[len(self.prefix) :].strip("/")
        if request.method == "PROPFIND":
            if request.headers.get("depth") != "1":
                return httpx.Response(400)
            if rel in self.hostile:
                return httpx.Response(207, content=self.hostile[rel])
            if rel not in self.folders:
                return httpx.Response(404)
            return httpx.Response(
                207, content=self.multistatus(rel), headers={"content-type": "application/xml; charset=utf-8"}
            )
        if request.method == "GET" and rel in self.files:
            return httpx.Response(200, content=self.files[rel], headers={"content-type": _media(rel)})
        return httpx.Response(404)

    def _response(self, rel: str, folder: bool) -> str:
        href = quote(f"{self.prefix}/{rel}".rstrip("/") + ("/" if folder else ""))
        perms = self.root_permissions if rel == "" else ("RGDNVCK" if folder else "RGDNVW")
        if folder:
            props = "<d:resourcetype><d:collection/></d:resourcetype>"
        else:
            size = 1 if self.lie_about_size else len(self.files[rel])
            props = (
                f"<d:resourcetype/><d:getcontenttype>{_media(rel)}</d:getcontenttype>"
                f"<d:getcontentlength>{size}</d:getcontentlength>"
                f'<d:getetag>"etag-{len(self.files[rel])}"</d:getetag>'
            )
        return (
            f"<d:response><d:href>{href}</d:href><d:propstat><d:prop>{props}"
            "<d:getlastmodified>Mon, 21 Dec 2026 10:00:00 GMT</d:getlastmodified>"
            f"<oc:fileid>{abs(hash(rel)) % 100000}</oc:fileid><oc:permissions>{perms}</oc:permissions>"
            "<oc:owner-display-name>Quality Office</oc:owner-display-name>"
            "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )

    def multistatus(self, rel: str) -> bytes:
        parts = [self._response(rel, True)]
        for folder in sorted(self.folders):
            if folder and _parent(folder) == rel:
                parts.append(self._response(folder, True))
        for path in sorted(self.files):
            if _parent(path) == rel:
                parts.append(self._response(path, False))
        if rel == "":
            for href in self.extra_hrefs:
                parts.append(
                    f"<d:response><d:href>{href}</d:href><d:propstat><d:prop><d:resourcetype/>"
                    "<d:getcontentlength>3</d:getcontentlength></d:prop>"
                    "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
                )
        return (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">' + "".join(parts) + "</d:multistatus>"
        ).encode()


def _parent(rel: str) -> str:
    return rel.rsplit("/", 1)[0] if "/" in rel else ""


# --- Google Drive ---------------------------------------------------------------------------------


@cache
def service_key() -> tuple[ServiceAccountKey, rsa.RSAPublicKey]:
    """An RSA key generated at test time; no key file is committed."""
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()
    from pydantic import SecretStr

    key = ServiceAccountKey(
        client_email="reader@demo-project.iam.gserviceaccount.com",
        private_key_id="kid-0001",
        private_key=SecretStr(pem),
    )
    return key, private.public_key()


def b64decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


class FakeDrive:
    def __init__(
        self,
        items: list[dict[str, Any]],
        *,
        contents: dict[str, bytes] | None = None,
        exports: dict[tuple[str, str], bytes] | None = None,
        root_can_edit: bool = False,
        page_size: int = 2,
        token_status: int = 200,
    ) -> None:
        self.items = items
        self.contents = contents or {}
        self.exports = exports or {}
        self.root_can_edit = root_can_edit
        self.page_size = page_size
        self.token_status = token_status
        self.queue: list[httpx.Response] = []
        self.requests: list[Seen] = []
        self.assertions: list[str] = []
        self.list_params: list[dict[str, str]] = []

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        seen = record(request, self.requests)
        if self.queue:
            return self.queue.pop(0)
        if request.url.host == TOKEN_HOST and request.method == "POST" and request.url.path == "/token":
            form = {k: v[0] for k, v in parse_qs(seen.body.decode()).items()}
            if form.get("grant_type") != "urn:ietf:params:oauth:grant-type:jwt-bearer":
                return httpx.Response(400)
            self.assertions.append(form["assertion"])
            if self.token_status != 200:
                return httpx.Response(self.token_status, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": DRIVE_TOKEN, "expires_in": 3600})
        if request.url.host != API_HOST or request.method != "GET":
            return httpx.Response(405)
        if request.headers.get("authorization") != f"Bearer {DRIVE_TOKEN}":
            return httpx.Response(401)
        params = dict(request.url.params)
        path = request.url.path
        if path == "/drive/v3/files":
            self.list_params.append(params)
            q = params.get("q", "")
            parent = q.split("'")[1]
            children = [i for i in self.items if parent in i.get("parents", [])]
            start = int(params.get("pageToken", "0"))
            page = children[start : start + self.page_size]
            body: dict[str, Any] = {"files": [{k: v for k, v in i.items() if k != "parents"} for i in page]}
            if start + self.page_size < len(children):
                body["nextPageToken"] = str(start + self.page_size)
            return httpx.Response(200, json=body)
        if path.endswith("/export"):
            file_id = path.split("/")[-2]
            data = self.exports.get((file_id, params.get("mimeType", "")))
            return httpx.Response(200, content=data) if data is not None else httpx.Response(404)
        file_id = path.rsplit("/", 1)[-1]
        if params.get("alt") == "media":
            data = self.contents.get(file_id)
            return httpx.Response(200, content=data) if data is not None else httpx.Response(404)
        if file_id == DRIVE_ROOT_ID:
            return httpx.Response(
                200,
                json={
                    "id": DRIVE_ROOT_ID,
                    "name": "Audit",
                    "mimeType": "application/vnd.google-apps.folder",
                    "capabilities": {"canEdit": self.root_can_edit},
                },
            )
        return httpx.Response(404, content=json.dumps({"error": {"code": 404}}).encode())
