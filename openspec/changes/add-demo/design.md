# Design: demo

## Context

No code exists. ADRs 0001 to 0011 hold; this design says where the demo takes a shortcut and how the
later step stays open. Lessons applied from an earlier internal tool: report what was seen, read and
skipped; never let a scanned PDF count as "no evidence"; never let a cap or a failed run look
complete; close orphaned runs; one run at a time; model ids in one place.

## Goals / Non-Goals

Goal: in dev, an operator starts a scan and within minutes the screen shows the connected sources, the
landscape per topic, the planted contradictions with both quotes, 15 triaged requirements with verified
quotes and a priority, the action list and the interview questions per role; it accepts an override with
a note, and downloads an xlsx. `verify.sh` proves the same path with the fake provider.

Non-goals: customer documents, more than one workspace, self-service connection of sources.

## Shortcuts and how the later step stays open

| Area | Demo | Later (change) | Kept open by |
|---|---|---|---|
| Tenancy | One seeded workspace, no row-level security | RLS, users, roles (`add-platform-foundation`) | `workspace_id NOT NULL` on every table now; all queries go through one helper that takes a workspace id |
| Login | One shared password, session cookie; one operator-set bearer token for scripts | OIDC, scoped tokens | Auth is one dependency returning `(workspace_id, actor)`; endpoints do not know how it was established |
| Connector settings | Operator configuration (environment and mounted files) | Stored per workspace, encrypted (`add-source-onboarding`) | Connectors take a settings object; they never read the environment themselves |
| SSRF | Not exposed: no URL comes from a web form or the API | Outbound guard | All connector HTTP goes through one client factory; the guard is added there |
| Google auth | Service account, folder shared as viewer | OAuth per customer, app verification | Token source is an interface behind the Drive connector |
| Upload | None; local folder source instead | Upload with encrypted spool | Same connector contract |
| Hostile files | Size caps, XML without DTD, zip limits, timeouts | Subprocess sandbox with resource limits | Extractors are pure functions `bytes -> passages` |
| Near duplicates | Exact Jaccard over shingle sets, pairwise | MinHash when document counts grow | One function `similar_pairs(documents)` |
| Candidate passages | All passages when the corpus fits the per-call limit, else full-text search top N | Two-stage mapping | One function `candidates(requirement)`; truncation is recorded either way |
| Coverage | Counts per source and reason | Per-file report, include/exclude screen | Skip reasons are a fixed enum from the start |
| Backoff | Three retries, honours `Retry-After` | Jitter, per-source concurrency, budgets | In the client factory |
| Secrets | Kubernetes Secrets, read at start | KMS port | Nothing secret is written to the database |
| UI | One static page, TypeScript, no framework, English | Product UI, Dutch | All data comes from `GET /v1/overview` and list endpoints |
| Screen before the pipeline | `DATA_MODE=sample`: fixed, hand-written answers on the synthetic set, labelled as sample data; quotes verified, priority and actions computed by the same code | Scan results | The screen reads only `/v1`; the overview payload says `data_origin: sample` or `scan` |
| Login in dev | Shared password, or the cluster's login proxy (OIDC) passing the user's e-mail address (`AUTH_MODE=forwarded_user`), API reachable only from the proxy | OIDC in the app | Same auth dependency |
| Screen language and rationale language | English | nl and en | Strings in one catalog file |

Not shortcut: no raw file is persisted, quotes are verified by code, auditor decisions are
append-only, no standard text, model ids only in configuration, provider restrictions by data class.

## Decisions

### Layout

```
src/theauditflow/
  api/          FastAPI app, routers, auth dependency
  worker/       job loop, scan pipeline
  connectors/   base.py (contract, client factory), drive.py, nextcloud.py, folder.py
  extract/      pdf.py, docx.py, xlsx.py, text.py, anchors.py
  analysis/     dedup.py, claims.py, landscape.py, contradictions.py, triage.py, priority.py,
                preparation.py, quotes.py
  llm/          port.py, anthropic_api.py, bedrock.py, fake.py, config.py
  packs/        loader.py, lint.py
  export/       xlsx.py
  db/           helper, migrations
web/            index.html, src/*.ts, generated types
normpacks/iso27001-2022/pack.yaml, normpacks/iso9001-2015/pack.yaml
eval/demo/      documents/, expected.yaml, build scripts
deploy/base, deploy/dev
openapi/openapi.json
```

### Data model

All tables carry `workspace_id`. `workspace`, `source`, `scan`, `scan_source_count`, `document`,
`passage`, `duplicate_group`, `duplicate_member`, `claim`, `contradiction`, `pack_requirement`,
`topic_summary`, `summary_statement`, `audit`, `proposal`, `quote`, `decision`, `action`,
`action_change`, `interview_question`, `llm_call`, `job`, `session`.

