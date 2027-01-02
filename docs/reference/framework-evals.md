---
status: current
last_reviewed: 2027-01-02
---

# Framework evaluations

A norm pack for a new standard or framework is named on the site as tested only after it passed a
**framework evaluation**: the real pipeline (economy profile) on a small synthetic document set that
both meets and misses some of the pack's questions, compared with hand-written gold answers. The demo
set (`eval/demo/`) keeps its own thresholds from the demo-evaluation spec; a framework set is
recognised by `kind: framework` in its `expected.yaml` and evaluated by
`src/theauditflow/framework_eval.py`.

| Set | Packs in scope | Report |
|---|---|---|
| `eval/frameworks/ensia/` | `ensia-bio2`, `ensia-digid`, `ensia-suwinet` | [2026-12-25](eval-2026-12-25-ensia.md): all three passed, five runs, each on its own; before: [2026-12-24](eval-2026-12-24-ensia.md), all three passed |
| `eval/frameworks/iso-cloud-privacy/` | `iso27017-2026`, `iso27018-2025`, `iso27701-2025` (gold re-graded blind, see below) | [2026-12-25](eval-2026-12-25-iso-cloud-privacy.md): all three passed, five runs, each run meeting every threshold on its own; on the previous editions and gold: [2026-12-24](eval-2026-12-24-iso-cloud-privacy.md), none passed |
| `eval/frameworks/bio104/` | `bio-1-04` (the ENSIA set's documents, its own scope and gold) | [2026-12-25](eval-2026-12-25-bio104.md): passed, five runs, each on its own |
| `eval/frameworks/nen7510/` | `nen7510-2024` | [2026-12-25](eval-2026-12-25-nen7510.md): passed, five runs, each on its own |
| `eval/frameworks/soc2/` | `soc2-tsc-2017` | [2026-12-25](eval-2026-12-25-soc2.md): passed, five runs, each on its own; before: [2026-12-24](eval-2026-12-24-soc2.md), passed |
| `eval/frameworks/iso27001-saas/`, `eval/frameworks/iso27001-logistics/` | `iso27001-2022` 1.1.0, **all 123 requirements**, on a 40-person SaaS company (English) and a 200-person logistics company (Dutch); gold authored in `gold.yaml` and converted by `scripts/framework_gold_build.py`, frozen before the run (`eval/iso27001-full/2027-01-02/freeze.sha256`) | [2027-01-02](eval-2027-01-02-iso27001-full.md): **not passed**; logistics 5 of 5 runs on their own, SaaS 0 of 5 (A.7.3 and A.7.11 conform); 0 conform on a gold major gap; scored with `scripts/iso27001_full_score.py` |
| `notebooks/generated/<company>/` (own standard) | a workspace's own standard (Nordkade 2.1, fictional) | [2026-12-25](eval-2026-12-25-own-standard.md): all three companies passed, five runs each, every run on its own (the third's planted contradiction is a rule and its breach, found as a minor nonconformity: [ADR 0013](../explanation/adr/0013-a-rule-and-its-breach-is-a-minor-nonconformity.md)); before: [2026-12-24](eval-2026-12-24-own-standard.md) |

The latest result per pack, with a link to its report, is in the table of [norm packs](norm-packs.md).

## A set

```
eval/frameworks/<set>/
  documents/files/<folder>/<file>.md|.txt   # synthetic documents, our own sentences, fictional organisation
  sample.yaml                               # the gold answers, written by hand
  expected.yaml                             # accepted states, must-not-be-conform, contradictions, thresholds
```

`sample.yaml` uses the demo set's format, reduced to what a scan needs: `workspace`, `audit_id`, the
`documents` (`id`, `source` = folder name, `name` = file name), `landscape` (may be empty),
`contradictions` (as in the demo: `id`, `topic`, `explanation`, `requirements`, quotes `a` and `b`) and
`standards`: per pack the requirements in scope with `state`, `basis`, `rationale`, `quotes`
(`doc`, `anchor`, `text`), and for open ones `action` and `questions`. The scope of the eval is
exactly the clauses listed there. Every quote must occur literally in its file
(`tests/test_framework_sets.py`).

`expected.yaml`:

```yaml
kind: framework
name: "ENSIA: BIO2, DigiD and Suwinet on a fictional municipality"
files: {G1: gemeente/Informatiebeveiligingsbeleid 2025.md, ...}   # id -> folder/file
contradictions:
  X1: {topic: backup_retention, documents: [G1, G4], requirements: ["ensia-bio2:8.13.01"]}
requirements:
  ensia-bio2:
    "5.01.01": {accepted: [conform], evidence: [G1]}
    "8.13.01": {accepted: [minor, unclear_interview], evidence: [G4]}
must_not_be_conform:
  ensia-bio2: ["8.13.01"]
thresholds: {}     # defaults below; a set may only make them stricter
token_budget: 6000000   # optional: the budget per scan a large scope needs (TOKEN_BUDGET for a real run)
```

