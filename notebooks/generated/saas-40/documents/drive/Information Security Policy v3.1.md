# Information Security Policy

**Fjordline Software B.V.**

## Document control

| Item | Detail |
|---|---|
| Document | Information Security Policy |
| Version | 3.1 |
| Status | Approved |
| Approval date | 3 March 2026 |
| Approver | Ruben Okafor, CEO |
| Document owner | Lotte Brand, Security Officer |
| Classification | Internal |

## 1. Introduction

Fjordline Software B.V. is a Dutch software company with 40 staff. We make Fjordline Planner, a web application that care homes and retailers use to schedule their staff. Our office is in Amersfoort, and everything else we use runs in the cloud.

Our customers rely on us to handle their planning information with care. This policy is the company's top-level statement on information security. It sets out who is responsible and states a number of basic rules that apply across the company.

## 2. Scope

This policy applies to all employees of Fjordline Software. It covers the information we process and the systems we use to develop, deliver and support Fjordline Planner, both in the Amersfoort office and in the cloud.

## 3. Objectives

Through this policy, Fjordline Software aims to:

- keep information accessible only to those who are meant to see it (confidentiality);
- keep information accurate and complete (integrity);
- keep information and services usable when they are needed (availability).

## 4. Definitions

| Term | Meaning |
|---|---|
| Critical system | A system on which the delivery or development of Fjordline Planner directly depends. |
| Information owner | The named person who is answerable for a critical system and the information in it. |
| Security update | A software update that fixes a security weakness. |

## 5. Approval, review and communication

CEO Ruben Okafor approved it on 3 March 2026. It is reviewed every year in the first quarter and after any significant change. It is published on the intranet and every employee confirms having read it when they join and after each new version.

## 6. Roles and responsibilities

Security Officer Lotte Brand is responsible for information security. Each of our three critical systems has a named information owner, as shown below.

| Critical system | Information owner | Owner's responsibilities |
|---|---|---|
| Fjordline Planner production | Sanne de Wit, Head of Engineering | Answers for the secure operation of the application and decides how the production environment is used. |
| Customer database | Ruben Okafor, CEO | Answers for the protection of customer information and decides for which purposes it may be used. |
| CI/CD platform | Sanne de Wit, Head of Engineering | Answers for the integrity of the build and delivery pipeline and decides how the platform is used. |

All employees are expected to know this policy and to follow it in their daily work. Questions about its meaning can be put to the Security Officer.

## 7. Security updates

Security updates rated critical are installed within 7 days of release. Systems that cannot be updated are listed in an overview with the measure taken. At present this is one legacy build server, which is isolated from the network.

## 8. Backups

At Fjordline Software, backups are kept for 35 days.

## 9. Version and validity

This is version 3.1 of the Information Security Policy. It is valid from its approval on 3 March 2026 and remains in force until a newer approved version replaces it. The version published on the intranet is the one that applies.
