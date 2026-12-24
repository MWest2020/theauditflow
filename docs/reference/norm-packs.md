---
status: draft
last_reviewed: 2026-12-24
---

# Norm packs

A norm pack lists every requirement of one standard or framework **in our own words**: a clause
number, a theme, a short label, the question an auditor checks, and whether the standard asks for
documented information there. It holds no text of the standard. Use the tool next to your own
licensed copy.

**Starter packs.** Since 24 December 2026 the main path is that a customer loads their own licensed
standard into their own workspace ([own standards](own-standards.md),
[ADR 0012](../explanation/adr/0012-customer-loaded-standards.md)). The packs below are starters:
examples in our own words for a first look, for frameworks without a licence question, and for the
evaluations. They stay without any text of a standard.

**Any standard can be a pack.** Every directory under `normpacks/` (`NORMPACK_DIR`) with a
`pack.yaml` is loaded and linted at start; nothing in the code names a standard. ISO/IEC 27001 and
ISO 9001 were the first two packs; a sector standard, a customer's requirements or an
organisation's own framework is one more directory in the same format.

| Pack | Standard | Requirements | Documented information flagged |
|---|---|---|---|
| `normpacks/iso27001-2022/` | ISO/IEC 27001:2022 | 120: clauses 4 to 10 (27) and Annex A (93) | 24 |
| `normpacks/iso9001-2015/` | ISO 9001:2015 | 53 | 28 |
| `normpacks/demo-baseline-1/` | Demo baseline framework 1.0, made up for this repository | 12 | 4 |
| `normpacks/ensia-bio2/` | BIO2 1.3 government measures, a selection for ENSIA | 35 of 117 measure numbers | see the pack |
| `normpacks/ensia-digid/` | DigiD ICT security assessment norm 3.0 (Logius), as used in ENSIA 2025 | 15 of 21 norms | see the pack |
| `normpacks/ensia-suwinet/` | Suwinet guideline GeVS 2025: BIO 1.04 measures selected for Suwinet | 14 of 26 | see the pack |
| `normpacks/iso27017-2015/` | ISO/IEC 27017:2015: the seven CLD controls and cloud guidance on 27 controls | 34 | see the pack |
| `normpacks/iso27018-2019/` | ISO/IEC 27018:2019, Annex A | 25 | see the pack |
| `normpacks/iso27701-2019/` | ISO/IEC 27701:2019, Annex A (controllers, 31) and Annex B (processors, 18) | 49 | see the pack |
| `normpacks/soc2-tsc-2017/` | AICPA Trust Services Criteria 2017 (revised points of focus 2022), all five categories | 61 | 25 |

## Tested on sample documents

A pack may be named on the site as tested only after it passed a
[framework evaluation](framework-evals.md) (the demo packs: the [demo evaluation](eval-2026-12-24.md)).
Economy profile, two independent runs each, 24 December 2026:

| Pack | Set | In scope | Within accepted (run 1) | Runs agree | Result |
|---|---|---|---|---|---|
| `ensia-bio2` | [ensia](eval-2026-12-24-ensia.md) | 13 | 13 | 13 | **passed** |
| `ensia-digid` | [ensia](eval-2026-12-24-ensia.md) | 6 | 6 | 6 | **passed** |
| `ensia-suwinet` | [ensia](eval-2026-12-24-ensia.md) | 6 | 6 | 6 | **passed** |
| `soc2-tsc-2017` | [soc2](eval-2026-12-24-soc2.md) | 18 | 16 | 15 | **passed** |
| `iso27017-2015` | [iso-cloud-privacy](eval-2026-12-24-iso-cloud-privacy.md) | 12 | 10 | 12 | not passed: conform on CLD.12.4.5 (must not be), contradiction X2 not found |
| `iso27018-2019` | [iso-cloud-privacy](eval-2026-12-24-iso-cloud-privacy.md) | 12 | 9 (need 10) | 12 | not passed: X2 not found |
| `iso27701-2019` | [iso-cloud-privacy](eval-2026-12-24-iso-cloud-privacy.md) | 12 | 11 | 12 | not passed: X2 not found |

How hard these were: in the ENSIA set most requirements accept two states, and DigiD and Suwinet had
six requirements each, so their pass is a small sample. In the SOC 2 set both majors came out as minor
(accepted), and agreement was exactly at the threshold. In the ISO set the reading check suggests that
some gold answers are stricter than the documents (A.11.6, A.12.1, A.7.2.1, CLD.12.4.5: the model
found a real gap or a real arrangement the gold answer did not count); the gold set is not changed after
seeing the model's answers. The site names the passed packs as tested on sample documents, the others
as planned ([claims](site-claims.md)).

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
- **ISO/IEC 27017, 27018, 27701.** Numbering from public overviews (BSI, certification bodies), not
  from the standards. Newer editions exist: **27017:2026** (July 2026, built on 27002:2022),
  **27018:2025** and **27701:2025** (14 October 2025, now a management system standard of its own with
  a restructured Annex A). Their control lists could not be verified from public sources, so the packs
  stay on the 2015 and 2019 numbering and say so.
- **SOC 2.** The AICPA text and points of focus are copyrighted; only the 61 criterion ids (checked
  against a public crosswalk) are used. A SOC 2 type II report is about operation over a period;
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
screen and the export state it as "15 of 120 requirements in scope; not a full assessment". The demo
scope is in `eval/demo/sample.yaml`: 15 clauses of ISO/IEC 27001:2022 and 12 of ISO 9001:2015.

## Why there is no standard text: a design constraint

- ISO and its national members (NEN in the Netherlands) hold the copyright in their standards and
  do not allow copying without written permission. ISO's licence terms also exclude using its
  content for training or evaluating AI systems and for text and data mining, and ISO opts out of the
  text-and-data-mining exception of Article 4 of Directive (EU) 2019/790. A customer's purchased copy
  does not change that: the customer may not feed it to an AI model either.
- So: **no text of a standard in this repository, in a prompt, in stored data, on screen or in the
  export.** Only clause numbers, our own labels and our own questions. A paraphrase that follows the
  standard sentence by sentence can still be a derived work, so the questions say what an auditor
  checks, not what the clause says.
- The model sees only what `PackRequirement.for_model()` returns: clause number, our label, our
  question, the documented-information flag. A test holds that to exactly those four fields.
- The tool is a **finding aid**. The evidence is always the organisation's own source document: each
  finding shows a literal quote, the document, the anchor in it, and the hash of the extracted text,
  so anyone can open the source and check. The auditor decides; the tool proposes.

Whether a licensed copy may be used privately to check the packs' wording (for example a reviewer
reading both side by side) is the owner's question to settle with the licence terms; nothing in the
repository depends on it.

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
