# Business Continuity and Disaster Recovery Plan

Kestrel Ledger B.V.
Version 1.1. Approved by the CEO on 25 February 2026.
Owner: CTO.

## 1 Critical services

The critical services are the Kestrel Books application, the customer database and the login service; their recovery time objective is 4 hours and their recovery point objective is 1 hour.

## 2 Recovery

When an availability zone fails, the platform continues in the second zone. When both zones fail, the platform is rebuilt from code in another region of the cloud provider and the database is restored from the latest backup. Backups are kept for 30 days.

## 3 Tests

The recovery of the platform into the second availability zone was tested on 17 March 2026; the test met both objectives and is recorded in the test report.

## 4 People and office

If the office cannot be used, everyone works from home with their company laptop. The CEO decides when this plan is started and informs customers through the status page.
