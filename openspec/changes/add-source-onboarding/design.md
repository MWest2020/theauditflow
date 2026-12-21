# Design: source onboarding

## Context

The connector contract, the client factory with its verb allow-list, skip reasons and counts exist
from `add-demo`. The secrets port, roles and event log exist from `add-platform-foundation`.
ADR 0004, 0008 and 0009 apply.

## Goals / Non-Goals

Goals: an admin connects a Nextcloud and a Google Drive without operator help; cannot make the system
call an internal address; excludes a folder before anything in it is fetched; sees per file why it
was not read.

Non-goals: making Nextcloud read-only by scope. No such scope is documented for app passwords; the
claim stays "dedicated account with read-only shares, and a client that cannot write".

## Decisions

### Outbound guard

Lives in the client factory, on for every host that came from a workspace.

1. Scheme `https` only; port 443 unless the deployment's configuration lists others.
2. Resolve the name; refuse when any address is loopback, private, link-local, carrier-grade NAT,
   unique-local, multicast, unspecified, an IPv4-mapped form of those, or a cloud metadata address.
3. Connect to the resolved address that was checked, with the original name for TLS and `Host`.
   This removes the window for DNS rebinding.
4. Redirects are not followed by the HTTP library. The client follows at most three, same host only,
   each through steps 1 to 3 again.
5. Caps: response size, header size, connect and read timeouts, total time per request.
6. A deployment may configure an allow-list of internal ranges (a customer running the product next
   to their own Nextcloud). Default: none.

Second layer: the worker's NetworkPolicy denies cluster, service and private ranges. A guard bug then
meets a closed network.

Tests use an in-process resolver and server: name resolving to a private address; name whose second
resolution differs; redirect to an internal address; redirect chain; IPv6 forms; oversized response.

Rejected: a block-list checked before the request with a normal client afterwards (resolves twice;
rebinding passes); an egress proxy as the only control (useful later, but a second service to run).

### Nextcloud connect

Form: base URL, user name, app password. On submit: guard, then `check()`. The result shows roots
visible and whether the account could write. A write-capable account is accepted with a warning that
stays on the source; refusing it would block users whose administrator will not create a second
account, and the client cannot write either way. The guidance text recommends a dedicated account
that receives read-only shares.

### Google Drive connect

OAuth authorization code flow with PKCE, scope `drive.readonly` only, offline access. The refresh
token is a secret of the workspace, entered-by the connecting user. The user picks folders in a
browse view backed by `list`. The service-account path from the demo remains for operator use.

`drive.readonly` is a restricted scope. Until verification and the required security assessment are
complete the consent screen stays in Testing status: listed test users only, and refresh tokens that
expire after a short period. The source shows `reauthorisation_needed` when the token stops working.
The screen says this in plain words to test users.

Rejected: `drive.file` with a picker (per-file consent does not fit "read this folder tree");
domain-wide delegation by default (asks for more than a single audit needs).

### Upload and spool

Upload is a connector whose `list` returns spooled entries. Bytes go to a spool table: encrypted
per file through the secrets port, `UNLOGGED` so they stay out of the write-ahead log and base
backups, deleted after successful extraction, and by a sweep after 24 hours otherwise. A database
failover empties an unlogged table; the affected documents show `upload_lost` and ask for the file
again. Formats: PDF, DOCX, XLSX, TXT, MD, ODT, ODS. Limits per file and per upload request.

Rejected: a shared volume between API and worker (state on disk, breaks the one-image rule on hosts
without shared volumes); object storage (a second datastore for a 24-hour need); extracting inside
the upload request (parses hostile files in the API process).

A test restores a base backup taken while the spool held a file and asserts the spool is empty.

### Extraction sandbox

Each file is extracted in a child process with limits on memory, CPU time, open files and wall time,
no inherited credentials in its environment, and input on stdin. A crash or limit hit gives a skip
reason. Macro-enabled files are parsed like their plain forms; macros are never run and their
presence is recorded. OpenDocument text and spreadsheets are read from `content.xml` with the same
XML rules.

### Include and exclude

Per source an ordered list of rules: `include <path prefix>` and `exclude <path prefix or glob>`.
No include rule means the connection root. Exclude wins. Rules are evaluated on `list` results, so
nothing under an excluded path is fetched; for folder-walking connectors an excluded folder is not
listed either. The browse view shows the tree one level at a time with the effect of the rules.

### Coverage report

Table `scan_entry`: scan, source, path, name, size, outcome (`read`, `skipped`), reason. Counts in the
scan record are sums over it, not a separate tally. API: paged list, filter by source and reason,
xlsx sheet in the export. File names are customer content: they are in this table and the export,
not in the event log.

### Backoff

Per request: retry on 429, 502, 503, 504 and connection errors; delay is `Retry-After` when given,
else exponential from 1 s to a cap of 60 s with full jitter; at most six attempts. Per source: a
concurrency limit (default 2) and a retry budget per scan; when the budget is spent the source stops
with `rate_limited` and the scan ends `partial`. 401 and 403 are never retried.

## Risks / Trade-offs

- The guard is the one place where a mistake reaches someone's internal network. It gets the densest
  tests in the code base and the network policy behind it.
- Testing status means Drive connections for outsiders are not possible and test users reconnect
  regularly. This is a launch dependency, not a defect to engineer around.
- Unlogged spool loses uploads on failover. Stated on screen; the alternative stores customer files
  in backups.
- A coverage table with one row per file grows with every scan. Rows of scans older than a configured
  number are reduced to counts.

## Migration Plan

Additive. Operator-configured sources keep working. Rollback: previous image; sources created through
the API become inert and their secrets remain encrypted.

## Open Questions

- When to start Google verification and who commissions the assessment. (Owner.)
- Whether a write-capable Nextcloud account should be refused in production instead of warned about. (Owner.)
