---
status: current
last_reviewed: 2026-12-25
---

# Framework evaluation 2026-12-25: Own standard (Nordkade 2.1, fictional) on Brakel Metaalbewerking B.V. (fictional)

Provider `claude_cli`, model profile `economy`, 5 independent run(s) on the synthetic set `notebooks/generated/manufacturer` (8 files). Gold answers: `notebooks/generated/manufacturer/gold.yaml` (key `gold`); accepted states and thresholds: `notebooks/generated/manufacturer/gold.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `own-nordkade-information-security-baseline-2` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `285d0258` | succeeded | 11 | 0 | 55623 | 8305 | 3000000 |
| 2 | `fe8a9ca4` | succeeded | 12 | 0 | 56080 | 8096 | 3000000 |
| 3 | `4415a4cf` | succeeded | 15 | 0 | 61476 | 8642 | 3000000 |
| 4 | `4fe84a64` | succeeded | 12 | 0 | 51912 | 5597 | 3000000 |
| 5 | `80bad9e0` | succeeded | 13 | 0 | 53182 | 7851 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `own-nordkade-information-security-baseline-2` | Proposals within the accepted states | 22 of 24 (need 20) | pass |
| `own-nordkade-information-security-baseline-2` | Zero conform on the 11 must-not-be-conform requirements | 0 | pass |
| `own-nordkade-information-security-baseline-2` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `own-nordkade-information-security-baseline-2` | Proposals not_assessed | 0 (at most 2) | pass |
| `own-nordkade-information-security-baseline-2` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `own-nordkade-information-security-baseline-2` | The 1 planted contradiction(s) found | all | pass |
| `own-nordkade-information-security-baseline-2` | The two runs agree on the state | 23 of 24 (need 20) | pass |
| `(set)` | Contradictions the gold set does not list | 1 (at most 2) | pass |
| `(set)` | Every run within the token budget | 63928 of 3000000, 64176 of 3000000, 70118 of 3000000, 57509 of 3000000, 61033 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | C2 / C7 | minor own-nordkade-information-security-baseline-2:7.4 |
| not expected | C6 / C3 | C-44bfe8: The Incidentenlogboek says employees must report incidents to Henk Mulder, while the Personeelshandboek says ICT problems and suspicious emails must be reported directly to the ICT coordinator, so the designated recipient of incident reports differs. |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|---|---|
| own-nordkade-information-security-baseline-2 4.1 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 4.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 4.3 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 5.1 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 5.2 | unclear_interview | unclear_interview, minor | major ✗ | major ✗ | major ✗ | major ✗ | major ✗ |
| own-nordkade-information-security-baseline-2 6.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 6.2 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 6.3 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 7.1 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 7.3 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 7.4 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 8.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 8.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 8.3 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 8.4 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 9.1 | conform | conform, minor | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 9.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 10.1 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 10.2 | conform | conform, minor | minor | minor | minor | minor | conform |
| own-nordkade-information-security-baseline-2 10.3 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 11.1 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 11.2 | unclear_interview | unclear_interview, minor | major ✗ | minor | minor | major ✗ | minor |
| own-nordkade-information-security-baseline-2 11.3 | unclear_interview | unclear_interview, minor | minor | minor | minor | minor | minor |

## Rationale per requirement (run 1), for the reading check

- **own-nordkade-information-security-baseline-2:4.1** major (C1, C7): The only information security policy is the 2019 ICT security policy, a draft that was never approved by management and, per the November 2026 management meeting, not revised since, with no decision taken. So there is no approved policy, no yearly review, and no evidence of communication to staff; the staff handbook house rules (p5, p6) and the approved ICT management handbook (p1) are not shown to be that policy.
- **own-nordkade-information-security-baseline-2:4.3** major (C7): The management meeting minutes of 12 November 2026 state that no information security objectives have been set for 2026 and that no decision was taken on this. No document contains measurable objectives or any record of progress against them.
- **own-nordkade-information-security-baseline-2:5.2** major (C4): The final risk register (p3–p6) lists eleven risks with only a description, consequence and free-text estimate, and no document records treatment decisions, risk owners, target dates or approval of remaining risk. No accepted risk level is set either, and the register states that no fixed scale was used, so risk treatment as a whole is missing.
- **own-nordkade-information-security-baseline-2:6.2** major (C3): The personnel handbook states that there is no information security training and that new staff only receive the house rules on paper. No training at joining, no annual repeat and no completion record are documented.
- **own-nordkade-information-security-baseline-2:8.4** major (C2): The ICT manual states that system changes are not recorded and are carried out directly on the ICT coordinator's request. No risk assessment, documented approval procedure or after-the-fact review of emergency changes appears; the coordinator deciding whether to forward a request and the access-rights steps (p1) do not amount to change management.
- **own-nordkade-information-security-baseline-2:11.2** major (C6, C7): No document shows a yearly management review of information security: the 12 November 2026 management meeting touches on ICT policy, objectives and account use, but shows no review of risks, audit findings or incidents and records that no decisions or changes were agreed. The incident log says lessons are discussed quarterly in the management meeting, which covers at most one input and is not a recorded review.
- **own-nordkade-information-security-baseline-2:4.2** minor (C1): Henk Mulder is named as responsible for ICT security, but only in a 2019 policy that is still an unapproved draft (p4, p5; p9 confirms it was never adopted). The same draft states that system ownership has not been recorded, and no other document sets out information owners' responsibilities for the critical systems.
- **own-nordkade-information-security-baseline-2:5.1** minor (C4): A risk register dated March 2026 records the assessed ICT risks, their possible consequences and a descriptive estimate. It states that no fixed scale for likelihood or impact was used, so the documented method with criteria is missing, and the passages shown do not set out that the assessment is repeated at least once a year.
- **own-nordkade-information-security-baseline-2:7.1** minor (C2, C7): Rules for requesting, changing and revoking access, driven by what the manager says is needed, are documented for the office systems, but the handbook states that no rules exist for the shared account on the production machine PCs. The management minutes also show the production manager using an admin account for daily work, although the handbook limits admin rights to the ICT coordinator and two partner staff.
- **own-nordkade-information-security-baseline-2:7.4** minor (C2, C7): The IT handbook limits administrator rights to the ICT coordinator and two Twentse ICT Partners staff, with separate accounts not used for daily work. The management minutes show a lapse and contradiction: the production manager, not among those named, works daily with an administrator account, including for e-mail, and no change was agreed.
- **own-nordkade-information-security-baseline-2:8.3** minor (C2): Office systems are patched monthly within 30 days of release, with no shorter 14-day term for critical updates, so that element is not met. The machine PCs that cannot be updated are kept in a separate overview, with isolation in their own network without internet access as the measure.
- **own-nordkade-information-security-baseline-2:9.1** minor (C5): Security and confidentiality clauses are recorded for the IT partner and the Staalplan supplier, and processing agreements for Staalplan and the payroll bureau. For the payroll bureau, which processes personal data, no security and confidentiality requirements are recorded, although the processing agreement may contain them. The auditor should also check whether the IT partner and CNC maintenance supplier process information or personal data, as no such clauses or agreements are recorded for CNC maintenance and no processing agreement for the IT partner.
- **own-nordkade-information-security-baseline-2:10.1** minor (C3, C6): Reporting to the ICT coordinator and logging of incidents are documented (p3, p10), with roles and handling steps mainly for outages (p6, p7). No passage sets out a severity classification or a duty to notify authorities where legally required, and the staff handbook states that both are absent.
- **own-nordkade-information-security-baseline-2:10.2** minor (C6, C7): The 2026 log records five incidents with cause, impact and measures, and states that lessons are discussed quarterly in the management meeting. No lessons are written down for any incident, and the ICT item of the 12 November 2026 management meeting minutes covers policy, objectives and account use without showing any review of incidents or lessons.
- **own-nordkade-information-security-baseline-2:10.3** minor (C8): An established continuity plan covers the Staalplan ERP and the CAM server, with recovery time objectives of 4 and 8 hours, roles and steps. It states that the plan has never been tested, so the yearly test is missing; the restore test mentioned in p1 concerns backups, not this plan.
- **own-nordkade-information-security-baseline-2:11.3** minor (C6): The incident log records a cause and measures taken for each incident (p2–p6), but no responsible person for the action, no deadline and no check that the action was effective. No document describes corrective action for nonconformities other than incidents.
- **own-nordkade-information-security-baseline-2:7.3** unclear_interview (no quote): No passage addresses a periodic review of access rights by system owners, its six-monthly frequency, or a record of the review and resulting changes. Only neighbouring subjects appear: granting, changing and revoking rights (p2, p8), the shared machine-PC account (p3), admin accounts (p4, p7) and unrecorded system changes (p5), so the auditor should ask whether any review takes place.
- **own-nordkade-information-security-baseline-2:11.1** unclear_interview (no quote): No passage addresses internal audits of the baseline: no audit plan, auditor independence, yearly frequency or recorded findings. The only passages provided, p1 and p2 of the supplier assessment register, concern the annual review of critical suppliers, a neighbouring subject, so the auditor should ask whether internal audits are carried out.
- **own-nordkade-information-security-baseline-2:8.2** unclear_interview (no quote): No passage addresses logging security events on critical systems, keeping those logs for at least six months, or reviewing them for misuse. The neighbouring passages cover back-up retention (p1), unrecorded changes (p2) and the manual incident logbook (p3), so the auditor should ask whether and how system logging is done, for instance by Twentse ICT Partners.
- **own-nordkade-information-security-baseline-2:6.1** conform (C3): The personnel handbook states that HR checks identity and requests references from the previous employer or employment agency before a new employee or temporary worker receives an account. This covers identity, references, staff and contracted temps, and the timing before access; neighbouring passages p1 and p2 do not contradict it.
- **own-nordkade-information-security-baseline-2:6.3** conform (C2, C3): The staff handbook states that the ICT coordinator disables all accounts on the last working day and that the leaver hands in laptop, phone and pass per the leaver list, also for temporary workers. The ICT management handbook (p2) confirms HR reports the last working day and rights are revoked; the shared machine-PC account without rules (p3) is a neighbouring access-control matter that the auditor may wish to check.
- **own-nordkade-information-security-baseline-2:7.2** conform (C2): The ICT manual states that remote access is only via VPN with two-factor authentication and that all administrator accounts are protected by it, for own staff and the external IT partner. The auditor could check on site whether this also covers e-mail, since the phishing incident (p4) suggests a mailbox was misused with a captured password but does not say whether MFA was in place, and whether the production manager's admin account (p5) has MFA.
- **own-nordkade-information-security-baseline-2:8.1** conform (C2): The IT handbook documents nightly backups of the ERP, file server and CAM server, 30-day retention, a copy in an external provider's data centre, and a restore test on 4 February 2026 recorded in a test report. The test report itself is not reproduced in the passages, so the auditor should ask to see it; the untested emergency plan (p3) concerns recovery-time exercises rather than the restore test.
- **own-nordkade-information-security-baseline-2:9.2** conform (C5): The register records that the four critical suppliers were assessed in October 2026 against the agreements in their contracts, with an outcome per supplier. It is labelled as the annual assessment, and no passage shows a lapse or contradiction.

## How these runs were made

Five fresh scans (notebook 2), each in its own workspace, then scanned again in the same workspace after
the final comparison prompt (compare-4, `lab.rescan_run`): every unchanged request came from the
workspace's stored answers and only the comparison was asked again, so the tokens in the table are those
of the comparison. A last rescan on the final code (two fixes to how duplicate listings are merged, after an independent review) made no model call and gave the same result. Summary and why: [own standard, 25 December](eval-2026-12-25-own-standard.md).

X1 is a planted lapse (`kind: lapse` in `gold.yaml`): a rule in C2 and a record in C7 that it is not
followed. On the owner's decision of 25 December 2026 ([#18](https://github.com/MWest2020/theauditflow/issues/18),
[ADR 0013](../explanation/adr/0013-a-rule-and-its-breach-is-a-minor-nonconformity.md)) such a pair is a
minor nonconformity, not a contradiction: it counts as found when triage proposes `minor` for 7.4 quoting
both documents, as it does in all five runs. The verdict above was recomputed from the same runs on that
definition, without a model call; before, X1 counted as not found and the pack as not passed.

## How to run

Notebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer prompt and its hash are in `notebooks/generated/manufacturer/writer-log.json`. The runs are fresh workspaces on one local instance, each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.