- `document`: source id, source-native id, path, name, media type, size, modified, author, revision
  marker (etag or Drive version), `bytes_sha256`, `text_sha256`, status, skip reason, extractor version.
- `passage`: document id, ordinal, anchor (`{"page": 3}`, `{"heading": ["4 Toegang", "4.2 Review"],
  "paragraph": 7}`, `{"sheet": "Risico's", "rows": [2, 40]}`, `{"lines": [10, 24]}`), text, normalised text.
- `quote`: passage id, start and end offset in the passage text, verified flag is implicit: a row
  exists only for a verified quote.
- `proposal`: scan id, audit id, clause, state, reason code, rationale, basis (`quote` or `absence`),
  searched document count, truncated flag. New rows per scan; old ones stay.
- `decision`: target type (`requirement` or `contradiction`), target key, state, note, actor, time.
  Insert only.
- `summary_statement`: topic summary id, text, claim ids (at least one).
- `action`: source type (`requirement`, `contradiction`, `document`) and key, type, proposed text,
  proposed priority and reason. One per source key; a scan updates the proposal only.
- `action_change`: action id, field, value, actor, time. Insert only; the newest value is effective.
- `interview_question`: action id, role, text, prompt version.
- `llm_call`: scan id, role, provider, model id, input and output tokens, stop reason, outcome.

### Connector contract

```python
class Connector(Protocol):
    kind: str

    def check(self) -> CheckResult: ...  # reachable, roots visible, write-capable?
    def list(self) -> Iterator[Entry]: ...  # metadata only
    def fetch(self, entry: Entry) -> bytes: ...  # size-capped, in memory
```

No write method exists. `Entry`: native id, path, name, media type, size, modified, author, revision
marker. Every connector gets its HTTP client from `client_factory(allowed={(host, method), ...})`,
which raises before sending anything outside the allow-list.

- Drive: allow `GET` on the Drive API host and `POST` on the token endpoint only. `files.list` per
  folder, recursive, `files.get?alt=media` for binary files, `files.export` for Google Docs (to DOCX,
  keeps headings) and Sheets (to XLSX, keeps all sheets). Shortcuts and other Google-native types are
  skipped with a reason. Scope requested: `drive.readonly`, nothing else.
- Nextcloud: allow `PROPFIND` and `GET` on the configured host. `PROPFIND` with `Depth: 1` per folder,
  never `infinity`. Response XML is parsed with DTDs refused and a size cap. `check()` reads the
  permission property of the root and reports when the account could write; the client still cannot.
  A 401 stops the source at once (no retries: Nextcloud throttles repeated failures).
- Folder: reads a directory given in configuration; used with the bundled synthetic set when Drive
  and Nextcloud are unreachable. Off by default, so the same documents are not counted three times.

### Scan pipeline

`POST /v1/scans` enqueues one job; a second start while one is active returns 409. Steps:

1. `sync`: for each source `check`, `list`, upsert documents. Unchanged revision marker and known
   `bytes_sha256`: skip fetch.
2. `extract`: fetch into memory, hash, extract, store passages, drop the bytes. Zero extracted
   characters: status `unreadable`, reason `no_text_layer` or `empty`; never an empty document.
3. `dedup`: exact groups by `bytes_sha256` and by `text_sha256`; near groups by similarity.
4. `claims`: one call per primary document that has no claims for its `text_sha256` and prompt version.
5. `landscape`: one call per topic that has claims.
6. `contradictions`: compare claims per topic.
7. `triage`: one call per applicable requirement; code sets the priority.
8. `prepare`: one call per open requirement; actions for contradictions and documents need no call.

Each step stores results keyed by content hash and prompt version, so a retry resumes and an
unchanged document costs nothing on the next scan. A scan row is written at start and closed at the
end with state `succeeded`, `partial` or `failed`; on worker start, scans that are open without a live
job lease are closed as `failed: interrupted`.

### Job queue

Table `job`, claim with `FOR UPDATE SKIP LOCKED`, lease 60 s renewed every 15 s, three attempts with
exponential delay, progress counters per step. One worker replica. Job rows hold ids and counters only.

### Extraction and anchors

| Format | Passage | Anchor |
|---|---|---|
| PDF | page, split at blank lines when over the size limit | page number |
| DOCX (and exported Google Docs) | paragraphs under one heading, tables row by row | heading path, paragraph index |
| XLSX (and exported Google Sheets) | row block per sheet, cells joined with tabs, cached values for formulas | sheet name, row range |
| MD | section | heading path, line range |
| TXT | paragraph block | line range |

Passage size limit: 6 000 characters; a passage is never split inside a paragraph or row. Extraction
is deterministic for given bytes and extractor version. Libraries must be pure Python and under a
licence compatible with EUPL-1.2 distribution; the choice is checked in task 3.1.

