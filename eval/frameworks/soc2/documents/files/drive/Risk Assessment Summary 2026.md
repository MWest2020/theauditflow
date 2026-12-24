# Risk Assessment Summary 2026

Brakvelde Analytics B.V.
Prepared by the Security Officer, 22 September 2026. Approved by the Management Board on 14 October 2026.

## 1 Method

The Security Officer runs the risk assessment once a year with the CTO, the Head of Customer Operations and the People Lead, and updates it after a serious incident or a large change. We look at risks to the confidentiality, integrity and availability of Brakvelde Insight and of customer data, and at risks to our commitments to customers.

Each risk is scored for likelihood and impact on a scale of 1 to 5, and the product of the two is its risk score. A score of 1 to 7 is low, 8 to 14 is medium and 15 to 25 is high. Every risk with a score of 15 or higher needs a treatment plan with an owner and a due date, approved by the Managing Director. A medium risk may be accepted by its owner with a written reason; low risks are accepted. The full register, with all 21 risks, is kept on the company drive.

## 2 Main risks in 2026

- R01 Ransomware or destruction of the production platform. Owner: CTO. Score 4 x 5 = 20, high. Treatment: encrypted backups in a second region, restore tests, limited administrator rights. Due: done; to be checked in the 2027 test.
- R02 Long outage at the hosting provider. Owner: CTO. Score 2 x 5 = 10, medium. Accepted: the platform runs in two zones and can be rebuilt in a second region.
- R03 Stolen credentials of an engineer. Owner: Security Officer. Score 3 x 5 = 15, high. Treatment: hardware security keys for all engineers. Due: 31 March 2027.
- R04 A customer sees data of another customer because of a software error. Owner: Lead Engineer. Score 2 x 5 = 10, medium. Treatment: automated tests on tenant separation in the pipeline.
- R05 Breach at a supplier that holds customer data. Owner: Security Officer. Score 3 x 4 = 12, medium. Treatment: supplier assessments, see section 3.
- R06 Wrong reports because of incorrect customer uploads. Owner: Product Owner. Score 3 x 3 = 9, medium. Accepted with import validation in place.
- R07 Dependence on two engineers for the recovery runbook. Owner: CTO. Score 3 x 4 = 12, medium. Treatment: train a third engineer in 2027.

## 3 Critical suppliers

The suppliers below handle customer data or are needed to run the service:

- Example Cloud Hosting GmbH (hosting of the production platform): SOC 2 Type II report last reviewed in May 2024.
- Example Support Desk Ltd (customer support tool, holds customer contact data): no security assessment on file.
- Example Payments B.V. (invoicing and card payments): ISO 27001 certificate checked at contract start in 2022.

All three have a signed data processing agreement.

## 4 Changes since 2025

The score of R03 went up from 12 to 15 after a phishing attempt aimed at engineers in June 2026. R07 is new. The risk of losing the office was removed, because all staff can work from home.

## 5 Next steps

The treatment plans of the high risks are followed in the quarterly security report to the Management Board. The next full assessment is planned for September 2027.
