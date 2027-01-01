# Secure Development Standard

Kestrel Ledger B.V.
Version 2.0. Approved by the CEO on 1 July 2026.
Owner: CTO.

## 1 Scope

This standard applies to all software Kestrel develops: Kestrel Books, its mobile app and the internal tools. Security is part of each stage of our development process: design, build, review, test and release, as described in this standard.

## 2 Projects

Every product or internal project starts with a short security and privacy assessment in the project template, which the Security and Privacy Officer reviews before work starts and checks again at delivery.

## 3 Requirements

For a new feature the engineer writes the security requirements in the ticket when they think it is relevant; there is no review or approval of those requirements.

## 4 Secure coding

Engineers follow the secure coding rules of this section: validate all input, use parameterised queries, encode output, and never put secrets in code. The rules are checked in every code review and by static analysis in the pipeline.

## 5 Design principles

The secure design principles in annex B (least privilege, defence in depth, secure defaults and tenant isolation) are a draft from April 2026 and have not been approved yet; engineers are asked to follow them.

## 6 Testing

Every change passes automated security tests in the pipeline (static analysis and dependency scanning), and every release goes through a dynamic scan of the acceptance environment before it is accepted. An external penetration test of Kestrel Books is carried out every year; the last one was in June 2026.

## 7 Environments

Development, test and production run in the same cloud account and the same network, so the test environment can reach the production database.

## 8 Test data

Test environments use generated test data. To reproduce customer problems, engineers sometimes load a copy of a customer administration into the test environment without masking; a rule to stop this is being written.

## 9 Changes

Every change to code or infrastructure goes through a pull request with a description, is approved by a second engineer, passes the automated tests and is deployed by the pipeline, which records who deployed what and when. Emergency changes may be deployed with the approval of the CTO alone and are reviewed by a second engineer within two business days.

## 10 Deployment

Software reaches production only through the deployment pipeline; no one installs software on production servers by hand, and the server images are rebuilt from code.
