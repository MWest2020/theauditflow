"""Google Drive v3 as a service account with the `drive.readonly` scope.

Allowed requests: `GET` on the Drive API host and `POST` on the token endpoint, nothing else. The
JWT assertion is built and signed here (RS256 with `cryptography`) so no Google client library sits
between us and the wire. Binary files are fetched as they are; Google Docs and Sheets are exported
to DOCX and XLSX; Forms, shortcuts and other Google-native types are skipped as `unsupported_type`.
"""

from __future__ import annotations

import base64
import json
import re
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from pydantic import SecretStr

from theauditflow.config import ConfigError, DriveSource
from theauditflow.connectors.base import (
    COULD_WRITE_WARNING,
    CheckResult,
    Entry,
    FetchFailed,
    Response,
    SkipReason,
    SourceClient,
    SourceStopped,
    StopCode,
    Unreachable,
    client_factory,
)

API_HOST = "www.googleapis.com"
API_BASE = f"https://{API_HOST}/drive/v3"
TOKEN_HOST = "oauth2.googleapis.com"  # noqa: S105 - a host name, not a secret
TOKEN_URL = f"https://{TOKEN_HOST}/token"
SCOPE = "https://www.googleapis.com/auth/drive.readonly"

FOLDER = "application/vnd.google-apps.folder"
GOOGLE_NATIVE = "application/vnd.google-apps."
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
EXPORTS = {"application/vnd.google-apps.document": DOCX, "application/vnd.google-apps.spreadsheet": XLSX}

LIST_FIELDS = (
    "nextPageToken,files(id,name,mimeType,size,modifiedTime,lastModifyingUser(displayName,emailAddress),"
    "version,md5Checksum,capabilities(canEdit))"
)
LISTING_CAP = 8 * 1024 * 1024
TOKEN_CAP = 64 * 1024
FILE_ID = re.compile(r"^[A-Za-z0-9_-]{1,200}$")


# --- token source ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class ServiceAccountKey:
    client_email: str
    private_key_id: str
    private_key: SecretStr  # PEM

    @classmethod
    def from_json(cls, raw: bytes) -> ServiceAccountKey:
        try:
            data = json.loads(raw)
        except ValueError:
            raise ConfigError("service-account file is not JSON") from None
        if not isinstance(data, dict) or data.get("type") != "service_account":
            raise ConfigError("service-account file is not a service-account key")
        if data.get("token_uri", TOKEN_URL) != TOKEN_URL:
            raise ConfigError(f"service-account token_uri must be {TOKEN_URL}")
        try:
            return cls(
                client_email=str(data["client_email"]),
                private_key_id=str(data["private_key_id"]),
                private_key=SecretStr(str(data["private_key"])),
            )
        except KeyError as exc:
            raise ConfigError(f"service-account file misses {exc.args[0]}") from None


def load_service_account(path: Path) -> ServiceAccountKey:
    try:
        raw = path.read_bytes()
    except OSError:
        raise ConfigError("DRIVE_SERVICE_ACCOUNT_FILE cannot be read") from None
    return ServiceAccountKey.from_json(raw)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def jwt_assertion(key: ServiceAccountKey, now: int) -> str:
    """RS256-signed JWT bearer assertion asking for `drive.readonly` and nothing else."""
    header = {"alg": "RS256", "typ": "JWT", "kid": key.private_key_id}
    claims = {"iss": key.client_email, "scope": SCOPE, "aud": TOKEN_URL, "iat": now, "exp": now + 3600}
    signing_input = f"{_b64(json.dumps(header).encode())}.{_b64(json.dumps(claims).encode())}".encode("ascii")
    try:
        private = serialization.load_pem_private_key(key.private_key.get_secret_value().encode(), password=None)
    except (ValueError, TypeError):
        raise ConfigError("service-account private key cannot be loaded") from None
    if not isinstance(private, rsa.RSAPrivateKey):
        raise ConfigError("service-account private key is not RSA")
    signature = private.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{signing_input.decode('ascii')}.{_b64(signature)}"


class TokenSource(Protocol):
    """Interface behind the Drive connector: a service account now, per-customer OAuth later."""

    def token(self) -> str: ...


