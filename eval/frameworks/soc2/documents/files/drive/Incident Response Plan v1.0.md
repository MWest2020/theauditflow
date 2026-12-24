# Incident Response Plan

Brakvelde Analytics B.V.
Version 1.0, 2 September 2025. Owner: Security Officer. Approved by the Management Board.

## 1 Purpose

This plan says what we do when the security of Brakvelde Insight, our customer data or our own systems may be at risk. It aims to limit the damage, restore normal service quickly, inform the people who need to know, and learn from what happened.

## 2 What counts as an incident

A security incident is any event that harms, or could harm, the confidentiality, integrity or availability of customer data or of our systems. Examples are a lost laptop, a phishing email that someone clicked, a customer who sees data of another customer, an account used by someone other than its owner, or an outage caused by an attack.

## 3 Reporting

Incidents come to light through reports by staff, customers or suppliers. Anyone who notices a possible security incident reports it within one hour to the Security Officer via the #security-incident channel or by phone. Customers report through the support address or their account manager; the support team passes such a report on to the Security Officer at once.

## 4 Roles

The Security Officer acts as incident lead, unless the Security Officer appoints someone else. The incident lead decides on the severity, keeps the incident record, and coordinates the response. The CTO supplies the engineers needed to contain and fix the incident. The Managing Director decides on communication to customers and the press. The Privacy Officer assesses whether personal data is involved.

## 5 Severity

The incident lead sets one of three severity levels and records it in the incident register:

- Low: no customer data involved and no effect on the service.
- High: customer data may be involved, or the service is degraded for several customers.
- Critical: customer data has been exposed or lost, or the service is down for all customers.

For High and Critical incidents the incident lead opens a call with the CTO and the Managing Director within one hour of the decision.

## 6 Response steps

1. Contain: stop the damage from spreading, for example by disabling an account, revoking keys or taking a component offline.
2. Investigate: find out what happened, which systems and which customers are affected, and keep the evidence.
3. Fix: remove the cause, such as a vulnerable component or a compromised credential.
4. Recover: bring the systems back to normal operation and check that they work as expected.
5. Close: the incident lead closes the incident when the cause is removed and the service is normal.

Every step is written down in the incident record with the time and the person who carried it out.

## 7 Communication

Customers whose data is affected by a confirmed incident are informed without undue delay, and at the latest within 48 hours of confirmation. When personal data is involved, the Privacy Officer decides whether the breach is reportable and notifies the Dutch Data Protection Authority within 72 hours where the law requires it. Only the Managing Director or someone appointed by the Managing Director speaks to the press.

## 8 After the incident

For every High or Critical incident the incident lead holds a post-incident review within ten business days. The review records the cause, what went well, what went wrong and the actions to prevent a repeat, each with an owner and a due date. Actions are tracked in the engineering backlog. The Security Officer reports all incidents and open actions to the Management Board every quarter.

## 9 Practice

The plan is practised once a year with a tabletop exercise led by the Security Officer.
