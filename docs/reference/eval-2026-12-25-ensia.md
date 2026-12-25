---
status: current
last_reviewed: 2026-12-25
---

# Framework evaluation 2026-12-25: ENSIA: BIO2, DigiD and Suwinet on a fictional municipality

Provider `claude_cli`, model profile `economy`, 5 independent run(s) on the synthetic set `eval/frameworks/ensia` (9 files). Gold answers: `eval/frameworks/ensia/sample.yaml`; accepted states and thresholds: `eval/frameworks/ensia/expected.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `ensia-bio2` | **passed**: every threshold met |
| `ensia-digid` | **passed**: every threshold met |
| `ensia-suwinet` | **passed**: every threshold met |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `648da239` | succeeded | 15 | 0 | 75465 | 14448 | 3000000 |
| 2 | `a4f121cc` | succeeded | 15 | 0 | 77364 | 13843 | 3000000 |
| 3 | `3e191254` | succeeded | 15 | 0 | 77119 | 14907 | 3000000 |
| 4 | `70fc1d3c` | succeeded | 15 | 0 | 73986 | 12884 | 3000000 |
| 5 | `194106c4` | succeeded | 15 | 0 | 76289 | 12992 | 3000000 |

The calls and tokens in the table above are those of the rescans (the comparison only). The first scans of the same runs, which read everything:

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `0c8d60f0` | succeeded | 106 | 0 | 739750 | 122629 | 3000000 |
| 2 | `6319aaf6` | succeeded | 106 | 0 | 740305 | 121379 | 3000000 |
| 3 | `20c94941` | succeeded | 106 | 0 | 732949 | 123830 | 3000000 |
| 4 | `f1cd76fd` | succeeded | 106 | 0 | 744169 | 117132 | 3000000 |
| 5 | `7bd04306` | succeeded | 104 | 0 | 738754 | 122305 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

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
| `(set)` | Contradictions the gold set does not list | 1 (at most 2) | pass |
| `(set)` | Every run within the token budget | 89913 of 3000000, 91207 of 3000000, 92026 of 3000000, 86870 of 3000000, 89281 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | G1 / G5 | C-b642ba |
| X2 | G2 / G7 | C-2d1a02 |
| not expected | G8 / G4 | C-242633: The supplier management document requires suppliers to report incidents to the municipal service desk within 24 hours, while the incident procedure requires supplier employees to report them immediately to the service desk. |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|---|---|
| ensia-bio2 5.01.01 | conform | conform | conform | conform | conform | conform | conform |
| ensia-bio2 5.01.02 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-bio2 5.02.02 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-bio2 5.08.01 | minor | minor, major | minor | minor | minor | minor | minor |
| ensia-bio2 5.18.02 | minor | minor, major | minor | minor | minor | minor | minor |
| ensia-bio2 5.20.03 | major | major, minor | minor | minor | minor | minor | minor |
| ensia-bio2 5.24.07 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-bio2 5.30.01 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| ensia-bio2 5.36.01 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-bio2 7.10.02 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| ensia-bio2 8.13.04 | conform | conform | conform | conform | conform | conform | conform |
| ensia-bio2 8.15.04 | minor | minor, unclear_interview | minor | minor | minor | minor | minor |
| ensia-bio2 8.24.01 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| ensia-digid B.01 | minor | minor, major | minor | minor | minor | minor | minor |
| ensia-digid B.05 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-digid C.04 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-digid C.07 | unclear_interview | unclear_interview, minor | minor | minor | minor | minor | minor |
| ensia-digid C.09 | minor | minor, major | minor | minor | minor | minor | minor |
| ensia-digid U/NW.03 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |
| ensia-suwinet 5.1.1.1 | conform | conform, minor | conform | conform | conform | conform | conform |
| ensia-suwinet 6.1.1.4 | minor | minor, major | minor | minor | minor | minor | minor |
| ensia-suwinet 7.2.2.2 | unclear_interview | unclear_interview, minor | minor | minor | minor | minor | minor |
| ensia-suwinet 9.2.5.3 | conform | conform | conform | conform | conform | conform | conform |
| ensia-suwinet 12.4.2.2 | minor | minor, unclear_interview | minor | minor | minor | minor | minor |
| ensia-suwinet 12.4.2.3 | unclear_interview | unclear_interview, major, minor | unclear_interview | unclear_interview | unclear_interview | unclear_interview | unclear_interview |

## Rationale per requirement (run 1), for the reading check

- **ensia-bio2:5.18.02** minor (G1, G5, G7): The documents contradict each other on the review interval: the policy requires a yearly review by the system owner, while the access management procedure sets it at once every two years, which does not meet the yearly minimum. Only Suwinet authorisations have a more frequent (quarterly) review.
- **ensia-bio2:8.15.04** minor (G2, G7): Retention periods are set, but the documents contradict each other for Suwinet-Inkijk logs: twelve months in the ISMS document (p2) and six months in the Suwinet document (p5). No passage bases the log retention period on a risk assessment or considers attackers who stay unnoticed for a long time, and SIEM data is not mentioned; the general risk principle in p4 is not applied to log retention.
- **ensia-suwinet:12.4.2.2** minor (G2, G7): The documents contradict each other on the retention of Suwinet-Inkijk logs: twelve months in the ISMS (p3) versus six months followed by deletion in the Suwinet procedure (p5). Neither passage bases the retention period on an explicit risk consideration; the general risk-based principle (p4) and risk method (p1) are not applied to log retention.
- **ensia-bio2:5.08.01** minor (G2, G9): An agreed method exists and the documents require a risk analysis before new systems or major changes, with the outcome setting security requirements. In practice only two of the five new systems introduced in 2025 had one beforehand; the other three, including the new case system, are only planned for Q1 2026.
- **ensia-bio2:5.20.03** minor (G6, G8): Only the hosting supplier delivers a yearly IT auditor statement, covering its part of the DigiD requirements. The municipality states it does not currently require annual independent assurance reports from suppliers; other suppliers only complete a questionnaire at contract start, and extending the requirement from 2026 is only an intention.
- **ensia-digid:B.01** minor (G1, G6): The organisation states that its information security policy has no separate section on web applications such as the DigiD connection; this is only planned for the next revision. The policy covers general matters such as access, two-factor login and the DigiD requirements of Logius, and other documents handle portal access, patching and penetration tests, but the policy does not address web-application topics such as data classification or vulnerability management for the portal.
- **ensia-digid:C.07** minor (G2, G6, G9): The security state is partly followed through monthly patch overviews, annual penetration tests and quarterly incident reporting, but the internal check shows the patch overviews were not reviewed in time and critical patches were late. No passage describes regular review of log or detection data of the DigiD web environment with findings passed on for action; central logs are only said to be collected, retained and access-restricted (p4), and the sampling in p9 covers Suwinet-Inkijk only.
- **ensia-digid:C.09** minor (G6, G9): Patch terms and monthly reporting by the hosting party are defined (critical within 14 days, others in the monthly maintenance round). The internal control report shows a lapse: two critical patches on the portal's web server were installed after 31 and 45 days, and the monthly overviews were not reviewed in time; a follow-up through the monthly meeting is stated, but no passage shows it has proved effective.
- **ensia-suwinet:6.1.1.4** minor (G2): The documents show a CISO appointed as of 1 March 2023, with reporting line, advisory rights and tasks described. The CISO function profile was drawn up in 2024 but has not yet been adopted by the municipal secretary, so the adopted profile is missing.
- **ensia-suwinet:7.2.2.2** minor (G1): The documents provide for awareness through an annual campaign, yearly team discussions and a policy reference for new staff, but none requires or shows an awareness training completed within three months of starting. Neither the onboarding procedure (p4) nor the Suwinet access rules (p5) includes such training for staff, contractors or Suwinet users.
- **ensia-bio2:8.24.01** unclear_interview (no quote): No passage addresses cryptography or encryption, so there is nothing on when it is used, roles, key management, registration, standards or protection level. Neighbouring passages p1 (general security principles and the BIO framework) and p2 (login, second factor and passwords) do not cover a cryptography policy.
- **ensia-bio2:5.30.01** unclear_interview (no quote): No passage addresses continuity plans, their yearly testing by the process owner for effectiveness, completeness and currency, or improvements after such tests. The neighbouring passages cover back-up restore tests and their reporting (p2, p3, p7, p8), and p1 states that the back-up procedure is not a continuity plan; the general improvement cycle (p5) and incident evaluations (p6) do not concern continuity plan tests.
- **ensia-bio2:7.10.02** unclear_interview (no quote): No passage addresses wiping media that leave the organisation, checking that the data is unrecoverable, or recording that check. The neighbouring passages cover supplier deletion of data with written confirmation at contract end (p1) and collecting laptops and phones from leavers (p2); the auditor should ask how media are disposed of, returned or reused outside the organisation.
- **ensia-digid:U/NW.03** unclear_interview (no quote): No passage describes network zoning or a DMZ between the internet and the internal network for the DigiD web application. p1 only mentions a separate segment for the backup environment, and p2 only says the hosting supplier manages the web and database servers and the surrounding network, so the auditor should ask for the network design or supplier assurance.
- **ensia-suwinet:12.4.2.3** unclear_interview (no quote): No passage describes a periodic check, half-yearly or otherwise, that log files still exist unaltered. Neighbouring passages cover write protection and retention of logs (p3), monthly sampling of Suwinet queries (p4) and half-yearly restore tests (p2), none of which is this check; p3 and p4 also give different retention periods for Suwinet-Inkijk logs (12 versus 6 months), which is worth raising in the interview.
- **ensia-bio2:5.01.01** conform (G1): The information security policy was adopted by the college on 11 February 2025 and covers principles, the security function, line responsibilities, the applicable norms (BIO, Logius, BKWI), annual evaluation and awareness promotion. An internal control report also shows the college reviewed it on 16 September 2025.
- **ensia-bio2:5.01.02** conform (G1, G2, G9): The policy requires an annual review by the college in September during budget preparation, within a yearly cycle that the ISMS document aligns with planning and control. The internal control report records that the last review took place on 16 September 2025, with the outcome and a reference to the decision list.
- **ensia-bio2:5.02.02** conform (G1, G2): The documents show a CISO appointed as of 1 March 2023 with an explicit right to advise and report to the college independently, without going through the line, supported by the policy stating the CISO advises solicited and unsolicited and sits outside the ICT line. The unapproved job profile does not affect the appointment or the reporting right the question asks about.
- **ensia-bio2:5.24.07** conform (G4): The incident procedure sets CSIRT (IBD) notification of significant incidents as an early warning within 24 hours and a full report within 72 hours, and requires affected people to be informed without undue delay and within the legal term. It also sets how warnings and advisories from the IBD are assessed within one working day and followed up.
- **ensia-bio2:5.36.01** conform (G2, G9): The documents show an annual cycle aligned with planning and control, with quarterly CISO reports feeding the annual report. The college accounts each year for all of information security in the operational management paragraph of the annual report, based on the ENSIA self-assessment and CISO reports, with the CISO coordinating its drafting.
- **ensia-bio2:8.13.04** conform (G3, G9): The procedure requires a restore test every six months with a test report, plus an extra test within a month after a major change to the backup environment, and records successful tests on 18 March and 23 September 2025. The internal control report confirms both were performed and recorded.
- **ensia-digid:B.05** conform (G6, G8): The documents show that the contract with the hosting provider contains the DigiD security requirements and a division of tasks, and that the gemeentesecretaris, the top civil servant, signed it on 3 June 2024. The late patching (p12) and the missing web application paragraph in the security policy (p2) do not concern whether the contract holds the requirements or who agreed them.
- **ensia-digid:C.04** conform (G6): The documents show an annual penetration test by an independent firm covering the web application and underlying infrastructure, following a fixed test plan, plus limited tests after new portal versions. The medium findings of the 14 May 2025 test were resolved and retested on 30 June 2025, and there were no high findings.
- **ensia-suwinet:5.1.1.1** conform (G1): The college adopted the information security policy on 11 February 2025, and it sets out principles, the organisation of the security function and line responsibilities. It reaches the social domain by naming data processed there, applying to all staff and suppliers, and setting additional requirements for Suwinet.
- **ensia-suwinet:9.2.5.3** conform (G7): The Suwinet document requires a quarterly check of all Suwinet authorisations with the outcome recorded in a control report, and shows checks carried out in March, June and September 2025, with December planned. The general policy (p1, yearly) and access procedure (p2, every two years) state other frequencies for systems in general, which should be aligned, but the Suwinet-specific rule is stricter than the half-year requirement.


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
  SAMPLE_DIR=eval/frameworks/ensia FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH=eval/frameworks/ensia/documents/files/gemeente \
  DATA_MODE=scan uv run theauditflow eval --runs 5 --dump <folder> --out <report>
```
