# own-standards

## ADDED Requirements

### Requirement: A customer loads their own standard into their workspace

The system SHALL let an owner or consultant upload a norm document (PDF, DOCX, XLSX, Markdown or text, at
most 5 MB) and SHALL read its requirements (number, section, title, text) without calling a model, as a
draft the customer checks and edits. The uploaded file SHALL NOT be stored; only the reviewed list and a
hash of the upload.

#### Scenario: A numbered norm document

- **WHEN** a Markdown norm document with numbered clauses under numbered sections is uploaded
- **THEN** every numbered clause is a requirement with its section as theme, its heading as title and its text, and the contents list is not read as requirements

#### Scenario: A file without numbered requirements

- **WHEN** a file holds no numbered requirement and no table with a number column
- **THEN** the upload is refused with the code `no_requirements` and the refusal is in the audit log

### Requirement: Activation needs the licence confirmation

The system SHALL use an own standard in a scope or a scan only after it was activated, and SHALL refuse
activation unless the customer confirms that their licence allows its use in the tool, including
processing by the model provider; who confirmed it and when SHALL be recorded.

#### Scenario: Not confirmed

- **WHEN** activation is asked without the confirmation
- **THEN** it is refused with `licence_not_confirmed` and the standard stays a draft that no scope can name

### Requirement: An own standard belongs to one workspace

An own standard and its requirements SHALL be readable and writable only inside their workspace (forced
row-level security), SHALL never be part of another workspace's packs, scope or scan, and SHALL be
deleted with the workspace.

#### Scenario: Another workspace

- **WHEN** a member of another workspace lists standards, reads the standard's id or names it in a scope
- **THEN** the list is empty, the read is 404 and the scope is refused with `unknown_pack`

#### Scenario: Workspace deletion

- **WHEN** a workspace is deleted on request
- **THEN** its own standards and requirements are deleted, and those of other workspaces stay

### Requirement: The owner decides who reads the full text

The full text of a workspace's own standards SHALL be returned only to the owner and consultants, unless
the owner has set the workspace to open it to every member. Auditors and viewers SHALL otherwise get the
number, section and title without the text, in the standard itself, the overview, the export and every
other answer that would carry it. Only the owner SHALL change the setting. The request that writes
actions and interview questions SHALL NOT carry an own standard's text. The rationale is written with the
text in view; the model is instructed not to quote or paraphrase it, which no code enforces (accepted
limitation).

#### Scenario: Default

- **WHEN** an auditor or a viewer reads an own standard, the overview or the export
- **THEN** each own requirement comes with its number and title, its text is empty and marked hidden

#### Scenario: The owner opens it

- **WHEN** the owner sets the workspace to `all_members`
- **THEN** auditors and viewers read the full text, and a consultant, auditor or viewer trying to change the setting is refused with 403

#### Scenario: Actions and interview questions

- **WHEN** a scan writes the action and interview questions for an own requirement
- **THEN** the model request names the requirement by number and title, without its text
