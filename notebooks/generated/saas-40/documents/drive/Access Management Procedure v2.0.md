# Access Management Procedure

**Fjordline Software B.V.**

| Item | Detail |
|---|---|
| Document | Access Management Procedure |
| Version | 2.0 |
| Date | 24 December 2026 |
| Status | Approved |
| Owner | Lotte Brand, Security Officer |
| Approver | Ruben Okafor, CEO |
| Classification | Internal |

## 1. Purpose

This procedure describes how Fjordline Software B.V. manages accounts and access rights. It sets out how access is asked for, who decides on it, how administrator access is arranged and what happens to accounts when someone leaves.

## 2. Scope

Fjordline Software makes Fjordline Planner, a web application for staff scheduling used by care homes and retailers. The company has about 40 staff, an office in Amersfoort and runs everything else in the cloud.

This procedure applies to staff accounts and access rights on the company's systems, including the VPN, the production platform, the CI/CD platform and the customer support portal. Accounts that customers manage for their own users inside Fjordline Planner are outside its scope.

## 3. Definitions

- **Account:** a user identity that allows a person to sign in to a system.
- **Access right:** a permission attached to an account.
- **Information owner:** the person who is responsible for a system and the information in it.
- **Administrator account:** an account with rights to configure a system or to manage other accounts.
- **Multi-factor authentication (MFA):** sign-in that requires more than one kind of proof of identity.
- **Leaver:** an employee whose employment at Fjordline Software is ending.

## 4. Roles

- **Employee:** uses the accounts issued to them for their work.
- **Manager:** decides whether an employee in their team needs the requested access.
- **Information owner:** decides whether access to their system may be given.
- **Head of Engineering (Sanne de Wit):** responsible for the engineering platforms.
- **HR lead (Joris Tan):** the point of contact for employment matters, including departures.
- **Security Officer (Lotte Brand):** owns this procedure and answers questions about it.

## 5. Requesting, changing and revoking access

Access is requested through a ticket. The request must be approved by the employee's manager and by the information owner of the system concerned. Access is granted only for what the role needs to know.

The steps are as follows:

1. A ticket is opened that names the employee, the system and the access needed, with a short explanation of why the role needs it.
2. The employee's manager assesses the request.
3. The information owner of the system assesses the request.
4. Once both have approved, the access is set up as described in the ticket.

Changes to access rights and revocations of access follow the same ticket route. This applies, for example, when an employee moves to another role and needs different rights.

## 6. Multi-factor authentication

Multi-factor authentication is required for the VPN and for administrator accounts on the production platform and the CI/CD platform.

The administrator accounts of the customer support portal do not have multi-factor authentication yet. Adding it is planned for the first quarter of 2027.

## 7. Administrator rights

Administrator rights are held only by four named engineers. Each of these engineers has a separate administrator account per system.

Administrator accounts are never used for e-mail or other daily work. For those tasks, the engineers use their ordinary accounts.

## 8. Leavers

All accounts of a leaver are disabled on their last working day. This covers ordinary accounts as well as any administrator accounts the person holds.

## 9. Document management

The Security Officer maintains this procedure. The current version is the one approved by the CEO, and it replaces all earlier versions.

| Version | Date | Status |
|---|---|---|
| 2.0 | 24 December 2026 | Approved |
