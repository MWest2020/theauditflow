# Backup and Restore Standard v1.4

| Item | Detail |
|---|---|
| Organisation | Fjordline Software B.V. |
| Document owner | Sanne de Wit, Head of Engineering |
| Version | 1.4 |
| Date | 2 June 2026 |
| Status | Final |
| Classification | Internal |

## 1. Purpose

This standard describes how backups of the Fjordline Planner production platform are made and how data is restored from them. It gives staff one shared description of what is backed up, when this happens, how long the copies are available and where they are held.

## 2. Background

Fjordline Software B.V. is a Dutch software company of 40 staff with an office in Amersfoort. It makes Fjordline Planner, a web application for staff scheduling used by care homes and retailers. Apart from the office, the company's systems run in the cloud. The schedules that customers keep in the application depend on the data held on the production platform.

## 3. Scope

This standard covers the production database and the file storage of Fjordline Planner. Other environments and the equipment in the Amersfoort office are outside its scope.

## 4. Definitions

- **Production platform:** the cloud environment in which Fjordline Planner is run for customers.
- **Production database:** the database holding the application data of that environment.
- **File storage:** the store for files belonging to the application.
- **Backup:** a copy of data taken so that it can be restored later.
- **Restore:** bringing data back from a backup into a usable state.
- **Restore test:** a restore carried out to check that a backup can be used.

## 5. Roles

The Head of Engineering, Sanne de Wit, owns this standard and is the contact for questions about how backups are made and restored. The Security Officer, Lotte Brand, is the contact for questions about how this standard relates to information security. Engineering staff use it as their reference when working with backups of the production platform.

## 6. Backup schedule and retention

Backups of the production database and the file storage are made every night. Backups are kept for 14 days. This period applies to the backups of both the database and the file storage.

## 7. Storage location

One copy of the backups is stored in a second cloud region, separate from the region that holds the other data of the production platform.

## 8. Restoring data

A restore starts with establishing which data is needed: the production database, the file storage, or both. The engineer then determines the date to which the data should be returned and selects the matching nightly backup. Because of the retention period in section 6, the choice is limited to backups from the last 14 days.

After the data has been restored, the engineer checks that it is readable and corresponds to the selected date, and informs the person who asked for the restore of the outcome.

## 9. Restore testing

The last restore test was carried out on 12 May 2026. The result of that test is recorded in the test log. Readers who want to know the outcome should consult that entry, as this standard describes the method and does not repeat test results.
