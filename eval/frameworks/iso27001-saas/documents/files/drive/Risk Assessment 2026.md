# Risk Assessment 2026

Kestrel Ledger B.V.
Version 1.0, 14 September 2026. Approved by the CEO on 21 September 2026.
Owner: Security and Privacy Officer.

## 1 Method

Each risk is scored for likelihood and impact on a scale of 1 to 5; the risk score is likelihood times impact. Risks with a score of 12 or higher are above our acceptance level and need a treatment plan; risks below 12 may be accepted by the risk owner. Every risk has an owner, who decides on its treatment together with the Security and Privacy Officer.

The assessment is repeated every year in September and after a major change to the platform or the organisation; the results are kept in this document and in the risk register on the wiki. After the move of the production platform to two availability zones in February 2026 the affected risks were assessed again; that update is included here.

## 2 Risks and opportunities from the context

The risks and opportunities in this assessment start from the issues and interested parties in the ISMS Manual; each one is linked to the issue it comes from. The opportunities we chose to act on are certification as a sales argument towards accountancy firms, and single sign-on for customers.

## 3 Risk register (summary)

| Id | Risk | Score | Treatment | Owner |
|---|---|---|---|---|
| R1 | An employee account is taken over through phishing | 16 | Multi-factor authentication, awareness training | CTO |
| R2 | A vulnerable library reaches production | 12 | Dependency scanning on every build | CTO |
| R3 | One availability zone of the cloud provider fails | 10 | Accepted; the platform runs in two zones | CTO |
| R4 | An employee copies customer data out of the company | 15 | See below | CEO |
| R5 | A customer administration is shown to the wrong user | 15 | Tenant isolation tests in the pipeline | CTO |
| R6 | Loss of knowledge when a key engineer leaves | 12 | Runbooks and pairing | CTO |
| R7 | Test environments hold real customer data | 12 | Rule on test data being written | CTO |
| R8 | A supplier leaks customer data | 12 | Supplier assessments and contracts | Security and Privacy Officer |
| R9 | Old laptops with data are lost | 12 | Wiping procedure still to be arranged | Finance and HR lead |

For R4 there are no measures against customer data leaving the company through e-mail, file sharing or uploads; the CEO decided on 21 September 2026 not to take such measures before 2027.

## 4 Treatment and Statement of Applicability

The Statement of Applicability v1.1 lists all 93 Annex A controls with, for each, whether it applies, the reason, and whether it is implemented. Of the nine risks above the acceptance level, the risk owners have approved the remaining risk for six; for R4, R7 and R9 the approval is still open.

## 5 Progress of the treatment plan

Of the 14 treatment actions agreed in 2025, 9 are completed, 3 are in progress with a new date, and 2 are overdue without a new date: the hardware security keys for administrators and the yearly restore exercise with the customer success team.
