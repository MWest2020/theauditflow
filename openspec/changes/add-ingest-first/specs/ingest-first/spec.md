# ingest-first

## ADDED Requirements

### Requirement: A scan can ingest without any model call

The system SHALL offer a scan mode `ingest` that lists, fetches, extracts and stores every source's
documents, finds duplicates and versions, marks unreadable files, computes the token estimate of the
model step and, when the instance can mask, a masking preview of counts with our own recogniser; and
SHALL make no model call in that mode. The scan SHALL end in state `ingested`. Serves FO-006, FO-007,
NFO-004, NFO-009.

#### Scenario: Ingest only

- **WHEN** a member who may scan starts a scan with mode `ingest`
- **THEN** the scan ends `ingested` with every document's status, the duplicate groups and an estimate, and no `llm_call` row exists for it

#### Scenario: The recogniser is down during ingest

- **WHEN** the instance can mask but the recogniser cannot be reached during an ingest scan
- **THEN** the scan still ends `ingested` and its masking preview says `masking_unavailable`

### Requirement: The model step is an explicit second step on the latest ingested scan

The system SHALL start the model step of an `ingested` scan only on request of a member who may scan,
only for the workspace's latest scan, and SHALL then run the model roles on the passages stored by the
ingest, with the same results as a full scan of the same documents. Serves FO-014, FO-027.

#### Scenario: Model step after ingest

- **WHEN** the model step is started on the latest ingested scan
- **THEN** the scan runs claims, landscape, contradictions, triage and preparation and ends `succeeded` or `partial`, with the same proposals as a full scan

#### Scenario: Not ingested or not the latest

- **WHEN** the model step is asked for a scan that is not `ingested`, or a newer scan exists
- **THEN** the request is refused with 409 `not_ingested` or `not_latest` and nothing is queued

### Requirement: The masking choice is made per scan and never lowers the owner's setting

The system SHALL accept a masking choice (`on` or `off`) when a full scan or a model step is started;
effective masking SHALL be on when the workspace setting is on or the choice is `on`. A choice `off` on a
workspace whose owner switched masking on SHALL be refused, and a choice `on` on an instance that cannot
mask SHALL be refused. Serves NFO-004, NFO-006 (ADR 0014).

#### Scenario: Owner's setting is on

- **WHEN** masking is on for the workspace and a model step is asked with masking `off`
- **THEN** the request is refused with 409 `masking_required`

#### Scenario: Choosing to mask one scan

- **WHEN** masking is off for the workspace and a model step is started with masking `on`
- **THEN** that scan's requests carry placeholders instead of the dictionary terms and pattern values, and the workspace setting stays off
