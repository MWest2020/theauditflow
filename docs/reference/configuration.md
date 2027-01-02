---
status: current
last_reviewed: 2026-12-30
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
| `SITE_DIR` | `site/` in the repository (`/app/site` in the image) | The product site, served at `/site/` with its placeholders filled in; see [product site](site.md) |
| `SITE_CONTACT_EMAIL` | the owner's current address | The site's contact address: every mailto link and the visible address (`{{CONTACT_EMAIL}}`) |
| `SITE_SOURCE_REPO` | the public repository | Shown as text on the site's open-source page (`{{SOURCE_REPO}}`); the site's Documentation links point to `docs/` in it (`{{DOCS_URL}}`) |

## Sign-in, users and workspaces

| Variable | Default | Meaning |
|---|---|---|
| `AUTH_MODE` | `password` | `oidc`: the login proxy in front (oauth2-proxy) does the OIDC code flow with PKCE and passes the ID token as `Authorization: Bearer`; the API verifies it and reads the user from it. `password`: local development only, one shared password, the user is `demo` |
| `OIDC_ISSUER` | none | Issuer as it appears in `iss`, e.g. `https://iam.example.org/realms/x` (oidc mode) |
| `OIDC_CLIENT_ID` | none | The client the ID token must be issued to (`aud`) (oidc mode) |
| `OIDC_JWKS_URL` | none | Where the issuer's signing keys are fetched; may be an in-cluster address. Only `http` and `https` (oidc mode) |
| `OIDC_SIGN_OUT_URL` | `/oauth2/sign_out` | Where "sign out" goes |
| `ALLOWED_USERS` | empty | Comma-separated e-mail addresses allowed in, checked against the verified token: the dev user list. Required in oidc mode on a synthetic-data instance |
| `DEMO_WORKSPACE_OWNERS` | empty | Comma-separated addresses that are owners of the demo workspace; linked to a person at their first sign-in with that verified address |
| `ALLOW_WORKSPACE_CREATION` | `true` | Signed-in users may create workspaces; the creator is their owner |
| `EVENT_RETENTION_DAYS` | `400` | Audit-log retention; below 365 the process does not start, and the database refuses to delete a younger event anyway |
| `DEMO_PASSWORD` | none | Shared password, at least 12 characters (password mode) |
| `SESSION_SECRET` | none | Signs the session cookie, at least 32 characters (password mode) |
| `COOKIE_SECURE` | `true` | Set `false` only for plain-HTTP local runs |

The API needs `DATABASE_URL`: users, memberships, decisions and the audit log live in PostgreSQL.
`DATA_CLASS=customer` refuses `AUTH_MODE=password`. The operator bearer token (`API_TOKEN`) and
`AUTH_MODE=forwarded_user` are gone: no header other than a verified token names a user. Scoped API
tokens for scripts are part of `add-platform-foundation` and not built yet.

## Data

