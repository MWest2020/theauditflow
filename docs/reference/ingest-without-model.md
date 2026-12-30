---
status: current
last_reviewed: 2026-12-30
---

# Ingest without a model, then the model step

The owner (29 December 2026): ingestion without a model first; then the model step; with a cloud model,
a choice to mask (encode and decode) or not; then everything as normal. This page says what ingestion
does today, what a model would add to it, and how the two steps work in the product
(change `add-ingest-first`).

## What ingestion is today

Every step before the claims role is code. No model is called while a scan reads its sources.

| Step | Code | What it gives |
|---|---|---|
| List | `connectors/` (read-only Drive, Nextcloud, folder) | Every file with path, name, type, size, modified, author, revision |
| Fetch and hash | `worker/scan.py` `run_source` | SHA-256 of the bytes; the same bytes and extractor version reuse the stored version; the bytes are dropped after extraction (ADR 0004) |
| Extract | `extract/` (pypdf for the PDF text layer, OOXML for DOCX and XLSX, Markdown, plain text), in a child process with a time limit | Passages with anchors (page, heading path, sheet and rows), document properties |
| Unreadable and skipped | the same | `no_text_layer` (a scanned PDF), `encrypted`, `empty`, `too_large`, `parse_error`, `unsupported_type` (images) |
| Duplicates and versions | `analysis/dedup.py` | Exact copies by text hash, versions by five-word shingles (Jaccard 0.80), with their differences |
| Masking preview | `masking/` with our own recogniser instance | Counts of what would be replaced, per type, layer and document; nothing sent |
| Estimate | `estimate_tokens` | Tokens the model step will use, before any call |

On the synthetic demo set (`eval/demo/expected.yaml`): 18 files, 15 read, 1 unreadable (a scanned signed
statement, PDF without text layer), 1 skipped as an image, 1 exact copy and 1 version pair found. All of
it without a model, in CI on every change (`tests/test_scan.py`, `tests/test_ingest_and_spend.py`).

## Is there an advantage to reading with a model?

Today the model adds nothing at ingestion: it is not called there. Its first reading is the claims role,
which is analysis (what each document says, with a literal quote), and it reads the passages that code
extracted. Where a model could add something at ingestion, and what it would cost:

| Possible gain | Today, without a model | With a model at ingestion | Verdict |
|---|---|---|---|
| Scanned PDFs (OCR) | `unreadable: no_text_layer`, shown per document so the customer can supply a text version | A vision model reads the page image | Real gain for scanned records (signed statements, old procedures). But the page image goes to the model **before** masking: names, signatures and handwriting cannot be masked in an image (ADR 0014). If built, local OCR (an engine on our side) is the route, not a cloud model |
| Tables in PDFs | pypdf gives the text in reading order; cell boundaries are lost. DOCX and XLSX tables keep their rows | A model can rebuild the table | Small gain: the policies and procedures we read are mostly prose; XLSX registers already keep rows. Not measured as a cause of a missed finding in any evaluation so far |
| Layout (headers, footers, columns) | Repeated headers stay in the passage text | A model can drop page furniture | Small: duplicates do not change a quote check; the pre-filter weighs words |
| Language detection | Not done; it is not needed: the models read Dutch and English, the recogniser runs in one language per instance (`MASKING_NER_LANGUAGE`) | A model or a library names the language | No gain for the model step. A library (no model) would help only to run the recogniser in the right language for mixed folders |
| Images, diagrams, org charts | Skipped (`unsupported_type`) | A vision model describes them | Real but rare as audit evidence; same masking problem as OCR |

So the advantage of a model at ingestion is limited to documents without a text layer and to images.
Everything else that ingestion does is deterministic, repeatable, free and sends nothing out. The
measured unreadable share on the synthetic sets is one file in eighteen; on a customer folder it is
unknown until the first real ingest, and an ingest-only scan is exactly how to find out without sending
anything.

## In the product

- **Ingest only** (`POST {ws}/scans` with `{"mode": "ingest"}`, the button "Ingest only"): the sources
  are read, copies and versions found, unreadable files marked, the masking preview counted (when the
  instance can mask) and the model step estimated. No model call. The scan ends `ingested`; the overview
  keeps showing the last analysed scan.
- **The model step** (`POST {ws}/scans/{scan_id}/model`, "Start the model step"): only on the latest
  scan, only when it is `ingested`. It runs claims, landscape, contradictions, triage and preparation on
  the passages the ingest stored; the results are the same as a full scan of the same documents.
- **Masking choice**, with a cloud model (every provider but `fake`): mask first and restore in the
  results, or send the text as written. The screen proposes masking when the instance can mask. A
  workspace whose owner switched masking on always masks (an `off` choice is refused,
  `masking_required`); a choice to mask applies to that scan only and leaves the setting as it is
  ([ADR 0014](../explanation/adr/0014-personal-data-pseudonymised-before-model-calls.md), addendum).
- **Full scan** (`mode: full`, the default, "Start scan") still runs straight through and takes the same
  masking choice.
- The provider is one per deployment (`LLM_PROVIDER`); there is no local model provider yet, so "local"
  today means `fake` only ([model provider](llm-provider.md)).
