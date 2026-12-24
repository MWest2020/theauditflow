# Nordkade Information Security Baseline 2.1

Published by the Nordkade Standards Council. **Fictional.** This framework was invented for the
evaluation of this repository: it is not a real standard, it paraphrases none, and every sentence in it
was written for this test. It stands in for a customer's own licensed standard in the
"bring your own standard" evaluation (`docs/reference/own-standards.md`).

## Contents

1 Scope ........................................ 2
2 Normative references ......................... 2
3 Terms and definitions ........................ 2
4 Governance ................................... 3
5 Risk management .............................. 3
6 People ....................................... 4
7 Access ....................................... 4
8 Operations ................................... 5
9 Suppliers .................................... 6
10 Incidents and continuity .................... 6
11 Evaluation and improvement .................. 7

## Foreword

This second edition replaces edition 2.0. Requirements are stated with "shall"; notes are informative.

## 1 Scope

This baseline sets requirements for the protection of information and the continuity of services in
organisations of any size. Organisations may exclude a requirement only with a recorded justification.

## 2 Normative references

There are no normative references in this baseline.

## 3 Terms and definitions

**Information owner**: the person accountable for a set of information and the decisions about it.

**Critical system**: a system whose unavailability for more than one working day stops a core service.

## 4 Governance

### 4.1 Security policy

The organisation shall have an information security policy approved by its top management. The policy
shall be reviewed at least once every year and after a significant change, and shall be communicated to
all staff.

### 4.2 Roles and responsibilities

The organisation shall assign a named person responsible for information security, and shall record the
responsibilities of information owners for each critical system.

### 4.3 Security objectives

The organisation shall set measurable information security objectives each year and shall record
progress against them at least twice a year.

## 5 Risk management

### 5.1 Risk assessment

The organisation shall carry out an information security risk assessment at least once a year, using a
documented method with criteria for likelihood and impact, and shall record the results.

### 5.2 Risk treatment

For every risk above the accepted level the organisation shall record a treatment decision, an owner and
a target date, and the risk owner shall approve the remaining risk.

## 6 People

### 6.1 Screening

Before granting access to confidential information the organisation shall verify the identity and
relevant references of new staff and contractors, proportionate to the role.

### 6.2 Awareness training

All staff shall complete information security awareness training when they join and at least once a
year after that. The organisation shall keep a record of completion.

### 6.3 Leavers

When employment or a contract ends, the organisation shall revoke all access on the last working day
and recover company equipment.

## 7 Access

### 7.1 Access policy

The organisation shall document rules for granting, changing and revoking access, based on the need to
know.

### 7.2 Multi-factor authentication

Multi-factor authentication shall be required for remote access and for every administrator account.

### 7.3 Access review

Owners of critical systems shall review user access rights at least every six months and shall record
the review and the changes made.

### 7.4 Privileged accounts

Administrator rights shall be limited to named persons, granted per system, and shall not be used for
daily work such as e-mail.

## 8 Operations

### 8.1 Backup

Backups of critical systems shall be made daily, kept for at least 30 days, and stored with one copy
off-site or offline. A restore shall be tested at least once a year and the result recorded.

### 8.2 Logging and monitoring

Security-relevant events of critical systems shall be logged, the logs kept for at least six months, and
reviewed for signs of misuse.

### 8.3 Vulnerability management

Security updates rated critical shall be installed within 14 days of release. The organisation shall
keep an overview of systems that cannot be updated and the measures taken for them.

### 8.4 Change management

Changes to critical systems shall be recorded, assessed for risk and approved before they are made, and
emergency changes shall be reviewed afterwards.

## 9 Suppliers

### 9.1 Supplier agreements

Agreements with suppliers that process the organisation's information shall contain security and
confidentiality requirements, and for personal data a processing agreement.

### 9.2 Supplier monitoring

The organisation shall assess its critical suppliers at least once a year against the agreed
requirements and record the outcome.

## 10 Incidents and continuity

### 10.1 Incident response

The organisation shall have a documented procedure for reporting and handling security incidents, with
roles, a classification of severity and the duty to notify authorities where the law requires it.

### 10.2 Incident records

Every security incident shall be recorded with its cause, impact and the measures taken, and lessons
learned shall be reviewed.

### 10.3 Continuity plan

The organisation shall maintain a continuity plan for its critical systems with recovery time
objectives, and shall test the plan at least once a year.

## 11 Evaluation and improvement

### 11.1 Internal audit

The organisation shall carry out internal audits of this baseline at least once a year, according to a
plan, by auditors who do not audit their own work, and shall record the findings.

### 11.2 Management review

Top management shall review the information security management at least once a year, covering at
least incidents, audit findings, risks and the status of objectives, and shall record its decisions.

### 11.3 Corrective action

For every nonconformity the organisation shall record the cause, the corrective action, a responsible
person and a deadline, and shall check that the action was effective.

## Annex A (informative) Relation to edition 2.0

Edition 2.1 adds requirement 7.4 and the yearly restore test in 8.1.
