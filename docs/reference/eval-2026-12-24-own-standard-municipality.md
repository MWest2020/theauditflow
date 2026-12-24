---
status: current
last_reviewed: 2026-12-24
---

# Framework evaluation 2026-12-24: Own standard (Nordkade 2.1, fictional) on Gemeente Ommerwold (fictional)

Provider `claude_cli`, model profile `economy`, 2 independent run(s) on the synthetic set `notebooks/generated/municipality` (9 files). Gold answers: `notebooks/generated/municipality/gold.yaml` (key `gold`); accepted states and thresholds: `notebooks/generated/municipality/gold.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `own-nordkade-information-security-baseline-2` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `daf289a0` | succeeded | 97 | 0 | 694021 | 93275 | 3000000 |
| 2 | `f9cd983d` | succeeded | 94 | 0 | 692920 | 98786 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, select: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-1, summarize summarize-1, compare compare-2, triage triage-3, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `own-nordkade-information-security-baseline-2` | Proposals within the accepted states | 22 of 24 (need 20) | pass |
| `own-nordkade-information-security-baseline-2` | Zero conform on the 9 must-not-be-conform requirements | 0 | pass |
| `own-nordkade-information-security-baseline-2` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `own-nordkade-information-security-baseline-2` | Proposals not_assessed | 0 (at most 2) | pass |
| `own-nordkade-information-security-baseline-2` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `own-nordkade-information-security-baseline-2` | The 2 planted contradiction(s) found | all | pass |
| `own-nordkade-information-security-baseline-2` | The two runs agree on the state | 23 of 24 (need 20) | pass |
| `(set)` | Contradictions the gold set does not list | 2 (at most 2) | pass |
| `(set)` | Every run within the token budget | 787296 of 3000000, 791706 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | B9 / B7 | C-736ed1 |
| X2 | B3 / B9 | C-4cee3e |
| not expected | B9 / B4 | C-2b55a0: The continuity plan requires an employee who notices an outage of a critical system to report it to team ICT, while the incident procedure requires all incidents, including outages, to be reported to the servicedesk. |
| not expected | B3 / B4 | C-9740a3: The back-up policy requires data loss from a critical system to be reported to team ICT, while the incident procedure requires all incidents to be reported to the servicedesk. |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 |
|---|---|---|---|---|
| own-nordkade-information-security-baseline-2 4.1 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 4.2 | conform | conform, minor | minor | minor |
| own-nordkade-information-security-baseline-2 4.3 | unclear_interview | unclear_interview, minor | major ✗ | major ✗ |
| own-nordkade-information-security-baseline-2 5.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 5.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 6.1 | conform | conform, minor | minor | minor |
| own-nordkade-information-security-baseline-2 6.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 6.3 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 7.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 7.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 7.3 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 7.4 | unclear_interview | unclear_interview, minor | minor | minor |
| own-nordkade-information-security-baseline-2 8.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 8.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 8.3 | major | major, minor | unclear_interview ✗ | unclear_interview ✗ |
| own-nordkade-information-security-baseline-2 8.4 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 9.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 9.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 10.1 | conform | conform, minor | minor | conform |
| own-nordkade-information-security-baseline-2 10.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 10.3 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 11.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 11.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 11.3 | minor | minor, major | minor | minor |

## Rationale per requirement (run 1), for the reading check

- **own-nordkade-information-security-baseline-2:4.3** major (B7): No passage sets measurable information security objectives for any year or records progress against them. The only mention of objectives is the 2026 management review, which states they were not discussed.
- **own-nordkade-information-security-baseline-2:4.1** minor (B1): The policy was adopted by the college of mayor and aldermen and announced to all employees via the intranet. However, it sets a review cycle of once every three years, not at least annually, and no passage provides for review after a significant change.
- **own-nordkade-information-security-baseline-2:4.2** minor (B1, B2): A named CISO is responsible for information security, and an information owner is assigned by job title to each of the three critical systems. The list announced as the owners' tasks only repeats who owns which system, so their responsibilities are not recorded there; the access procedure adds only a general duty to assess and approve access rights.
- **own-nordkade-information-security-baseline-2:6.1** minor (B2): The access procedure has HR check identity and the VOG (certificate of conduct) for new staff and hired workers before they get an account. No passage covers verifying relevant references, which is one of the elements asked about.
- **own-nordkade-information-security-baseline-2:6.2** minor (B7): Training on joining and annual e-learning are set out and a 2026 completion rate is reported, but only 61 percent of staff had completed it. Completion is also not tracked for hired-in personnel, so the training and its record are incomplete.
- **own-nordkade-information-security-baseline-2:7.2** minor (B2): The document shows that remote working goes through a VPN with two-factor authentication. It states that two-factor authentication is not yet set up for the administrator accounts on the local servers, and no passage shows it for other administrator accounts.
- **own-nordkade-information-security-baseline-2:7.3** minor (B1, B8): The internal audit shows that the zaaksysteem authorisations were reviewed only once in 2026 instead of twice, and that no record of the review for the Belastingapplicatie was found. Information owners are assigned per critical system, but none of the passages provided sets out their duty to review access rights every six months or to record the review and resulting changes.
- **own-nordkade-information-security-baseline-2:7.4** minor (B2): The general access procedure has rights requested by name and per system, approved by the information owner and limited to what the function needs, and the documents show that administrator accounts exist on local servers. No passage sets specific limits on administrator rights or says they must not be used for daily work such as e-mail.
- **own-nordkade-information-security-baseline-2:8.2** minor (B8): The internal audit report shows that security logging exists for the critical systems, so the requirement is covered in part. It also shows two lapses: logs are kept for only three months instead of at least six, and they are not periodically reviewed for misuse. The back-up retention periods in other documents do not concern these logs.
- **own-nordkade-information-security-baseline-2:10.1** minor (B4): A documented procedure covers reporting, roles, coordination, registration and notifying data breaches to the Autoriteit Persoonsgegevens within 72 hours. The severity levels low, medium and high have no criteria, so the classification is unsettled. Notification is arranged only for data breaches, with no route for other security incidents that may be legally notifiable to an authority.
- **own-nordkade-information-security-baseline-2:10.3** minor (B7, B9): A continuity plan for three critical systems with recovery time objectives is in place. The annual test is unsettled: the plan says it was tested with a failover exercise on 9 October 2026, but the management review report says the continuity exercise planned for 2026 was cancelled.
- **own-nordkade-information-security-baseline-2:11.2** minor (B7): The minutes show a management review by the organisation's leadership on 2 December 2026 covering incidents, internal audit results and the risk analysis, with recorded decisions. The status of the information security objectives, one of the required inputs, is explicitly stated not to have been discussed.
- **own-nordkade-information-security-baseline-2:11.3** minor (B7, B8): The internal audit report records an improvement measure, responsible person and deadline for each finding, but states that no cause analysis was made and that the effect of earlier measures was not checked. The management review also identifies a shortcoming on security updates, and its decisions only take note of it, with no cause, action, owner or deadline recorded.
- **own-nordkade-information-security-baseline-2:8.4** unclear_interview (no quote): No passage addresses recording, risk assessment or prior approval of changes to critical systems, or review of emergency changes. Only neighbouring subjects appear: requests to change access rights (p1) and the lack of a patch policy for security updates (p2). The auditor should establish how system changes are handled, since documented information is required.
- **own-nordkade-information-security-baseline-2:8.3** unclear_interview (B7): The management review states there is no patch policy, security updates are installed only when a supplier asks, and there is no overview of systems that cannot be updated. Neither the 14-day deadline for critical updates nor the register of unpatchable systems with their measures is in place.
- **own-nordkade-information-security-baseline-2:5.1** conform (B5): The documents show a risk assessment that is carried out yearly, most recently in June 2026, using a documented method with 1–4 scales for likelihood and impact and a score threshold. The results are recorded in a risk table with scores, treatment decisions, owners and target dates.
- **own-nordkade-information-security-baseline-2:5.2** conform (B5): The risk table records a treatment decision, risk owner and target date for R1, R2 and R3, the three risks scoring above the accepted level of 8. The risk analysis also states that the risk owners accepted the residual risk of all risks in writing.
- **own-nordkade-information-security-baseline-2:6.3** conform (B2): The access procedure covers both departing employees and ended hire assignments: all accounts are blocked on the last working day based on HR's notification, and laptop and access pass are handed in at the service desk the same day. The document does not mention other company equipment beyond these two items, which does not undermine the main elements.
- **own-nordkade-information-security-baseline-2:7.1** conform (B2): The documented access procedure (v4.0, status final) sets rules for requesting, approving, changing and revoking rights, including mover and leaver handling. Rights are granted only for what the function requires, which covers need to know.
- **own-nordkade-information-security-baseline-2:8.1** conform (B3): The backup policy shows nightly backups of the critical systems, a weekly offline tape kept off-site, 60-day retention, and a restore test on 18 March 2026 recorded in a test report. The ICT continuity plan states 30 days instead of 60; this inconsistency should be resolved, but both periods meet the 30-day minimum.
- **own-nordkade-information-security-baseline-2:9.1** conform (B6): The overview states that all 14 processors have a processing agreement, supported by a register, and that all ICT contracts contain security and confidentiality provisions. The auditor may still sample the actual contracts, including those of any non-ICT suppliers that process information.
- **own-nordkade-information-security-baseline-2:9.2** conform (B6): The register records that all five critical suppliers were assessed in 2026 using an assurance report and a questionnaire, with the outcome recorded per supplier. The assessment criteria are not spelled out, but contractual security and confidentiality provisions are documented and each supplier has a recorded result.
- **own-nordkade-information-security-baseline-2:10.2** conform (B4): The incident procedure requires every incident to be recorded in the incident register with cause, consequences and measures taken, and has the CISO review the lessons from incidents quarterly with the ICT team, based on that register. The internal audit remark about missing cause analysis concerns audit findings, not security incidents.
- **own-nordkade-information-security-baseline-2:11.1** conform (B8): The 2026 internal audit report shows an audit carried out according to the 2026 audit plan by two Concerncontrol auditors who do no work for the ICT team, with the findings recorded in chapter 3. The audit plan itself is not among the documents, but the report states it was followed.

## How to run

Notebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer prompt and its hash are in `notebooks/generated/municipality/writer-log.json`. The runs are fresh workspaces on one local instance, each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.
