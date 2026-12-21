# Add source onboarding

## Why

In the demo an operator configures the sources. A customer must be able to connect their own
Nextcloud and Google Drive, choose what is read, and see what was and was not read. The moment a
customer types a server address, the system makes requests to a host an outsider chose, and it
starts parsing files nobody vetted. This change makes connecting a self-service action and closes
those two exposures together, not one after the other.

Serves: FO-001, FO-003, FO-004, FO-005, FO-006, FO-025 (as empty state), NFO-001, NFO-004, NFO-010, NFO-016.

## What Changes

- Connect a Nextcloud source from the screen or API: URL, user name, app password.
- Connect Google Drive through OAuth with `drive.readonly`, per user; published in Testing status
  with listed test users until verification is complete.
- File upload as a source, with an encrypted short-lived spool.
- Outbound guard on every request to a customer-supplied host.
- Folder include and exclude rules per source, with a browse view.
- Coverage report per scan: every entry seen, read or skipped, with reason.
- Backoff with jitter, `Retry-After`, per-source concurrency and a retry budget.
- Extraction in a subprocess with resource limits; OpenDocument formats.
- Source removal and credential replacement.

Out of scope: Microsoft 365 (next connector phase), delta scan, Google verification itself (an owner
process outside the code; this change prepares what it needs), tier limits on sources.

## Capabilities

### New Capabilities

- `source-onboarding`: connect, replace credential, remove; Nextcloud form, Google OAuth, upload.
- `outbound-guard`: rules for requests to customer-supplied hosts.
- `source-coverage`: include and exclude, coverage report, backoff.
- `document-intake-hardening`: sandboxed extraction, upload spool, OpenDocument.

### Modified Capabilities

- `source-connectors`: the requirement that settings come only from the operator is removed.

## Impact

- Depends on `add-platform-foundation` (secrets port, roles, event log).
- New endpoints for sources, rules, coverage and upload; the screen gains a sources section with forms.
- NetworkPolicy for the worker changes from named hosts to "public internet, no private ranges".
- Needs from the owner: Google Cloud project with an OAuth client and consent screen in Testing
  status; decision when to start verification and the security assessment that the restricted scope
  requires before public launch.