class ServiceAccountTokenSource:
    def __init__(self, key: ServiceAccountKey, client: SourceClient, clock: Callable[[], float] = time.time) -> None:
        self._key = key
        self._client = client
        self._clock = clock
        self._token: str | None = None
        self._expires = 0.0

    def token(self) -> str:
        now = self._clock()
        if self._token is not None and now < self._expires - 60:
            return self._token
        assertion = jwt_assertion(self._key, int(now))
        form = httpx.QueryParams({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion})
        try:
            resp = self._client.request(
                "POST",
                TOKEN_URL,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                content=str(form).encode("ascii"),
                max_bytes=TOKEN_CAP,
            )
        except FetchFailed as exc:
            code = StopCode.RATE_LIMITED if exc.reason is SkipReason.RATE_LIMITED else StopCode.UNREACHABLE
            raise SourceStopped(code, f"token endpoint: {exc.detail}") from None
        if resp.status in (400, 401, 403):
            raise SourceStopped(StopCode.AUTH_FAILED, f"token endpoint answered {resp.status}")
        if resp.status != 200:
            raise SourceStopped(StopCode.UNREACHABLE, f"token endpoint answered {resp.status}")
        try:
            body = json.loads(resp.content)
            token = str(body["access_token"])
            lifetime = float(body.get("expires_in", 3600))
        except (ValueError, KeyError, TypeError):
            raise SourceStopped(StopCode.AUTH_FAILED, "token endpoint gave no access token") from None
        self._token, self._expires = token, now + lifetime
        return token


