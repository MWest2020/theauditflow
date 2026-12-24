# Add own standards (bring your own standard) and the mock-company lab

## Why

The owner's mail of 24 December 2026: a customer must load their own norms, or we end up with version
differences and buying a hundred ISO editions; several runs on several mock companies, one agent writing
the documents and another scanning them as through the API, with tested prompts in Jupyter notebooks.

## What Changes

- **Own standards.** A customer uploads the norm document they hold a licence for (PDF, DOCX, XLSX,
  Markdown, text) into their workspace. Its requirement structure (number, section, title, text, whether
  documented information is asked for) is read without a model into a draft; the customer checks and
  edits it, confirms that the licence allows this use including processing by the model provider, and
  activates it. It is a pack of that workspace only (forced row-level security), in scope next to the
  starter packs, deleted with the workspace. The uploaded file is not kept.
- API `/v1/workspaces/{id}/standards` (list, import, read, save, activate, delete) and `/scope` (read, set);
  the CLI `theauditflow standard`; a Standards page in the app.
- The packs in `normpacks/` become starter packs: examples in our own words. ADR 0012 records that the
  customer's own text may live in their own workspace and reach the model during their scan.
- **Mock-company lab.** Three fictional companies with plans written by hand; a writer role with a
  versioned prompt (`notebooks/prompts/writer.md`) writes their documents and returns literal quotes; a
  scanner role uses only the HTTP API; a compare step reports accuracy and run-to-run agreement. Jupyter
  notebooks (and a Jupyter Book configuration) under `notebooks/`.

## Impact

- Code: `src/theauditflow/packs/importer.py`, `own_standards.py`, `api/app.py`, `cli.py`, `worker/main.py`,
  `scan_overview.py`, `web/src/view-standards.ts`, migration `0008_own_standard.sql`, `notebooks/lab.py`.
- Docs: own standards, the lab how-to, ADR 0012, norm packs, API, data model, site claims, pricing.
