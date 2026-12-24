# mock-company-lab

## ADDED Requirements

### Requirement: The writer and the scanner are independent

The lab SHALL generate each fictional company's documents with a versioned writer prompt from a plan
written by hand, SHALL check that every quote the writer returns occurs literally in its document, and
SHALL scan the documents only through the product's HTTP API, each run in a fresh workspace.

#### Scenario: A misquoting writer

- **WHEN** the writer returns a quote that is not in its document
- **THEN** the document is written again with the problems listed, and after the last try the generation stops with an error

#### Scenario: Two runs

- **WHEN** a company is scanned twice
- **THEN** the runs use different workspaces, so no cached model answer is shared, and the report gives accuracy per run and the agreement between the runs
