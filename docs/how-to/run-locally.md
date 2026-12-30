---
status: current
last_reviewed: 2026-12-30
---

# Run it locally

Needs Python 3.12 with [uv](https://docs.astral.sh/uv/), Node.js 20 and PostgreSQL 16 or later:
users, workspaces, decisions and the audit log live in the database, also in sample mode. A
private server in your home directory needs no root (adjust the binary path to your installation):

```
PG=/usr/lib/postgresql/16/bin; D=~/.local/share/lantri-pg
$PG/initdb -D $D/data -U lantri --auth=trust && \
  $PG/pg_ctl -D $D/data -l $D/log -o "-p 5442 -k $D -c listen_addresses=127.0.0.1" start
psql postgresql://lantri@127.0.0.1:5442/postgres -c 'create database lantri'
```

The role `initdb` makes is a superuser, and a superuser is not bound by row-level security. That is
fine for a local look; to see isolation work locally, create a role without superuser and
`BYPASSRLS`, make it the database owner and use it in `DATABASE_URL` (the tests do exactly this).

```
cd web && npm ci && npm run build && cd ..
export DATABASE_URL=postgresql://lantri@127.0.0.1:5442/lantri
uv run theauditflow migrate
DEMO_PASSWORD='choose-a-local-password' SESSION_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" \
  COOKIE_SECURE=false uv run theauditflow api --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` and sign in with the password: you are `demo`, owner of the demo
workspace. The screen opens on the overview of the sample: made-up documents of the fictional Noordwal Demo B.V. and
fixed example answers, with a banner that says so. Create a second workspace from the profile button (top right) to see
organisation switching there; members and roles of other people need OIDC (`AUTH_MODE=oidc`, see
[configuration](../reference/configuration.md)).

- `bash verify.sh` runs every check (CI runs the same script). It installs Playwright's headless Chromium
  for the browser test in `tests/test_scan_chapters.py`; that test needs the built page (`npm run build`).
- `uv run theauditflow openapi` rewrites `openapi/openapi.json`; then `npm run gen` in `web/`
  regenerates the typed client. Both are checked for drift.
- The sample answers are in `eval/demo/sample.yaml`; the document texts in
  `eval/demo/documents/text/`. Every quote in the sample must be found literally in its document,
  or the API refuses to start.

## Scan mode

Then, with the bundled synthetic set as two folder sources (Nextcloud first, as in the spec):

```
export DATABASE_URL=postgresql://lantri@127.0.0.1:5442/lantri DATA_MODE=scan \
  FOLDER_SOURCE_ENABLED=true \
  FOLDER_SOURCE_PATH="$PWD/eval/demo/documents/files/nextcloud,$PWD/eval/demo/documents/files/drive"
uv run theauditflow migrate            # tables and the demo workspace
uv run theauditflow worker &           # claims scan jobs (or: uv run theauditflow scan --run)
uv run theauditflow api ...            # as above; the dashboard has a Start scan button
```

`LLM_PROVIDER=fake` (the default) replays the hand-written answers for the model's part; everything
else (reading, extraction, quote checks, rules, storage) runs for real. For a model, see
[the model provider page](../reference/llm-provider.md): `LLM_PROVIDER=claude_cli` with
`LLM_MODEL_<ROLE>` set, on your own machine, synthetic data only.

The binary forms of the synthetic set (`eval/demo/documents/files/`) are built from the text forms
by `uv run python scripts/build_demo_set.py`; the build is byte-for-byte reproducible and a test
checks that the committed files match it.

## Evaluation

`uv run theauditflow eval --runs 2` (same environment as scan mode, with `claude_cli`) runs the
pipeline twice with independent caches, compares with the gold set and writes
`docs/reference/eval-<date>.md` with every threshold of the demo-evaluation spec.

`verify.sh` starts a throwaway PostgreSQL for the tests when `TEST_DATABASE_URL` is not set.
