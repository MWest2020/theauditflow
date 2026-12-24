# Access Control Procedure

Brakvelde Analytics B.V.
Version 1.4, 3 June 2025. Owner: CTO. Approved by the Security Officer.

## 1 Purpose

This procedure describes how people at Brakvelde Analytics get access to internal systems and to the production platform of Brakvelde Insight, how that access changes when their role changes, and how it is removed. It applies to employees, contractors and interns.

## 2 Systems and owners

Each system has a system owner, recorded in the system list on the company drive. The main systems and their owners are:

- Production platform and hosting console: CTO
- Code repository and deployment pipeline: Lead Engineer
- Customer support tool: Head of Customer Operations
- Finance and HR systems: Managing Director

## 3 Requesting access

Access to a system is requested by the person's line manager through a ticket in the IT service desk. The ticket names the system, the role or permission group, and the reason. The system owner approves or rejects the request in the ticket. Only after approval does the administrator create the account or add the permission. Accounts are personal; shared accounts are not allowed, except for the break-glass administrator account described in section 6.

## 4 Roles and least privilege

Permissions are granted through permission groups that match a role, such as "support agent", "engineer" or "finance". A person gets the group that matches their role and nothing more. Engineers have read-only access to production by default. Write access to production is granted for a limited time through the just-in-time access tool and expires after eight hours.

## 5 Changes and leavers

When someone changes role, the line manager requests the new access and the removal of access that is no longer needed in one ticket. When someone leaves, HR creates a leaver ticket at least five working days before the last working day. IT disables all accounts of a leaver by the end of their last working day and removes them within one business day. Company laptops are returned on the last working day.

## 6 Privileged and emergency access

Administrative rights on the hosting console are held by no more than four people, named in the system list. The break-glass administrator account is kept in a sealed vault in the password manager; every use is reported to the Security Officer on the same day and its password is changed afterwards.

## 7 Periodic review

System owners review all user access rights every quarter and record the outcome in the access review log. For each account they confirm that the person still needs the access, or they request removal through a ticket. Rights that are not confirmed within ten working days are removed. The Security Officer checks each quarter that every system owner has completed the review.

## 8 Multi-factor authentication

Multi-factor authentication is required on every system that supports it. Where a system does not support it, access is only possible through the company single sign-on.

## 9 Records

Access tickets are kept for three years. The access review log is kept on the company drive, with one sheet per quarter.
