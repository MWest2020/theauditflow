---
status: current
last_reviewed: 2026-12-24
---

# Own standard on three fictional companies, 24 December 2026

Bring your own standard, end to end: the fictional Nordkade baseline 2.1 (`eval/own-standard/`, 24
requirements on) imported through the API into a fresh workspace per run, scanned against the documents
of three fictional companies written by a separate writer role ([the lab](../how-to/own-standards-lab.md)).
Provider `claude_cli` (development route), profile `economy` (Haiku reads, Sonnet judges), two runs per
company, each in its own workspace so no cached answer is shared. Gold answers were written before the
runs and not changed after seeing them.

| Company | Requirements | Exact gold state (run 1 / run 2) | Within accepted (run 1 / run 2) | Runs agree | Contradictions found | Not expected | Tokens per run | Passed |
|---|---|---|---|---|---|---|---|---|
| [saas-40](eval-2026-12-24-own-standard-saas-40.md): Fjordline Software B.V., 40 staff, English | 24 | 21 / 21 of 24 | 23 / 23 of 24 | 24 of 24 | 2 of 2 | 0 | 599,193 / 619,528 | yes |
| [municipality](eval-2026-12-24-own-standard-municipality.md): Gemeente Ommerwold, 380 staff, Dutch | 24 | 18 / 19 of 24 | 22 / 22 of 24 | 23 of 24 | 2 of 2 | 2 | 787,296 / 791,706 | yes |
| [manufacturer](eval-2026-12-24-own-standard-manufacturer.md): Brakel Metaalbewerking B.V., 120 staff, Dutch | 24 | 17 / 18 of 24 | 22 / 22 of 24 | 23 of 24 | 0 of 1 | 0 | 698,286 / 700,807 | no: the planted contradiction was not found |

Together: 134 of 144 proposals within the accepted states (93 %), 114 of 144 exactly the gold state
(79 %), the two runs agree on 70 of 72 states (97 %), 4 of 5 planted contradictions found. Every scan
succeeded with no failed call, in about three minutes each. Writer: 25 documents, every one accepted on
the first try (all quotes literal), about 59,000 input and 53,000 output tokens on Sonnet.

## What went wrong, and why

1. **Absence of required records becomes major, where the gold left it to the interview** (saas-40 11.3,
   municipality 4.3, manufacturer 5.2). No document mentions the subject; the requirement asks for records,
   so the triage rule lets "absence" be a nonconformity. The import proposes "documented information asked
   for" from words like *record*, which most requirements of a real standard contain. Defensible as a
   reading; the customer can untick the flag in the review. Kept as a finding, not a gold change.
2. **"Stated as not done" read as unclear instead of major** (municipality 8.3: "er is geen patchbeleid";
   manufacturer 4.1: the policy is an unapproved 2019 draft). The model hedged where the prompt says a
   document stating that something is not done is major. Both runs did the same, so it is systematic. Next
   step: a triage example for own requirements, with a new prompt version and a rerun.
3. **A contradiction outside the fixed topic list is not compared** (manufacturer X1, administrator
   accounts used for daily work). Contradictions are looked for per topic, and the topic list was written
   for ISO 27001 and 9001; "privileged access" is not on it. With customers' own standards the topics should
   follow the standard's sections. Not built; a known gap.
4. **Two contradictions the plan did not plant** (municipality): the writer gave the back-up and
   continuity documents a different reporting channel than the incident procedure (team ICT against the
   servicedesk). They are real contradictions in the documents, so finding them is correct.

## Cost

About 4.2 million tokens for the six scans and 0.11 million for the writer, on the development route.
At API list prices (EU endpoint, [cost model](pricing-cost-model.md): EUR 0.33 per million in full scans)
that is about EUR 1.40 for the scans and USD 0.65 for the writer.
