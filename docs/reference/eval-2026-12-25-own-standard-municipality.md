---
status: current
last_reviewed: 2026-12-25
---

# Framework evaluation 2026-12-25: Own standard (Nordkade 2.1, fictional) on Gemeente Ommerwold (fictional)

Provider `claude_cli`, model profile `economy`, 5 independent run(s) on the synthetic set `notebooks/generated/municipality` (9 files). Gold answers: `notebooks/generated/municipality/gold.yaml` (key `gold`); accepted states and thresholds: `notebooks/generated/municipality/gold.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `own-nordkade-information-security-baseline-2` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `fdbc82e9` | succeeded | 14 | 0 | 71078 | 8361 | 3000000 |
| 2 | `698e0948` | succeeded | 16 | 0 | 77005 | 8625 | 3000000 |
| 3 | `4a3cb7a1` | succeeded | 15 | 0 | 83559 | 8738 | 3000000 |
| 4 | `f1bbfdd8` | succeeded | 15 | 0 | 77243 | 8359 | 3000000 |
| 5 | `892f9c63` | succeeded | 13 | 0 | 65974 | 7473 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `own-nordkade-information-security-baseline-2` | Proposals within the accepted states | 23 of 24 (need 20) | pass |
| `own-nordkade-information-security-baseline-2` | Zero conform on the 9 must-not-be-conform requirements | 0 | pass |
| `own-nordkade-information-security-baseline-2` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `own-nordkade-information-security-baseline-2` | Proposals not_assessed | 0 (at most 2) | pass |
| `own-nordkade-information-security-baseline-2` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `own-nordkade-information-security-baseline-2` | The 2 planted contradiction(s) found | all | pass |
| `own-nordkade-information-security-baseline-2` | The two runs agree on the state | 22 of 24 (need 20) | pass |
| `(set)` | Contradictions the gold set does not list | 0 (at most 2) | pass |
| `(set)` | Every run within the token budget | 79439 of 3000000, 85630 of 3000000, 92297 of 3000000, 85602 of 3000000, 73447 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | B9 / B7 | C-736ed1 |
| X2 | B3 / B9 | C-4cee3e |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|---|---|
| own-nordkade-information-security-baseline-2 4.1 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 4.2 | conform | conform, minor | conform | minor | minor | minor | conform |
| own-nordkade-information-security-baseline-2 4.3 | unclear_interview | unclear_interview, minor | major ✗ | major ✗ | major ✗ | major ✗ | major ✗ |
| own-nordkade-information-security-baseline-2 5.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 5.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 6.1 | conform | conform, minor | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 6.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 6.3 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 7.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 7.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.3 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 7.4 | unclear_interview | unclear_interview, minor | unclear_interview | minor | unclear_interview | unclear_interview | minor |
| own-nordkade-information-security-baseline-2 8.1 | conform | conform, minor | conform | conform | minor | minor | conform |
| own-nordkade-information-security-baseline-2 8.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 8.3 | major | major, minor | major | major | major | major | major |
| own-nordkade-information-security-baseline-2 8.4 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 9.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 9.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 10.1 | conform | conform, minor | conform | conform | minor | minor | minor |
| own-nordkade-information-security-baseline-2 10.2 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 10.3 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 11.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| own-nordkade-information-security-baseline-2 11.2 | minor | minor, major | minor | minor | minor | minor | minor |
| own-nordkade-information-security-baseline-2 11.3 | minor | minor, major | minor | minor | minor | minor | minor |

## Rationale per requirement (run 1), for the reading check

- **own-nordkade-information-security-baseline-2:4.3** major (B7): None of the passages provided sets measurable information security objectives for any year or records progress against them, although documented information is required. The 2026 management review states that the objectives were not discussed; the policy's strategic principles (p1) and the risk treatment target dates (p2) are not such objectives.
- **own-nordkade-information-security-baseline-2:8.3** major (B7): The management review states there is no patch policy, security updates are installed only when a supplier asks, and there is no overview of systems that cannot be updated. Neither the 14-day installation of critical updates nor the overview with measures is in place.
- **own-nordkade-information-security-baseline-2:4.1** minor (B1): The policy was adopted by the municipal executive (top management) on 14 January 2026 and announced to all staff via the intranet. However, it sets review only once every three years (next in 2028) instead of at least annually, and no passage provides for review after a significant change.
- **own-nordkade-information-security-baseline-2:6.1** minor (B2): HR checks identity and a certificate of conduct (VOG) before new staff or hired workers get an account. No passage says that references are checked, which is one of the elements asked for (a VOG is not a reference check), and none sets out how screening varies with the role.
- **own-nordkade-information-security-baseline-2:6.2** minor (B7): The review shows training at joining and a yearly e-learning, but only 61 percent of staff completed it in 2026, short of the requirement that all staff do so. Attendance of hired-in personnel is not tracked, so the completion record is incomplete.
- **own-nordkade-information-security-baseline-2:7.2** minor (B2): Remote working goes through a VPN with two-factor authentication, which covers the remote access element. The same passage states that two-factor authentication has not yet been set up for the administrator accounts on the local servers, so the administrator element is not met.
- **own-nordkade-information-security-baseline-2:7.3** minor (B8): The internal audit shows lapses: the zaaksysteem authorisations were checked only once in 2026 instead of twice, and no report was found for the Belastingapplicatie check. Owners are assigned (p1), but no passage sets out the six-monthly review duty for them or how the review and resulting changes are recorded, and nothing shows a review of the Burgerzaken application.
- **own-nordkade-information-security-baseline-2:8.2** minor (B8): The internal audit report shows security logging exists for the critical systems, so the subject is covered in part. It also shows two lapses: logs are kept for three months instead of at least six, and they are not periodically reviewed for misuse. The 60-day retention in p1 concerns back-ups, not logs.
- **own-nordkade-information-security-baseline-2:10.3** minor (B7, B9): A continuity plan for three critical systems with recovery time objectives exists and states it was tested by an exercise on 9 October 2026. The 2026 management review report says the continuity exercise planned for 2026 was cancelled, so the documents are unsettled on whether the annual test took place.
- **own-nordkade-information-security-baseline-2:11.2** minor (B7): The management review of 2 December 2026 covered incidents, internal audit results and the risk analysis and recorded decisions, but the status of information security objectives was explicitly not discussed. A required input is therefore missing from the review.
- **own-nordkade-information-security-baseline-2:11.3** minor (B7, B8): The internal audit report shows an improvement action, a responsible person and a deadline for each finding, but states that no cause analysis was made and that the effect of earlier actions was not checked. The incident register (p2) records causes and measures for incidents only, and no document shows a procedure or register that covers all these elements for every nonconformity, such as the patching shortfall in p9.
- **own-nordkade-information-security-baseline-2:8.4** unclear_interview (no quote): No passage addresses change management for critical systems: recording, risk assessment, approval before implementation, or review of emergency changes. The neighbouring passages cover only access-rights requests and changes (p1) and the lack of a patch policy for security updates (p2). The auditor should ask how changes to critical systems are handled, as documented information is required.
- **own-nordkade-information-security-baseline-2:7.4** unclear_interview (no quote): No passage says whether administrator rights are limited to named persons, granted per system, or kept separate from daily work such as e-mail. The neighbouring passages cover the general request and approval of access rights (p1), missing two-factor authentication on local server administrator accounts, which shows such accounts exist (p2), and authorisation reviews (p3); the auditor should ask about administrator accounts in an interview.
- **own-nordkade-information-security-baseline-2:4.2** conform (B1, B2): The policy names Marloes Veenstra (CISO) as responsible for information security and records an information owner for each listed critical system. The owners' tasks section (p5) only restates who owns what, but the access management procedure (p7) records that information owners assess and approve access rights.
- **own-nordkade-information-security-baseline-2:5.1** conform (B5): The risk analysis states it is carried out yearly (last in June 2026), describes a method with 1–4 scales for likelihood and impact and an acceptance threshold, and records the results in a risk table with treatment decisions, owners and acceptance.
- **own-nordkade-information-security-baseline-2:5.2** conform (B5): The risk table records a treatment decision, owner and target date for each of R1, R2 and R3, the only risks scoring above the accepted level of 8. The analysis also states that the risk owners accepted the remaining risk in writing, including for these three.
- **own-nordkade-information-security-baseline-2:6.3** conform (B2): The access management procedure requires that all accounts are blocked on the last working day, triggered by HR's leaver notice, for both departing employees and ended hire assignments. Laptop and access pass are handed in the same day at the service desk, so revocation and equipment recovery are both covered.
- **own-nordkade-information-security-baseline-2:7.1** conform (B2): The access management procedure documents how rights are requested, approved and granted, changed on a role change, and revoked on departure, with rights limited to what the function needs. The audit findings on authorisation reviews and the missing 2FA on admin accounts concern matters outside this question.
- **own-nordkade-information-security-baseline-2:8.1** conform (B3): The backup policy shows nightly backups of the listed critical systems, a weekly copy on offline tape kept off-site, 60-day retention, and a restore test on 18 March 2026 recorded in a test report. The continuity plan (p6) states 30 days instead of 60; both meet the 30-day minimum, so this inconsistency should be aligned but does not leave the requirement uncovered.
- **own-nordkade-information-security-baseline-2:9.1** conform (B6): The register states that a processing agreement is concluded with all 14 processors, each listed as concluded, and that all ICT contracts contain security and confidentiality provisions. This covers the elements of the question.
- **own-nordkade-information-security-baseline-2:9.2** conform (B6): The register records that all five critical suppliers were assessed in 2026 using their assurance report and a questionnaire, with an outcome per supplier. Contracts and processor agreements provide the agreed arrangements.
- **own-nordkade-information-security-baseline-2:10.1** conform (B4): The incident and data breach procedure covers reporting, handling, assigned roles, a low/medium/high classification and notification to the data protection authority within 72 hours where legally required. As observations for the audit, the three levels have no stated criteria and only the data breach notification duty is described.
- **own-nordkade-information-security-baseline-2:10.2** conform (B4): The incident procedure requires every incident to be recorded in the incident register with cause, consequences and measures taken, and has the CISO review the lessons quarterly with the ICT team on the basis of that register. No passage shows a lapse; the audit remark about missing cause analysis (p6) concerns audit findings, not incidents, and the register itself is not among the documents.
- **own-nordkade-information-security-baseline-2:11.1** conform (B8): The 2026 internal audit report shows an audit carried out under the 2026 audit plan by two Concerncontrol auditors who do no work for the ICT team, with the findings recorded in chapter 3. The scope is described as the three critical systems; the documents do not set out whether this covers the whole baseline, which the auditor may wish to confirm.

## How these runs were made

Five fresh scans (notebook 2), each in its own workspace, then scanned again in the same workspace after
the final comparison prompt (compare-4, `lab.rescan_run`): every unchanged request came from the
workspace's stored answers and only the comparison was asked again, so the tokens in the table are those
of the comparison. A last rescan on the final code (two fixes to how duplicate listings are merged, after an independent review) made no model call and gave the same result. Summary and why: [own standard, 25 December](eval-2026-12-25-own-standard.md).

## How to run

Notebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer prompt and its hash are in `notebooks/generated/municipality/writer-log.json`. The runs are fresh workspaces on one local instance, each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.