| Variable | Default | Meaning |
|---|---|---|
| `DATA_MODE` | `sample` | `sample`: fixed example answers on the synthetic set (`eval/demo/sample.yaml`), no scan, no AI call. `scan`: the scan pipeline; the overview shows the latest finished scan. Needs `DATABASE_URL` |
| `DATA_CLASS` | `synthetic` | `synthetic` or `customer`; decides which model providers may start |
| `DATABASE_URL` | none | PostgreSQL, required by the API. Holds users, workspaces, scans, decisions and the audit log (also in sample mode). The role must not be a superuser and must not have `BYPASSRLS`: row-level security is forced on every tenant table. `/readyz` answers 503 while it is unreachable. `theauditflow migrate` creates the tables |
| `MIGRATION_DATABASE_URL` | none | Only for `theauditflow migrate`: a role that owns the schema. Migrations run as that role; the role in `DATABASE_URL` then gets row access only (select, insert, update, delete), so the running application cannot disable or un-force row-level security, drop a policy or a trigger. Tables, sequences and functions the application role still owns (a deployment from before) move to the migration role first, which needs the migration role to be a member of the application role; the database itself should belong to the migration role (`migrate` warns when it does not). Without it, the role in `DATABASE_URL` owns everything (local use) |
| `TOKEN_BUDGET` | `3000000` | Tokens per scan for a workspace on the `trial` plan (the demo workspace, and new workspaces until the operator picks a plan). Other plans have their own budget (below). Over the estimate before any call: the scan fails `over_budget`; reached during the scan: the rest is `not_assessed: budget_exhausted` and the scan ends `partial` |
| `PLAN_TOKEN_BUDGETS` | empty | Tokens per scan per plan, overriding the built-in budgets: `scan_included=40000000,saas_included=70000000`. Plans: `trial`, `open_source`, `own_key`, `consultancy`, `scan_included`, `saas_included`, `enterprise`. An unknown plan or a value below 1 stops the start. See [token budget per plan](#token-budget-per-plan) |
| `LLM_CONCURRENCY` | `2` | Model calls in flight at once (each `claude -p` call is one process) |
| `TRIAGE_MAX_PASSAGES` | `200` | Candidate passages per requirement, by search score; a cut is recorded with the proposal |
| `TRIAGE_PREFILTER` | `count` | How step 1 cuts when a scan has more passages than `TRIAGE_MAX_PASSAGES`: `count` (a raw count of query words) or `bm25` (weighted by rarity, corrected for length, with a code-built context line of document name and heading). Below the cap neither runs. The default stays `count` until end recall over five runs says otherwise ([passage recall](eval-2026-12-26-passage-recall.md)) |
| `TRIAGE_SELECT_PASSAGES` | `24` | With more candidates than this and a model for the `select` role, that model reads every candidate and keeps at most this many for triage; `0` switches selection off. See the [model choice](model-choice.md) |
| `NEAR_DUPLICATE_THRESHOLD` | `0.80` | Jaccard over five-word shingles at or above which two documents form a version group |
| `LLM_CACHE_SALT` | empty | Part of the cache key of model answers; the evaluation sets it per run |
| `LLM_MONTHLY_BUDGET_USD` | `180` | What billed model calls (`anthropic`, later `bedrock`) may cost per calendar month (UTC) over every workspace of the instance, at list price (`prices.yaml` next to `LLM_MODELS_FILE`). At or above it a full scan or model step is refused (409 `monthly_budget`) and a running scan ends `partial: monthly_budget`; ingest-only scans always run. `theauditflow spend` prints the month's use |
| `LLM_MONTHLY_CREDIT_USD` | `200` | The monthly credit the `spend` report line compares with; changes no behaviour |
| `MASKING_SECRET` | none | Masking before the model ([ADR 0014](../explanation/adr/0014-personal-data-pseudonymised-before-model-calls.md)): at least 32 characters; each workspace's placeholder key is derived from it and the workspace id. Never logged or stored. Changing it changes every placeholder, so every masked request is asked again on the next scan |
| `MASKING_NER_URL` | none | Our own OpenAnonymiser Light instance (`https`, or `http` to localhost or a cluster Service). Without it, or without `MASKING_SECRET`, an owner cannot switch masking on; `DATA_CLASS=customer` refuses to start without both |
| `MASKING_NER_TIMEOUT_S` | `120` | Per call to the recogniser; one retry, then the scan stops `masking_unavailable` before any model call |
| `MASKING_NER_LANGUAGE` | `nl` | `nl` or `en`, passed to the recogniser |

Whether a workspace masks is its owner's choice on the Masking page (`PUT {ws}/masking`), off by
default; it is not a process setting.

### Token budget per plan

Every scan gets a token budget when it starts, from the workspace's plan (`src/theauditflow/plans.py`).
The operator sets the plan; members of the workspace cannot:

```
uv run theauditflow plan <workspace id>                              # show plan and budget
uv run theauditflow plan <workspace id> --set scan_included          # pick a plan
uv run theauditflow plan <workspace id> --token-budget 40000000      # this workspace's own budget
uv run theauditflow plan <workspace id> --token-budget plan          # back to the plan's budget
```

First match wins: the workspace's own budget, then `PLAN_TOKEN_BUDGETS` for its plan, then the
built-in budget of the plan, and for `trial` `TOKEN_BUDGET`.

| Plan | Price page | Built-in budget per scan |
|---|---|---|
| `trial` | none: the demo workspace and new workspaces | `TOKEN_BUDGET` (3 million) |
| `open_source` | Open source, own key | 150 million (guard only) |
| `own_key` | As a service, own key | 150 million (guard only) |
| `consultancy` | Scan with an advice day | 45 million |
| `scan_included` | Audit-prep scan (one-off allowance) | 45 million |
| `saas_included` | Audit-ready, Audit-ready Plus (monthly allowance) | 80 million |
| `enterprise` | More documents or standards | 150 million |

The budgets with model use included are the [cost model](pricing-cost-model.md)'s full scan with the
default model profile at the plan's document size against both full packs (176 requirements) at the
default triage cap, with a margin of 19 % or more; they guard one scan, while the
[token allowance](#token-allowance) caps what an offer uses across scans; a test fails when the cost model outgrows a budget. Own-key plans pay their own
model use; their budget only guards against a runaway scan.

The estimate before any call (`estimate_tokens` in `worker/scan.py`) counts the text that claims
and triage will send, with the same candidate selection the triage step uses, at 2.2 characters per
token, plus per role what the measured scans showed: claims write up to 1.65 times what they read
(Haiku, at most 40 claims per document), summarize and compare read the claims, with selection the
select role reads every candidate in parts and triage the passages it keeps, and every call carries
its prompt. On the measured scan with the default profile (60 documents, 27 requirements, 200
passages) the estimate was 5.42 million tokens against 5.42 million used (see the cost model).

### Token allowance

Offers are capped on tokens across scans, not on the number of scans (`src/theauditflow/allowance.py`,
[cost model](pricing-cost-model.md)). The operator grants tokens; a subscription gets its month's tokens
at its first scan of a calendar month, usable that month and the two after:

```
uv run theauditflow allowance <workspace id>                                    # what is left, per grant
uv run theauditflow allowance <workspace id> --grant 75000000 --kind scan --note "invoice 2027-001"
uv run theauditflow allowance <workspace id> --monthly 40000000                 # a subscription
uv run theauditflow allowance <workspace id> --grant 25000000 --kind topup      # twelve months
uv run theauditflow allowance <workspace id> --grant 9000000 --kind refund --note "scan 1a2b failed on our side"
```

Usage is every model call not answered from the cache, taken from the grant that expires first. A
workspace without grants is not metered (trial, own key, open source): only its plan's budget per scan
applies. With grants, a scan's budget is the smaller of the plan's and what is left; a scan whose budget
was cut that way is not refused by the estimate up front but runs until the allowance is used, ends
`partial` with the rest `not_assessed: budget_exhausted`, and the next scan reuses everything already
read. With nothing left, starting a scan answers 409 `allowance_exhausted`.

### Scope, packs and deletion

`theauditflow pack`, `theauditflow scope` and `theauditflow delete-workspace` are operator commands:
see [norm packs](norm-packs.md#adding-a-pack) and [retention and deletion](data-model.md#retention-and-deletion).

## Model provider

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `fake` | `fake`, `claude_cli`, `anthropic`, `bedrock` (`bedrock` is not built yet) |
| `ANTHROPIC_API_KEY` | none | The key for `anthropic`; the worker refuses to start without it; the API and `migrate` do not need it (give it to the worker only). Never logged |
| `LLM_MODELS_FILE` | `models/profiles.yaml` | Model profiles: one model id per role. No model id appears in code |
| `LLM_MODEL_PROFILE` | the file's `default` (`economy`) | `economy`: Haiku reads, summarises, compares, selects and prepares, Sonnet judges each requirement; `quality`: Sonnet for every role, no selection. Applies to `claude_cli` and `anthropic`. An unknown profile stops the start |
| `LLM_MODEL_CLAIMS`, `_SUMMARIZE`, `_COMPARE`, `_SELECT`, `_TRIAGE`, `_PREPARE` | from the profile | Model id for one role, overriding the profile. `bedrock` takes its model ids only from these |
| `LLM_REGION` | none | Bedrock region; must be in the EU for `DATA_CLASS=customer` |
| `LLM_MODEL_NO_RETENTION` | `false` | The configured Bedrock model has no provider-side retention |

Start-up rules: `claude_cli` and `anthropic` need `DATA_CLASS=synthetic`; `anthropic` also needs `ANTHROPIC_API_KEY` in the worker (its provider refuses to start without it). `DATA_CLASS=customer`
needs `bedrock` in an EU region with a model marked as having no retention, and cannot run in
sample mode. `claude_cli` also refuses to start inside the container image. See
[the model provider page](llm-provider.md).

## Document sources

Read by `SourceSettings` in `config.py`; the API and `preflight` both use it, and `preflight` needs
nothing else. A source with none of its keys is not configured. A source with some but not all of
its keys stops the process at start. See [the connectors page](connectors.md).

| Variable | Default | Meaning |
|---|---|---|
| `NEXTCLOUD_URL` | none | Nextcloud address, `https://` (plain `http://` only for localhost, or for a cluster Service when the next setting allows it); no credentials, query or fragment |
| `NEXTCLOUD_ALLOW_CLUSTER_HTTP` | `false` | Allows plain `http://` to a Service host in the same Kubernetes cluster (`*.svc.cluster.local`, `*.svc`): traffic stays on the pod network behind NetworkPolicies. Any other http host is still refused |
| `NEXTCLOUD_USERNAME` | none | The dedicated account that receives the read-only share |
| `NEXTCLOUD_APP_PASSWORD` | none | App password made while logged in as that account; secret, never logged |
| `NEXTCLOUD_ROOT` | none | Folder inside that account's files, e.g. `Audit`; `/` for all of them |
| `DRIVE_SERVICE_ACCOUNT_FILE` | none | Path to the service-account JSON key (a mounted file, never in git) |
| `DRIVE_FOLDER_ID` | none | Id of the folder shared with the service account as Viewer |
| `FOLDER_SOURCE_ENABLED` | `false` | Turns on the local folder source |
| `FOLDER_SOURCE_PATH` | none | Directory the folder source reads; required when enabled. Several directories separated by commas become several sources (ids `folder-<name>`), in that order |
