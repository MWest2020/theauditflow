---
status: current
last_reviewed: 2026-12-24
---

# Framework evaluation 2026-12-24: Own standard (Nordkade 2.1, fictional) on Brakel Metaalbewerking B.V. (fictional)

Provider `claude_cli`, model profile `economy`, 2 independent run(s) on the synthetic set `notebooks/generated/manufacturer` (8 files). Gold answers: `notebooks/generated/manufacturer/gold.yaml` (key `gold`); accepted states and thresholds: `notebooks/generated/manufacturer/gold.yaml`; rules: [framework evaluations](framework-evals.md).

| Pack | Result |
|---|---|
| `own-nordkade-information-security-baseline-2` | **not passed** |

| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |
|---|---|---|---|---|---|---|---|
| 1 | `3bd1e0e7` | succeeded | 101 | 0 | 597379 | 100907 | 3000000 |
| 2 | `b075223f` | succeeded | 100 | 0 | 603132 | 97675 | 3000000 |

Model ids: claims: claude-haiku-5-5, compare: claude-haiku-5-5, prepare: claude-haiku-5-5, select: claude-haiku-5-5, summarize: claude-haiku-5-5, triage: claude-sonnet-5-6. Prompt versions: claims claims-1, summarize summarize-1, compare compare-2, triage triage-3, prepare prepare-1, select select-1.

## Thresholds (run 1; agreement uses both runs)

| Pack | Threshold | Measured | Result |
|---|---|---|---|
| `own-nordkade-information-security-baseline-2` | Proposals within the accepted states | 22 of 24 (need 20) | pass |
| `own-nordkade-information-security-baseline-2` | Zero conform on the 11 must-not-be-conform requirements | 0 | pass |
| `own-nordkade-information-security-baseline-2` | Every conform proposal quotes one of its gold evidence documents | all | pass |
| `own-nordkade-information-security-baseline-2` | Proposals not_assessed | 0 (at most 2) | pass |
| `own-nordkade-information-security-baseline-2` | An interview question for the 0 requirements only an interview can settle | all | pass |
| `own-nordkade-information-security-baseline-2` | The 1 planted contradiction(s) found | X1 | fail |
| `own-nordkade-information-security-baseline-2` | The two runs agree on the state | 23 of 24 (need 20) | pass |
| `(set)` | Contradictions the gold set does not list | 0 (at most 2) | pass |
| `(set)` | Every run within the token budget | 698286 of 3000000, 700807 of 3000000 | pass |

## Contradictions (run 1)

| Expected | Documents | Found |
|---|---|---|
| X1 | C2 / C7 | no |

## Requirement states

| Requirement | Gold | Accepted | Run 1 | Run 2 |
|---|---|---|---|---|
| own-nordkade-information-security-baseline-2 4.1 | major | major, minor | unclear_interview ✗ | unclear_interview ✗ |
| own-nordkade-information-security-baseline-2 4.2 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 4.3 | major | major, minor | major | major |
| own-nordkade-information-security-baseline-2 5.1 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 5.2 | unclear_interview | unclear_interview, minor | major ✗ | major ✗ |
| own-nordkade-information-security-baseline-2 6.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 6.2 | major | major, minor | major | major |
| own-nordkade-information-security-baseline-2 6.3 | conform | conform, minor | minor | conform |
| own-nordkade-information-security-baseline-2 7.1 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 7.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 7.3 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 7.4 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 8.1 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 8.2 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 8.3 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 8.4 | major | major, minor | major | major |
| own-nordkade-information-security-baseline-2 9.1 | conform | conform, minor | minor | minor |
| own-nordkade-information-security-baseline-2 9.2 | conform | conform, minor | conform | conform |
| own-nordkade-information-security-baseline-2 10.1 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 10.2 | conform | conform, minor | minor | minor |
| own-nordkade-information-security-baseline-2 10.3 | minor | minor, major | minor | minor |
| own-nordkade-information-security-baseline-2 11.1 | unclear_interview | unclear_interview, minor | unclear_interview | unclear_interview |
| own-nordkade-information-security-baseline-2 11.2 | unclear_interview | unclear_interview, minor | minor | minor |
| own-nordkade-information-security-baseline-2 11.3 | unclear_interview | unclear_interview, minor | minor | minor |

