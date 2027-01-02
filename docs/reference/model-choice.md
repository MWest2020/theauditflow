---
status: current
last_reviewed: 2026-12-30
---

# Which model for which role

Every role of the scan pipeline can run on its own model (`models/profiles.yaml`, see the
[model provider page](llm-provider.md#which-model-does-what)). This page is the measurement behind the
default profile, `economy`: Claude Haiku 5.5 (`claude-haiku-5-5`) reads every document, summarises,
compares, picks the passages each requirement needs and writes the interview questions; Claude Sonnet
5.6 (`claude-sonnet-5-6`) judges each requirement. Model ids and prices from the Claude docs (models
overview and pricing pages, read 24 December 2026).

## Before: what the €60 was made of

Until 24 December every role ran on Sonnet, and triage sent up to 200 candidate passages per
requirement to Sonnet. On the real-size set (60 documents, 27 requirements, scan `9db13d85`) the
split was:

| Role | Share of input tokens | Share of cost |
|---|---|---|
| claims (reading each document) | 24 % | 46 % |
| summarize and compare | 23 % | 19 % |
| triage (judging each requirement) | 51 % | 32 % |
| prepare | 2 % | 2 % |

At 250 documents against both full packs (173 requirements then, 176 since 2 January 2027) triage grows to 82 % of the tokens: 173
calls of about 134,000 tokens each. That is the EUR 65 per scan of the earlier cost model (EUR 60 to 65
in the owner's mail). Reading the documents was the smaller part; the expensive part was Sonnet reading
hundreds of passages for every requirement.

## Mixes tried on the evaluation set

Each row is one evaluation: two independent runs on the synthetic set (eighteen files) against the
thresholds of the demo-evaluation spec, with the development route (`claude -p`). USD per run is list
price without the regional premium.

| Mix | claims | summarize | compare | select | triage | prepare | Result | 27001 within accepted (runs) | Runs agree | All 27 within accepted | USD per run |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet only (22 Dec, Sonnet 5.5) | S | S | S | - | S | S | all met | 15, 15 | 15 | 25, 25 | 1.20 |
| Haiku only | H | H | H | - | H | H | all met | 14, 14 | 15 | 22, 22 | 0.09 |
| Haiku, Sonnet triage and compare | H | H | S | - | S | H | contradiction count: 2 extra | 15, 15 | 15 | 24, 24 | 0.75 |
| Haiku, Sonnet compare only | H | H | S | - | H | H | **2 missed**: agreement 11 of 15, 5.2 or A.5.1 not conform | 12, 14 | 11 | 20, 22 | 0.19 |
| Haiku, Sonnet triage (run A) | H | H | H | - | S | H | all met | 14, 15 | 14 | 23, 24 | 0.65 |
| Haiku, Sonnet triage (run B) | H | H | H | - | S | H | contradiction count: 2 extra | 15, 14 | 14 | 24, 23 | 0.65 |
| **economy**: Haiku selects, Sonnet triage (run A) | H | H | H | H | S | H | all met | 14, 15 | 14 | 23, 25 | 0.38 |
| **economy** (run B) | H | H | H | H | S | H | contradiction count: 2 extra | 15, 15 | 15 | 23, 23 | 0.38 |

What this shows:

- **Haiku reads as well as Sonnet.** Recall of the gold quotes in the claims: 100 % in every Haiku run,
  97 % with Sonnet. Haiku writes about twice as many claims per document (it fills the 40-claim cap
  more often), which costs tokens but little money.
- **Haiku should not judge.** With Haiku on triage the two runs of one evaluation disagreed on 4 of 15
  requirements and missed the policy-based conform on 5.2 or A.5.1. The all-Haiku evaluation passed,
  but the next evaluation with Haiku on triage did not: too unstable to sell. Judging stays on Sonnet.
- **Haiku can pick the passages Sonnet judges.** With the select step Sonnet reads 24 passages instead
  of every candidate, and the triage thresholds are met with the same margin as without it (14 and 15
  of 15 within the accepted states, threshold 12; runs agree on 14 and 15 of 15, threshold 13).
- **The one threshold missed is a real finding.** "At most one contradiction that is not C1, C2 or C3"
  failed in three evaluations, each time on the same pair: the management review (N5) names R02 and
  R05 as the highest risks, while the risk register (D2) scores R01 highest (16, against 15 and 12).
  That inconsistency is in the synthetic documents; the gold set does not list it. Sonnet compare found
  it too. Adding it to the expected contradictions is a question for the owner (default: add it).
- ISO 9001 (no threshold): 8 or 9 of 12 within the accepted states with Haiku reading, 10 of 12 in the
  Sonnet-only round of 22 December.

Reports: `~/.local/state/experiments/lantri-1224c/eval/` on the operator's machine (one Markdown
report per mix, written by `theauditflow eval`).

## On the real-size set

60 documents of the real-size synthetic set, demo scope (27 requirements), development route:

| Scan | Profile | Passages | claims | summarize + compare | select | triage | prepare |
|---|---|---|---|---|---|---|---|
| `9db13d85` | Sonnet only | 40 | 427,680 in, 213,300 out | 421,352 in, 39,748 out | - | 930,242 in, 22,034 out | 39,856 in, 6,446 out |
| `cf7658cd` | Haiku, Sonnet triage | 40 | 419,328 in, 480,187 out | 480,272 in, 165,105 out | - | 930,242 in, 21,377 out | 41,140 in, 14,437 out |
| `b5e8e55d` | economy | 200 | (cached) | (cached) | 3,203,725 in, 121,595 out | 466,970 in, 20,280 out | 45,464 in, 14,193 out |

With selection, Sonnet reads 17,300 tokens per requirement at 200 candidates, against 116,500 without
it. Haiku reads the candidates in parts of about 120,000 characters, so each call stays under its price
step at 100,000 tokens (above it Haiku costs five times as much).

## The default

`economy` is the default (`models/profiles.yaml`): the cheapest mix that met the triage thresholds with
margin in both of its evaluations. `quality` (Sonnet for every role, no selection) stays available for
a second opinion. The cost per scan follows in the [cost model](pricing-cost-model.md): about EUR 12
for 250 documents against both full packs, against EUR 65 before.

Limits: one evaluation set of eighteen files with 57 candidate passages per requirement, so the select
step there picks 24 of 57; on a real corpus it picks 24 of 200. There is no gold set at real size yet,
so selection at that scale is measured for cost, not for quality. A real-size gold set is the next
check before a customer depends on it.

## Proposals, not applied (30 December 2026)

No profile changed: nothing cheaper has met the thresholds with margin. In the first cluster scans triage on
Sonnet was about 83 % of a scan's cost (USD 0.25 to 0.26 of 0.31), about half of it answer and thinking tokens.
The other roles already run on the cheapest model of the price list.

| Proposal | Why it may save | Evidence so far | Needed before a change |
|---|---|---|---|
| Haiku on triage | its tokens cost a twentieth of Sonnet's | **against**: two runs agreed on 11 of 15 and missed 5.2 or A.5.1 (table above) | not proposed again without a new model or prompt |
| Lower `effort` for Sonnet on triage | fewer thinking tokens, the dearest part | none | five batch runs per setting against the five of 30 December: planted contradictions 5 of 5, at least 23 of 27 within the accepted states, no must-not-be-conform hit |
| Haiku first, Sonnet only where Haiku is unsure or says conform | most requirements are open, not conform | none; Haiku's instability on 4 of 15 speaks against it | a design first, then the same runs |

The second is the one to try first: one setting, the same model, and batches halve what the runs cost.
