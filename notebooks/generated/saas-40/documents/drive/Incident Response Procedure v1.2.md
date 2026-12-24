# Incident Response Procedure

**Fjordline Software B.V.**

| Document control | |
|---|---|
| Document owner | Lotte Brand, Security Officer |
| Approver | Ruben Okafor, CEO |
| Version | 1.2 |
| Date | 24 December 2026 |
| Status | Final |
| Classification | Internal |

## 1. Purpose

This procedure describes how security incidents at Fjordline Software B.V. are reported and handled. Annex A summarises the incidents registered in 2026.

## 2. Scope

Fjordline Software makes Fjordline Planner, a web application for staff scheduling used by care homes and retailers. The company has 40 staff, an office in Amersfoort and runs everything else in the cloud. This procedure applies to all staff and covers incidents affecting the application, company information, the cloud environment and the office.

## 3. Definitions

- **Security incident:** an event that harms, or threatens to harm, the confidentiality, integrity or availability of information or services.
- **Personal data breach:** a security incident leading to the loss, alteration, unauthorised disclosure of, or unauthorised access to personal data.
- **Incident lead:** the person who coordinates the handling of an incident from report to closure.

## 4. Key rules

Incidents go to the Security Officer, who is incident lead, and are classed P1 (critical), P2 (high) or P3 (low). A personal data breach is reported to the Dutch Data Protection Authority within 72 hours where the law requires it.

## 5. Roles

| Role | Responsibility in an incident |
|---|---|
| Security Officer (Lotte Brand) | Receives reports, acts as incident lead, assigns the priority and maintains the incident register |
| Head of Engineering (Sanne de Wit) | Handles the technical side of incidents involving Fjordline Planner or the cloud environment |
| HR lead (Joris Tan) | Supports the incident lead where staff matters are involved |
| CEO (Ruben Okafor) | Is informed of serious incidents |
| All staff | Report incidents and suspected incidents |

## 6. Procedure

### 6.1 Reporting

Anyone who notices or suspects an incident reports it to the Security Officer. The report states what happened, when it was noticed, which systems or information are involved and who is reporting. A reporter who is unsure whether something counts as an incident reports it anyway.

### 6.2 Classification

The incident lead assigns one of three priorities:

| Priority | Level | Guidance |
|---|---|---|
| P1 | Critical | Serious harm to customers or the company, for example exposure of customer data or an unavailable service |
| P2 | High | Significant harm or risk that is limited in extent |
| P3 | Low | Minor event with little or no effect on customers or data |

The priority may be adjusted as more becomes known.

### 6.3 Handling

The incident lead coordinates the response, involves the people needed and decides on the measures to contain and resolve the incident.

### 6.4 Personal data breaches

Where an incident involves personal data, the incident lead assesses whether it is a personal data breach and whether the law requires it to be reported. If so, the report to the Dutch Data Protection Authority is made within 72 hours.

### 6.5 Registration and closure

The incident lead records the incident in the incident register and closes it once it has been resolved.

## Annex A: Summary of the 2026 incident register

The 2026 incident register lists five incidents with date, description and the measures taken. The cause is recorded for only one of them, and no lessons-learned review has been held in 2026.

| No. | Date | Description | Measures taken | Cause |
|---|---|---|---|---|
| 1 | 17 February 2026 | A staff member entered account details on a phishing page | Password reset and active sessions ended | Not recorded |
| 2 | 8 April 2026 | A schedule export was emailed to the wrong customer contact | Recipient asked to delete the file and confirmed deletion | Not recorded |
| 3 | 23 June 2026 | A company laptop was lost while travelling | Device remotely wiped and account password reset | Not recorded |
| 4 | 2 September 2026 | Fjordline Planner was unavailable to users for part of a morning | Application service restarted and affected customers informed | Expired TLS certificate |
| 5 | 12 November 2026 | A former contractor's account was found to be still active | Account disabled | Not recorded |
