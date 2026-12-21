---
status: draft
last_reviewed: 2026-12-22
---

# Norm packs

A norm pack lists every requirement of one standard **in our own words**: a clause number, a theme,
a short label, the question an auditor checks, and whether the standard asks for documented
information there. It holds no text of the standard. Use the tool next to your own licensed copy.

| Pack | Standard | Requirements | Documented information flagged |
|---|---|---|---|
| `normpacks/iso27001-2022/` | ISO/IEC 27001:2022 | 120: clauses 4 to 10 (27) and Annex A (93) | 24 |
| `normpacks/iso9001-2015/` | ISO 9001:2015 | 53 | 28 |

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
