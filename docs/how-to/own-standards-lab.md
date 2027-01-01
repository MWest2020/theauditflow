---
status: current
last_reviewed: 2026-12-25
---

# Run the mock-company lab (own standards on three fictional companies)

Three notebooks under `notebooks/` test [own standards](../reference/own-standards.md) end to end with
two independent roles; a fourth measures how much results vary between runs, for these companies and
for the framework sets. Everything is synthetic: the companies, their documents, and the standard (the
fictional Nordkade baseline in `eval/own-standard/`, written as a realistic norm document).

| Role | What it gets | What it does | Where |
|---|---|---|---|
| Plan (by hand) | nothing | per company: profile, documents, per requirement the gold state and the facts that make it so, planted contradictions | `notebooks/companies/<id>.yaml` |
| Writer (a model) | profile, one document's brief, its facts, the subjects nobody may mention | writes the document and returns a literal quote per fact; quotes are checked, a failing document is written again | prompt `notebooks/prompts/writer.md` (versioned), `lab.write_company` |
| Scanner (the product) | the documents as a folder source, the norm document | over HTTP only: new workspace, upload, activate, scope, scan, overview; a fresh workspace per run | `lab.scan_run` |
| Compare | gold answers, the runs | framework-evaluation checks, exact and accepted states, agreement between runs | `lab.compare` |

The writer never sees the norm text or the scanner's prompts; the scanner never sees the plan.

The companies: `saas-40` (Fjordline Software B.V., 40 staff, English documents), `municipality`
(Gemeente Ommerwold, 380 staff, Dutch), `manufacturer` (Brakel Metaalbewerking B.V., 120 staff, Dutch).
Each plan covers all 24 requirements of the baseline with every state (conform, minor, major, left to the
interview) and one or two planted contradictions.

## Run it

Needs: this repository with `uv`, PostgreSQL 16 where you may create databases, and `claude` signed in
with your own login (synthetic data only, the development route).

```
uv sync --group lab
export LAB_DATABASE_URL=postgresql://<you>@127.0.0.1:5432/postgres
cd notebooks && uv run --group lab jupyter lab
```

On the agent host the lab server is the private PostgreSQL on port 5442 (see [run it
locally](run-locally.md)); its role `agent` (may create databases, no superuser) and password are in
`~/.config/lantri/lab.env` (mode 0600), so there:

```
set -a; . ~/.config/lantri/lab.env; set +a
cd notebooks && uv run --group lab jupyter lab
```

Open and run in order:

1. `01-generate.ipynb`: writes `generated/<company>/` (documents, `gold.yaml`, `writer-log.json`).
   About 25 model calls.
2. `02-scan-via-api.ipynb`: per company a `lab_<company>` database, the API and one worker on this
   machine, five runs; each run saved as `runs/<company>/run-<n>.json`.
3. `03-compare.ipynb`: the reports `docs/reference/eval-<date>-own-standard-<company>.md` and one summary
   table (the evaluation's agreement check uses runs 1 and 2).
4. `04-variance.ipynb`: run-to-run variance of the framework sets and of the three companies, from the
   runs kept in `eval/variance/<date>/` (no model call), or new runs with `RUN_NEW = True`; the numbers of
   25 December are in [the variance report](../reference/eval-2026-12-25-variance.md).

As a book: `uv run --group lab jupyter-book build notebooks/` (the notebooks are not executed by the
build; run them first).

## Upload the documents yourself

1. Take the documents of one company from `notebooks/generated/<company>/documents/<folder>/` (or run
   notebook 1 first).
2. Put them in the folder or Nextcloud share your instance reads as a source. For a local instance:
   `FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH=<that folder>`, then `uv run theauditflow api` and
   `uv run theauditflow worker` (with `LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy` for a real
   model; on the cluster the provider is the fake one, which only replays the demo's gold answers).
3. Sign in, profile menu, **Standards**, **Load your own criteria**: choose
   `eval/own-standard/nordkade-baseline-2.1.md`.
4. Check the list: 24 requirements on, 1, 2 and 3 (scope, references, terms) off. Tick the licence box,
   **Activate**.
5. Back on **Standards**: tick *In the audit scope* for the Nordkade standard only, **Save the scope**.
6. Start a scan on the overview. When it is done, save `GET /v1/workspaces/<id>/overview` and
   `GET /v1/workspaces/<id>/scans/latest` as `runs/<company>/run-<n>.json` with the keys `overview`,
   `status`, `standard` (the standard's id) and `label`; notebook 3 compares them.

A second run must be in a new workspace (profile menu, **New organisation**), or the first run's cached
answers come back and the runs agree by construction.

## Checked on every change

`tests/test_lab.py`: every plan covers the whole standard with every state and evidence for every
conform; the writer prompt carries its version and rules; quotes must occur literally; a misquoting
writer is asked again and then refused; write, two scans through the API (fake writer, fake provider)
and compare; the notebooks are valid, call only `lab`, and are committed without outputs.
