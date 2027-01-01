# Incident Response Procedure

Kestrel Ledger B.V.
Version 1.3. Approved by the CEO on 6 March 2026.
Owner: Security and Privacy Officer.

## 1 Reporting

Anyone who notices something that may be a security event reports it at once in the #security channel or to the Security and Privacy Officer by phone; reporting without blame is encouraged.

## 2 Roles

The Security and Privacy Officer is the incident lead; the CTO stands in. The incident lead forms a response team, informs the CEO of every high or critical incident within two hours, and informs customers when their data is affected.

## 3 Assessing events

The incident lead assesses every reported event within four hours against the criteria below and records whether it is an incident, and with which priority.

| Priority | Criteria |
|---|---|
| Critical | Customer data of several customers exposed, or the service down for everyone |
| High | Customer data of one customer exposed, or an account of staff taken over |
| Low | An attempt that failed, or a weakness without known misuse |

## 4 Handling

Each incident is handled in the steps of this section (contain, investigate, fix, recover, close) and recorded in the incident register. A personal data breach is reported to the Dutch Data Protection Authority within 72 hours where the law requires it.

## 5 Learning

After every high or critical incident the team discusses what can be learned in the weekly engineering meeting; the lessons are not recorded.

## 6 Contacts

The contacts at the Dutch Data Protection Authority, the police cybercrime desk, the national CERT and the cloud provider's security team are listed in annex 2; the list was last checked on 5 November 2026.

## Annex 1: incident register 2026 (summary of 10 November 2026)

In 2026 staff reported 23 events through the #security channel; six of them were treated as incidents.

| Id | Date | Priority | What happened |
|---|---|---|---|
| INC-2026-01 | 14 January | High | Support employee's mailbox taken over by phishing; password reset, sessions revoked |
| INC-2026-02 | 2 March | Low | Failed brute-force attempt on the login page |
| INC-2026-03 | 29 April | High | Invoice of one customer visible to another customer for ten minutes |
| INC-2026-04 | 11 June | Low | Laptop left on a train, found and returned |
| INC-2026-05 | 19 August | Low | Library with a known weakness in production |
| INC-2026-06 | 7 October | Low | Phishing e-mail reported by nine employees, nobody clicked |

Of the six incidents in 2026, four are recorded with all steps; for INC-2026-03 and INC-2026-05 only the report and the closing date are recorded.