### Quote verification

Normalisation `N`: Unicode NFKC; remove soft hyphens and zero-width characters; typographic quotes
and dashes to ASCII; join a word hyphenated across a line break; collapse whitespace runs to one
space; trim. No case folding. `N` keeps a map from normalised offsets to original offsets.

The model returns `(passage_id, quote_text)`. Code computes `N(quote_text)` and searches it in
`N(passage.text)` of exactly that passage. Accepted when found, 20 to 600 characters long, and the
passage was in the request. The stored quote is the original slice of the passage, not the model's
string. Otherwise the quote is dropped and counted.

Consequences for a proposal: see `specs/triage/spec.md`. The check proves the words are in the
document. It does not prove they support the conclusion; the auditor and the evaluation set cover that.

### Claims and contradictions

Claims call, per document: return up to 40 claims, each `{topic, statement, passage_id, quote_text}`.
`topic` comes from a list in configuration (about 25 management-system topics such as access review,
backup retention, incident reporting, password rules) or `other`. `statement` is one sentence in the
model's words, shown as a label; the quote is the evidence. A claim whose quote fails verification is
discarded.

Comparison call, per topic with claims from at least two documents: input is the claims with ids;
output is pairs `{claim_a, claim_b, explanation}`. Code accepts a pair only when both ids were in the
request, the claims come from different documents, and the documents are not in the same duplicate
group. Pairs inside one duplicate group are version differences and are shown there.

Rejected: comparing all document pairs directly (quadratic in tokens); embeddings (a second index to
keep in step; not needed at this size). Known limit: a contradiction is found only if both claims
were extracted and got the same topic. The evaluation set measures this.

### Landscape

The claims step already labels what each document says, so the landscape needs no clustering of its
own: a document belongs to the topics of its verified claims. One call per topic turns the claims into
one to five statements, each `{text, claim_ids}`. Code drops a statement without a claim id from the
request. A summary therefore rests on quotes that were verified before it was written. It can still
word them badly; the quotes are one click away and the evaluation reads the statements.

Rejected: clustering with embeddings (topics without names, a second index); letting the model
summarise whole documents (nothing to check it against).

### Priority

Set by code from facts, never by the model, so that it can be explained and does not vary per run:

| Priority | When |
|---|---|
| high | `major`; or `minor` with an open contradiction |
| medium | `minor`; `conform` or `unclear_interview` with an open contradiction; `unclear_interview` where the pack requires documented information; an open contradiction linked to no requirement; `not_assessed` |
| low | other `unclear_interview`; an unreadable document |
| none | `conform` without an open contradiction; `not_applicable` |

The reason is the row that applied, in words. The auditor can change it per action.

### Audit preparation

Actions are derived by code: which items need one, and of which type. `major` and `minor` with basis
`quote` give `change_document`; with basis `absence`, and `not_assessed`, give `find_evidence`;
`unclear_interview` gives `interview`. For each open requirement one call proposes the action text (at
most 300 characters) and zero to three questions `{role, text}`, from our question, the state, the
rationale and the verified quotes. Roles come from configuration: management, security officer, HR, IT,
process owner, supplier manager. Contradictions and unreadable documents use standard texts.

Rejected: letting the triage call return the action as well. It is cheaper, but the action would then
belong to a state the auditor may have overruled.

### Triage

One call per requirement: clause number, our question, whether documented information is required,
candidate passages with ids and document names. Output schema: `state` in `conform | minor | major |
unclear_interview`, `rationale` (at most 600 characters), `quotes` (0 to 3). The model cannot return
`not_applicable` or `not_assessed`. Code then applies the rules in `specs/triage/spec.md`.

Document text is wrapped as data, with an instruction that text inside is never an instruction. That
is a mitigation, not a control. The controls are in code: a closed output schema, passage ids limited
to those sent, quote verification, no tools, no model output used as an instruction anywhere.

### LLM provider port

```python
class LlmProvider(Protocol):
    def complete(self, req: LlmRequest) -> LlmResponse: ...


# LlmRequest: role, system, messages, json_schema, max_output_tokens
# LlmResponse: parsed, input_tokens, output_tokens, stop_reason, model_id
```

Configuration: `LLM_PROVIDER` (`claude_cli` | `anthropic` | `bedrock` | `fake`), model id per role (`claims`,
`summarize`, `compare`, `triage`, `prepare`), `LLM_REGION` for Bedrock, `DATA_CLASS` (`synthetic` | `customer`).
Start-up rules: `claude_cli` and `anthropic` require `DATA_CLASS=synthetic`; `DATA_CLASS=customer` requires `bedrock`
with an EU region and a model entry marked as having no provider-side retention. No model id appears
in code; a test fails on a model-id-shaped string literal outside configuration examples.

