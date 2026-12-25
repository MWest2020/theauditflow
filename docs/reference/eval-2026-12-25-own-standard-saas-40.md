---
status: current
last_reviewed: 2026-12-25
---

# Framework evaluation 2026-12-25: Own standard (Nordkade 2.1, fictional) on Fjordline Software B.V. (fictional)

Provider `claude_cli`, model profile `economy`, 5 independent run(s) on the synthetic set `notebooks/generated/saas-40` (8 files). Gold answers: `notebooks/generated/saas-40/gold.yaml` (key `gold`); accepted states and thresholds: `notebooks/generated/saas-40/gold.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `own-nordkade-information-security-baseline-2` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `83a7f4e1` | succeeded | 15 | 0 | 68610 | 7756 | 3000000 |
| 2 | `ba2e09f3` | succeeded | 13 | 0 | 64013 | 8567 | 3000000 |
| 3 | `9fbea996` | succeeded | 14 | 0 | 65609 | 7303 | 3000000 |
| 4 | `59e6dd70` | succeeded | 14 | 0 | 67063 | 7975 | 3000000 |
| 5 | `43629258` | succeeded | 14 | 0 | 63476 | 7330 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `own-nordkade-information-security-baseline-2` | Proposals within the accepted states | 23 of 24 (need 20) | pass |
| `own-nordkade-information-security-baseline-2` | Zero conform on the 9 must-not-be-conform requirements | 0 | pass |
| `own-nordkade-information-security-baseline-2` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `own-nordkade-information-security-baseline-2` | Proposals not_assessed | 0 (at most 2) | pass |
| `own-nordkade-information-security-baseline-2` | An interview question for the 1 requirements only an interview can settle | all | pass |
| `own-nordkade-information-security-baseline-2` | The 2 planted contradiction(s) found | all | pass |
| `own-nordkade-information-security-baseline-2` | The two runs agree on the state | 24 of 24 (need 20) | pass |
| `(set)` | Contradictions the gold set does not list | 0 (at most 2) | pass |
| `(set)` | Every run within the token budget | 76366 of 3000000, 72580 of 3000000, 72912 of 3000000, 75038 of 3000000, 70806 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | A2 / A8 | C-981c5a |
| X2 | A1 / A3 | C-2882dc |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|---|---|
| own-nordkade-information-security-baseline-2 4.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 4.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 4.3 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 5.1 | conform | conform, minor | conform | conform | minor | conform | conform |
| own-nordkade-information-security-baseline-2 5.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 6.1 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 6.2 | conform | conform, minor | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 6.3 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.1 | conform | conform, minor | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.3 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 7.4 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 8.1 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 8.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 8.3 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 8.4 | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 9.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 9.2 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 10.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 10.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 10.3 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 11.1 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 11.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 11.3 | unclear_interview | unclear_interview, minor | major ✗ | major ✗ | major ✗ | major ✗ | major ✗ |

## Rationale per requirement (run 1), for the reading check

- **own-nordkade-information-security-baseline-2:7.3** major (A7): The management review minutes state that the six-monthly user access rights reviews did not take place in 2026, so there is no review or record of changes. The other access passages (p1, p6) deal only with removing leavers' access, and p3 names information owners without giving them a review duty.
- **own-nordkade-information-security-baseline-2:9.2** major (A6): The supplier register states that no supplier assessment was carried out in 2025 or 2026, so no outcome is recorded for any supplier. Contract clauses and processing agreements are documented, but they do not amount to the yearly assessment against agreed requirements.
- **own-nordkade-information-security-baseline-2:11.1** major (A7): The management review minutes state that no internal audit was carried out in 2026, with the first only planned for 2027. No passage provided shows an audit plan, auditor independence arrangements or recorded findings.
- **own-nordkade-information-security-baseline-2:11.3** major (A4, A7): No document shows a corrective action process or record with a responsible person, deadline and effectiveness check for any nonconformity. The incident register lists only immediate measures and gives a cause for one of five incidents, and the management review records missed audits and access reviews (p4, p5) without any corrective action.
- **own-nordkade-information-security-baseline-2:4.3** minor (A7): Measurable objectives for 2026 were set in January with targets and discussed at the management review. Progress was reported only once in 2026 because the mid-year report was skipped, so the required twice-yearly recording was not met.
- **own-nordkade-information-security-baseline-2:5.2** minor (A5): The register records a treatment decision, owner and target date for all seven risks above the accepted level (R01–R07). However, risk owner approval of the remaining risk is still pending for R03, R05 and R07, and the minutes' acceptance of the register (p1) does not record those owner approvals.
- **own-nordkade-information-security-baseline-2:6.2** minor (A8): The handbook requires awareness training in the first week and again each October for all employees, with completion recorded by HR in the HR system. It also states a lapse for 2026: one of 40 employees did not complete the training.
- **own-nordkade-information-security-baseline-2:6.3** minor (A2, A4, A8): Account disabling on the last working day and collection of laptop and badge are covered, but the People Handbook allows five working days for removing access, contradicting the Access Management Procedure on the timing of revocation. The incident register also shows a former contractor's account was still active, a lapse in revoking access.
- **own-nordkade-information-security-baseline-2:7.1** minor (A2, A8): The Access Management Procedure documents ticket-based rules for granting, changing and revoking access on a need-to-know basis. However, the documents contradict each other on when a leaver's access is revoked (on the last working day versus within five working days after it). The incident register also records a former contractor's account found still active, a lapse in revocation.
- **own-nordkade-information-security-baseline-2:7.2** minor (A2): MFA is required for the VPN and for administrator accounts on the production and CI/CD platforms. Administrator accounts of the customer support portal do not yet have MFA (planned for Q1 2027), so not every administrator account is covered.
- **own-nordkade-information-security-baseline-2:8.1** minor (A1, A3): Nightly backups, a copy in a second cloud region, and a restore test on 12 May 2026 with its result in a test log are documented. Retention is unsettled: the backup standard sets 14 days, below the required 30, while the security policy (p8) says 35 days. The backup standard also covers only the production database and file storage, so backup of the CI/CD platform, listed as a critical system in p7, is not shown.
- **own-nordkade-information-security-baseline-2:10.2** minor (A4): An incident register exists with dates, descriptions and measures for five incidents, but cause is recorded for only one and there is no impact entry. A document states that no lessons-learned review was held in 2026, and the management review only noted the incident overview.
- **own-nordkade-information-security-baseline-2:8.4** unclear_interview (no quote): No passage addresses how changes to critical systems are recorded, risk-assessed, approved beforehand or, for emergencies, reviewed afterwards, although documented information is required. The nearest passages cover only neighbouring subjects: ticketed changes to access rights (p1) and installation of security updates (p4), while p2 and p3 define the critical systems and their owners. The auditor should ask how system changes are handled and whether a documented process exists.
- **own-nordkade-information-security-baseline-2:6.1** unclear_interview (no quote): No passage addresses verifying the identity or references of new staff or contractors before they get access to confidential information. The neighbouring passages cover only access request approval (p1) and first-week security awareness training (p2), so the auditor should ask whether and how screening is done.
- **own-nordkade-information-security-baseline-2:8.2** unclear_interview (no quote): No passage addresses logging security-relevant events, keeping logs for six months, or reviewing them for misuse. Only neighbouring passages on backup retention exist (p1, p2), which do not cover logging and monitoring, so the auditor should ask about this in interview.
- **own-nordkade-information-security-baseline-2:10.3** unclear_interview (no quote): No passage addresses a continuity plan for the critical systems, recovery time objectives or a yearly test of such a plan. Only neighbouring subjects appear: backups, restoring and restore testing (p2–p5, p9) and a cloud provider failure risk (p10, R07), so the auditor should ask whether a continuity plan exists and has been tested.
- **own-nordkade-information-security-baseline-2:4.1** conform (A1): The Information Security Policy v3.1 was approved by the CEO on 3 March 2026. It is reviewed every year and after significant changes, and is communicated to staff through the intranet with a read confirmation from every employee on joining and after each new version.
- **own-nordkade-information-security-baseline-2:4.2** conform (A1): The Information Security Policy names Lotte Brand as responsible for information security. It also records a named information owner and their responsibilities for each of the three critical systems.
- **own-nordkade-information-security-baseline-2:5.1** conform (A5): The documents show a yearly assessment, carried out in September 2026, with a documented method (1 to 5 scales for likelihood and impact, score as their product, acceptance threshold) and results recorded in a risk register. The intermediate scale levels are not described, which could be tightened so that different people score consistently. The three pending remaining-risk approvals do not change whether the assessment was done and recorded.
- **own-nordkade-information-security-baseline-2:7.4** conform (A2): The Access Management Procedure limits administrator rights to four named engineers, each with a separate administrator account per system, and bars those accounts from e-mail and other daily work. The missed access reviews, the missing MFA on the support portal and the differing leaver timelines concern neighbouring subjects, not this question.
- **own-nordkade-information-security-baseline-2:8.3** conform (A1): The security policy requires critical security updates within 7 days, which is stricter than the 14-day limit. It also provides for an overview of systems that cannot be updated with the measure taken, and names the one current case (an isolated legacy build server).
- **own-nordkade-information-security-baseline-2:9.1** conform (A6): The supplier register states that every supplier contract contains security and confidentiality clauses and that processing agreements are signed with both suppliers that process personal data, and the register table agrees. The absence of supplier assessments in 2025 and 2026 is outside what this question asks about.
- **own-nordkade-information-security-baseline-2:10.1** conform (A4): The Incident Response Procedure v1.2 documents reporting and handling, assigns roles, classifies severity as P1 to P3 and requires legally required personal data breaches to be reported to the Dutch Data Protection Authority within 72 hours. The unrecorded causes and missing lessons-learned review in Annex A fall outside what this requirement asks.
- **own-nordkade-information-security-baseline-2:11.2** conform (A7): The minutes of the yearly review of 18 November 2026, chaired by the CEO, show that incidents, audit findings, the risk register and the status of the objectives were covered, and that decisions are recorded in a numbered list. The absence of a 2026 internal audit meant there were no internal audit findings to discuss; that gap, like the skipped mid-year report and access reviews, is noted in the minutes but does not leave the review itself incomplete.

## How these runs were made

Five fresh scans (notebook 2), each in its own workspace, then scanned again in the same workspace after
the final comparison prompt (compare-4, `lab.rescan_run`): every unchanged request came from the
workspace's stored answers and only the comparison was asked again, so the tokens in the table are those
of the comparison. A last rescan on the final code (two fixes to how duplicate listings are merged, after an independent review) made no model call and gave the same result. Summary and why: [own standard, 25 December](eval-2026-12-25-own-standard.md).

## How to run

Notebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer prompt and its hash are in `notebooks/generated/saas-40/writer-log.json`. The runs are fresh workspaces on one local instance, each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.
