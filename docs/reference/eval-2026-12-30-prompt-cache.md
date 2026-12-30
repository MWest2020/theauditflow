---
status: current
last_reviewed: 2026-12-31
---

# One demo scan with the prompt cache, 30 December 2026

What does the [prompt cache](llm-provider.md#prompt-cache) save, and does the new order of the selection
request (documents first, then the requirement) cost quality? One full scan of the demo set in the dev
cluster, image `sha-42fce66`, profile `economy`, masking on, direct calls, compared with the five masked runs of
[the same day](eval-2026-12-30-masking-5plus5.md). Numbers: `eval/prompt-cache/2026-12-30-on-1.json`.
Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

## Cost

| Role | Attempts | Input tokens | Read from the cache | USD without the cache, same tokens | USD |
|---|---|---|---|---|---|
| claims | 14 | 30,811 | 66 % | 0.0130 | 0.0113 |
| summarize | 17 | 18,346 | 42 % | 0.0070 | 0.0063 |
| compare | 15 | 36,183 | 34 % | 0.0055 | 0.0044 |
| select | 27 | 205,609 | 92 % | 0.0232 | 0.0066 |
| triage | 27 | 61,057 | 57 % | 0.2550 | 0.1902 |
| prepare | 27 | 29,240 | 54 % | 0.0060 | 0.0046 |
| **scan** | **127** | **381,246** | **73 %** | **0.310** | **0.2235** |

115 of the 127 calls read from the cache. In each step the first two calls start together and both write the
entry. The five runs without a cache cost USD 0.316 on average (0.311 to 0.322), so this scan was 29 % cheaper.
Three quarters of the saving is our own prompt on Sonnet in triage; what triage still costs is mostly its answers.

## Quality

| Metric | This scan | Five masked runs |
|---|---|---|
| Planted contradictions found (of 5) | 5 | 5 in each |
| Unexpected contradictions | 0 | 0 to 1 |
| Requirements within their accepted states (of 27) | 24 | 23 to 24 |
| Conform on a must-not-be-conform requirement, not assessed | 0, 0 | 0, 0 |
| Verified quotes per requirement | 2.15 | 2.07 to 2.19 |
| Claims: recall against gold | 0.972 | 0.972 to 1.0 |
| Attempts that failed the schema check | 6 | 1 to 6 |
| Seconds | 195 | 198 to 212 |
| Scan ended | **partial** | succeeded in each |

Every threshold of the evaluation was met. Every state equals the majority of the five runs.

**The scan ended `partial`**: 1 of 22 preparation calls failed the schema check twice, so one requirement has no
proposed action. All 49 retries of the ten earlier runs passed; here 4 of 5 did. The image sent the retry's
correction without the blank line between it and our prompt. One failure does not show that this was the cause
(1 of 5 against 0 of 49, Fisher's exact test, p = 0.09), but the text should not have changed. The next image
sends it exactly as before; the first scan on it ended `succeeded`
([31 December](eval-2026-12-31-cost-250.md)).

## What this does not show

- One run gives no spread. The next evaluation gives five.
- At 250 documents the candidates are cut per requirement, so selection reads only our prompt from the cache.
  The saving there is mostly on triage and smaller as a share than here.
- The batch discount: no evaluation has run in batches yet ([what was tried](llm-provider.md#batches-for-the-evaluation-only)).
