---
status: current
last_reviewed: 2026-12-24
---

# Framework evaluation 2026-12-24: ISO/IEC 27017, 27018 and 27701 on a fictional Dutch SaaS provider

Provider `claude_cli`, model profile `economy`, 2 independent run(s) on the synthetic set `eval/frameworks/iso-cloud-privacy` (9 files). Gold answers: `eval/frameworks/iso-cloud-privacy/sample.yaml`; accepted states and thresholds: `eval/frameworks/iso-cloud-privacy/expected.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `iso27017-2015` | **not passed** |
| `iso27018-2019` | **not passed** |
| `iso27701-2019` | **not passed** |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `2a4b064f` | succeeded | 130 | 0 | 905776 | 114659 | 3000000 |
| 2 | `377a09ab` | succeeded | 129 | 0 | 899261 | 116278 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, select: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-1, summarize summarize-1, compare compare-2, triage triage-3, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `iso27017-2015` | Proposals within the accepted states | 10 of 12 (need 10) | pass |
| `iso27017-2015` | Zero conform on the 5 must-not-be-conform requirements | CLD.12.4.5 | fail |
| `iso27017-2015` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27017-2015` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27017-2015` | An interview question for the 3 requirements only an interview can settle | all | pass |
| `iso27017-2015` | The 2 planted contradiction(s) found | X2 | fail |
| `iso27017-2015` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `iso27018-2019` | Proposals within the accepted states | 9 of 12 (need 10) | fail |
| `iso27018-2019` | Zero conform on the 5 must-not-be-conform requirements | 0 | pass |
| `iso27018-2019` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27018-2019` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27018-2019` | An interview question for the 2 requirements only an interview can settle | all | pass |
| `iso27018-2019` | The 2 planted contradiction(s) found | X2 | fail |
| `iso27018-2019` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `iso27701-2019` | Proposals within the accepted states | 11 of 12 (need 10) | pass |
| `iso27701-2019` | Zero conform on the 6 must-not-be-conform requirements | 0 | pass |
| `iso27701-2019` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `iso27701-2019` | Proposals not_assessed | 0 (at most 1) | pass |
| `iso27701-2019` | An interview question for the 3 requirements only an interview can settle | all | pass |
| `iso27701-2019` | The 1 planted contradiction(s) found | X2 | fail |
| `iso27701-2019` | The two runs agree on the state | 12 of 12 (need 10) | pass |
| `(set)` | Contradictions the gold set does not list | 0 (at most 2) | pass |
| `(set)` | Every run within the token budget | 1020435 of 3000000, 1015539 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | W3 / W5 | C-a746f8 |
| X2 | W3 / W7 | no |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 |
|---|---|---|---|---|
| iso27017-2015 CLD.6.3.1 | conform | conform | conform | conform |
| iso27017-2015 CLD.8.1.5 | minor | minor, conform | minor | minor |
| iso27017-2015 CLD.9.5.1 | conform | conform, minor | conform | conform |
| iso27017-2015 CLD.9.5.2 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27017-2015 CLD.12.4.5 | minor | minor, major | conform ✗ | conform ✗ |
| iso27017-2015 CLD.13.1.4 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27017-2015 10.1.1 | minor | minor, major | minor | minor |
| iso27017-2015 12.1.3 | conform | conform | conform | conform |
| iso27017-2015 12.3.1 | conform | conform, minor | conform | conform |
| iso27017-2015 12.4.1 | conform | conform, minor | conform | conform |
| iso27017-2015 16.1.2 | minor | minor, conform | minor | minor |
| iso27017-2015 16.1.7 | unclear_interview | unclear_interview | minor ✗ | minor ✗ |
| iso27018-2019 A.2.1 | conform | conform | conform | conform |
| iso27018-2019 A.3.2 | conform | conform | conform | conform |
| iso27018-2019 A.5.1 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2019 A.6.1 | conform | conform, minor | conform | conform |
| iso27018-2019 A.6.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| iso27018-2019 A.8.1 | minor | minor, major | minor | minor |
| iso27018-2019 A.10.1 | minor | minor, conform | minor | minor |
| iso27018-2019 A.10.3 | minor | minor, conform | minor | minor |
| iso27018-2019 A.11.3 | major | major, minor | unclear_interview ✗ | unclear_interview ✗ |
| iso27018-2019 A.11.6 | conform | conform | minor ✗ | minor ✗ |
| iso27018-2019 A.11.13 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27018-2019 A.12.1 | conform | conform | minor ✗ | minor ✗ |
| iso27701-2019 A.7.2.1 | conform | conform | minor ✗ | minor ✗ |
| iso27701-2019 A.7.2.2 | minor | minor, major | minor | minor |
| iso27701-2019 A.7.2.5 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27701-2019 A.7.3.3 | conform | conform, minor | minor | minor |
| iso27701-2019 A.7.3.10 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27701-2019 A.7.4.7 | minor | minor, major | minor | minor |
| iso27701-2019 A.7.5.1 | conform | conform, minor | conform | conform |
| iso27701-2019 B.8.2.1 | conform | conform | conform | conform |
| iso27701-2019 B.8.2.4 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| iso27701-2019 B.8.2.6 | major | major, minor | major | major |
| iso27701-2019 B.8.4.2 | minor | minor, conform | minor | minor |
| iso27701-2019 B.8.5.8 | conform | conform, minor | conform | conform |

## Rationale per requirement (run 1), for the reading check

- **iso27701-2019:B.8.2.6** major (W4): The register document covers only processing where Wolkenveld is controller and states that a register of processing carried out as processor for customers has not yet been drawn up. Application logs that record the customer and the unrecorded customer-requested restores do not amount to such a record.
- **iso27018-2019:A.10.1** minor (W3, W5): The documents commit the provider to informing affected customers of a breach of their personal data, but they state different deadlines. The model processing agreement says at the latest within 24 hours of discovery, while the breach procedure says within 48 hours, so there is no single time across documents.
- **iso27017-2015:CLD.8.1.5** minor (W3, W7): Return (customer export during the notice period) and removal (from production, then by backup expiry, with confirmation) are described. The removal period is contradictory: the model processing agreement promises deletion of personal data within 30 days after the contract ends, while the procedure allows up to 90 days for removing customer data from production.
- **iso27017-2015:10.1.1** minor (W1): Traffic is encrypted with TLS 1.2+ and production databases and file storage with AES-256, but the external backup copy (all customer data) is not yet encrypted, with introduction planned for Q2 2027. Customers can get a description of the encryption on request, although the processing agreement annex refers to encryption of stored customer data without noting the unencrypted backup copy.
- **iso27017-2015:16.1.2** minor (W3, W5): Customers can report suspected incidents through the portal or a security mailbox, but the time for informing customers is inconsistent: the model processing agreement says within 24 hours, while the data breach procedure says within 48 hours. Both time limits also cover only breaches of personal data, and no time is stated for informing customers about other incidents in the service.
- **iso27017-2015:16.1.7** minor (W5, W8): Log lines are protected against change, kept twelve months, and a customer's administrator can request an export of their own logs, which covers part of the question. No document says how evidence for a specific incident is collected and preserved (the breach procedure has no such step), or agrees with customers how they obtain incident evidence; the processing agreement and responsibility matrix only cover notification and information.
- **iso27018-2019:A.8.1** minor (W3, W6): The model processing agreement and the subprocessor list in the customer portal tell customers which subprocessors are used and where, with 30 days' notice of changes. The list is not current: it was last updated on 14 March 2023, and the support software supplier, in use since January 2025 and receiving user ticket data, is still to be added with its service, location and agreement details.
- **iso27018-2019:A.10.3** minor (W3, W7): Export during the notice period and deletion with written confirmation are documented, but the periods conflict: the model processor agreement says all personal data is deleted within 30 days after the end, while the procedure allows 90 days for the production environment, with backups expiring later still.
- **iso27018-2019:A.11.6** minor (W1, W7): User traffic to Wolkenveld HR is encrypted with TLS 1.2 or higher and unencrypted connections are refused. The external backup copy, sent from Amsterdam to Frankfurt, is not yet encrypted (planned for Q2 2027), and no document states that this transfer is encrypted in transit or runs over a private link.
- **iso27018-2019:A.12.1** minor (W3, W6, W9): Customers are told that customer data is stored and processed only in the Netherlands and Germany, through the location policy (referenced by the processing agreement) and the subprocessor list in the customer portal. However, the list entry for the support software supplier, in use since January 2025, still lacks its location, although the policy says that software is hosted in the Netherlands.
- **iso27701-2019:A.7.2.1** minor (W3, W4): The register records a purpose for each controller processing (V1–V5), but a register of the processing Wolkenveld performs as processor for customers has not yet been drawn up. The processor agreement only states generally that data is processed to deliver the Wolkenveld HR service, which does not set out the purpose of each processing.
- **iso27701-2019:A.7.2.2** minor (W4): The controller register records a lawful basis for V1, V2, V4 and V5, and V4 points to note FG-2025-04 for its legitimate-interest balancing (the note itself is not among the documents). For V3, the newsletter, the basis is still undecided between consent and legitimate interest, so no basis or reasoning is settled for that processing.
- **iso27701-2019:A.7.3.3** minor (W4): The privacy statement and its register give purposes, data subject rights, a complaint route and a DPO contact, with legal grounds and retention periods listed per processing activity. However, the retention period for the service desk and the legal ground for the newsletter are still undetermined, and no passage shows where or how the statement is made available to people.
- **iso27701-2019:A.7.4.7** minor (W3, W4, W7): The register sets retention periods for most processing activities, but none is set for the service desk data (V2). The documents also conflict on deleting customer data at contract end: the model processor agreement promises 30 days, while the deletion procedure allows 90 days in production, so data may be kept longer than committed.
- **iso27701-2019:B.8.4.2** minor (W3, W7): Return by customer export during the notice period and deletion after the end are described, but the periods conflict: the model processing agreement promises deletion of all personal data within 30 days, while the procedure allows 90 days for production. Backups then expire later still (35-day retention), so the agreed period is unsettled.
- **iso27018-2019:A.6.2** unclear_interview (W3, W8): No document addresses a record of disclosures of customer personal data to third parties showing what was disclosed, to whom and when. Only neighbouring subjects appear: notifying customers of authority requests (p10), logging of data exports (p8), the sub-processor list (p3-p7) and a processor register not yet drawn up (p11). The auditor should ask whether any disclosures have occurred and how they are recorded.
- **iso27701-2019:A.7.2.5** unclear_interview (no quote): No passage addresses a privacy impact assessment or any assessment of risk to data subjects before new or changed high-risk processing, so the auditor should ask about this and request the documented information. Only neighbouring subjects appear: FG approval for transfers outside the EEA (p1), an annual security risk analysis (p3), sub-processor vetting (p4), a legitimate-interest balancing note (p5) and register updates (p6).
- **iso27017-2015:CLD.9.5.2** unclear_interview (no quote): No passage addresses how virtual machines are built or hardened, including switching off unneeded ports, services or accounts. The nearest passages cover staff admin access (p1) and responsibility for servers, storage and networks (p2), so the auditor should ask whether virtual machines are used and how they are configured.
- **iso27017-2015:CLD.13.1.4** unclear_interview (no quote): No passage addresses virtual network configuration or its consistency with physical network security rules. The only neighbouring passage (p1) assigns Wolkenveld responsibility for servers, storage, networks and physical security via data-centre agreements, so the auditor should establish in interview how virtual and physical network configurations are aligned.
- **iso27018-2019:A.5.1** unclear_interview (no quote): No passage addresses temporary files or working copies holding personal data, a period for removing them, or a check on that removal. Only neighbouring subjects appear: back-up expiry after 35 days (p4), log retention (p1) and deletion of customer data at contract end or on request (p2, p7, p8).
- **iso27018-2019:A.11.3** unclear_interview (W7, W8): The backup procedure states that no record is made of restores performed at a customer's request. General logging of administrator actions and the recorded quarterly restore tests do not show that customer data restores are recorded with who performed them, what was restored and why.
- **iso27018-2019:A.11.13** unclear_interview (no quote): No passage says whether storage space is cleared before it is reused for another customer. The documents cover only neighbouring subjects: logical separation between customers (p1), deletion of data at contract end or on request (p2, p4, p5) and backup expiry (p3), so the auditor should ask how freed storage is handled, including by any hosting provider.
- **iso27701-2019:A.7.3.10** unclear_interview (no quote): No document addresses decisions about people made solely by automated means, so it is unclear whether the organisation makes any. The neighbouring passages are the automatic security alarms, which engineers assess (p1), and the data subject rights in the privacy statement, which do not mention automated decisions or human review (p2).
- **iso27701-2019:B.8.2.4** unclear_interview (W3): No passage says Wolkenveld will tell the customer when it believes an instruction breaks privacy law. The model processor agreement only defines what counts as instructions (p2) and covers informing the customer about binding requests from authorities (p3), which is a neighbouring subject; the auditor should ask whether this warning is agreed elsewhere.
- **iso27017-2015:CLD.6.3.1** conform (W2): A versioned, approved responsibility matrix assigns security tasks per area to Wolkenveld or the customer, and states who does what where both have a role. It is shared with all customers as an annex to the agreement and in the customer portal, new versions are emailed to customer administrators, and the policy and processing agreement refer to it.
- **iso27017-2015:CLD.9.5.1** conform (W1): The policy describes separation through a per-customer database schema and encryption key, plus an application check on every request that the user belongs to the right customer. It also states an annual external penetration test that explicitly tests tenant separation, with the May 2026 test finding no breach and a 30-day follow-up rule for findings.
- **iso27017-2015:CLD.12.4.5** conform (W8): The application logs sign-ins, permission and user changes and exports, with the customer concerned recorded in each entry, and a customer's administrator can obtain an export of that customer's log lines on request today, which was requested four times in 2026. A self-service audit log in the application is only planned, but the customer can already obtain the activity.
- **iso27017-2015:12.1.3** conform (W8): The logging and monitoring document shows continuous monitoring of compute, memory, database connections and storage, with thresholds at 75% (ticket) and 90% (alarm to on-call engineer). A monthly review by the head of Operations includes a six-month forecast and records decided expansions.
- **iso27017-2015:12.3.1** conform (W7): The documents show nightly full backups with 15-minute transaction log backups and 35-day retention, plus quarterly restore tests, the latest successful on 7 October 2026. They state that customers can find in the customer portal what the backup covers, how often it is made and how long copies are kept.
- **iso27017-2015:12.4.1** conform (W8): The logging document defines which security events are logged, protects them on a separate platform against change and deletion, keeps them twelve months, and states that customers get an export of their log lines on request while a self-service audit log is not yet available. The back-up procedure says customer-requested restores are not recorded, which may need checking against the claim that all Wolkenveld administrator actions are logged.
- **iso27018-2019:A.2.1** conform (W2, W3): The data processing agreement states that the application lets the customer view, export, correct and delete a data subject's data, that direct requests are forwarded to the customer within 2 working days, and that the service desk gives further help within 5 working days. The shared responsibility matrix, which is shared with all customers, confirms this division and the support offered.
- **iso27018-2019:A.3.2** conform (W1, W3): The model data processing agreement states that customers' personal data is not used for Wolkenveld's own marketing or advertising, and the cloud security policy limits customer data to delivering the service. The newsletter entry in the processing register, whose legal basis is still undecided, concerns informing customers and interested parties by name and e-mail and does not show that data processed on customers' behalf is used for marketing.
- **iso27018-2019:A.6.1** conform (W3): The model data processing agreement commits Wolkenveld to inform the customer directly of a legally binding request from a government body for the customer's personal data, unless the law forbids it. No other document contradicts this.
- **iso27701-2019:A.7.5.1** conform (W9): The one transfer outside the EEA shown (newsletter service in the US) has its ground recorded (Data Privacy Framework, with standard contractual clauses in addition), and customer data may not leave the EEA. A procedure requires the DPO to record the ground for any new transfer; the undetermined basis in register entry V3 concerns the processing itself, not the transfer.
- **iso27701-2019:B.8.2.1** conform (W3): The model processing agreement, to be concluded with every customer before personal data is entered, sets out roles, instructions and purpose limits, security, sub-processors, location and end-of-contract deletion. It also describes help with data subject requests, breach notification and compliance information; differing breach and deletion periods in the internal procedures are contradictions to be handled separately.
- **iso27701-2019:B.8.5.8** conform (W3, W6): The model processing agreement requires notice at least 30 days before a subprocessor is added or replaced, with a right to object and to terminate free of charge, and the subprocessor list confirms advance notice. The auditor may want to check the notice given for the support software supplier in use since January 2025, whose list entry is still incomplete on a list dated 14 March 2023; no document says customers were not told.

## How to run

```
LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy DATABASE_URL=<a fresh local database> \
  SAMPLE_DIR=eval/frameworks/iso-cloud-privacy FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH=eval/frameworks/iso-cloud-privacy/documents/files/share \
  DATA_MODE=scan uv run theauditflow eval --runs 2 --out <report>
```
