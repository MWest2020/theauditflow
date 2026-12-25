---
status: current
last_reviewed: 2026-12-25
---

# Claims on the site, and their evidence

The owner's standing rule (mail of 24 December 2026): **nothing on the site that we have not proven.**
Every claim on every page of the [product site](site.md), Dutch and English, live style and the three
style previews (they share the markup), has a row here with its evidence in the repository, or is
marked on the page itself as planned (`Gepland`, `Planned`, `Nog niet gebouwd`, `Plan`), an estimate
(`naar schatting`, `by our estimate`). Prices and offer terms are the owner's decision of 25 December
2026; the page no longer labels them as a proposal.

The claim sentences themselves are listed per row in `site-claims.yaml`; `scripts/site_claims.py`
finds every sentence on the built pages that looks like a claim (four words or more with a number or
a claim word: capabilities, numbers, durations, standards, security and privacy, what an offer
includes). `tests/test_site.py` fails when such a sentence has no entry, when an entry names a row that
is not in this table, and when an entry is no longer on any page. A new claim therefore needs a row
with evidence, or an existing row, before the site can carry it.

```
uv run python scripts/site_claims.py      # which claim sentences lack an entry
```

## Status

| Status | Meaning |
|---|---|
| proven | a test or the code shows it; the test is named |
| measured | a measurement or evaluation report in `docs/reference/` |
| estimate | computed or extrapolated from a measurement; the page says so |
| sample | about the sample (Noordwal Demo B.V., synthetic documents); the page calls it an example; the data is the gold set |
| decided | a price or offer term the owner decided (mail of 25 December 2026); not something code can show |
| planned | not built; the page labels it as planned or not built |
| owner | a statement by the owner about himself or how he works; not something code can show |
| none | not a claim: navigation, a question heading, a narrative line |

## Claims

