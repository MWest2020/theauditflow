# Change Management Procedure

Brakvelde Analytics B.V.
Version 1.1, 20 January 2026. Owner: CTO.

## 1 Scope

This procedure covers every change to Brakvelde Insight: application code, infrastructure code, configuration of the hosting environment, and the database schema. Changes to customer data made by hand are covered too. It does not cover changes to office IT, which the IT supplier handles.

## 2 How a change starts

Every change starts as a ticket in the engineering backlog, which describes what is to change and why. Changes that a customer asked for link to the customer request. The product owner sets the priority of the ticket.

## 3 Making the change

Every change to application code, infrastructure code or database schema is made through a pull request in the central repository. Nobody can push directly to the main branch; the repository settings block it. The pull request links to its ticket and says how the change was tested.

## 4 Review and testing

A pull request can only be merged after at least one other engineer has approved it and all automated tests in the pipeline have passed. The author of a change cannot approve their own pull request. The pipeline runs unit tests, integration tests and a dependency check for known vulnerable libraries. Changes to the import schema or the report calculations also need the approval of the product owner, because they change what customers see.

## 5 Deployment

Approved changes are deployed by the deployment pipeline, first to the staging environment and then to production. Engineers do not deploy by hand. The pipeline records for each deployment the version, the time and the person who started it. If a deployment fails its health checks, the pipeline rolls back to the previous version.

## 6 Emergency changes

Sometimes a fix cannot wait for the normal review, for example when production is down. Emergency changes may be deployed with the approval of the CTO alone, and are reviewed by a second engineer within two business days. The ticket of an emergency change is labelled "emergency" so that the Security Officer can check every month that each one was reviewed afterwards.

## 7 Changes to data by hand

Correcting customer data directly in the production database is only allowed at the written request of the customer, through a ticket. A second engineer checks the script before it runs, and the script and its output are attached to the ticket.

## 8 Infrastructure

The hosting environment is defined in infrastructure code in the same repository. Changes to the hosting environment follow the same review and pipeline as application changes. Changes made by hand in the hosting console are only allowed for emergency changes and are copied into the infrastructure code within five business days.

## 9 Records and checks

The repository keeps the full history of pull requests, approvals and pipeline runs. Tickets are kept in the engineering backlog. Each quarter the Lead Engineer takes a sample of ten deployments and checks that each one has a ticket, an approved pull request and passed tests, and reports the result to the CTO.
