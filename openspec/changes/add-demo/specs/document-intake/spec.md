# document-intake

## ADDED Requirements

### Requirement: Extraction with anchors

The system SHALL extract text from PDF, DOCX, XLSX, Markdown and plain text into passages, each with
an anchor that a person can find in the document: page number for PDF, heading path and paragraph
index for DOCX, sheet name and row range for XLSX, heading path or line range for text formats.
Serves: FO-015, FO-004, NFO-011.

#### Scenario: PDF page

- **WHEN** a three-page PDF is extracted
- **THEN** every passage has a page number between 1 and 3 and text that occurs on that page

#### Scenario: Exported Google Doc

- **WHEN** a Google Doc exported to DOCX is extracted
- **THEN** passages carry the heading path of the section they are in

#### Scenario: Spreadsheet with two sheets

- **WHEN** an XLSX with two sheets is extracted
- **THEN** passages from both sheets exist, each naming its sheet and rows, with cells of one row kept on one line

#### Scenario: Same bytes, same passages

- **WHEN** the same file is extracted twice with the same extractor version
- **THEN** the passages are identical

### Requirement: Passages fit the model's limits

The system SHALL keep passages under a configured size, splitting only at paragraph or row boundaries.
Serves: NFO-011.

#### Scenario: Long section

- **WHEN** a section exceeds the size limit
- **THEN** it becomes several passages, none over the limit, none cut inside a paragraph or row

### Requirement: Metadata per document

The system SHALL record for each document its source, path, file name, modified time, author when the
source provides one, size, media type and content hashes, and SHALL leave a field empty when the
source does not provide it. Serves: FO-006.

#### Scenario: Author unknown

- **WHEN** a source gives no author for a file
- **THEN** the author field is empty and is not filled from another field

### Requirement: Unreadable is not the same as absent

The system SHALL give a document that yields no text a status `unreadable` with a reason, SHALL show
it in the counts, and SHALL never pass it to analysis as an empty document. Serves: FO-015, FO-014.

#### Scenario: Scanned PDF

- **WHEN** a PDF has no text layer
- **THEN** its status is `unreadable: no_text_layer`, and no claim, proposal or absence conclusion refers to it as read

### Requirement: Limits on what is parsed

The system SHALL refuse files over the configured size, archives that expand beyond the configured
size or entry count, and XML with a DTD, and SHALL stop an extraction that exceeds its time limit,
each with a skip reason and without failing the scan. Serves: FO-004 (no NFO covers hostile files).

#### Scenario: Zip bomb in a DOCX

- **WHEN** a DOCX expands beyond the limit
- **THEN** it is skipped with `too_large` and the scan continues

#### Scenario: One bad file

- **WHEN** one file raises a parse error
- **THEN** it is skipped with `parse_error` and all other files are processed

### Requirement: No source file is stored

The system SHALL keep fetched file bytes in memory only and SHALL store extracted text, metadata,
hashes and quotes, never the file. Serves: NFO-004.

#### Scenario: After a scan

- **WHEN** a scan of the synthetic set has finished
- **THEN** no table, volume or log holds the bytes of any source file

#### Scenario: What the screen says

- **WHEN** the screen or the export describes retention
- **THEN** the wording is "source files are not stored; extracted text, quotes and metadata are", and never "nothing is stored"
