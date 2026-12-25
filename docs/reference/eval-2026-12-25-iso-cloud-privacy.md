---
status: current
last_reviewed: 2026-12-25
---

# Framework evaluation 2026-12-25: ISO/IEC 27017:2026, 27018:2025 and 27701:2025 on a fictional Dutch SaaS provider

Provider `claude_cli`, model profile `economy`, 5 independent run(s) on the synthetic set `eval/frameworks/iso-cloud-privacy` (9 files). Gold answers: `eval/frameworks/iso-cloud-privacy/sample.yaml`; accepted states and thresholds: `eval/frameworks/iso-cloud-privacy/expected.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `iso27017-2026` | **passed**: every threshold met |
| `iso27018-2025` | **passed**: every threshold met |
| `iso27701-2025` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `afd5203d` | succeeded | 16 | 0 | 86243 | 12831 | 3000000 |
| 2 | `992e413c` | succeeded | 17 | 0 | 89945 | 13711 | 3000000 |
| 3 | `3b023adb` | succeeded | 16 | 0 | 86306 | 14272 | 3000000 |
| 4 | `fc7602e5` | succeeded | 16 | 0 | 86229 | 13302 | 3000000 |
| 5 | `61c349ab` | succeeded | 15 | 0 | 81692 | 13645 | 3000000 |

The calls and tokens in the table above are those of the rescans (the comparison only). The first scans of the same runs, which read everything:

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `097b771e` | succeeded | 137 | 0 | 966510 | 134565 | 3000000 |
| 2 | `1ab6cc0c` | succeeded | 138 | 0 | 980122 | 137572 | 3000000 |
| 3 | `4f400585` | succeeded | 136 | 0 | 991625 | 144939 | 3000000 |
| 4 | `bedc939b` | succeeded | 135 | 0 | 962001 | 136106 | 3000000 |
| 5 | `15e7699d` | succeeded | 132 | 0 | 948565 | 135801 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `iso27017-2026` | Proposals within the accepted states | 11 of 12 (need 10) | pass |
| `iso27017-2026` | Zero conform on the 6 must-not-be-conform requirements | 0 | pass |
| `iso27017-2026` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27017-2026` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27017-2026` | An interview question for the 3 requirements only an interview can settle | all | pass |
| `iso27017-2026` | The 2 planted contradiction(s) found | all | pass |
| `iso27017-2026` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `iso27018-2025` | Proposals within the accepted states | 11 of 12 (need 10) | pass |
| `iso27018-2025` | Zero conform on the 7 must-not-be-conform requirements | 0 | pass |
| `iso27018-2025` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27018-2025` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27018-2025` | An interview question for the 2 requirements only an interview can settle | all | pass |
| `iso27018-2025` | The 2 planted contradiction(s) found | all | pass |
| `iso27018-2025` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `iso27701-2025` | Proposals within the accepted states | 12 of 12 (need 10) | pass |
| `iso27701-2025` | Zero conform on the 8 must-not-be-conform requirements | 0 | pass |
| `iso27701-2025` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27701-2025` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27701-2025` | An interview question for the 1 requirements only an interview can settle | all | pass |
| `iso27701-2025` | The 1 planted contradiction(s) found | all | pass |
| `iso27701-2025` | The two runs agree on the state | 10 of 12 (need 10) | pass |
| `(set)` | Contradictions the gold set does not list | 0 (at most 2) | pass |
| `(set)` | Every run within the token budget | 99074 of 3000000, 103656 of 3000000, 100578 of 3000000, 99531 of 3000000, 95337 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | W3 / W5 | C-a746f8 |
| X2 | W3 / W7 | C-87830e |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|---|---|
| iso27017-2026 CLD.5.38 | conform | conform | conform | conform | conform | conform | conform |
| iso27017-2026 5.11 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27017-2026 CLD.8.35 | conform | conform | conform | conform | conform | conform | conform |
| iso27017-2026 8.9 | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27017-2026 8.16 | minor | minor, conform, major | conform | conform | conform | conform | conform |
| iso27017-2026 8.20 | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27017-2026 8.24 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27017-2026 8.6 | conform | conform | conform | conform | conform | conform | conform |
| iso27017-2026 8.13 | conform | conform | conform | conform | conform | conform | conform |
| iso27017-2026 8.15 | conform | conform, minor | conform | conform | conform | conform | conform |
| iso27017-2026 6.8 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27017-2026 5.28 | unclear_interview | unclear_interview | minor ✗ | minor ✗ | minor ✗ | minor ✗ | minor ✗ |
| iso27018-2025 A.2.1 | conform | conform | conform | conform | conform | conform | conform |
| iso27018-2025 A.3.2 | conform | conform | conform | conform | conform | conform | conform |
| iso27018-2025 A.5.1 | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2025 A.6.1 | conform | conform | conform | conform | conform | conform | conform |
| iso27018-2025 A.6.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2025 A.8.1 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27018-2025 A.10.1 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27018-2025 A.10.3 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27018-2025 A.11.3 | major | major, minor | major | major | major | major | major |
| iso27018-2025 A.11.6 | conform | conform | minor ✗ | minor ✗ | minor ✗ | minor ✗ | conform |
| iso27018-2025 A.11.13 | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2025 A.12.1 | minor | minor, conform, major | minor | minor | minor | minor | conform |
| iso27701-2025 A.1.2.2 | conform | conform | conform | minor ✗ | conform | conform | conform |
| iso27701-2025 A.1.2.3 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27701-2025 A.1.2.6 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27701-2025 A.1.3.4 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27701-2025 A.1.3.11 | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27701-2025 A.1.4.8 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27701-2025 A.1.5.2 | conform | conform | conform | conform | conform | conform | conform |
| iso27701-2025 A.2.2.2 | conform | conform | conform | conform | conform | conform | conform |
| iso27701-2025 A.2.2.5 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | major ✗ |
| iso27701-2025 A.2.2.7 | major | major, minor | major | major | major | major | major |
| iso27701-2025 A.2.4.3 | minor | minor, major | minor | minor | minor | minor | minor |
| iso27701-2025 A.2.5.9 | minor | minor, conform, major | minor | conform | conform | conform | conform |

## Rationale per requirement (run 1), for the reading check

- **iso27018-2025:A.11.3** major (W7): The back-up procedure states that restores performed at a customer's request are not recorded at all, so who restored what and why is not captured. Quarterly restore tests are reported (p4) and general event logging (p1) covers exports and administrator actions, but neither shows that restores of customer data are recorded.
- **iso27701-2025:A.2.2.7** major (W4): The documents state that a register of the processing Wolkenveld carries out as processor for customers has not yet been drawn up; the existing register covers only its own controller processing. The sub-processor list and application logs do not serve as such a record.
- **iso27017-2026:5.11** minor (W3, W7): The documents describe how data is returned (a full export during the notice period) and removed (access blocked, deletion from production, expiry from back-ups). They contradict each other on the removal period: the model processing agreement says within 30 days after the end, while the deletion procedure says within 90 days.
- **iso27017-2026:6.8** minor (W3, W5): Customers can report suspected incidents via the portal or a security mailbox, but the time for informing customers is inconsistent: the processing agreement says within 24 hours and the breach procedure says within 48 hours. Both time limits cover only personal data breaches, and no time is stated for informing customers of other security incidents.
- **iso27018-2025:A.10.1** minor (W3, W5): The provider commits to informing customers of a breach affecting their personal data, but the documents state different deadlines. The model processing agreement says at the latest 24 hours after discovery, while the data breach procedure says within 48 hours, so there is no single consistent time.
- **iso27018-2025:A.10.3** minor (W3, W7): Export during the notice period, deletion at contract end and written confirmation are documented. The deletion period is not single: the model processing agreement (p2) says all customer personal data is deleted within 30 days, while the deletion procedure (p5) allows 90 days for the production environment, after which backups still have to expire.
- **iso27701-2025:A.2.4.3** minor (W3, W7): The documents state how data is returned (customer export during the notice period) and deleted (from production, then expiring from backups kept 35 days, with confirmation). They contradict each other on the deletion period: the model processing agreement says within 30 days after the end, while the procedure allows 90 days for production alone, with backups expiring later.
- **iso27017-2026:5.28** minor (W2, W8): The documents protect log lines against change or deletion for twelve months, let a customer's administrator request an export of that customer's logs, and promise the information the customer needs for breach notification. No passage agrees how evidence about a specific incident is collected and preserved (for example beyond log retention, or for sources other than logs), or how the customer obtains that incident evidence.
- **iso27017-2026:8.24** minor (W1): Traffic (TLS) and production data (AES-256) are encrypted and customers can get a description on request, but the external backup copy is not yet encrypted (planned for Q2 2027). Each customer has its own encryption key, yet no passage says who manages the keys.
- **iso27018-2025:A.8.1** minor (W3, W6): The model processing agreement and the subprocessor list in the customer portal provide for telling customers which subprocessors are used, where, and in advance of changes. The list is not current: it was last updated on 14 March 2023, and the support software supplier, in use since January 2025, is still under 'to be added' without its details.
- **iso27018-2025:A.11.6** minor (W1, W7): User traffic is covered: TLS 1.2 or higher, with unencrypted connections refused. However, backups are copied from Amsterdam to Frankfurt, the external copy is stated as not yet encrypted (planned for Q2 2027), and no passage says whether that transfer is encrypted or runs over a private link.
- **iso27018-2025:A.12.1** minor (W3, W6, W9): Customers are told the countries (the Netherlands and Germany) through the data location policy, which the model processing agreement refers to, and through the subprocessor list with locations for hosting, back-up and mail. The list, last updated in March 2023, still lacks the service, location and agreement details of the support software supplier in use since January 2025, although the policy states that this software is hosted in the Netherlands.
- **iso27701-2025:A.1.2.3** minor (W4): The controller register records a lawful basis for V1, V2, V4 and V5, and for V4 (legitimate interest) it points to a documented balancing test in note FG-2025-04. The basis for the newsletter (V3) is still undetermined between consent and legitimate interest, so no basis or reasoning is settled for that processing.
- **iso27701-2025:A.1.3.4** minor (W4): A privacy statement covers purposes, rights, complaints and a privacy contact, and refers to the register in part B for purpose, legal ground and retention per processing. That information is incomplete: the legal ground for the newsletter is still undecided and no retention period has been set for service desk data.
- **iso27701-2025:A.1.4.8** minor (W3, W4, W7): Retention periods exist for logs, backups and most controller processing activities, but none is set for service desk data (V2), and the processor register is not yet drawn up (p4). Deletion of customer data also conflicts: the model processing agreement promises 30 days after contract end, while the procedure allows 90 days in production, plus backup expiry.
- **iso27701-2025:A.2.5.9** minor (W3, W6): The model processing agreement gives customers at least 30 days' notice of a new or replaced subprocessor, with a right to object and to terminate free of charge. However, the customer-facing subprocessor list, dated March 2023, shows a support software supplier in use since January 2025 whose service, location and agreement details are still to be completed, and no passage shows that customers were told of this addition in time.
- **iso27018-2025:A.6.2** unclear_interview (no quote): No passage describes a record of disclosures of customer personal data to third parties (what, to whom, when), or says whether any disclosure has occurred. Neighbouring passages cover handling of authority requests (p11), application logging including exports (p8, p9), sub-processors (p3-p7, p10) and the missing processor register (p12); the auditor should ask whether disclosures occur and where they are recorded.
- **iso27701-2025:A.1.2.6** unclear_interview (no quote): No passage addresses a privacy impact assessment before new or changed high-risk processing. Only neighbouring subjects appear: DPO approval and record for transfers outside the EEA (p1), an annually updated risk analysis for security measures (p2), and security and privacy assessment of sub-processors (p3).
- **iso27017-2026:8.9** unclear_interview (no quote): No passage addresses how virtual machines are built or hardened, or whether unneeded ports, services and accounts are switched off. The neighbouring passages p1 (staff access and admin accounts) and p2 (responsibility for servers and infrastructure) do not cover it; the auditor should ask whether and how virtual machines are used and configured.
- **iso27017-2026:8.20** unclear_interview (no quote): No passage addresses how virtual networks are configured or whether that configuration is kept consistent with rules for the underlying physical network. Neighbouring passages only cover responsibility for networks and physical security (p3), tenant separation (p1) and encryption in transit (p2), so the auditor should ask whether virtual networks are used and how they are aligned.
- **iso27018-2025:A.5.1** unclear_interview (no quote): No passage addresses temporary files or working copies holding personal data, their removal period, or any check on that removal. Only neighbouring subjects appear: log retention (p1), deletion at contract end (p2, p4), back-up retention (p3) and deletion by the customer in the application (p5), so the auditor should ask which temporary files and copies arise and how their clean-up is verified.
- **iso27018-2025:A.11.13** unclear_interview (no quote): No passage says whether storage space that held one customer's data is cleared before it is reassigned to another. Neighbouring passages cover tenant separation and per-customer encryption keys (p1) and deletion of customer data at contract end, from back-ups or on request (p2, p4, p5); the auditor should ask how freed storage is sanitised before reuse, including by any hosting provider.
- **iso27701-2025:A.1.3.11** unclear_interview (no quote): No passage addresses decisions made solely by automated means, informing people about them, or human review, and nothing shows whether such decisions are made at all. Neighbouring passages on data subject rights (p1, p2) cover access, correction, deletion, restriction, objection and complaints only, so the auditor should confirm whether this applies.
- **iso27701-2025:A.2.2.5** unclear_interview (no quote): No passage says that Wolkenveld, as processor, tells the customer when it believes an instruction breaks privacy law. The neighbouring passages only define what counts as the customer's instructions (p2) and cover notifying the customer of binding requests from authorities (p3); the auditor should ask whether this warning is agreed elsewhere.
- **iso27017-2026:CLD.5.38** conform (W2): A versioned, management-approved responsibility matrix assigns security tasks to Wolkenveld or the customer by area, and describes who does what where both have a role. It is shared with all customers as a contract annex and in the portal, with new versions emailed to their administrators. The differing breach notification periods (24 versus 48 hours) concern a deadline, not the division of responsibility.
- **iso27017-2026:CLD.8.35** conform (W1, W3): The policy describes separation between customers (own database schema and encryption key, tenant check on every request) and an annual external penetration test that explicitly tests this separation, last performed in May 2026 with no breach. Protection against outsiders is supported by encryption and two-factor access for administrators.
- **iso27017-2026:8.6** conform (W8): The logging and monitoring document shows continuous monitoring of compute, memory, database connections and storage, thresholds at 75% (ticket) and 90% (alert to on-call engineer), and a monthly capacity discussion with a six-month forecast, recorded in the meeting minutes. All elements asked about are covered.
- **iso27017-2026:8.13** conform (W7): The backup procedure sets nightly full backups, 35-day retention, and quarterly restore tests, with a successful test recorded on 7 October 2026. It states that customers can find in the portal what the backup covers, how often it is made and how long copies are kept.
- **iso27017-2026:8.15** conform (W8): The logging document lists the security-relevant events logged, shows that log lines are protected against change and kept for twelve months, and states that customers get an export of their own log lines on request, with a self-service audit log planned but not yet available.
- **iso27017-2026:8.16** conform (W8): Customer administrators can obtain an export of their own log lines on request, and this has been used four times in 2026; the logs cover sign-in attempts, permission changes and user management and record which customer each action concerned. A self-service audit log in the application is only planned, but the question allows obtaining the activity as well as viewing it.
- **iso27018-2025:A.2.1** conform (W2, W3): The documents show in-application functions to view, export, correct and delete data subjects' data, service desk help within 5 working days, and forwarding of requests received directly to the customer within 2 working days. The responsibility matrix confirms that the customer answers these requests with the provider's support.
- **iso27018-2025:A.3.2** conform (W3): The model processing agreement states that customers' personal data is not used for Wolkenveld's own marketing or advertising, which is stricter than allowing such use with express consent. The newsletter entry (p3), with its legal basis still undetermined, appears to be Wolkenveld's own processing of contact details rather than use of data processed for customers, though the auditor may want to confirm that no addresses come from the service.
- **iso27018-2025:A.6.1** conform (W3): The model data processing agreement (v3.0, Article 7) commits the provider to inform the customer directly when it receives a legally binding request from a government body for the customer's personal data, unless the law forbids this. No passage shows a lapse or contradiction on this point.
- **iso27701-2025:A.1.2.2** conform (W3, W4): The register gives a written purpose for each of the five controller processings (V1–V5, p6–p10), and the model processing agreement states the purpose of processing customer data as processor (p2). The register of processor activities is not yet drawn up (p5), but this does not leave that processing without a written purpose; the auditor may also check whether website visit data beyond the contact form is processed, as V4 states a purpose only for the form.
- **iso27701-2025:A.1.5.2** conform (W9): The only transfer outside the EEA shown (newsletter supplier in the US) has its ground recorded (EU-US Data Privacy Framework, checked certification, plus standard contractual clauses), and the policy requires the DPO to record the ground for any new transfer. Customer data is stated to stay in the Netherlands and Germany; the still undetermined processing basis for the newsletter in the register is a different matter from the transfer ground.
- **iso27701-2025:A.2.2.2** conform (W3): The model processing agreement is concluded with every customer before personal data is entered, and sets out instructions and purpose limits, security, sub-processors, data subject requests, breach notification, audit information and end-of-contract handling. The differing breach and deletion periods in the procedures (p22, p21 against p15, p19) do not remove this coverage and are left to the separate contradiction step.

## Gold re-graded blind (25 December 2026)

On the owner's decision the gold of this set was graded again before this run, blind, by an independent
model (Gemini through `agy`) that saw only the nine documents, the in-scope requirements of the
new-edition packs and the state definitions, and no model output, report or previous gold
([procedure](framework-evals.md#blind-re-grade-of-a-gold-set); its answer is in
`eval/frameworks/iso-cloud-privacy/regrade/`). The scope is the same twelve subjects per pack as on
24 December, renumbered to the new editions. Where the blind gold differs from the previous one (the
previous number in brackets):

| Requirement | Previous gold, accepted | Blind gold, accepted |
|---|---|---|
| iso27018-2025 A.12.1 | conform | **minor**, conform, major |
| iso27701-2025 A.1.3.4 (A.7.3.3) | conform, minor | **minor**, major |
| iso27701-2025 A.2.5.9 (B.8.5.8) | conform, minor | **minor**, conform, major |
| iso27017-2026 8.16 (CLD.12.4.5) | minor, major | minor, conform, major |
| iso27017-2026 5.11 (CLD.8.1.5), 6.8 (16.1.2); iso27018-2025 A.10.1, A.10.3; iso27701-2025 A.2.4.3 (B.8.4.2) | minor, conform | minor, major |
| iso27017-2026 CLD.8.35 (CLD.9.5.1), 8.13 (12.3.1); iso27018-2025 A.6.1; iso27701-2025 A.1.5.2 (A.7.5.1) | conform, minor | conform |
| iso27701-2025 A.1.2.6 (A.7.2.5), A.2.2.5 (B.8.2.4) | unclear_interview | unclear_interview, minor |

The other 21 are unchanged. The blind grader found the same two contradictions (X1, X2). It agrees with
the previous gold on A.11.6 (conform) and A.11.3 (major), where the model differs in both runs.

## What changed since the first run of 25 December

The first run of the day (claims-1, compare-2, triage-3, two runs) met every threshold except one:
contradiction **X2** (deletion at contract end: 30 days in the model processing agreement W3, 90 days in
the backup and deletion procedure W7) was not listed in either run. Causes and fixes:

1. **The two claims were never compared.** Contradictions are looked for per topic, and the claims step
   gave every claim one topic. The W3 claim was labelled `other` (53 of 179 claims were), and `other` was
   not compared at all; the W7 claim was `backup_retention`. Fix (claims-2): the retention topic covers
   deletion ("Backup, retention and deletion of data"), three topics were added (personal data, data
   location, patching), a claim may carry a second topic and is compared under both, and the claims left
   as `other` are compared as one more group.
2. **A quoted "not done" was turned into "ask in the interview".** For A.11.3 the model answered `major`,
   quoting "Er wordt geen vastlegging gemaakt van herstelacties op verzoek van klanten", with basis
   `absence`, as triage-3 asked for a stated absence; the absence rule (ADR 0006) then made it
   `unclear_interview`. Fix (triage-4): a passage that says something is not done is basis `quote`;
   basis `absence` means no passage addresses the subject, with no quotes. The rule itself is unchanged.
3. **The wider comparison listed more.** Fix (compare-4): a general assignment of who does something
   against a different role for one named case, and different roles for different steps, are not
   contradictions; two different values for the same thing still are; two documents conflicting on one
   topic are listed once.

The gold and the packs were not changed. Every intermediate version and why it was dropped:
[variance report](eval-2026-12-25-variance.md#intermediate-versions).

## How these runs were made

Five fresh runs (two for the demo set) on the final claims and triage prompts (claims-2, triage-4) with
an earlier comparison prompt, then the same runs scanned again with their cache salt (`theauditflow eval
--salt`) after compare-4: every unchanged request came from the stored answers and only the comparison
was asked again. A last rescan on the final code (two fixes to how duplicate listings are merged, after
an independent review) made no model call and gave the same result. Why: [variance
report](eval-2026-12-25-variance.md#intermediate-versions).

## How to run

```
LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy DATABASE_URL=<a fresh local database> \
  SAMPLE_DIR=eval/frameworks/iso-cloud-privacy FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH=eval/frameworks/iso-cloud-privacy/documents/files/share \
  DATA_MODE=scan uv run theauditflow eval --runs 5 --dump <folder> --out <report>
```
