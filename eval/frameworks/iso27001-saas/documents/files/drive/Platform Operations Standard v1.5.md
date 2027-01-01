# Platform Operations Standard

Kestrel Ledger B.V.
Version 1.5. Approved by the CEO on 26 October 2026.
Owner: CTO.

## 1 Runbooks

The runbooks for operating the platform (deployment, scaling, restore, certificate renewal and on-call) are kept in the operations space of the wiki and are linked from every alert.

## 2 Capacity

CPU, memory, storage and database load are monitored; the platform scales out automatically, and the CTO reviews the capacity forecast every quarter against the expected customer growth.

## 3 Malware

All staff laptops run the company endpoint protection, managed centrally, and production images are scanned for malware before release. The security awareness training covers how to recognise malicious attachments and links.

## 4 Vulnerabilities and threat information

Vulnerability scans of the platform run every week, and dependencies are scanned on every build. Critical vulnerabilities are fixed within 14 days. The scan report of October 2026 shows three critical vulnerabilities that were open for more than 14 days.

The Security and Privacy Officer receives the security advisories of the national CERT and of the cloud provider; they are read when time allows, but there is no analysis of what they mean for Kestrel and no record of the actions taken.

## 5 Configuration

All servers, databases and network settings are defined as code in the infrastructure repository, including the security settings; changes go through the change process of the Secure Development Standard. A configuration check runs every night and reports any difference from the code to the on-call engineer; the baselines are reviewed every year.

## 6 Deleting data

Customer data is deleted from the production database 90 days after the end of the contract. The data of customers who left before 2024 has not yet been deleted; the clean-up is planned.

## 7 Masking

In the support console, bank account numbers and citizen service numbers are masked except for the last four digits.

## 8 Backups

Backups of the production database are made every hour and kept for 35 days in a second availability zone. A restore test is done every quarter and recorded in the restore log; the last one, on 8 October 2026, succeeded.

## 9 Redundancy

The platform runs in two availability zones; the database has a standby copy in the second zone that takes over automatically.

## 10 Logging and monitoring

Application, access and administrator events are sent to the central log service, protected against change, and kept for 12 months. Alerts from the logs are reviewed by the on-call engineer every day.

The monitoring service watches the network, the servers and the application for unusual behaviour, such as sign-in spikes or data exports out of the ordinary, and alerts the on-call engineer, who opens an incident where needed.

## 11 Networks

The platform networks are closed by default; only the load balancer accepts traffic from the internet, and management access goes through the VPN with multi-factor authentication. The office network is separate from the platform, and within the platform the web tier and the database tier are in separate network segments.

## 12 Encryption

Data is encrypted in transit with TLS 1.2 or higher and at rest with the cloud provider's key management service. The keys are rotated every year, and only the CTO and one platform engineer can manage them.
