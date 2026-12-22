---
status: draft
last_reviewed: 2026-12-23
---

# Source connectors

How the product reads documents from Google Drive, Nextcloud and a local folder, and why it cannot
change them ([ADR 0008](../explanation/adr/0008-read-only-connectors.md)). Code:
`src/theauditflow/connectors/`. Spec: `openspec/changes/add-demo/specs/source-connectors/spec.md`.

## Contract

Every connector has exactly three operations and no write operation:

| Operation | Returns | Notes |
|---|---|---|
| `check()` | `CheckResult`: reachable, root visible, can write, warnings, error code | Reads the root only |
| `list()` | `Entry` per file: native id, path, name, media type, size, modified, author, revision marker | Metadata only; recursive with depth and entry caps |
| `fetch(entry)` | the file's bytes, in memory, size-capped | Never written to disk |

An entry that cannot be read is counted with one reason from a fixed list: `unsupported_type`,
`too_large`, `no_text_layer`, `empty`, `encrypted`, `parse_error`, `fetch_error`, `rate_limited`,
`duplicate_exact`. A whole source stops with one of `auth_failed`, `unreachable`,
`root_not_visible`, `rate_limited`; nothing behind a stopped source is counted as seen.

Connectors receive their settings as typed objects and never read the environment; a test fails on
any environment access in the package.

## The client every connector uses

All source HTTP goes through `client_factory(allowed={(host, METHOD), ...})`
(`connectors/base.py`). It:

- refuses any host and method pair outside the connector's allow-list **before** the request is sent
  (checked in the wrapper and again in a hook inside the HTTP client);
- follows at most three redirects, only to the same scheme, host and port, and re-checks each hop
  against the allow-list; a redirect to another host is refused;
- caps every response body while streaming and aborts over the cap;
- has timeouts (10 s connect, 30 s read) and ignores proxy and certificate settings from the
  environment;
- retries 429 and 503 at most three times, waiting as long as `Retry-After` says (capped at 60 s);
  after that the entry counts as `rate_limited`. A 401 is never retried.

The outbound guard against internal addresses (later, with self-service onboarding) goes in the same
factory. In the demo no user can supply an address: hosts come from operator configuration only, and
no API request schema has a field for a source host, URL or credential (tested).

## Allowed requests per connector

| Connector | Allowed | Everything else |
|---|---|---|
| Google Drive | `GET` on `www.googleapis.com`; `POST` on `oauth2.googleapis.com` (token endpoint) | Refused before sending |
| Nextcloud | `PROPFIND` (always `Depth: 1`, never `infinity`) and `GET` on the configured host | Refused before sending |
| Local folder | No network; reads below its root only | Symbolic links that resolve outside the root count as `fetch_error`; directory links are not followed |

`tests/test_connectors_allowlist.py` records every request the connector suite sends to the fake
servers (including retries, a 401 and a hostile listing) and fails on anything outside this table.
`tests/test_connector_base.py` checks that `PUT`, `POST`, `DELETE`, `PATCH`, `MKCOL`, `MOVE`,
`COPY`, `PROPPATCH` and `LOCK` are refused on the source hosts with nothing sent.

## Google Drive

- Authenticates as a **service account**: the connector builds and signs (RS256) the JWT assertion
  itself and asks for exactly one scope, `https://www.googleapis.com/auth/drive.readonly`.
- Lists the folder with `files.list` (`'<id>' in parents and trashed=false`, all pages, shared
  drives included), recursively.
- Binary files: `files.get?alt=media`. Google Docs: export to DOCX. Google Sheets: export to XLSX.
  Forms, shortcuts and every other Google-native type: skipped as `unsupported_type`.
- Revision marker: the Drive `version`. Author: the last modifying user.
- `check()` warns "account could write; this client cannot" when the service account could edit the
  folder (`capabilities.canEdit`).

**What the owner provides:** a service-account JSON key file (mounted as a file, never in git) and a
folder shared with the service account's e-mail address as **Viewer**. Sharing as Viewer is what
makes it read-only on Google's side; the scope makes it read-only for the token.

## Nextcloud