| Id | Claim | Status | Evidence |
|---|---|---|---|
| C01 | Sources are read read-only; files are never changed, moved or deleted; code refuses every write request, also when the account could write | proven | `tests/test_connectors_allowlist.py` (`test_write_verb_is_refused_before_sending`, `test_connectors_have_no_write_operation`), `tests/test_connector_nextcloud.py::test_account_could_write_warns_and_scan_continues`, `tests/test_connector_drive.py::test_requested_scope_is_exactly_drive_readonly_and_signed` |
| C02 | No import or migration: documents stay in Nextcloud or Google Drive | proven | the connectors read in place (`src/theauditflow/connectors/`); `tests/test_scan.py::test_no_file_bytes_are_stored` |
| C03 | Every quote is checked by code word for word against the source text (after evening out spaces, quote marks and hyphenation); a quote that is not there is dropped; the model reads and proposes | proven | `src/theauditflow/analysis/quotes.py`, `tests/test_quotes.py`, `tests/test_pipeline.py::test_quote_not_in_the_passage_is_dropped`, `tests/test_scan.py::test_every_stored_quote_is_a_slice_of_its_passage` |
| C04 | Without a verified quote a requirement is never covered | proven | `src/theauditflow/analysis/pipeline.py` (`needs_quote`: conform without a verified quote becomes not assessed), `tests/test_pipeline.py::test_one_of_two_quotes_verified_keeps_the_proposal` |
| C06 | People decide: the owner decides, the auditor confirms or disputes, the proposal stays visible, everything is in the audit log | proven | `src/theauditflow/decisions.py`, `tests/test_decisions.py`, `tests/test_access.py::test_auditor_confirms_and_a_later_decision_outdates_it`, `tests/test_scan.py::test_decisions_and_events_are_append_only` |
| C07 | Code sets priority and order, not the model | proven | `src/theauditflow/analysis/priority.py`, `tests/test_priority.py` |
| C08 | A sentence addressed to an AI is not accepted as evidence when code recognises it | proven | `tests/test_pipeline.py::test_obeying_the_planted_injection_gives_no_finding`, `::test_claims_keep_only_verified_quotes_and_never_the_injection` |
| C09 | The model gets extracted text in passages with the question per requirement; not the files, not the folder structure, not credentials | proven | `tests/test_pack.py::test_only_our_own_fields_reach_a_model`, `tests/test_connector_settings.py::test_no_request_schema_carries_a_source_host_url_or_credential` |
| C10 | Kept: extracted text, quotes with location, proposals, decisions, audit log, tokens per call; never the files; the audit log holds who did what, not document content | proven | `tests/test_scan.py::test_no_file_bytes_are_stored`, `src/theauditflow/db/migrations/0001_init.sql` (`llm_call` with token counts), `src/theauditflow/decisions.py` |
| C11 | Every organisation has its own workspace; the database shows no rows of another workspace | proven | `tests/test_access.py` (`test_second_workspace_is_isolated`, `test_row_level_security_without_and_across_context`, `test_catalog_every_tenant_table_has_forced_rls_and_the_policy`) |
| C12 | Deletion on request of a whole workspace in one go (text, quotes, proposals, decisions, model answers); the audit log follows after its own retention of at least a year | proven | `tests/test_rescan_and_scope.py::test_a_workspace_is_deleted_on_request_and_only_that_one`, `tests/test_access.py::test_retention_removes_only_old_events_and_the_floor_holds`, `EVENT_RETENTION_DAYS` (default 400, floor 365) |
| C13 | Results are kept while a subscription runs, and at least two years after a one-off scan | decided | an offer term; nothing in the code deletes results ([pricing](pricing-cost-model.md)) |
| C14 | The site measures nothing: no cookies, no tracking, no scripts or forms, no requests to other parties | proven | `tests/test_site.py::test_site_has_no_scripts_forms_or_outside_requests`, `::test_site_pages_carry_the_display_name_and_set_no_cookie` |
| C15 | Claude Haiku 5.5 reads, summarises, compares and selects; Claude Sonnet 5.6 judges (the split was chosen after evaluations of two independent runs against the same thresholds; the site no longer recites that) | measured | `models/profiles.yaml`, [model choice](model-choice.md), [evaluation 2026-12-24](eval-2026-12-24.md) |
| C16 | Now the model reads only the sample documents, never client documents (during development it runs on the founder's own subscription, on synthetic documents only, a route never used for clients) | proven | [model provider](llm-provider.md), `tests/test_config.py::test_direct_providers_need_synthetic`, `tests/test_llm.py::test_claude_cli_refuses_in_image` |
| C17 | For customer documents: the same models through an EU region without provider-side retention; not built | planned | the start refuses customer data without it: `tests/test_config.py::test_customer_needs_bedrock_in_eu_without_retention` |
| C18 | Settled: no real customer documents are scanned before EU processing and no training are in a processing agreement | proven | the same start check (`DATA_CLASS=customer` needs an EU model entry without retention); `DATA_CLASS=synthetic` is the default |
| C19 | Hosting and processing in the EU, backups included, and no training on customer documents | planned | labelled "Plan, nog geen toezegging" on the page; [hosting](hosting.md) |
| C20 | Any standard or framework can be a norm pack (number, short name, the auditor's question in our own words); a pack is checked when it is loaded; several standards in one scan, a document read once | proven | `src/theauditflow/packs/loader.py`, `tests/test_pack.py`, `tests/test_rescan_and_scope.py::test_every_pack_on_disk_is_found_and_linted`, `::test_a_third_standard_is_scanned_end_to_end`, [norm packs](norm-packs.md) |
| C21 | No text of a standard in our own packs; clause numbers and our own questions | proven | `tests/test_pack.py::test_every_pack_names_a_reviewer_and_has_no_text_field`, `::test_field_for_standard_text_is_refused`, [norm packs](norm-packs.md) |
| C22 | Tested on sample documents: ISO 9001 and ISO/IEC 27001 (every requirement in the pack; 12 and 15 tested in the evaluation); the wording is not yet checked against a licensed copy; on the site these lead, with NEN 7510 (C43; the sentence naming all three is filed there) | measured | [evaluation 2026-12-25](eval-2026-12-25.md) (before: [2026-12-24](eval-2026-12-24.md)), reviewer `pending` in both packs |
| C23 | Tested on sample documents: ENSIA (`ensia-bio2`, `ensia-digid`, `ensia-suwinet`), BIO 1.04 (`bio-1-04`, 30 of 138 measures, 16 tested) and SOC 2 (`soc2-tsc-2017`, 61 criteria; 18 tested); every threshold met; a selection in our own words, not official, independent of VNG | measured | [ENSIA evaluation](eval-2026-12-25-ensia.md), [BIO 1.04 evaluation](eval-2026-12-25-bio104.md), [SOC 2 evaluation](eval-2026-12-25-soc2.md), [framework evaluations](framework-evals.md), [norm packs](norm-packs.md) (edition notes) |
| C24 | Tested on sample documents: ISO/IEC 27017:2026, 27018:2025 and 27701:2025 (`iso27017-2026`, `iso27018-2025`, `iso27701-2025`, twelve requirements each, gold re-graded blind on 25 December); every threshold met, and every one of five runs met them on its own; numbering partly verified from public sources | measured | [ISO cloud and privacy evaluation, 25 Dec](eval-2026-12-25-iso-cloud-privacy.md), [variance report](eval-2026-12-25-variance.md), [norm packs](norm-packs.md) (edition notes) |
| C25 | A finding aid, not certification; no certificate and no guarantee; the auditor decides; only an accredited body certifies | proven | the app states it next to every verdict: `openspec/changes/add-overview-and-style/specs/at-a-glance/spec.md`, `tests/test_glance.py` |
| C26 | A rescan reads only what changed (measured: 13 % of a full scan with 3 of 60 documents changed; the site no longer quotes the figure) | measured | `tests/test_rescan_and_scope.py::test_a_rescan_reads_only_the_changed_document_again`, `::test_a_rescan_without_changes_pays_for_nothing`, scans `2548344a` and `fcca9c98` in [pricing](pricing-cost-model.md) |
| C27 | An exact copy of a document is not read or counted again | proven | `tests/test_extract.py::test_exact_copy_on_the_later_source_is_the_copy` |
| C28 | Offers are capped on tokens: scan as often as you like within the allowance; when it runs out the scan stops cleanly and shows what is open; the next scan reuses what was read; monthly roll-over two months; tokens back after a failed scan; no bill afterwards | proven | `src/theauditflow/allowance.py`, `tests/test_rescan_and_scope.py` (`test_a_scan_stops_when_the_allowance_runs_out_and_starts_none_without_it`, `test_a_subscription_gets_its_month_once`, `test_usage_comes_off_the_grant_that_expires_first`); a refund is a grant of kind `refund` |
| C29 | The app shows the tokens used per scan | proven | `web/src/view-scan.ts` (usage line), `scan_status` usage |
| C30 | Tokens and durations per scan at 250 and 1,000 documents, what a rescan costs, a smaller framework costs less | estimate | [pricing and cost model](pricing-cost-model.md), `scripts/cost_model.py`; computed from measured scans of 60 documents; the page says "naar schatting" / "by our estimate" |
| C31 | Prices, allowances, validity, hours online, advice days, what an offer includes and excludes, who an offer is for; the launch offer (the first 10 customers who take a 1-year Audit-klaar Plus get a free advice day, a 1-year Audit-klaar a half day); the scan is automated software and no consultant works on it, the advice day is eight hours with an auditor or consultant | decided | the owner's mail of 25 December 2026 ("de onderstaande prijzen lijken me redelijk"), [pricing and cost model](pricing-cost-model.md), `tests/test_site.py::test_prices_are_concrete` |
| C32 | Outcome within one working day after read access; walkthrough in the same week | planned | there is no service yet; labelled `Gepland` / `Planned` |
| C33 | Today: the overview per standard on one screen, the printable report in the app, the xlsx workbook, actions per open gap with the highest priority first, questions per role, a proposed state and priority per requirement, the topics nothing is written about | proven | `web/src/view-overview.ts`, `web/src/view-report.ts`, `src/theauditflow/export/xlsx.py`, `tests/test_export.py`, `tests/test_glance.py`, `tests/test_sample.py::test_preparation` |
| C34 | A summary of at most four pages with appendices A to F and arrows from finding to evidence | planned | a design ([story redesign](../plans/story-redesign.md)); not built; the page shows it as a design and labels it `Gepland` / `Planned` |
| C35 | Source code under the EUPL-1.2, public; contains the connectors, reading and quoting, the quote check, the rules, the web app, the evaluation and the site | proven | `LICENSE`, the public repository, the tree itself |
| C36 | Running it yourself: Linux with Python 3.12 and Node.js 20 or containers, PostgreSQL 16 or later, a read-only account or a service account with a shared folder; steps in the repository | proven | `pyproject.toml` (`requires-python`), [run locally](../how-to/run-locally.md), `Dockerfile` |
| C37 | Scanning with your own model key is not built; the own-key subscription is not available | planned | [model provider](llm-provider.md) (`anthropic`, `bedrock`: to do) |
| C38 | Without a model the software runs on the fixed sample answers; everything except the model is real | proven | `src/theauditflow/llm/gold.py`, `tests/test_scan.py::test_states_priorities_actions_match_the_gold_set` |
| C39 | Sources: Nextcloud and Google Drive; a file that cannot be read is listed as unreadable, not dropped | proven | `tests/test_extract.py::test_scanned_pdf_is_unreadable_not_empty`, `tests/test_sample.py::test_counts_per_source` |
| C42 | Bring your own standard: the customer loads the standard they hold a licence for into their own workspace (PDF, DOCX, XLSX, Markdown, text); requirements are read from their numbers without a model; the customer checks and edits the list and confirms the licence before it is used; no other workspace can read it; within the workspace the owner chooses whether viewers and auditors read the full text (default: only owner and consultant), enforced by the server on every response that carries it; it is deleted with the workspace | proven | `src/theauditflow/packs/importer.py`, `src/theauditflow/own_standards.py`, `tests/test_own_standards.py` (`test_markdown_norm_document_gives_numbered_requirements_under_their_sections`, `test_docx_headings_and_a_table_both_give_requirements`, `test_xlsx_with_a_header_row_maps_its_columns`, `test_import_review_activate_scope_and_scan_end_to_end`, `test_an_own_standard_is_never_visible_from_another_workspace`, `test_own_standards_are_deleted_with_their_workspace_and_only_that_one`, `test_read_only_roles_see_number_and_title_until_the_owner_opens_the_text`, `test_overview_export_and_confirmations_hide_the_text_from_read_only_roles`), [own standards](own-standards.md) |
| C43 | Tested on sample documents: NEN 7510 (`nen7510-2024`, a selection of 36 requirements of NEN 7510-1:2024 including all eight healthcare-specific controls; 17 tested on a made-up care organisation); every threshold met; numbering mostly verified from public sources | measured | [NEN 7510 evaluation](eval-2026-12-25-nen7510.md), [norm packs](norm-packs.md) |
| C40 | Made by one person in the Netherlands; you email the founder; no help desk or agreed response time; no help when you run it yourself | owner | the owner's statements in the [site and pricing brief](../how-to/site-and-pricing-brief.md) |
| C41 | Deletion from backups, an export before deletion, and backups with a tested restore | planned | labelled `Nog niet gebouwd` / `Gepland` on the page; roadmap phase 5 |
| S01 | The sample: Noordwal Demo B.V., its files, counts, findings, contradictions, quotes and screenshots | sample | `eval/demo/sample.yaml`, `eval/demo/expected.yaml`, `tests/test_sample.py`; every quoted sentence on the site occurs in `eval/demo/documents/text/` (`tests/test_site.py::test_every_quoted_document_sentence_on_the_site_is_in_the_synthetic_set`) |
| N01 | Navigation, question headings, narrative lines | none | |

## What the audit of 24 December changed

Removed or reworded because there was no evidence:

- **"Ready: ISO/IEC 27001 and ISO 9001"** became "tested on sample documents", with what was tested (15
  and 12 requirements) and that the wording is not yet checked against a licensed copy.
- **The four-page summary with appendices A to F** is not built (the app has a printable report and the
  xlsx workbook). The page "What you get", the offers and the home page now say what exists and show
  the summary as a planned design.
- **"Measured" token table**: the 250 and 1,000 document rows are computed from measured scans of 60
  documents; the page now says "estimated".
- **Durations** (about an hour, a few hours) are marked as estimates; **"a rescan within the hour"** is
  gone (never measured); **"outcome within one working day"** is marked planned (there is no service
  yet).
- **"A rescan costs next to nothing"** became the measured 13 % (3 of 60 documents changed).
- **"Many times cheaper"** became "by our estimate more than five times cheaper".
- **"Updates and backups"** in the offers: backups with a tested restore are planned, so they are
  named as planned.
- **"The summary follows the layout of audits the founder did"**: removed (nothing to show it, and the
  summary is not built).
- **"Character by character"** became "word for word" (code evens out spaces and quote marks first).
- **"Without a quote it says not demonstrated"** became "without a verified quote a requirement is
  never covered" (it can also end as not assessed or as a question for the interview).
- **"Your documents never leave their folder"** became "the files stay in their folder" (extracted
  text does go to the model).
- **"Always with the literal sentence"** became "with the literal sentence, or the note that nothing
  was found".
- **"Your hours go to the gaps"** (no measurement) became "you start at the gaps".
- **"Storage is cheap; we throw nothing away"**: removed.
- **Audit log retention "of a year"** became "of at least a year" (default 400 days, floor 365).

Added on 25 December after the evaluations of that day: NEN 7510 (C43) and BIO 1.04 as tested on sample
documents; the site leads with ISO 9001, ISO/IEC 27001 and NEN 7510; the ISO cloud and privacy packs moved
to their newest editions and stay planned.

Added on 24 December after the framework evaluations: ENSIA and SOC 2 as tested on sample
documents (both passed every threshold), ISO/IEC 27017, 27018 and 27701 as planned (not passed).

Changed on 25 December: the owner accepted the prices, so the label "Prijsvoorstel, nog niet vastgesteld" is
gone and C13 and C31 are `decided`; the price page states the launch offer once under its head, and
says in two cards and a question that the scan is software and the advice day is eight hours with a
person.

Changed on 25 December, later: a year of Audit-klaar costs EUR 690 and of Audit-klaar Plus EUR 1,490,
ten times the monthly price (two months free; the owner on
[#17](https://github.com/MWest2020/theauditflow/issues/17): "Ja, jaarprijs mag 2 maanden eraf"), under C31;
`tests/test_site.py::test_prices_are_concrete` checks both and that the old year prices are gone.
