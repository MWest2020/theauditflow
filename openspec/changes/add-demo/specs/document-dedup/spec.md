# document-dedup

## ADDED Requirements

### Requirement: Exact duplicates

The system SHALL group documents with identical bytes, and documents with identical extracted text
after normalisation, across all sources, and SHALL analyse one member per group. Serves: FO-007.

#### Scenario: Same PDF in Drive and Nextcloud

- **WHEN** a byte-identical PDF exists in both sources
- **THEN** one group lists both locations, and claims and triage use it once

### Requirement: Near duplicates and version differences

The system SHALL group documents whose text similarity is at or above a configured threshold
(default 0.80, Jaccard over five-word shingles), SHALL mark the most recently modified member as
primary, and SHALL list the passages that differ between members with their anchors. Serves: FO-007.

#### Scenario: Two versions of a policy

- **WHEN** version 3.0 and version 3.1 of a policy differ in two sentences
- **THEN** they form one group, 3.1 is primary, and the two differing passages are listed with anchors from both documents

#### Scenario: Unrelated documents

- **WHEN** two documents share only boilerplate below the threshold
- **THEN** they are not grouped

### Requirement: Only primaries are analysed, and that is visible

The system SHALL use only the primary of each group for claims and triage, SHALL show which documents
were left out for that reason, and SHALL let the auditor choose another primary. Serves: FO-007, FO-016.

#### Scenario: Older version is left out

- **WHEN** a scan runs with a two-version group
- **THEN** the older version is shown as "not analysed: older version of ..." and no proposal quotes it

#### Scenario: Auditor switches primary

- **WHEN** the auditor marks the other member as primary
- **THEN** the next scan analyses that member, and the choice survives later scans
