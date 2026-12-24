# Information Security Policy

Brakvelde Analytics B.V., Utrecht
Version 2.3. Approved by the Management Board on 9 February 2026.
Owner: Security Officer.

## 1 Purpose and scope

Brakvelde Analytics builds and runs Brakvelde Insight, a web application in which logistics companies upload their shipment and fleet data and get dashboards and reports back. Our customers trust us with data about their operations, their drivers and their own customers. This policy sets out how we protect that data and the service that holds it.

The policy applies to all employees, contractors and interns of Brakvelde Analytics, to every system that stores or processes customer data, and to the laptops and accounts our people use for their work. Suppliers that handle customer data on our behalf are covered by section 7.

## 2 Approval and review

The Management Board approves this policy. The Security Officer reviews it every year, and earlier after a serious incident or a large change to the platform, and proposes changes to the Management Board. The current version and the previous versions are kept in the policy folder on the company drive.

## 3 Roles

The Managing Director is accountable for information security at Brakvelde Analytics and reports on it to the supervisory director. The Security Officer coordinates security day to day, keeps the risk assessment up to date and advises the Management Board. The CTO is responsible for the security of the platform and of the engineering process. Every system has a named system owner who decides who may use it. Every employee is responsible for following this policy and for reporting anything that looks wrong.

## 4 Code of conduct

Every employee and contractor signs the Brakvelde Code of Conduct before their first working day and confirms it again every year in the HR system. The code covers honesty towards customers and colleagues, confidentiality, conflicts of interest, gifts, and the careful use of company equipment. Suspected breaches of the Code of Conduct are investigated by the People Lead and can lead to disciplinary measures, up to dismissal. Staff can raise a concern in confidence with the People Lead or with the supervisory director.

## 5 Access

Access to systems is given on the basis of a person's role and only to the extent needed for the work. Access is requested and approved as described in the Access Control Procedure. User access rights are reviewed every six months by the system owner. When someone leaves, their access is removed as set out in that procedure.

## 6 Passwords and sign-in

Passwords are at least 14 characters long and are kept in the company password manager. Multi-factor authentication is required for email, the code repository, the hosting console and every administrative account of Brakvelde Insight.

## 7 Suppliers

Before a contract is signed with a supplier that will handle customer data, the Security Officer assesses the supplier's security, using its SOC 2 or ISO 27001 report where one exists. The contract includes confidentiality terms and, where the supplier processes personal data, a data processing agreement. The list of critical suppliers is kept in the Risk Assessment Summary.

## 8 Availability commitment

Brakvelde Insight is a business-critical tool for many of our customers. After a major outage, Brakvelde Insight is restored within 4 hours. How we prepare for outages and recover from them is described in the Business Continuity and Disaster Recovery Plan.

## 9 Data processing quality

Customers rely on our reports to plan their fleets, so the data we load has to be right. Every file a customer uploads is validated against the published import schema before any row is loaded. The schema states for each field its type, whether it is required and the allowed values. Rows that fail validation are not loaded and are listed, with the reason, in the import log that the customer sees in the application. A file in which more than 5 percent of the rows fail is rejected as a whole, and the customer is told by email.

## 10 Awareness

New employees complete the security awareness course in their first two weeks. Everyone completes a refresher course every year. The People Lead keeps track of completion.

## 11 Incidents

Security incidents are reported within one hour to the Security Officer, as set out in the Incident Response Plan. Nobody is blamed for reporting a mistake of their own.
