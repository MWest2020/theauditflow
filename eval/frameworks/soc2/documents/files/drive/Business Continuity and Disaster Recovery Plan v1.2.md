# Business Continuity and Disaster Recovery Plan

Brakvelde Analytics B.V.
Version 1.2, 17 March 2026. Owner: CTO. Approved by the Management Board.

## 1 Purpose and scope

This plan describes how Brakvelde Analytics keeps Brakvelde Insight available and how we recover it after a serious disruption, such as the loss of a hosting zone, a corrupted database, a ransomware attack or the loss of key staff. It covers the production platform, the data it holds and the people and suppliers needed to run it.

## 2 Availability targets

Our contracts promise customers a monthly availability of 99.9 percent, not counting planned maintenance announced at least five days ahead. The recovery time objective (RTO) for Brakvelde Insight is 24 hours. The recovery point objective (RPO) is one hour: after a disaster we may lose at most the last hour of uploaded data.

## 3 How the platform is built for availability

The platform runs at Example Cloud Hosting GmbH in an EU region. The platform runs in two availability zones, so that the loss of one zone does not stop the service. The databases keep a standby copy in the second zone that takes over automatically.

## 4 Backups

Production databases are backed up every hour, and each backup is encrypted and copied to a second region of the hosting provider in another EU country. Backups are kept for 35 days. The files that customers upload are stored with versioning switched on, so a deleted or overwritten file can be recovered for 35 days. The engineer on duty checks the backup report every working day and opens a ticket for any failed backup.

## 5 Recovery

If the primary region is lost, the CTO decides to start disaster recovery. The engineers rebuild the platform in the second region from the infrastructure code and restore the latest backups. The runbook for this is kept in the code repository and on paper in the office safe, so that it can be found when the platform is down.

## 6 Testing

The disaster recovery plan is tested once a year by restoring the full platform in the second region. The test measures how long the recovery takes and how much data would have been lost, and the outcome is reported to the Management Board. In addition, one database restore is tested every quarter on the staging environment.

## 7 People and suppliers

At least two engineers can carry out each step of the recovery runbook. The on-call rota makes sure one of them can be reached at all times. The hosting provider supports us through its premium support contract, with a response time of one hour for critical cases.

## 8 Communication during a disruption

The Head of Customer Operations informs customers through the status page and by email within one hour of the start of a major outage, and every two hours after that until the service is restored.

## 9 Office and staff

All staff can work from home with their company laptop. Loss of the office therefore does not stop the service. If a key person is unavailable, their deputy, named in the role list, takes over.

## 10 Review

The CTO reviews this plan every year and after every disaster recovery test or real disaster.