## Rationale per requirement (run 1), for the reading check

- **own-nordkade-information-security-baseline-2:4.3** major (C1, C7): The management meeting minutes state that no information security objectives were set for 2026 and that no decision was taken. No document contains measurable objectives or progress records; the unapproved 2019 draft policy only lists general aims.
- **own-nordkade-information-security-baseline-2:5.2** major (C2, C4): The 2026 risk register lists eleven risks with only a description, consequence and free-text estimate, with no treatment decision, risk owner, target date or approval of remaining risk, and no accepted risk level appears in any document. The separate network for the machine PCs (p1) is an isolated measure, not a recorded risk treatment.
- **own-nordkade-information-security-baseline-2:6.2** major (C3): The staff handbook states that there is no information security training and that new employees only receive the house rules on paper. No document shows annual awareness training or a record of completion.
- **own-nordkade-information-security-baseline-2:8.4** major (C2): The handbook states that changes to systems are not recorded and that the external ICT partner carries them out directly on request. The ICT coordinator only decides whether a request goes to the partner; no risk assessment, formal approval before change, or after-the-fact review of emergency changes is described.
- **own-nordkade-information-security-baseline-2:4.2** minor (C1, C7): Henk Mulder is named as responsible for ICT security, but only in a 2019 policy that is still a draft and was never adopted by management. The same document states that system ownership has not been recorded, and no other document records information owners' responsibilities for the critical systems.
- **own-nordkade-information-security-baseline-2:5.1** minor (C4): An ICT risk assessment was made in March 2026 and its results are recorded in a risk register. However, the document states that risks were estimated from experience with no fixed scale for likelihood or impact, so the documented method with criteria is missing.
- **own-nordkade-information-security-baseline-2:6.3** minor (C2, C3): The documents arrange that all accounts are disabled on the last working day and that laptop, phone and pass are handed in, including for agency workers. However, operators use a shared account on the production machine PCs for which no rules are recorded, so it is unsettled how a leaver's access through that account is revoked (for example by changing the password).
- **own-nordkade-information-security-baseline-2:7.1** minor (C2, C7): The ICT handbook documents requesting, changing and revoking access for the office systems, with the manager stating what access is needed, but it states that no rules exist for the shared operator account on the production machine PCs. The management minutes also report the production manager working daily with an administrator account, although the handbook limits admin rights to the ICT coordinator and two partner staff.
- **own-nordkade-information-security-baseline-2:7.4** minor (C2, C7): The ICT handbook limits administrator rights to the ICT coordinator and two people at Twentse ICT Partners, with separate accounts not used for daily work. The management meeting minutes report a lapse: the production leader uses an administrator account daily, including for e-mail, and no change was agreed. The handbook also does not show that rights are granted per system.
- **own-nordkade-information-security-baseline-2:8.3** minor (C2): Office systems are patched monthly within 30 days of release, and no passage sets a 14-day limit for critical security updates. Systems that cannot be updated are covered: the Windows 7 machine PCs are listed in a separate overview and isolated in their own network without internet access.
- **own-nordkade-information-security-baseline-2:9.1** minor (C2, C5): Security and confidentiality clauses are recorded for Twentse ICT Partners and the Staalplan supplier, and processing agreements for Staalplan and the payroll bureau. No processing agreement is recorded for Twentse ICT Partners, although it holds a backup copy of the ERP and file server, which likely contain personal data. The register also does not show security or confidentiality requirements for the payroll bureau beyond its processing agreement.
- **own-nordkade-information-security-baseline-2:10.1** minor (C3, C6): Reporting to the ICT coordinator and basic handling are documented (incident log, staff handbook, and an outage plan with roles). There is no severity classification and no duty to notify authorities where legally required, and the handbook says so explicitly.
- **own-nordkade-information-security-baseline-2:10.2** minor (C6, C7): The 2026 log records cause, impact and measures for each of the five incidents and states that lessons are discussed quarterly in the management meeting. No lessons are recorded for any incident, and the ICT item of the 12 November 2026 management meeting, held nine days after the latest incident, shows no discussion of incidents or lessons.
- **own-nordkade-information-security-baseline-2:10.3** minor (C8): An adopted continuity plan covers the ERP system and the CAM server with recovery times of 4 and 8 hours, roles and a procedure. The plan itself states it has never been tested, so the annual test is missing and the recovery times are unproven; the restore test mentioned for backups is not a test of this plan.
- **own-nordkade-information-security-baseline-2:11.2** minor (C6, C7): Management discusses incident lessons quarterly, and the 12 November 2026 minutes (still a draft) record an ICT item on policy, the lack of 2026 objectives and account use. No document shows an annual information security review that also covers audit findings and risks, and the minutes record no decisions on the points raised.
- **own-nordkade-information-security-baseline-2:11.3** minor (C6, C7): The incident log records cause and measures per incident, but names no responsible person or deadline for the actions and shows no check that they were effective. No document describes a nonconformity or corrective action process, and the management meeting raises shortcomings, such as daily use of an administrator account, without agreeing any action.
- **own-nordkade-information-security-baseline-2:7.3** unclear_interview (C1, C2): No document addresses a periodic review of access rights by system owners, its six-month frequency or a record of it; only neighbouring subjects appear: requesting, changing and revoking rights (p1, p8) and administrator accounts (p3, p7). The 2019 policy also says system ownership has not been recorded, so the auditor should ask who owns the critical systems and whether any review takes place.
- **own-nordkade-information-security-baseline-2:11.1** unclear_interview (no quote): No passage addresses internal audits of the baseline: no audit plan, auditor independence or recorded findings. The only related material is an annual supplier assessment register (Leveranciersbeoordeling 2026.md, p1-p2), which is a neighbouring subject and does not cover internal audit.
- **own-nordkade-information-security-baseline-2:4.1** unclear_interview (C1, C7): The only security policy shown is a 2019 draft that the minutes of 12 November 2026 confirm was never approved by management or revised, and no decision was taken then. No approved information security policy, annual review or communication of a policy to staff appears; the approved staff handbook passages concern house rules, not such a policy.
- **own-nordkade-information-security-baseline-2:8.2** unclear_interview (no quote): No passage addresses logging of security events on critical systems, keeping those logs for at least six months, or reviewing them for misuse. Only neighbouring subjects appear: the manual incident log (p4, p5), 30-day back-up retention (p2) and a shared account on the machine PCs (p1). The auditor should ask whether any logging or log review takes place, for example at Twentse ICT Partners.
- **own-nordkade-information-security-baseline-2:6.1** conform (C3): The personnel handbook states that HR checks identity documents and requests references from the previous employer or staffing agency before a new employee or agency worker gets an account. This covers identity and reference verification before access; proportionality by role is not spelled out, and other contractors beyond agency workers are not mentioned.
- **own-nordkade-information-security-baseline-2:7.2** conform (C2): The ICT handbook states that remote access is only possible through a VPN with two-factor authentication and that all administrator accounts are protected with it, for both staff and the external IT partner. The minutes report the production manager using an administrator account for daily work, which concerns account use and holder list rather than multi-factor authentication, though the auditor may check that this account is covered.
- **own-nordkade-information-security-baseline-2:8.1** conform (C2): The ICT handbook shows nightly backups of ERP, file server and CAM server, 30-day retention, a copy in the ICT partner's data centre, and a restore test on 4 February 2026 recorded in a test report, which is not itself among the documents. The statement that the emergency plan has never been tested concerns that plan and its recovery times, not the backup restore test.
- **own-nordkade-information-security-baseline-2:9.2** conform (C5): A vastgesteld register records that the four critical suppliers were assessed in October 2026 against the agreements in their contracts, with an outcome per supplier. It defines what makes a supplier critical; the documents show one annual assessment cycle, which is what the snapshot can show.

## How to run

Notebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer prompt and its hash are in `notebooks/generated/manufacturer/writer-log.json`. The runs are fresh workspaces on one local instance, each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.
