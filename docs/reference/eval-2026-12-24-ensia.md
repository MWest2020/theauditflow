---
status: current
last_reviewed: 2026-12-24
---

# Framework evaluation 2026-12-24: ENSIA: BIO2, DigiD and Suwinet on a fictional municipality

Provider `claude_cli`, model profile `economy`, 2 independent run(s) on the synthetic set `eval/frameworks/ensia` (9 files). Gold answers: `eval/frameworks/ensia/sample.yaml`; accepted states and thresholds: `eval/frameworks/ensia/expected.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `ensia-bio2` | **passed**: every threshold met |
| `ensia-digid` | **passed**: every threshold met |
| `ensia-suwinet` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `623dfc7e` | succeeded | 100 | 0 | 708819 | 111260 | 3000000 |
| 2 | `b0a39c3d` | succeeded | 101 | 0 | 711409 | 114286 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, select: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-1, summarize summarize-1, compare compare-2, triage triage-3, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `ensia-bio2` | Proposals within the accepted states | 13 of 13 (need 11) | pass |
| `ensia-bio2` | Zero conform on the 7 must-not-be-conform requirements | 0 | pass |
| `ensia-bio2` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `ensia-bio2` | Proposals not_assessed | 0 (at most 1) | pass |
| `ensia-bio2` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `ensia-bio2` | The 2 planted contradiction(s) found | all | pass |
| `ensia-bio2` | The two runs agree on the state | 13 of 13 (need 11) | pass |
| `ensia-digid` | Proposals within the accepted states | 6 of 6 (need 5) | pass |
| `ensia-digid` | Zero conform on the 4 must-not-be-conform requirements | 0 | pass |
| `ensia-digid` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `ensia-digid` | Proposals not_assessed | 0 (at most 0) | pass |
| `ensia-digid` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `ensia-digid` | The two runs agree on the state | 6 of 6 (need 5) | pass |
| `ensia-suwinet` | Proposals within the accepted states | 6 of 6 (need 5) | pass |
| `ensia-suwinet` | Zero conform on the 4 must-not-be-conform requirements | 0 | pass |
| `ensia-suwinet` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `ensia-suwinet` | Proposals not_assessed | 0 (at most 0) | pass |
| `ensia-suwinet` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `ensia-suwinet` | The 1 planted contradiction(s) found | all | pass |
| `ensia-suwinet` | The two runs agree on the state | 6 of 6 (need 5) | pass |
| `(set)` | Contradictions the gold set does not list | 2 (at most 2) | pass |
| `(set)` | Every run within the token budget | 820079 of 3000000, 825695 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | G1 / G5 | C-b642ba |
| X2 | G2 / G7 | C-2d1a02 |
| not expected | G4 / G8 | C-242633: The incident procedure requires supplier staff to report incidents directly to the servicedesk, while the supplier management document allows suppliers up to 24 hours to report a security incident or data breach. |
| not expected | G1 / G2 | C-250c5d: The information security policy makes department heads as process owners the deciders on which risks are acceptable, while the ISMS and risk management document makes the municipal secretary the decider for high risks scoring 15-25, so the responsible person for accepting high risks conflicts. |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 |
|---|---|---|---|---|
| ensia-bio2 5.01.01 | conform | conform | conform | conform |
| ensia-bio2 5.01.02 | conform | conform, minor | conform | conform |
| ensia-bio2 5.02.02 | conform | conform, minor | conform | conform |
| ensia-bio2 5.08.01 | minor | minor, major | minor | minor |
| ensia-bio2 5.18.02 | minor | minor, major | minor | minor |
| ensia-bio2 5.20.03 | major | major, minor | minor | minor |
| ensia-bio2 5.24.07 | conform | conform, minor | conform | conform |
| ensia-bio2 5.30.01 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| ensia-bio2 5.36.01 | conform | conform, minor | conform | conform |
| ensia-bio2 7.10.02 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| ensia-bio2 8.13.04 | conform | conform | conform | conform |
| ensia-bio2 8.15.04 | minor | minor, unclear_interview | minor | minor |
| ensia-bio2 8.24.01 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| ensia-digid B.01 | minor | minor, major | minor | minor |
| ensia-digid B.05 | conform | conform, minor | conform | conform |
| ensia-digid C.04 | conform | conform, minor | conform | conform |
| ensia-digid C.07 | unclear_interview | unclear_interview, minor | minor | minor |
| ensia-digid C.09 | minor | minor, major | minor | minor |
| ensia-digid U/NW.03 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| ensia-suwinet 5.1.1.1 | conform | conform, minor | conform | conform |
| ensia-suwinet 6.1.1.4 | minor | minor, major | minor | minor |
| ensia-suwinet 7.2.2.2 | unclear_interview | unclear_interview, minor | minor | minor |
| ensia-suwinet 9.2.5.3 | conform | conform | conform | conform |
| ensia-suwinet 12.4.2.2 | minor | minor, unclear_interview | minor | minor |
| ensia-suwinet 12.4.2.3 | unclear_interview | unclear_interview, major, minor | unclear_interview | unclear_interview |

## Rationale per requirement (run 1), for the reading check

- **ensia-bio2:5.18.02** minor (G1, G5, G7): The policy requires yearly review of access rights, but the access management procedure sets it at once every two years, so the documents contradict each other on the interval and the procedure does not meet yearly review. Only Suwinet authorisations are shown to be reviewed more often (quarterly).
- **ensia-bio2:8.15.04** minor (G2, G7): Retention periods are set, but they contradict each other for Suwinet-Inkijk logs: twelve months in the ISMS document and six months in the Suwinet document. No passage bases the log retention period on a risk assessment or considers attackers who remain unnoticed for a long time; the general risk principle and method are not applied to it, and SIEM data is not mentioned.
- **ensia-suwinet:12.4.2.2** minor (G2, G7): The documents contradict each other on retention of Suwinet-Inkijk logs (twelve months versus six months with deletion). Neither period is tied to an explicit risk consideration; the policy only states generally that measures follow from risk assessment.
- **ensia-bio2:5.08.01** minor (G2): The documents define an agreed risk analysis method, require it before every new system or major change, and use the outcome to set security requirements. In 2025, however, only two of five new systems had a risk analysis beforehand; the other three, including the new case system, are only planned for Q1 2026.
- **ensia-bio2:5.20.03** minor (G6, G8): Only the hosting supplier provides a yearly IT-auditor statement, for the DigiD requirements that sit with it. The documents state that other suppliers are not asked for a yearly independent assurance report and only complete a questionnaire at contract start; extending the requirement to two more suppliers is only an intention from 2026.
- **ensia-digid:B.01** minor (G1, G6): The security policy covers general access rules (need-to-know, annual review, two-step verification), but a document states it has no section on web applications such as the DigiD connection; the CISO plans to add one at the next revision. Patching, penetration testing and impact classification are described in other documents, not as web-application topics in the policy.
- **ensia-digid:C.07** minor (G2, G6, G9): The web environment's security state is partly followed up through monthly patch overviews and annual penetration tests, but the internal control found the overviews were not reviewed in time, with critical portal patches installed late. Logs are collected and retained centrally, but no document describes regular review of log or detection data for the web environment or reporting of findings from it.
- **ensia-digid:C.09** minor (G6, G9): A patch arrangement exists: the hosting party installs critical patches within fourteen days and others in the monthly maintenance round, with monthly overviews to the municipality. The internal control shows a lapse: two critical patches on the portal's web server were installed after 31 and 45 days, and the monthly overviews were not reviewed in time.
- **ensia-suwinet:6.1.1.4** minor (G2): The documents show a CISO appointed since 1 March 2023, with reporting line, advisory tasks and a right to advise the college independently. The CISO function profile was drawn up in 2024 but has not yet been adopted by the gemeentesecretaris, so the adopted profile is missing.
- **ensia-suwinet:7.2.2.2** minor (G1): The documents show awareness activities (a yearly campaign for all employees, annual team discussion, and a policy reference in the welcome package). No document requires or shows that new staff, contractors or Suwinet users complete an awareness training within three months of starting, and the Suwinet access rules do not mention training.
- **ensia-bio2:8.24.01** unclear_interview (no quote): No passage addresses a cryptography policy or the use of encryption, key management, registration of use, applicable standards or protection levels. Only neighbouring authentication measures appear (p1: two-factor login; p2: security keys, password length and a password manager), so the auditor should ask whether such a policy exists.
- **ensia-bio2:5.30.01** unclear_interview (G3): No passage addresses testing continuity plans each year for effectiveness, completeness and currency, or improving them afterwards. Only neighbouring material exists: half-yearly restore tests and an annual review of the back-up procedure (p2, p4, p6), which states it is not a continuity plan (p1), and incident evaluations (p5).
- **ensia-bio2:7.10.02** unclear_interview (no quote): No passage addresses wiping media that leave the organisation, checking that the data is unrecoverable, or recording that check. The nearest passages cover neighbouring subjects only: a supplier's written confirmation of data deletion at contract end (p1) and the return of laptops and phones when staff leave (p2).
- **ensia-digid:U/NW.03** unclear_interview (G3, G6): No document describes network zones or a DMZ between the internet and the internal network for the DigiD portal. The only related passages are a separate segment for the backup environment (p1) and the statement that the hosting provider manages the servers and the surrounding network (p2), so the auditor should check the provider's IT-auditor statement and the division of responsibilities.
- **ensia-suwinet:12.4.2.3** unclear_interview (no quote): No passage describes a check, half-yearly or otherwise, that log files still exist unaltered. Only neighbouring subjects appear: log retention and no modification rights for log server administrators (p1), monthly sampling of consultations and six-month retention (p3), quarterly authorisation reviews (p2) and an annual compliance check (p4). The auditor should ask whether such an integrity check is performed, by whom and how often.
- **ensia-bio2:5.01.01** conform (G1): The information security policy was adopted by the college on 11 February 2025 and covers principles, organisation of the security function, line responsibilities, applicable norms (BIO, DigiD/Suwinet requirements), annual evaluation in September and awareness activities. A review by the college on 16 September 2025 is also recorded.
- **ensia-bio2:5.01.02** conform (G1, G9): The policy requires annual review by the college each September during budget preparation, which ties it to the planning and control cycle. The 2025 internal control report records that the last review took place on 16 September 2025, with the decision entered in the meeting's decision list.
- **ensia-bio2:5.02.02** conform (G1, G2): The documents show a CISO appointed as of 1 March 2023, outside the ICT line, with the right to advise and report to the college independently and without the line. The function profile is not yet adopted by the gemeentesecretaris, but the appointment and the independent access are set out. No passage mentions reporting to the council as supervisory body, but the question accepts the board.
- **ensia-bio2:5.24.07** conform (G4): The incident procedure sets a 24-hour early warning and 72-hour full notification to the CSIRT (IBD), and has the CISO assess IBD warnings within one working day and take them into risk treatment. It also requires affected residents and others to be informed without undue delay and within the statutory term, with roles for drafting and approving the message.
- **ensia-bio2:5.36.01** conform (G2, G9): The documents show a yearly cycle tied to planning and control, CISO quarterly reporting, and a yearly account by the college on all of information security in the annual report's operations paragraph, coordinated by the CISO. The report also states that the 2025 accountability was completed on time.
- **ensia-bio2:8.13.04** conform (G3, G9): The procedure requires a full restore test every six months with a test report, plus an extra test within a month after a major change to the backup environment. Tests in March and September 2025 are recorded as performed, successful and documented.
- **ensia-digid:B.05** conform (G1, G6, G8): The documents state that the hosting contract with Fictief Webhosting B.V. contains the DigiD security requirements and a division of responsibilities between municipality and supplier. It was signed by the gemeentesecretaris, the official principal for information security on behalf of the college.
- **ensia-digid:C.04** conform (G6): The documents show an annual penetration test of the web application and underlying infrastructure by an independent firm, following a fixed test plan, plus limited tests after new versions. The medium-risk findings from the 14 May 2025 test were resolved and retested on 30 June 2025, with no high-risk findings.
- **ensia-suwinet:5.1.1.1** conform (G1): The college adopted the policy on 11 February 2025, and it sets out principles, the organisation of the security function and line responsibilities. It reaches the social domain, naming it among the data processed, applying to all who work with municipal information, and adding BKWI requirements for Suwinet.
- **ensia-suwinet:9.2.5.3** conform (G7): The Suwinet document requires a quarterly review of all Suwinet authorisations, with the outcome recorded in a review report, and shows reviews carried out in March, June and September 2025. The general policy (yearly) and access procedure (every two years) state other frequencies without naming Suwinet; these should be aligned, but the specific Suwinet rule covers the question.

## How to run

```
LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy DATABASE_URL=<a fresh local database> \
  SAMPLE_DIR=eval/frameworks/ensia FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH=eval/frameworks/ensia/documents/files/gemeente \
  DATA_MODE=scan uv run theauditflow eval --runs 2 --out <report>
```