`claude_cli` is the first real provider, because it needs no key. The worker runs on the operator's
machine, outside the container, under the operator's own login:

```
claude -p --model <id> --tools "" --setting-sources "" --strict-mcp-config \
  --no-session-persistence --system-prompt <prompt> --output-format json --json-schema <schema>
```

Document text goes in on standard input; the answer is `structured_output`, the tokens are in `usage`.
Tried once on 2026-12-21 with one passage: schema-valid output and a literal quote. The provider's terms
allow a subscription for the operator's own ordinary use, not for serving other people. So the operator
runs and evaluates with it; scans that others can start use an API key or Bedrock. Another vendor's
model is one more implementation of the port, and must pass the same evaluation thresholds.

No batch interface is used (not available on the EU endpoint). Calls run with a small concurrency
limit. A response cut off by the output limit, or that fails the schema, is retried once, then counted
as failed.

The fake provider answers from a scripted file keyed by role and a hash of the request, and has
scripted misbehaviour for tests: a quote that is not in the passage, an unknown passage id, a state
outside the schema, a truncated response, and a response that obeys the planted injection.

### Token budget and usage

Each scan has a token budget from the workspace's plan (operator-set; `TOKEN_BUDGET` for the
`trial` plan, `PLAN_TOKEN_BUDGETS` and a per-workspace budget override it; see
`docs/reference/configuration.md`). Before the LLM steps the worker estimates the tokens of every
role from character counts and the candidate passages triage will send; over budget: the scan stops as `failed: over_budget` before any call.
During the scan every call is recorded in `llm_call`. Budget reached mid-scan: remaining requirements
become `not_assessed: budget_exhausted` and the scan ends `partial`. The scan record shows calls,
tokens, failures and model ids. No prices are stored or shown in the demo.

### API

```
POST   /v1/session                         shared login
DELETE /v1/session
GET    /v1/overview                        landscape, triage and preparation, one payload
GET    /v1/sources                         kind, root label, check result, counts
POST   /v1/scans                           202, job id; 409 when one is active
GET    /v1/scans/{id}                      state, step, progress, counts, usage
GET    /v1/documents                       filter by source, status, group
GET    /v1/documents/{id}                  metadata and passages
GET    /v1/duplicate-groups
GET    /v1/landscape                       topics, documents, statements with claims and quotes
GET    /v1/contradictions
POST   /v1/contradictions/{id}/decisions
GET    /v1/audits/{id}/requirements        proposal, decisions, effective state, quotes
POST   /v1/audits/{id}/requirements/{clause}/decisions
GET    /v1/audits/{id}/actions             filter by priority, type, role, status
POST   /v1/audits/{id}/actions/{id}/changes
GET    /v1/audits/{id}/interview-questions grouped by role
GET    /v1/audits/{id}/export.xlsx
GET    /healthz  /readyz  /openapi.json
```

OpenAPI 3.1 generated by FastAPI; a committed copy is compared in `verify.sh`. Errors are
`application/problem+json` with a stable `code`.

### Deployment

One image; entrypoints `api`, `worker`, `migrate`; non-root, read-only root filesystem. `deploy/base`:
two Deployments (one replica each), migrate as init container of the api, Service, NetworkPolicy
(default deny; egress to PostgreSQL, the Drive API, the Nextcloud host, the LLM endpoint).
`deploy/dev`: overlay for the home cluster with the tunnel the cluster already uses. Credentials are
Secrets created out of band. Everything except `/healthz`, the login page and static assets requires
the session or the bearer token.

## Risks / Trade-offs

- Three parts instead of one make the demo larger. Order of work limits the risk: landscape, triage and
  preparation each end in something that can be shown, in that order.
- Triage and contradiction quality is unproven. The evaluation set with thresholds is part of this
  change; a demo that misses its planted answers is not done.
- A shared login gives no record of who decided what. Decisions store the actor `demo`. Acceptable
  only while one person demonstrates.
- The service-account key and the Nextcloud app password are long-lived credentials in the cluster.
  Both reach synthetic data only and are read-only on the far side.
- The dev instance is reached through a third party's edge. Synthetic data only.
- Without row-level security a query that forgets the workspace would cross tenants. There is one tenant.
- 15 requirements say little about quality on the full standard.

## Migration Plan

Greenfield. `add-platform-foundation` adds users and policies to tables that already have
`workspace_id`; no data moves.

## Open Questions

- Language of the synthetic documents: specified here as Dutch, because the first users' documents
  are Dutch and the pipeline must be shown to work on them. The repository rule is English; the set is
  test data, not repository prose. (Owner.)
- Which provider key is available first. The path is identical; only configuration differs.
