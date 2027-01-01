# Access Control Procedure

Kestrel Ledger B.V.
Version 2.1. Approved by the CEO on 10 January 2026.
Owner: CTO.

## 1 Principles

Access to systems and data is granted per role, on the basis of what the work requires, as set out in the role matrix in annex 1. Customer data in production is accessible only to the on-call engineers and, through the support console, to the support staff.

## 2 Accounts

Every account belongs to one named person or one named system; shared accounts are not allowed. Accounts are created from the HR onboarding ticket, changed on a role change ticket and disabled on the last working day from the offboarding ticket.

## 3 Requesting and approving access

Every access request needs the approval of the employee's manager and of the system owner, recorded in the ticket. Access is removed on the last working day, and on a change of role the rights of the old role are removed within five working days.

## 4 Passwords and other secrets

Initial passwords are sent through the company password manager and must be changed at the first sign-in; resets are done by IT only after the user has been verified by video call. Staff keep all passwords in the company password manager and never share them; API keys and other secrets of the platform are kept in the secrets vault.

## 5 Sign-in

Multi-factor authentication is required for every staff account, the cloud console, the code repositories and the VPN to the management network.

## 6 Periodic review

Access rights are reviewed by the system owners every six months; the review is recorded in the access review log.

## 7 Administrator rights

Administrator rights on the production platform are held by four named engineers, each with a separate administrator account that is used only for administration; the CTO reviews the list every quarter.

Direct database consoles on production can only be opened through the break-glass procedure, which alerts the Security and Privacy Officer and is reviewed within one business day.

## 8 Access inside Kestrel Books

Kestrel Books separates customer administrations at database level; a user sees only the administrations they have been invited to, with the role the customer gave them.

## 9 Source code

Write access to the source code repositories is limited to the engineering team; the main branch is protected, and third-party libraries come only from the approved package registry.