- WebDAV under `/remote.php/dav/files/<username>/<root>`, `PROPFIND` with `Depth: 1` per folder.
- The listing is parsed after a size cap (8 MiB) with DTDs, entities and external references refused,
  in any encoding (a UTF-16 body hides `<!DOCTYPE` from a byte search; the parser still sees it). A
  refused listing counts the folder as `fetch_error`; the scan goes on.
- Entries the server names outside the root, or on another host, are ignored.
- `check()` reads the root's `oc:permissions`. When it holds any of `W`, `C`, `K`, `D`, `N`, `V`
  (write, create, delete, rename, move) the result says "account could write; this client cannot"
  and the scan continues. Otherwise it says the account cannot write. Exception: on the top folder
  of a share received from someone else (flag `S`), `D` and `N` only remove or rename the share in
  the recipient's own view, so a read-only share reports `SGDN` and counts as read-only.
- A 401 stops the source at once with `auth_failed`, after exactly one request: Nextcloud throttles
  repeated failed logins.

**What the owner provides:** a **dedicated** Nextcloud account that only receives the audit folder
as a **read-only share**, and an **app password** created while logged in as that account
(Settings, Security, Devices and sessions). Nextcloud documents no read-only app password, so we do
not claim the credential is read-only: read-only rests on the share and on our client, which cannot
send a write.

## Local folder

Off by default, so the bundled synthetic set is not counted next to the same files in Drive and
Nextcloud. Used when those are unreachable. Media type follows the file extension.

## Configuration

All keys are environment variables, read once at start in `src/theauditflow/config.py`
(`SourceSettings`). A source with none of its keys set is not configured; a source with some but not
all of its keys refuses to start. Full table: [configuration](configuration.md#document-sources).

| Source | Keys |
|---|---|
| Nextcloud | `NEXTCLOUD_URL` (https; http only for localhost, or a cluster Service with `NEXTCLOUD_ALLOW_CLUSTER_HTTP=true`), `NEXTCLOUD_USERNAME`, `NEXTCLOUD_APP_PASSWORD`, `NEXTCLOUD_ROOT` |
| Google Drive | `DRIVE_SERVICE_ACCOUNT_FILE`, `DRIVE_FOLDER_ID` |
| Local folder | `FOLDER_SOURCE_ENABLED`, `FOLDER_SOURCE_PATH` |

Secrets are `SecretStr` and never printed or logged.

## Preflight

```
uv run theauditflow preflight                 # check() and list() per configured source
uv run theauditflow preflight --fetch-sample  # also read one document per source
```

Per source it prints whether it can be reached, whether the account could write, how many entries
were seen and are readable, skips per reason, warnings, and the first ten entries. It reads no
content unless `--fetch-sample` is given (then one document per source, shown as size and hash
only). Exit code 0 when every configured source passes, 1 when one fails or none is configured, 2 on
a configuration error. Only the source settings are needed, not the login settings.

## Limits

| Limit | Default | Over it |
|---|---|---|
| File size | 50 MiB | `too_large` (from the listing when the size is given, else while streaming) |
| Folder depth below the root | 20 | One `too_large` entry for the folder not walked |
| Entries per source | 10 000 | One `too_large` entry; the listing stops |
| Listing response | 8 MiB | Folder counted as `fetch_error` |
| Redirects | 3, same host | `fetch_error` |
| Retries on 429 and 503 | 3 | `rate_limited` |

## Dependencies

`httpx` (BSD-3-Clause; brings `certifi`, MPL-2.0, which is on the EUPL-1.2 compatibility list),
`defusedxml` (PSF), `cryptography` (Apache-2.0 or BSD-3-Clause). No Google client library.

## Launch note: Google's restricted scope

Google classes `drive.readonly` as a **restricted scope**. A public app that stores or transmits data
obtained with it must pass Google's verification and a yearly third-party security assessment (CASA).
The demo avoids this: it uses a service account and a folder the customer shares with it, with no
consent screen. Reading customers' Drive through OAuth in a public app needs CASA first; that is a
launch gap (phase 7 in the roadmap), not something the demo shows.

## Labels

Each source has a label for the screens and the export. Nextcloud: the host and the folder, or only
the folder when the host is a cluster-internal Service (`*.svc`, `*.svc.cluster.local`), which means
nothing to the reader. Google Drive: `shared folder` (the folder id stays in configuration). Folder:
its path.