A set with a large scope may keep its gold in a shorter authoring file, `gold.yaml` (state, accepted states,
evidence, quotes, rationale, action and questions per clause), and generate `sample.yaml` and `expected.yaml`
from it with `scripts/framework_gold_build.py`, which stops on any quote that is not literally in its document
and prints the SHA-256 of every file of the set with `--hashes`. The full ISO/IEC 27001 sets do so.

A planted contradiction with `kind: lapse` is a rule in one document and a record in another that it
is not followed. The product does not list that as a contradiction but as a minor nonconformity
([ADR 0013](../explanation/adr/0013-a-rule-and-its-breach-is-a-minor-nonconformity.md)), so it counts
as found when there is a listing with its pair of documents, or when triage proposes `minor` for one of
its `requirements` with quotes from both of its documents.

## Thresholds, per pack

| Threshold | Default | Demo spec it follows |
|---|---|---|
| Proposals within the accepted states | at least 80 % of the pack's requirements in scope | 12 of 15 |
| Conform on a must-not-be-conform requirement | zero | zero of seven |
| Every conform proposal quotes one of its gold evidence documents | all | 5.2 and A.5.1 from D1 |
| Proposals not_assessed | at most 10 % | at most 2 of 15 |
| An interview question for each requirement only an interview can settle | all | A.5.30, A.8.15, A.8.24, A.8.28 |
| The planted contradictions that touch the pack found | all | C1 and C2 |
| The two runs agree on the state | at least 80 % | 13 of 15 |

Per set: at most two contradictions the gold set does not list, and every run within its token
budget. A pack **passes** when every threshold of the pack and of its set is met.

## How to run

One fresh local database per set (the scope comes from the set's `sample.yaml`), then:

```
uv run theauditflow migrate
LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy DATABASE_URL=<database> DATA_MODE=scan \
  SAMPLE_DIR=eval/frameworks/<set> FOLDER_SOURCE_ENABLED=1 \
  FOLDER_SOURCE_PATH=eval/frameworks/<set>/documents/files/<folder> \
  uv run theauditflow eval --runs 2 --out docs/reference/eval-<date>-<set>.md
```

The command prints PASS or FAIL per threshold and pack and writes the report. The thresholds read
run 1, and the agreement runs 1 and 2; more runs are listed in the report's table of states.

## Run-to-run variance

On the owner's question whether the results are systematic or probabilistic (25 December 2026), every
set is also run at least five times on the same inputs: `--runs 5 --dump <folder>` writes each run's
outcome as `run-<n>.json`, and `notebooks/04-variance.ipynb` (`lab.variance`) computes per pack how many
requirements keep their state in every run, the agreement with the most common state and between every
two runs, how many runs meet every threshold on their own (the agreement threshold aside, the set's
unexpected contradictions included), in how many runs each planted contradiction is found, and per
step what stays identical. `--cached` gives every run the cache salt of run 1, as a rescan of unchanged
documents does. The numbers: [variance report](eval-2026-12-25-variance.md).

## Blind re-grade of a gold set

A gold set is not changed after seeing the model's answers. When the owner decides that a gold set
should be checked anyway (25 December 2026, for `iso-cloud-privacy`, after the reading check of
24 December suggested some gold answers were stricter than the documents), it is graded again **blind**
by an independent model, and that grade becomes the gold:

- The grader (Gemini through `agy -p`, read-only, run from a folder outside the repository) gets only the
  synthetic documents, the in-scope requirements of the packs (clause, label, question,
  documented-information flag), the state definitions with the absence rule, and the output format:
  `eval/frameworks/<set>/regrade/instructions.md` and `requirements.yaml`. It sees no model output, no
  evaluation report and not the previous gold.
- Its answer is kept as it came (`regrade/blind-grade-<date>.yaml`). Every quote is checked literally
  against its document; the conversion into `sample.yaml` and `expected.yaml` is mechanical
  (`scripts/framework_regrade_to_gold.py`): accepted = the gold state, the neighbour state the grader
  named as defensible, and for a minor or major gold state the other of the two
  ([ADR 0006](../explanation/adr/0006-triage-states-and-auditor-authority.md)); must-not-be-conform =
  every requirement whose accepted states do not include conform.
- Then the set is evaluated once. The report lists where the blind gold differs from the previous one.

## Rules for the packs and sets

- **No text of a standard.** Clause numbers, the framework's public structure and our own questions,
  as for every [norm pack](norm-packs.md). The questions say what an auditor checks, not what the
  clause says.
- **Synthetic documents only**: our own sentences about a fictional organisation, in the language
  such documents are usually written in (Dutch for the municipality and the cloud provider, English for
  the SOC 2 set).
- A pack that covers only part of a framework says so in its `standard` field and in the table of
  norm packs.
