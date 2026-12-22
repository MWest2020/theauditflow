---
status: current
last_reviewed: 2026-12-21
---

# Configuration

All configuration comes from the environment and is checked at start
(`src/theauditflow/config.py`). A missing or contradictory value stops the process with a
configuration error; it never starts half-configured.

## Name and address

The product name is provisional. It lives in exactly one place: `DISPLAY_NAME` (default in
`config.py`). The base URL is `BASE_URL`. Neither appears in routes, table names, API fields or
the web page source; a test fails when the default name shows up anywhere else.

| Variable | Default | Meaning |
|---|---|---|
| `DISPLAY_NAME` | the provisional name | Shown in the page title, header and export |
| `BASE_URL` | `http://localhost:8000` | Public address of this instance |

## Sign-in

| Variable | Default | Meaning |
|---|---|---|
| `AUTH_MODE` | `password` | `password`: one shared password and a session cookie. `forwarded_user`: the cluster's login proxy (OIDC) signs people in and passes their e-mail address |
| `DEMO_PASSWORD` | none | Shared password, at least 12 characters (password mode) |
| `SESSION_SECRET` | none | Signs the session cookie, at least 32 characters (password mode) |
| `API_TOKEN` | none | Optional operator bearer token for scripts, at least 32 characters |
| `COOKIE_SECURE` | `true` | Set `false` only for plain-HTTP local runs |
| `FORWARDED_USER_HEADER` | `X-Forwarded-Email` | Header the proxy sets (forwarded_user mode) |
| `ALLOWED_USERS` | empty | Comma-separated e-mail addresses; empty lets in everyone the proxy lets in |

`forwarded_user` is only safe when nothing but the login proxy can reach the API. The deployment
enforces that with a NetworkPolicy.

## Data

| Variable | Default | Meaning |
|---|---|---|
| `DATA_MODE` | `sample` | `sample`: fixed example answers on the synthetic set (`eval/demo/sample.yaml`), no scan, no AI call |
| `DATA_CLASS` | `synthetic` | `synthetic` or `customer`; decides which model providers may start |
| `DATABASE_URL` | none | PostgreSQL; `/readyz` answers 503 while it is set and unreachable |

## Model provider

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `fake` | `fake`, `claude_cli`, `anthropic`, `bedrock` (the last two are not built yet) |
| `LLM_MODEL_CLAIMS`, `_SUMMARIZE`, `_COMPARE`, `_TRIAGE`, `_PREPARE` | none | Model id per role. No model id appears in code |
| `LLM_REGION` | none | Bedrock region; must be in the EU for `DATA_CLASS=customer` |
| `LLM_MODEL_NO_RETENTION` | `false` | The configured Bedrock model has no provider-side retention |

Start-up rules: `claude_cli` and `anthropic` need `DATA_CLASS=synthetic`. `DATA_CLASS=customer`
needs `bedrock` in an EU region with a model marked as having no retention, and cannot run in
sample mode. `claude_cli` also refuses to start inside the container image. See
[the model provider page](llm-provider.md).

## Document sources

Read by `SourceSettings` in `config.py`; the API and `preflight` both use it, and `preflight` needs
nothing else. A source with none of its keys is not configured. A source with some but not all of
its keys stops the process at start. See [the connectors page](connectors.md).

| Variable | Default | Meaning |
|---|---|---|
| `NEXTCLOUD_URL` | none | Nextcloud address, `https://` (plain `http://` only for localhost); no credentials, query or fragment |
| `NEXTCLOUD_USERNAME` | none | The dedicated account that receives the read-only share |
| `NEXTCLOUD_APP_PASSWORD` | none | App password made while logged in as that account; secret, never logged |
| `NEXTCLOUD_ROOT` | none | Folder inside that account's files, e.g. `Audit`; `/` for all of them |
| `DRIVE_SERVICE_ACCOUNT_FILE` | none | Path to the service-account JSON key (a mounted file, never in git) |
| `DRIVE_FOLDER_ID` | none | Id of the folder shared with the service account as Viewer |
| `FOLDER_SOURCE_ENABLED` | `false` | Turns on the local folder source |
| `FOLDER_SOURCE_PATH` | none | Directory the folder source reads; required when enabled |