# --- connector ------------------------------------------------------------------------------------


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class DriveConnector:
    kind = "drive"

    def __init__(
        self,
        settings: DriveSource,
        *,
        key: ServiceAccountKey | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not FILE_ID.match(settings.folder_id):
            raise ConfigError("DRIVE_FOLDER_ID is not a Drive folder id")
        self._settings = settings
        # The folder id is an opaque string; the screens say which folder by its role, not its id.
        self.label = "shared folder"
        self._client = client_factory(
            {(API_HOST, "GET"), (TOKEN_HOST, "POST")},
            transport=transport,
            max_body=settings.max_file_bytes,
            sleep=sleep,
        )
        self._tokens: TokenSource = ServiceAccountTokenSource(
            key or load_service_account(settings.service_account_file), self._client, clock
        )

    def _get(self, path: str, params: dict[str, str], max_bytes: int, *, is_root: bool = False) -> Response:
        try:
            resp = self._client.request(
                "GET",
                f"{API_BASE}{path}",
                params=params,
                headers={"Authorization": f"Bearer {self._tokens.token()}"},
                max_bytes=max_bytes,
            )
        except FetchFailed as exc:
            if is_root and isinstance(exc, Unreachable):
                raise SourceStopped(StopCode.UNREACHABLE, exc.detail) from None
            if is_root and exc.reason is SkipReason.RATE_LIMITED:
                raise SourceStopped(StopCode.RATE_LIMITED, exc.detail) from None
            raise
        if resp.status == 401:
            raise SourceStopped(StopCode.AUTH_FAILED, "Drive answered 401")
        if resp.status == 403 and b"ateLimitExceeded" in resp.content:
            if is_root:
                raise SourceStopped(StopCode.RATE_LIMITED, "Drive answered 403 rate limit")
            raise FetchFailed(SkipReason.RATE_LIMITED, "Drive answered 403 rate limit")
        if resp.status in (403, 404) and is_root:
            raise SourceStopped(StopCode.ROOT_NOT_VISIBLE, f"Drive answered {resp.status}")
        if resp.status != 200:
            raise FetchFailed(SkipReason.FETCH_ERROR, f"Drive answered {resp.status}")
        return resp

    def _json(self, path: str, params: dict[str, str], *, is_root: bool = False) -> dict[str, Any]:
        resp = self._get(path, params, LISTING_CAP, is_root=is_root)
        try:
            data = json.loads(resp.content)
        except ValueError:
            raise FetchFailed(SkipReason.FETCH_ERROR, "Drive answer is not JSON") from None
        if not isinstance(data, dict):
            raise FetchFailed(SkipReason.FETCH_ERROR, "Drive answer is not an object")
        return data

    def check(self) -> CheckResult:
        try:
            meta = self._json(
                f"/files/{self._settings.folder_id}",
                {"fields": "id,name,mimeType,capabilities(canEdit)", "supportsAllDrives": "true"},
                is_root=True,
            )
        except SourceStopped as stop:
            return CheckResult(
                reachable=stop.code is not StopCode.UNREACHABLE, root_visible=False, can_write=False, error=stop.code
            )
        except FetchFailed as exc:
            return CheckResult(
                reachable=True,
                root_visible=False,
                can_write=False,
                warnings=(f"folder lookup failed: {exc.detail}",),
                error=StopCode.ROOT_NOT_VISIBLE,
            )
        if meta.get("mimeType") != FOLDER:
            return CheckResult(reachable=True, root_visible=False, can_write=False, error=StopCode.ROOT_NOT_VISIBLE)
        caps = meta.get("capabilities")
        can_write = isinstance(caps, dict) and caps.get("canEdit") is True
        return CheckResult(
            reachable=True,
            root_visible=True,
            can_write=can_write,
            warnings=(COULD_WRITE_WARNING,) if can_write else (),
        )

    def _children(self, folder_id: str, is_root: bool) -> Iterator[dict[str, Any]]:
        page: str | None = None
        while True:
            params = {
                "q": f"'{folder_id}' in parents and trashed=false",
                "fields": LIST_FIELDS,
                "pageSize": "1000",
                "orderBy": "name",
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page:
                params["pageToken"] = page
            data = self._json("/files", params, is_root=is_root)
            files = data.get("files")
            for item in files if isinstance(files, list) else []:
                if isinstance(item, dict):
                    yield item
            token = data.get("nextPageToken")
            if not isinstance(token, str) or not token:
                return
            page = token

    def list(self) -> Iterator[Entry]:
        s = self._settings
        seen = 0
        visited = {s.folder_id}
        stack: list[tuple[str, str, int]] = [(s.folder_id, "", 0)]
        while stack:
            folder_id, rel_dir, depth = stack.pop()
            subfolders: list[tuple[str, str, int]] = []
            try:
                for item in self._children(folder_id, is_root=depth == 0):
                    if seen >= s.max_entries:
                        yield _folder_entry(folder_id, rel_dir, SkipReason.TOO_LARGE, "(entry cap reached)")
                        return
                    seen += 1
                    entry, child = self._entry(item, rel_dir)
                    if child is not None:
                        if child in visited:
                            continue
                        visited.add(child)
                        if depth + 1 > s.max_depth:
                            yield _folder_entry(child, entry.path, SkipReason.TOO_LARGE)
                        else:
                            subfolders.append((child, entry.path, depth + 1))
                        continue
                    yield entry
            except FetchFailed as exc:
                yield _folder_entry(folder_id, rel_dir, exc.reason)
                if depth == 0:
                    return
            stack.extend(reversed(subfolders))

    def _entry(self, item: dict[str, Any], rel_dir: str) -> tuple[Entry, str | None]:
        """The entry for one listed item, and the folder id when it is a folder to walk."""
        s = self._settings
        file_id = str(item.get("id", ""))
        name = str(item.get("name", "")).replace("/", "\N{DIVISION SLASH}") or file_id
        path = f"{rel_dir}/{name}" if rel_dir else name
        mime = str(item.get("mimeType", ""))
        user = item.get("lastModifyingUser")
        author = None
        if isinstance(user, dict):
            author = user.get("displayName") or user.get("emailAddress")
        size_raw = item.get("size")
        size = int(size_raw) if isinstance(size_raw, str | int) and str(size_raw).isdigit() else None
        version = item.get("version")
        base = Entry(
            native_id=file_id,
            path=path,
            name=name,
            media_type=EXPORTS.get(mime, mime or "application/octet-stream"),
            size=size,
            modified=_parse_time(item.get("modifiedTime")),
            author=str(author) if author else None,
            revision=str(version) if version is not None else None,
            native_type=mime,
        )
        if not FILE_ID.match(file_id):
            return _replace_skip(base, SkipReason.FETCH_ERROR), None
        if mime == FOLDER:
            return base, file_id
        if mime in EXPORTS:
            return base, None
        if mime.startswith(GOOGLE_NATIVE):
            return _replace_skip(base, SkipReason.UNSUPPORTED_TYPE), None
        if size is not None and size > s.max_file_bytes:
            return _replace_skip(base, SkipReason.TOO_LARGE), None
        return base, None

    def fetch(self, entry: Entry) -> bytes:
        if entry.skip is not None:
            raise FetchFailed(entry.skip, "entry was skipped when listed")
        if not FILE_ID.match(entry.native_id):
            raise FetchFailed(SkipReason.FETCH_ERROR, "not a Drive file id")
        cap = self._settings.max_file_bytes
        if entry.native_type in EXPORTS:
            export = EXPORTS[entry.native_type]
            return self._get(f"/files/{entry.native_id}/export", {"mimeType": export}, cap).content
        if entry.native_type and entry.native_type.startswith(GOOGLE_NATIVE):
            raise FetchFailed(SkipReason.UNSUPPORTED_TYPE, entry.native_type)
        return self._get(f"/files/{entry.native_id}", {"alt": "media", "supportsAllDrives": "true"}, cap).content


def _replace_skip(entry: Entry, reason: SkipReason) -> Entry:
    return replace(entry, skip=reason)


def _folder_entry(folder_id: str, rel: str, reason: SkipReason, name: str | None = None) -> Entry:
    return Entry(
        native_id=folder_id,
        path=rel,
        name=name or (rel.rsplit("/", 1)[-1] if rel else "/"),
        media_type=FOLDER,
        native_type=FOLDER,
        skip=reason,
    )
