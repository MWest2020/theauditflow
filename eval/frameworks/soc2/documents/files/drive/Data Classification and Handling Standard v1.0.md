# Data Classification and Handling Standard

Brakvelde Analytics B.V.
Version 1.0, 5 May 2025. Owner: Security Officer.

## 1 Purpose

Not all information needs the same care. This standard sets four classes of information, says how each class is handled, and says how information is disposed of when it is no longer needed.

## 2 Classes

- Public: information meant for anyone, such as the website and published product documentation.
- Internal: information for staff only, such as internal procedures and meeting notes.
- Confidential: information that could harm customers or Brakvelde Analytics if it were disclosed, such as customer data, contracts and pricing.
- Restricted: secrets that give access to other information, such as passwords, encryption keys and API tokens.

All data that customers upload to Brakvelde Insight is classified as Confidential. Documents are Internal unless their author marks them otherwise. The author of a document or the owner of a system sets the class; when in doubt, the Security Officer decides.

## 3 Marking

Confidential documents carry the word "Confidential" in the header. Systems that hold Confidential data are marked as such in the system list.

## 4 Handling

Confidential data is encrypted at rest and in transit, and is accessible only to staff whose role requires it. Confidential data is not copied to personal devices or private cloud storage. Customer data is not used for testing; the staging environment uses generated test data. Restricted information is kept only in the password manager or the key management service of the hosting provider.

Confidential information is shared with a third party only under a signed non-disclosure agreement or a contract with confidentiality terms. Every employee and contractor signs a confidentiality statement as part of their contract.

## 5 Customer data at the end of a contract

When a customer contract ends, the customer's data is deleted from the production platform within 30 days. Before deletion, the customer can download an export of their data. Backups that still hold the data expire under the normal 35-day backup retention. On request, the customer receives a written confirmation of the deletion signed by the CTO.

## 6 Equipment and paper

Laptops that leave service are handed to the IT supplier for wiping; Brakvelde does not keep a record of which devices were wiped. Paper with Confidential information goes into the locked shredding bin.

## 7 Exceptions

An exception to this standard needs the written approval of the Security Officer, with a reason and an end date.

## 8 Review

The Security Officer reviews this standard every two years.
