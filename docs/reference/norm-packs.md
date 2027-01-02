---
status: draft
last_reviewed: 2027-01-02
---

# Norm packs

A norm pack lists every requirement of one standard or framework **in our own words**: a clause
number, a theme, a short label, the question an auditor checks, and whether the standard asks for
documented information there. It holds no text of the standard. Use the tool next to your own
licensed copy.

**How a pack is used.** Per clause or control one question in our own words, grouped per chapter or
theme. During a scan the model looks for evidence in the organisation's documents, per question, and
proposes a state with a verified quote. The text of the standard is never used: the organisation keeps
its licensed copy next to the tool, and the auditor judges against the real standard.

**The packs are the way to work with ISO and NEN standards.** A customer may not load the text of an
ISO or NEN standard instead: their licence terms forbid giving it to an AI service without a separate AI
licence, also for a purchased copy (below, and
[ADR 0015](../explanation/adr/0015-no-customer-loaded-standard-text-without-an-ai-licence.md), which
supersedes that part of [ADR 0012](../explanation/adr/0012-customer-loaded-standards.md)). What a
customer may load is their own criteria: policies, procedures, internal controls, a customer's
requirements, or a framework whose licence allows AI processing ([own standards](own-standards.md)).
Own questions per clause, in the organisation's own words, are planned
([#54](https://github.com/MWest2020/theauditflow/issues/54)).

**Internal audit.** The same holds for an internal auditor: the organisation owns a licensed copy, but
may not pass its text to an AI service either. Lantri does the preparation (per question the evidence
and the gaps in the documents); the internal auditor reads the real standard and judges.

**Any standard can be a pack.** Every directory under `normpacks/` (`NORMPACK_DIR`) with a
`pack.yaml` is loaded and linted at start; nothing in the code names a standard. ISO/IEC 27001 and
ISO 9001 were the first two packs; a sector standard, a customer's requirements or an
organisation's own framework is one more directory in the same format.

| Pack | Standard | Requirements | Documented information flagged |
|---|---|---|---|
| `normpacks/iso27001-2022/` | ISO/IEC 27001:2022 with Amendment 1:2024 (pack 1.1.0) | 123: clauses 4 to 10 (30, with 9.2 and 9.3 in their sub-clauses) and Annex A (93) | 24 |
| `normpacks/iso9001-2015/` | ISO 9001:2015 | 53 | 28 |
| `normpacks/demo-baseline-1/` | Demo baseline framework 1.0, made up for this repository | 12 | 4 |
| `normpacks/ensia-bio2/` | BIO2 1.3 government measures, a selection for ENSIA | 35 of 117 measure numbers | see the pack |
| `normpacks/ensia-digid/` | DigiD ICT security assessment norm 3.0 (Logius), as used in ENSIA 2025 | 15 of 21 norms | see the pack |
| `normpacks/ensia-suwinet/` | Suwinet guideline GeVS 2025: BIO 1.04 measures selected for Suwinet | 14 of 26 | see the pack |
| `normpacks/bio-1-04/` | BIO 1.04, a selection of government measures | 30 of 138 measure numbers | see the pack |
| `normpacks/nen7510-2024/` | NEN 7510-1:2024, a selection: 8 management clauses and 28 Annex A controls, all eight healthcare-specific ones | 36 | see the pack |
| `normpacks/iso27017-2026/` | ISO/IEC 27017:2026: the four cloud-specific controls and cloud guidance on 31 controls (ISO/IEC 27002:2022 numbering) | 35 | see the pack |
| `normpacks/iso27018-2025/` | ISO/IEC 27018:2025, Annex A (numbering partly verified, see below) | 25 | see the pack |
| `normpacks/iso27701-2025/` | ISO/IEC 27701:2025, Annex A tables A.1 (controllers, 31) and A.2 (processors, 18) | 49 | see the pack |
| `normpacks/iso27017-2015/` | previous edition: ISO/IEC 27017:2015, the seven CLD controls and cloud guidance on 27 controls | 34 | see the pack |
| `normpacks/iso27018-2019/` | previous edition: ISO/IEC 27018:2019, Annex A | 25 | see the pack |
| `normpacks/iso27701-2019/` | previous edition: ISO/IEC 27701:2019, Annex A (controllers, 31) and Annex B (processors, 18) | 49 | see the pack |
| `normpacks/soc2-tsc-2017/` | AICPA Trust Services Criteria 2017 (revised points of focus 2022), all five categories | 61 | 25 |

## Status per pack: how far each is tested

Measured on synthetic documents we wrote ourselves: per set a fictional organisation, with gold answers
written by hand before the run ([framework evaluations](framework-evals.md); ISO 9001: the
[demo evaluation](eval-2026-12-25.md); ISO/IEC 27001: the [full evaluation](eval-2027-01-02-iso27001-full.md)).
Only part of each pack is measured, except ISO/IEC 27001: all 123 requirements since 2 January 2027. A pack passes when at
least 80 % of its measured requirements are within the accepted states and every other threshold of the
pack and its set is met; the demo spec sets no threshold for ISO 9001, so the same 80 % is applied to it.

The table below is **generated**, the same one the site shows on its page about the standard packs
(`/site/normen/`, `/site/en/standards/`): `src/theauditflow/pack_status.py` reads the requirements in
the pack from `pack.yaml`, the measured requirements and the result from the current report (and checks
the count against the set's `expected.yaml`), the licensed-copy review from the pack's `reviewer` block,
and only the name, the current report and the known gaps from `eval/pack-status.yaml`. Run
`uv run python scripts/build_site.py` after a new evaluation; a test fails while the site or this page
is out of date. "Within accepted" is run 1; the packs evaluated on 25 December had five runs each, every
run meeting every threshold on its own ([variance report](eval-2026-12-25-variance.md)).

<!-- pack-status:start (generated by scripts/build_site.py from eval/pack-status.yaml; do not edit) -->
| Pack | Standard | In the pack | Measured | Within accepted | Result | Licence | Licensed copy | Known gaps |
|---|---|---|---|---|---|---|---|---|
| `iso27001-2022` | ISO/IEC 27001:2022 | 123 | 123 | 119 | [**below threshold**; not met: zero conform on the must-not-be-conform requirements; an interview question for every requirement only an interview can settle](eval-2027-01-02-iso27001-full.md) | B, verified | no | All 123 requirements measured on two fictional organisations: passed at the logistics company, not at the cloud company, where two physical controls (A.7.3 and A.7.11) were proposed covered on the strength of neighbouring measures; The expected answers are ours, reviewed once by a second AI model; no auditor has checked them |
| `iso9001-2015` | ISO 9001:2015 | 53 | 12 | 9 | [**below threshold**; not met: at least 10 within accepted](eval-2026-12-25.md) | B, verified | no | Below the 80 % threshold the other packs must meet; Amendment 1:2024 (climate change) is not in the pack yet; The 2026 edition has no pack yet |
| `nen7510-2024` | NEN 7510-1:2024 | 36 | 17 | 17 | [**passed**](eval-2026-12-25-nen7510.md) | B, verified | no | A selection: 8 management clauses and 28 Annex A controls, all eight healthcare-specific ones included |
| `soc2-tsc-2017` | SOC 2 (Trust Services Criteria 2017) | 61 | 18 | 16 | [**passed**; licence check pending, so the site does not call it tested](eval-2026-12-25-soc2.md) | pending, not verified | no | The AICPA terms on AI use and derivative works are not verified yet; until they are, the pack is not offered; Documents show how a control is designed; whether it operated over the period is for the interview |
| `bio-1-04` | BIO 1.04 | 30 | 16 | 16 | [**passed**](eval-2026-12-25-bio104.md) | B, not verified | no | A selection: 30 of the 138 government measures |
| `ensia-bio2` | ENSIA: BIO2 1.3 | 35 | 13 | 13 | [**passed**](eval-2026-12-25-ensia.md) | B, not verified | no | A selection: 35 of the 117 measures |
| `ensia-digid` | ENSIA: DigiD norm 3.0 | 15 | 6 | 6 | [**passed**](eval-2026-12-25-ensia.md) | B, not verified | no | A selection: 15 of the 21 norms; a small sample |
| `ensia-suwinet` | ENSIA: Suwinet (GeVS 2025) | 14 | 6 | 6 | [**passed**](eval-2026-12-25-ensia.md) | B, not verified | no | A selection: 14 of the 26 measures; a small sample |
| `iso27017-2026` | ISO/IEC 27017:2026 | 35 | 12 | 11 | [**passed**](eval-2026-12-25-iso-cloud-privacy.md) | B, verified | no | Which controls carry cloud guidance is our selection; the numbering is partly confirmed from public sources; Passed after the expected answers were graded again by another AI model; not yet confirmed by a person |
| `iso27018-2025` | ISO/IEC 27018:2025 | 25 | 12 | 11 | [**passed**](eval-2026-12-25-iso-cloud-privacy.md) | B, verified | no | Only Annex A; 20 of its 25 numbers are not confirmed for this edition; Passed after the expected answers were graded again by another AI model; not yet confirmed by a person |
| `iso27701-2025` | ISO/IEC 27701:2025 | 49 | 12 | 12 | [**passed**](eval-2026-12-25-iso-cloud-privacy.md) | B, verified | no | Only Annex A tables A.1 and A.2; clauses 4 to 10 and table A.3 are not in the pack; Passed after the expected answers were graded again by another AI model; not yet confirmed by a person |
| `iso27017-2015` | ISO/IEC 27017:2015 (previous edition) | 34 | 12 | 10 | [**below threshold**; not met: zero conform on the 5 must-not-be-conform requirements; the 2 planted contradiction(s) found](eval-2026-12-24-iso-cloud-privacy.md) | B, verified | no | Not evaluated again since the packs moved to the newest editions |
| `iso27018-2019` | ISO/IEC 27018:2019 (previous edition) | 25 | 12 | 9 | [**below threshold**; not met: at least 10 within accepted; the 2 planted contradiction(s) found](eval-2026-12-24-iso-cloud-privacy.md) | B, verified | no | Not evaluated again since the packs moved to the newest editions |
| `iso27701-2019` | ISO/IEC 27701:2019 (previous edition) | 49 | 12 | 11 | [**below threshold**; not met: the 1 planted contradiction(s) found](eval-2026-12-24-iso-cloud-privacy.md) | B, verified | no | Not evaluated again since the packs moved to the newest editions |
<!-- pack-status:end -->

**ISO/IEC 27001, every requirement (2 January 2027).** Two new fictional organisations, a 40-person SaaS
company (English) and a 200-person logistics company (Dutch), gold for all 123 requirements written before the
run, reviewed once by a second model, frozen with hashes; five runs each, economy profile, USD 10.49 for the ten
scans. **Not passed**: the logistics set met every threshold in 5 of 5 runs; the SaaS set proposed conform for
A.7.3 (office set-up, from entry control, alarm and clear desk) in every run and for A.7.11 (utilities, from two
availability zones) in four, where the gold says only an interview can settle them. No run proposed conform for a
gold major gap (0 of 115). Per theme, modal state equal to gold: clauses 4 to 10 52 of 60, A.5 65 of 74, A.6 16
of 16, A.7 18 of 28, A.8 61 of 68. Five gold answers look wrong after the runs and are listed as disputed in the
[report](eval-2027-01-02-iso27001-full.md); they stay in the score. Fixes to the questions and a blind re-grade:
[#57](https://github.com/MWest2020/theauditflow/issues/57). The row in the table reads the worse of the two
organisations. The questions are still not checked against a licensed copy.

How hard these were: in the ENSIA set most requirements accept two states, and DigiD and Suwinet had
six requirements each, so their pass is a small sample. In the SOC 2 set both majors came out as minor
(accepted), and agreement was exactly at the threshold. The BIO 1.04 set reuses the ENSIA documents with
its own scope of 16 measures and its own gold, written before the run; most requirements accept two
states. The NEN 7510 set is a new fictional care organisation (nine documents, 17 requirements of which
five healthcare-specific, two planted contradictions); its one miss was A.6.9 (board training), proposed
as unclear in both runs although a document says neither board had any training in 2025, and the set
used its full allowance of two contradictions the gold does not list (both are real differences in who
decides or assesses).

For the ISO cloud and privacy set the reading check of 24 December suggested some gold answers were
stricter than the documents. On the owner's decision (25 December) the packs moved to the newest
editions and the gold was **re-graded blind** by an independent model that saw no model output
([procedure](framework-evals.md#blind-re-grade-of-a-gold-set)); 15 of 36 accepted-state sets changed,
three gold states went from conform to minor. On the new gold the first run of 25 December passed every
threshold except one, for all three packs: the planted contradiction X2 (deletion within 30 days in the
processing agreement against 90 days in the procedure) was not listed, because the two claims had
different topic labels and one of them was never compared. With the comparison fixed (claims-2 and
compare-3, packs and gold unchanged) all three pass, in each of five runs
([report](eval-2026-12-25-iso-cloud-privacy.md)). The site shows the generated status table above and
never says "tested" without its scope ([claims](site-claims.md)).

## Licence and edition notes for the framework packs

- **ENSIA.** ENSIA 2025 (and the 2026 note) still uses **BIO 1.04**; BIO2 takes legal effect with the
  Cyberbeveiligingswet. `ensia-bio2` is where ENSIA is heading, `ensia-suwinet` uses the BIO 1.04
  numbers of the Suwinet table, `ensia-digid` the 21 norm numbers of the DigiD assessment (VNG
  "notitie verantwoordingsstelsel ENSIA 2025", annex 2). We use only names and numbers and write our own questions, so no text of either is reused (see the
  next point for the sources).
- **Do the ENSIA and BIO packs need VNG's permission?** No, as long as they hold only names, numbers
  and our own questions. Read on 24 December 2026:
  - [vng.nl/proclaimer](https://vng.nl/proclaimer): content may be copied, distributed and shown with
    attribution, but not used for commercial purposes without VNG's prior permission. That covers VNG's
    *text*: the ENSIA questionnaires and guidance. We copy none of it.
  - [BIO2 1.3, Staatscourant 2026, 7416](https://zoek.officielebekendmakingen.nl/stcrt-2026-7416.html):
    the ISO/NEN text in it is used with NEN's permission (that permission is not ours). The first digits
    of a measure number (5.01) are the ISO/IEC 27002 control number, the last two a BIO sequence number.
  - [bio-overheid.nl/copyright](https://www.bio-overheid.nl/copyright/): the site is under CC0, unless
    stated otherwise; a citation must not suggest that the government endorses the derived work.
  - [logius.nl/copyright](https://www.logius.nl/copyright): CC0 for the site, unless a text says
    otherwise. The DigiD norm document's own note could not be fetched; unverified.
  - Auteurswet article 15b: a work published by a public authority may be reused unless copyright is
    expressly reserved; Databankenwet article 8(2): no database right for public authorities unless
    reserved. VNG is an association, not a public authority, so neither applies to VNG's own texts.
  - Names and bare numbering are not original works (CJEU Infopaq C-5/08: "own intellectual
    creation"); short, factual use of a framework's name ("prepares for ENSIA") is descriptive use.
    A trademark search (BOIP, EUIPO) for "ENSIA" and "BIO" could not be completed automatically.
  - So: names, measure numbers and our own questions need no permission from VNG, BZK, Logius or NEN.
    Copying VNG's questionnaire or guidance wording commercially would need VNG's permission; reproducing
    the ISO/IEC 27002 control titles would need NEN's. The site may keep naming ENSIA, provided it does
    not suggest endorsement (no "approved by VNG", no logos), says we are independent, and does not call
    the packs complete or official. Not legal advice.
- **ISO/IEC 27017, 27018, 27701: the newest editions (25 December 2026).** The packs moved to
  **27017:2026**, **27018:2025** and **27701:2025**; the 2015 and 2019 packs stay as the previous
  editions, for workspaces still certified against them. Numbering from public sources only, never the
  standards' text or control titles; how far each could be checked:
  - **27017:2026: partly.** ISO's catalogue (second edition, July 2026) and
    [iso27001security.com](https://www.iso27001security.com/html/27017): clauses 5 to 8 follow
    ISO/IEC 27002:2022, four cloud-specific controls 5.38, 5.39, 8.35 and 8.36 (also in a tool vendor's
    release note, written CLD.5.38 and so on; the pack uses that form). Where the seven 2015 CLD controls
    went (5.38, 5.11, 8.35, 8.9, 5.37, 8.16, 8.20) comes from one consultancy overview only. Which
    ISO/IEC 27002:2022 controls carry cloud guidance could not be verified: the 31 in the pack are our
    selection, carried over from the 2015 pack by the public 2013-to-2022 correspondence.
  - **27018:2025: partly.** The publisher's preview of the third edition (August 2025) confirms the
    structure: clauses 5 to 8 carry guidance on all 93 ISO/IEC 27002:2022 controls, Annex A is the
    extended control set by the ISO/IEC 29100 principles, a new Annex B maps the 2019 edition. The
    preview does not list the Annex A numbers; one consultancy names five (A.2.1, A.5.1, A.10.1, A.11.8,
    A.12.1) on the same subjects as in 2019, so the pack keeps the 2019 Annex A numbering and says the
    other twenty are not confirmed for 2025.
  - **27701:2025: yes, from two public overviews.** Annex A has three tables: A.1 for controllers (31,
    A.1.2.2 to A.1.5.5), A.2 for processors (18, A.2.2.2 to A.2.5.9) and A.3 for shared security
    controls (29). The full list is from one overview (docs.modulos.ai); the counts and seven numbers,
    with four 2019-to-2025 examples, are confirmed by a second (isms.online). The pack covers A.1 and A.2;
    clauses 4 to 10 and table A.3 are left out.
- **ISO/IEC 27001:2022, pack 1.1.0 (2 January 2027).** Amendment 1:2024 adds a climate-change
  consideration to 4.1 and 4.2; both questions now ask about it, in our own words. 9.2 and 9.3 follow the
  2022 numbering: 9.2.1 (audits at planned times) and 9.2.2 (the programme), 9.3.1 (review at planned
  times), 9.3.2 (what the review looks at) and 9.3.3 (its decisions, kept as evidence); 123 requirements.
  The demo set's 9.2 and 9.3 became 9.2.2 and 9.3.3, the sub-clauses their questions and gold answers were
  about; gold states unchanged. The structure is from the public table of contents; the questions are still
  unchecked against a licensed copy (`checked_against_licensed_copy: false`, #55).
- **BIO 1.04.** Numbers checked against the public BIO v1.04zv (138 government measures, numbered after
  the ISO/IEC 27002:2017 control plus a sequence number); `bio-1-04` is a selection of 30. ENSIA 2025
  still uses BIO 1.04, so this pack is what municipalities are assessed against today; `ensia-bio2` is
  where ENSIA is heading. The same licence reasoning as for the ENSIA packs applies: numbers and our own
  questions only.
- **NEN 7510:2024.** Part 1 holds the requirements (clauses 4 to 10 as in ISO/IEC 27001:2022, Annex A
  with the 93 ISO/IEC 27002:2022 controls plus eight healthcare-specific ones), part 2 the guidance
  (amended in 2026, A1:2026; part 1 unchanged). The healthcare-specific numbers (5.38 to 5.43, 6.9, 8.35)
  come from one overview of all 101 controls; four of them are confirmed by a second source (NOREA) and
  two by a published statement of applicability. NEN text is copyrighted and sold by NEN: no text of the
  standard and no control titles, only numbers and our own questions.
- **SOC 2: licence check pending (#56).** The AICPA terms reportedly object to AI use of their content
  and forbid derivative works; not yet verified (the terms page returned 404 on 2 January 2027). Until it
  is, the site does not call the pack tested or offer it (`licence_check.group: pending`). The AICPA text
  and points of focus are copyrighted; only the 61 criterion ids (checked against a public crosswalk) are
  used. A SOC 2 type II report is about operation over a period;
  documents show design, so operating evidence is a question for the interview.

`demo-baseline-1` is not a real standard and paraphrases none: twelve questions we wrote ourselves
about policy, access, backups, incidents, people, suppliers and internal checks, so that a third pack
can be loaded and scanned end to end (`tests/test_rescan_and_scope.py`, and the measured scan in the
[model choice](model-choice.md)).

## Adding a pack

```
uv run theauditflow pack normpacks/<id>/pack.yaml     # lint one new pack before it goes live
uv run theauditflow pack                              # list every pack on disk (fails on a bad one)
uv run theauditflow scope <workspace id>              # which requirements the workspace's audit covers
uv run theauditflow scope <workspace id> --set demo-baseline-1 iso9001-2015:9.2,9.3
uv run theauditflow scope <workspace id> --demo       # back to the demo scope
```

The id is 2 to 48 lowercase letters, digits and hyphens and equals the directory name. A pack id
alone in `--set` takes every requirement of that pack; `pack:clause,clause` takes those. A scope set
this way is kept (`audit.scope_custom`); seeding the demo workspace no longer overwrites it. Packs are
read at start, so a new pack needs a restart of the API and the worker. Search terms are optional
but matter on large sets: triage sends the passages that share the most words with the label and the
search terms (`TRIAGE_MAX_PASSAGES`).

Both packs have reviewer `pending`: the wording and the documented-information flags are the pack
author's reading and have not been checked against a licensed copy. The screen and the export say
so. The flags the author was least sure of are listed at the end of this page.

## Format

```yaml
id: iso9001-2015                 # equals the directory name
version: "1.0.0"
standard: "ISO 9001:2015"
short_name: "ISO 9001"
licence: "EUPL-1.2 (our wording only; the standard itself is not included)"
reviewer: {name: "pending", checked_against_licensed_copy: false, note: "..."}
licence_check:                   # optional (#56): what the framework's own licence allows
  group: "B"                     # A full text may be used, B own words only, C permission first, pending
  verified: true                 # only once the licence terms themselves were read
  source: "https://..."          # where
  note: "..."
requirements:
  - clause: "8.4.1"
    theme: "Planning and delivering the work"    # 3-60 characters, our words
    label: "..."                                  # 3-80 characters, our words
    question: "...?"                              # 10-300 characters, a question
    documented_information_required: true
    search_terms: [leveranciersbeoordeling, ...]  # optional; Dutch keywords for candidate passages
```

The loader (`src/theauditflow/packs/loader.py`) refuses a pack with any other field, an over-long
label or question, a question that is not a question, the normative verb "shall" in a label,
question or theme, a duplicate clause, or an id that does not match its directory.

## Scope: what an audit looks at

A pack is the whole standard; an audit takes a **scope** per standard, a subset of clauses. The
screen and the export state it as "15 of 123 requirements in scope; not a full assessment". The demo
scope is in `eval/demo/sample.yaml`: 15 clauses of ISO/IEC 27001:2022 and 12 of ISO 9001:2015.

A sub-clause and its parent count as the same place in the shared structure of clauses 4 to 10: ISO/IEC
27001 9.2.2 links to ISO 9001 9.2 on the requirement screen (`same_structure` in
`src/theauditflow/sample/overview.py`). Annex A is not shared, and past 8.1 each standard fills clause 8
with its own subject, so there only the same number links.

## Why there is no standard text: a design constraint

- ISO and its national members (NEN in the Netherlands) hold the copyright in their standards and
  do not allow copying without written permission. Their licence terms also rule out AI use of a
  licensed copy, and that covers prompting, not only training (sources below). A customer's purchased
  copy does not change that: without a separate AI licence from ISO or NEN, the customer may not
  feed it to an AI model either, in this tool or any other.
- So: **no text of a standard in this repository, in a prompt, in stored data, on screen or in the
  export.** Only clause numbers, our own labels and our own questions. A paraphrase that follows the
  standard sentence by sentence can still be a derived work, so the questions say what an auditor
  checks, not what the clause says.
- Packs are written from our own knowledge and public sources. No licensed text of a standard is
  given to an AI model while a pack is written or reviewed. A person may read a licensed copy next
  to a pack to check it.
- The model sees only what `PackRequirement.for_model()` returns: clause number, our label, our
  question, the documented-information flag. A test holds that to exactly those four fields.
- The tool is a **finding aid**. The evidence is always the organisation's own source document: each
  finding shows a literal quote, the document, the anchor in it, and the hash of the extracted text,
  so anyone can open the source and check. The auditor decides; the tool proposes.

### What the licence terms say (read 2027-01-01)

| Use | ISO | NEN | In this tool |
|---|---|---|---|
| Training a model on the text | not allowed | not allowed | never done |
| Giving a licensed copy to an AI service to analyse or compare with documents | not allowed without a separate AI licence | not allowed without NEN's prior written permission | not offered: the own-criteria upload is for the organisation's own texts and frameworks whose licence allows AI processing ([own standards](own-standards.md), [ADR 0015](../explanation/adr/0015-no-customer-loaded-standard-text-without-an-ai-licence.md)) |
| Our own questions per clause number | no text of the standard, so allowed, if they do not follow the clause sentence by sentence and no licensed text went to an AI model in writing them | idem | the starter packs |

Sources:

- **ISO**, the *Licensing and use terms* printed in current ISO publications. We read them in the
  public preview of ISO 37003:2025 at
  [standards.iteh.ai](https://standards.iteh.ai/catalog/standards/iso/b9e6a781-88ca-4f06-b719-94dd1458fa8d/iso-37003-2025).
  Users may not use ISO documents "for any machine learning and/or artificial intelligence and/or
  similar purposes, including but not limited to accessing or using them a) as training data for
  large language or similar models, or b) for prompting or otherwise enabling artificial intelligence
  or similar tools to generate responses". That holds "Regardless of the Licence Type or Purpose".
  Such use needs "a specific licence agreement" by ISO or a member body, considered "on a
  case-by-case basis". ISO also "opts out" of the exception of Article 4 of Directive (EU) 2019/790.
  ISO's own licence pages say the same
  ([terms and licence agreement](https://www.iso.org/terms-conditions-licence-agreement.html),
  [OBP terms](https://www.iso.org/home/store/iso-obp-terms.html)), but iso.org does not serve them to
  automated readers, so the quotes here come from the notice.
- **NEN**,
  [Algemene verkoopvoorwaarden, versie 7, oktober 2026](https://www.nen.nl/media/PDF/Algemene_Verkoopvoorwaarden_voor_onze_Diensten_en_Producten.pdf).
  Article 6a: AI use "op of met betrekking tot (de inhoud van) Normproducten" is "niet toegestaan anders
  dan na voorafgaande specifieke schriftelijke toestemming van NEN". Article 6b counts "het
  verstrekken aan aanbieders van AI-systemen" as AI use. Article 28d(ii) bars using standards "in ...
  AI-systemen of andere geautomatiseerde toepassingen". Article 28b limits use to "eigen interne
  bedrijfsdoeleinden".
- **CEN and CENELEC**: their national members hold "the full right to sell, reproduce, translate, and
  otherwise exploit" European standards in their territory
  ([copyright](https://www.cencenelec.eu/european-standardization/ipr-and-patents/copyright/)), so
  for an EN standard bought in the Netherlands NEN's terms apply.
- **The text-and-data-mining exception** (Auteurswet article 15o, from Article 4 of
  [Directive (EU) 2019/790](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L0790))
  does not help, whether or not prompting counts as mining:
  - it does not apply where the rightholder has reserved the use "in an appropriate manner", and ISO
    and NEN have;
  - Article 7(1) makes a contract unenforceable only where it goes against Articles 3, 5 and 6.
    Article 4 is not among them, so the licence terms still bind the buyer;
  - the research exception (article 15n) covers research organisations and heritage institutions
    only.

This is our reading of the terms, not legal advice.

## ISO 9001:2026

ISO 9001:2026 was published on 16 September 2026; certificates to ISO 9001:2015 stay valid during
the transition, which ends on 30 September 2029. The demo pack targets **ISO 9001:2015**, because that
is what organisations are certified against today. A 2026 pack, and a "what changes for you" view
that maps a 2015 scope onto it, are on the roadmap (phase 4). Sources: certification bodies' notices
(LRQA, NSF, TÜV SÜD, December 2026 check).

## Flags to check against a licensed copy

ISO/IEC 27001:2022: 7.5.2 and 7.5.3 (set true), 8.1 (true; "to the extent necessary"), A.5.10, A.5.26,
A.5.31, A.8.9, A.8.27 (true), A.5.9, A.5.20, A.6.2, A.6.4, A.8.15 (false).

ISO 9001:2015: 4.4 (true; "to the extent necessary"), 7.1.5 (true; only where calibration applies),
8.2.4, 8.3.2, 8.5.1, 8.5.3 (true), 7.1.6, 8.4.3 (false).
