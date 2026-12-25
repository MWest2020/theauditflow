---
status: current
last_reviewed: 2026-12-25
---

# Framework evaluation 2026-12-25: ISO/IEC 27017:2026, 27018:2025 and 27701:2025 on a fictional Dutch SaaS provider

Provider `claude_cli`, model profile `economy`, 2 independent run(s) on the synthetic set `eval/frameworks/iso-cloud-privacy` (9 files). Gold answers: `eval/frameworks/iso-cloud-privacy/sample.yaml`; accepted states and thresholds: `eval/frameworks/iso-cloud-privacy/expected.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `iso27017-2026` | **not passed** |
| `iso27018-2025` | **not passed** |
| `iso27701-2025` | **not passed** |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `d3815272` | succeeded | 129 | 0 | 932146 | 125698 | 3000000 |
| 2 | `7eb92b7c` | succeeded | 131 | 0 | 933689 | 126441 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, select: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-1, summarize summarize-1, compare compare-2, triage triage-3, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `iso27017-2026` | Proposals within the accepted states | 11 of 12 (need 10) | pass |
| `iso27017-2026` | Zero conform on the 6 must-not-be-conform requirements | 0 | pass |
| `iso27017-2026` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27017-2026` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27017-2026` | An interview question for the 3 requirements only an interview can settle | all | pass |
| `iso27017-2026` | The 2 planted contradiction(s) found | X2 | fail |
| `iso27017-2026` | The two runs agree on the state | 11 of 12 (need 10) | pass |
| `iso27018-2025` | Proposals within the accepted states | 10 of 12 (need 10) | pass |
| `iso27018-2025` | Zero conform on the 7 must-not-be-conform requirements | 0 | pass |
| `iso27018-2025` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27018-2025` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27018-2025` | An interview question for the 2 requirements only an interview can settle | all | pass |
| `iso27018-2025` | The 2 planted contradiction(s) found | X2 | fail |
| `iso27018-2025` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `iso27701-2025` | Proposals within the accepted states | 12 of 12 (need 10) | pass |
| `iso27701-2025` | Zero conform on the 8 must-not-be-conform requirements | 0 | pass |
| `iso27701-2025` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27701-2025` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27701-2025` | An interview question for the 1 requirements only an interview can settle | all | pass |
| `iso27701-2025` | The 1 planted contradiction(s) found | X2 | fail |
| `iso27701-2025` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `(set)` | Contradictions the gold set does not list | 0 (at most 2) | pass |
| `(set)` | Every run within the token budget | 1057844 of 3000000, 1060130 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | W3 / W5 | C-a746f8 |
| X2 | W3 / W7 | no |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 |
|---|---|---|---|---|
| iso27017-2026 CLD.5.38 | conform | conform | conform | conform |
| iso27017-2026 5.11 | minor | minor, major | minor | minor |
| iso27017-2026 CLD.8.35 | conform | conform | conform | conform |
| iso27017-2026 8.9 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27017-2026 8.16 | minor | minor, conform, major | conform | minor |
| iso27017-2026 8.20 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27017-2026 8.24 | minor | minor, major | minor | minor |
| iso27017-2026 8.6 | conform | conform | conform | conform |
| iso27017-2026 8.13 | conform | conform | conform | conform |
| iso27017-2026 8.15 | conform | conform, minor | conform | conform |
| iso27017-2026 6.8 | minor | minor, major | minor | minor |
| iso27017-2026 5.28 | unclear_interview | unclear_interview | minor ✗ | minor ✗ |
| iso27018-2025 A.2.1 | conform | conform | conform | conform |
| iso27018-2025 A.3.2 | conform | conform | conform | conform |
| iso27018-2025 A.5.1 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2025 A.6.1 | conform | conform | conform | conform |
| iso27018-2025 A.6.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| iso27018-2025 A.8.1 | minor | minor, major | minor | minor |
| iso27018-2025 A.10.1 | minor | minor, major | minor | minor |
| iso27018-2025 A.10.3 | minor | minor, major | minor | minor |
| iso27018-2025 A.11.3 | major | major, minor | unclear_interview ✗ | unclear_interview ✗ |
| iso27018-2025 A.11.6 | conform | conform | minor ✗ | minor ✗ |
| iso27018-2025 A.11.13 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2025 A.12.1 | minor | minor, conform, major | minor | minor |
| iso27701-2025 A.1.2.2 | conform | conform | conform | conform |
| iso27701-2025 A.1.2.3 | minor | minor, major | minor | minor |
| iso27701-2025 A.1.2.6 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| iso27701-2025 A.1.3.4 | minor | minor, major | minor | minor |
| iso27701-2025 A.1.3.11 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27701-2025 A.1.4.8 | minor | minor, major | minor | minor |
| iso27701-2025 A.1.5.2 | conform | conform | conform | conform |
| iso27701-2025 A.2.2.2 | conform | conform | conform | conform |
| iso27701-2025 A.2.2.5 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| iso27701-2025 A.2.2.7 | major | major, minor | major | major |
| iso27701-2025 A.2.4.3 | minor | minor, major | minor | minor |
| iso27701-2025 A.2.5.9 | minor | minor, conform, major | conform | conform |

## Rationale per requirement (run 1), for the reading check

- **iso27701-2025:A.2.2.7** major (W4): The register document states that no record of the processing Wolkenveld performs as processor on behalf of customers has been drawn up yet; the existing register covers only its controller activities. Application logs with a customer field and the lack of logging for customer restores do not make up such a record.
- **iso27017-2026:6.8** minor (W2, W3, W5): Customers can report suspected incidents via the portal or a security e-mail address, and the provider does inform affected customers. The stated time conflicts: the model processing agreement says within 24 hours of discovery of a personal data breach, while the breach procedure says within 48 hours. The documents also give no time limit for telling customers about incidents that are not personal data breaches.
- **iso27018-2025:A.10.1** minor (W3, W5): The documents provide for notifying affected customers of a breach of their personal data, but the stated time differs: the model processing agreement says without unreasonable delay and at most 24 hours after discovery, while the breach procedure says within 48 hours. There is therefore no single time across all documents.
- **iso27017-2026:5.11** minor (W3, W7): The documents state how data is returned (a full export during the notice period) and removed (access blocked, deletion from production, backups expiring after 35 days). They contradict each other on the removal period: the model processing agreement promises deletion of personal data within 30 days after the contract ends, while the procedure allows 90 days for production, with backups expiring later still.
- **iso27017-2026:5.28** minor (W2, W8): Logs are centrally stored, protected against change, kept twelve months, and exported to a customer's administrator on request. No document sets out how evidence is secured when an incident occurs (e.g. collecting and preserving it beyond the log retention), or agrees that the customer can obtain incident evidence; the incident procedure and responsibility matrix only cover notification and information.
- **iso27017-2026:8.24** minor (W1, W3): Traffic (TLS 1.2+) and production data and file storage (AES-256) are encrypted, but the external backup copy is not encrypted until Q2 2027, although the model processing agreement tells customers that stored customer data is encrypted. A per-customer key is mentioned, but no passage says who manages the keys; customers get an encryption description on request.
- **iso27018-2025:A.8.1** minor (W3, W6): A subprocessor list with locations is published in the customer portal, and the model processing agreement requires 30 days' notice before a new or replaced subprocessor. The list is not current: the support software supplier, in use since January 2025, is still listed only as to be added, with its service, location and agreement details missing, and the list shows a last update of 14 March 2023.
- **iso27018-2025:A.10.3** minor (W3, W7): A written way exists for export during the notice period, deletion after the contract ends and confirmation to the customer. The documents contradict each other on the period: the model processor agreement promises deletion of all personal data within 30 days, while the procedure allows 90 days for production, after which backups (kept 35 days) still have to expire.
- **iso27018-2025:A.11.6** minor (W1, W7): Traffic between users and the service must use TLS 1.2 or higher, and unencrypted connections are refused. However, the external backup copy is not yet encrypted (planned for Q2 2027) and is copied from Amsterdam to Frankfurt, and no document says whether that transfer is encrypted or avoids public networks.
- **iso27018-2025:A.12.1** minor (W3, W6, W9): The policy names the Netherlands and Germany, says these countries are stated in the processing agreement and the subprocessor list, and the list gives locations for hosting, back-up and mail. However, the customer-facing list, last updated in March 2023, still lacks the service and location details of the support software supplier in use since January 2025, although the policy says that software is hosted in the Netherlands.
- **iso27701-2025:A.1.2.3** minor (W4): The controller register records a legal ground for most processing and refers to a documented balancing note for the legitimate interest case (V4). The newsletter's (V3) ground is still undetermined, and the register of processing carried out as processor has not been drawn up.
- **iso27701-2025:A.1.3.4** minor (W4): The privacy statement gives purposes, rights, a complaint route and a contact address, and refers to the register in part B for legal ground and retention. That information is unsettled for two processing activities: the service desk has no retention period and the newsletter has no chosen legal ground.
- **iso27701-2025:A.1.4.8** minor (W3, W4, W7): Retention periods are set for most processing activities, logs and back-ups, but the service desk data (V2) has no period yet. The documents also conflict on deleting customer data after contract end: the model processor agreement says within 30 days, while the deletion procedure allows 90 days for production, with back-ups expiring later.
- **iso27701-2025:A.2.4.3** minor (W3, W7): The documents describe return by customer export during the notice period and deletion with written confirmation. They contradict each other on the deletion period: the model processing agreement promises deletion of all personal data within 30 days, while the procedure allows 90 days for production, after which copies remain in backups until they expire (kept 35 days).
- **iso27018-2025:A.6.2** unclear_interview (W3, W4): No document describes a record of disclosures of customer personal data to third parties (what, to whom, when), and none shows whether any disclosure has occurred. Only neighbouring subjects appear: handling of authority requests (p9), the sub-processor list (p2-p6), logging of data exports (p7), recording of transfers outside the EEA, which are not allowed for customer data (p1), and a processor register not yet drawn up (p10). The auditor should ask whether disclosures happen and how they are recorded.
- **iso27701-2025:A.1.2.6** unclear_interview (no quote): No passage addresses a privacy impact assessment before new or changed high-risk processing. The nearest passages cover neighbouring subjects only: DPO approval and recording for new transfers outside the EEA (p1), and security and privacy vetting of new sub-processors (p2).
- **iso27017-2026:8.9** unclear_interview (W2): No passage addresses virtual machines, hardened build configurations or disabling unneeded ports, services and accounts. Only neighbouring subjects appear: staff access and admin accounts (p1) and Wolkenveld's responsibility for servers and networks (p2), so the auditor should ask whether and how virtual machines are used and hardened.
- **iso27017-2026:8.20** unclear_interview (W2): No passage addresses how virtual networks are configured or how that configuration is kept consistent with rules for the physical network. The neighbouring passages only assign responsibility for servers, storage and networks (p3), describe tenant separation at application and database level (p1) and describe the hosting datacentre's assurance (p2).
- **iso27018-2025:A.5.1** unclear_interview (no quote): No passage addresses removal of temporary files or working copies with personal data, or any check on it; back-up retention (p3), log retention (p1) and deletion of customer data (p2, p5, p6) are neighbouring subjects only. The auditor should ask about temporary files and exports, and whether the restore-test copy in the test environment (p4) is removed within a set period and verified.
- **iso27018-2025:A.11.3** unclear_interview (W7): The back-up and deletion procedure states that restores performed at a customer's request are not recorded at all. Quarterly restore tests are recorded in a test report and admin actions are logged generically, but neither shows that restores of customer data are recorded with who, what and why.
- **iso27018-2025:A.11.13** unclear_interview (no quote): No passage says whether storage space that held one customer's data is cleared before it is assigned to another customer. The documents only cover neighbouring subjects: separation between customers (p1) and deletion of customer data at the end of the agreement (p2, p3). The auditor should ask how storage is reused and whether this is handled by the organisation or an infrastructure provider.
- **iso27701-2025:A.1.3.11** unclear_interview (no quote): No passage addresses decisions about people made solely by automated means, whether people are told of them, or whether they can ask for human review, and nothing shows whether such decisions are made at all. The data subject rights in p2 (access, correction, deletion, restriction, objection) and the handling of requests in p1 are neighbouring subjects only; the auditor should establish in interview whether this applies.
- **iso27701-2025:A.2.2.5** unclear_interview (W3): No passage says Wolkenveld will tell the customer when it believes an instruction breaks privacy law. The model processing agreement only covers neighbouring subjects: what counts as the customer's instructions (p2) and notice of authority requests for data (p7 article, passage p3), so the auditor should ask whether and where this is agreed.
- **iso27017-2026:CLD.5.38** conform (W2): A documented, approved shared responsibility matrix assigns security tasks per area to Wolkenveld or the customer and describes each role where both are involved. It is shared with all customers as a contract annex and in the customer portal, with changes emailed to their administrators, and the policy and processing agreement refer to it.
- **iso27017-2026:CLD.8.35** conform (W1): The documents describe separation between customers (own database schema and encryption key, tenant check on every request) and an annual external penetration test that explicitly tests it, last done in May 2026 with no breach. Protection against outsiders is supported by TLS, encryption of stored data and two-factor admin access.
- **iso27017-2026:8.6** conform (W8): The document shows continuous monitoring of compute, memory, database connections and storage, with thresholds at 75% (ticket) and 90% (alarm to the on-call engineer). A monthly capacity review looks six months ahead based on customer growth, and the outcome and decided expansions are recorded.
- **iso27017-2026:8.13** conform (W7): The documents show nightly full backups with 15-minute log backups and 35-day retention, and quarterly restore tests with a recorded successful test on 7 October 2026. They also state that customers find in the portal what the backup covers, how often it is made and how long copies are kept.
- **iso27017-2026:8.15** conform (W8): The documents define which security events are logged, protect the logs on a separate platform against change or deletion with restricted read access, and keep them for twelve months. Customers get, on request by their administrator, an export of their own log lines for a chosen period; a self-service audit log is stated as planned but not yet available.
- **iso27017-2026:8.16** conform (W8): The documents show that sign-in attempts, rights changes, user creation and deletion and data exports are logged per customer, and that a customer's administrator can obtain an export of those log lines for a chosen period on request, which was used four times in 2026. A self-service audit log in the application is planned but not yet available; obtaining the activity is nevertheless in place today.
- **iso27018-2025:A.2.1** conform (W2, W3): The model processing agreement and the shared responsibility matrix show that the application lets customers view, export, correct and delete data subjects' data, with service desk help where needed. The agreement also says that requests received directly from data subjects are forwarded to the customer within 2 working days.
- **iso27018-2025:A.3.2** conform (W3): The model processing agreement states that customers' personal data is not used for Wolkenveld's own marketing or advertising, an unconditional commitment that covers the question. The newsletter in the privacy statement and register (V3, legal basis still undecided) appears to concern Wolkenveld's own controller processing of contacts and interested parties, not data processed on customers' behalf, though the auditor may wish to check that separation.
- **iso27018-2025:A.6.1** conform (W3): The model data processing agreement (Article 7) commits Wolkenveld to informing the customer immediately of a legally binding request from a government body to disclose the customer's personal data, unless the law forbids it. This covers the elements of the question.
- **iso27701-2025:A.1.2.2** conform (W3, W4): The register records a purpose for each of the five controller processings (V1–V5), and the model processing agreement states the purpose of processing on customers' behalf (providing Wolkenveld HR). The processor register is not yet drawn up, and V4's purpose covers the contact form but not website visits as such, which the auditor may wish to check.
- **iso27701-2025:A.1.5.2** conform (W9): The one transfer outside the EEA that the documents identify (newsletter supplier in the US) has its ground recorded: the EU-US Data Privacy Framework, checked by the DPO, with standard contractual clauses as an additional safeguard. Customer data stays in the Netherlands and Germany, transfers of it outside the EEA are not allowed, and new transfers require the DPO to record their ground.
- **iso27701-2025:A.2.2.2** conform (W3): A model processing agreement, to be concluded with every customer before personal data is entered, sets out roles, purpose and instructions, security, sub-processors, location, audit and end-of-contract handling, plus help with data subject requests and data breaches. The breach notice and deletion periods differ from those in the internal procedures (24 vs 48 hours, 30 vs 90 days), which is for the separate contradiction check.
- **iso27701-2025:A.2.5.9** conform (W3, W6): The model processing agreement commits to informing customers at least 30 days before a subprocessor is added or replaced, with a right to object within that period and to terminate free of charge, and the subprocessor list confirms advance notice. The list, last dated March 2023, mentions a support software supplier in use since January 2025 with details still pending, but no passage states that customers were not notified of it.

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

## Why the packs did not pass

Every threshold passes for all three packs except one: contradiction **X2** (deletion at contract end:
30 days in the model processing agreement W3, 90 days in the backup and deletion procedure W7) is not
listed as a contradiction, in either run, as on 24 December. The triage step does see it: the rationale
of 5.11, A.10.3 and A.2.4.3 names the 30-against-90-day conflict in both runs. The miss is in the compare
step that lists contradictions, not in the packs or the gold, so the packs were not changed and the set
was not run again.

## How to run

```
LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy DATABASE_URL=<a fresh local database> \
  SAMPLE_DIR=eval/frameworks/iso-cloud-privacy FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH=eval/frameworks/iso-cloud-privacy/documents/files/share \
  DATA_MODE=scan uv run theauditflow eval --runs 2 --out <report>
```
