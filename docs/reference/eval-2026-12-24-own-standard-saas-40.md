---
status: current
last_reviewed: 2026-12-24
---

# Framework evaluation 2026-12-24: Own standard (Nordkade 2.1, fictional) on Fjordline Software B.V. (fictional)

Provider `claude_cli`, model profile `economy`, 2 independent run(s) on the synthetic set `notebooks/generated/saas-40` (8 files). Gold answers: `notebooks/generated/saas-40/gold.yaml` (key `gold`); accepted states and thresholds: `notebooks/generated/saas-40/gold.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `own-nordkade-information-security-baseline-2` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `854a0883` | succeeded | 97 | 0 | 527002 | 72191 | 3000000 |
| 2 | `71f43098` | succeeded | 97 | 0 | 540543 | 78985 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, select: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-1, summarize summarize-1, compare compare-2, triage triage-3, prepare prepare-1, select select-1.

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
| `(set)` | Every run within the token budget | 599193 of 3000000, 619528 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | A2 / A8 | C-981c5a |
| X2 | A1 / A3 | C-2882dc |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 |
|---|---|---|---|---|
| own-nordkade-information-security-baseline-2 4.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 4.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 4.3 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 5.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 5.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 6.1 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 6.2 | conform | conform, minor | minor | minor |
| own-nordkade-information-security-baseline-2 6.3 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 7.1 | conform | conform, minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 7.3 | major | major, minor | major | major |
| own-nordkade-information-security-baseline-2 7.4 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 8.1 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 8.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 8.3 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 8.4 | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 9.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 9.2 | major | major, minor | major | major |
| own-nordkade-information-security-baseline-2 10.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 10.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 10.3 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 11.1 | major | major, minor | major | major |
| own-nordkade-information-security-baseline-2 11.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 11.3 | unclear_interview | unclear_interview, minor | major ✗ | major ✗ |

## Rationale per requirement (run 1), for the reading check

- **own-nordkade-information-security-baseline-2:7.3** major (A7): The management review minutes state that the six-monthly user access rights reviews did not take place in 2026, so there is no review or record of changes. The Access Management Procedure covers requests, changes and leavers but sets no periodic review by system owners, although the critical systems have named owners.
- **own-nordkade-information-security-baseline-2:9.2** major (A6): The supplier register states that no supplier assessment was carried out in 2025 or 2026 and that no assessment date or result is recorded for any supplier. The register records contractual clauses and processing agreements, but these do not show a yearly assessment of critical suppliers against agreed requirements.
- **own-nordkade-information-security-baseline-2:11.1** major (A7): The management review minutes state that no internal audit was carried out in 2026 and that the first one is only planned for 2027. No passage shows an audit plan, auditor independence or recorded findings.
- **own-nordkade-information-security-baseline-2:11.3** major (A4, A7): No document provides a corrective action procedure or record giving cause, action, responsible person, deadline and effectiveness check for nonconformities, although documented information is required. Known lapses, such as the missed access rights reviews, are only noted, and the incident register (a related record) lacks the cause for four of five incidents.
- **own-nordkade-information-security-baseline-2:4.3** minor (A7): Measurable objectives with targets were set for 2026, but the minutes state progress was reported only once, at the year-end review, and the mid-year report was skipped. This is a lapse against the twice-yearly progress recording asked for.
- **own-nordkade-information-security-baseline-2:5.2** minor (A5): All seven risks above the accepted level (R01–R07) have a recorded treatment decision, owner and target date. Risk owner approval of the remaining risk is recorded for only four; R03, R05 and R07 are still pending, and the management review's acceptance of the register does not record those approvals.
- **own-nordkade-information-security-baseline-2:6.2** minor (A8): The handbook requires awareness training in the first week and again each October, and HR records completion in the HR system. It also states that one of 40 employees did not complete the 2026 training, which is a lapse against the requirement that all staff complete it.
- **own-nordkade-information-security-baseline-2:6.3** minor (A2, A4, A8): Equipment recovery on the last working day is set out, but the documents contradict each other on when access is removed: on the last working day versus within five working days afterwards. The incident register also shows a former contractor's account still active, a lapse in revocation.
- **own-nordkade-information-security-baseline-2:7.1** minor (A2, A8): The Access Management Procedure documents need-to-know rules for requesting, approving, changing and revoking access. The rule for revoking leavers' access is unsettled: the procedure requires accounts to be disabled on the last working day, while the People Handbook allows up to five working days afterwards.
- **own-nordkade-information-security-baseline-2:7.2** minor (A2): The Access Management Procedure requires MFA for the VPN and for administrator accounts on the production and CI/CD platforms. It states that customer support portal administrator accounts do not yet have MFA (planned for Q1 2027), so not every administrator account is covered.
- **own-nordkade-information-security-baseline-2:8.1** minor (A1, A3): Nightly backups, a copy in a second cloud region and a restore test on 12 May 2026 recorded in a test log are documented, but the backup standard sets retention at 14 days, below the required 30, while the security policy says 35 days. The standard also covers only the Planner production database and file storage, and no passage shows backups for the CI/CD platform, which is listed as a critical system.
- **own-nordkade-information-security-baseline-2:10.2** minor (A4): An incident register records the 2026 incidents with date, description and measures, but cause is missing for four of five and no lessons-learned review was held. The summary shows no impact field, and the procedure only requires recording and closing incidents, without specifying cause, impact, measures or lessons learned.
- **own-nordkade-information-security-baseline-2:8.4** unclear_interview (no quote): No passage addresses recording, risk assessment, approval or emergency review of changes to critical systems. Only neighbouring subjects appear: ticketed approval of access-right changes (p1), and the definitions and ownership of critical systems and security updates (p2, p3).
- **own-nordkade-information-security-baseline-2:6.1** unclear_interview (no quote): No passage addresses verifying the identity or references of new staff or contractors before they get access to confidential information. The joining section of the People Handbook (p2) covers security awareness training, and the Access Management Procedure (p1) covers access approvals; both are neighbouring subjects, so the auditor should ask whether and how screening is done.
- **own-nordkade-information-security-baseline-2:8.2** unclear_interview (no quote): No passage addresses logging security-relevant events of critical systems, keeping those logs for at least six months, or reviewing them for misuse. The only related passages cover neighbouring subjects: backup retention (p1) and user access rights reviews (p2), so this needs to be checked in interview.
- **own-nordkade-information-security-baseline-2:10.3** unclear_interview (no quote): No passage addresses a continuity plan, recovery time objectives or an annual test of such a plan. Only neighbouring subjects appear: nightly backups, second-region storage, restore steps and a restore test (p2–p5, p8), and a cloud provider failure risk, R07, with remaining risk approval pending (p9), so the auditor should ask whether a continuity plan exists.
- **own-nordkade-information-security-baseline-2:4.1** conform (A1): The policy v3.1 is approved by the CEO, is reviewed every year in the first quarter and after any significant change, and is published on the intranet with every employee confirming they have read it on joining and after each new version. All elements asked about are covered.
- **own-nordkade-information-security-baseline-2:4.2** conform (A1): The Information Security Policy names Lotte Brand as responsible for information security and records a named information owner with responsibilities for each of the three critical systems it lists.
- **own-nordkade-information-security-baseline-2:5.1** conform (A5): The risk register records a yearly assessment carried out in September 2026, with a documented method scoring likelihood and impact on 1–5 scales, an acceptance threshold, and recorded results. Pending remaining-risk approvals for R03, R05 and R07 concern approval, not the assessment elements this question asks about.
- **own-nordkade-information-security-baseline-2:7.4** conform (A2): The Access Management Procedure limits administrator rights to four named engineers, gives each a separate administrator account per system, and states that these accounts are never used for e-mail or other daily work. No document shows a lapse on these elements.
- **own-nordkade-information-security-baseline-2:8.3** conform (A1): The policy requires critical security updates within 7 days, which is stricter than the 14 days asked. It also keeps an overview of systems that cannot be updated with the measure taken, currently one isolated legacy build server.
- **own-nordkade-information-security-baseline-2:9.1** conform (A6): The supplier register states that every supplier contract contains security and confidentiality clauses, and that processing agreements are signed with both suppliers that process personal data. The absence of supplier assessments concerns a matter this question does not ask about.
- **own-nordkade-information-security-baseline-2:10.1** conform (A4): The final Incident Response Procedure documents reporting and handling, assigns roles, classifies severity as P1 to P3, and requires personal data breaches to be reported to the Dutch Data Protection Authority within 72 hours where the law requires it. The unrecorded causes and missing lessons-learned review in Annex A fall outside what this question asks.
- **own-nordkade-information-security-baseline-2:11.2** conform (A7): The minutes of the yearly management review of 18 November 2026, chaired by the CEO, cover incidents, audit findings (recording that no internal audit took place in 2026), the risk register and the status of all three objectives. Decisions are recorded in a numbered list; the missed internal audit, progress report and access reviews are lapses in other activities, not in the review itself.

## How to run

Notebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer prompt and its hash are in `notebooks/generated/saas-40/writer-log.json`. The runs are fresh workspaces on one local instance, each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.
