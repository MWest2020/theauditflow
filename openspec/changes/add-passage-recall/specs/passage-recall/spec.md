# passage-recall

## ADDED Requirements

### Requirement: Gold passages are built by code from the lab plans and the writer's quotes

The system SHALL derive gold passages per requirement for each lab company from the plan's facts and
the writer's verified quotes (a passage of the fact's document that contains the quote after
normalisation), and gold documents per requirement for the framework sets from `expected.yaml`, without
a model and without new labels. Serves FO-014, FO-015.

#### Scenario: A fact quote inside one passage

- **WHEN** a requirement's fact quote occurs in one passage of its document
- **THEN** that passage is the requirement's gold passage

#### Scenario: A quote that is found nowhere

- **WHEN** a fact quote occurs in no passage of its document
- **THEN** the builder stops with an error that names the company, requirement and fact

### Requirement: Recall is measured after each step, with breakdowns

The evaluation SHALL report, per requirement with gold, whether a gold passage (or for framework sets a
passage of a gold document, reported as document-level) is present after `candidates`, after
`select_passages`, and among triage's verified quotes; overall and by document kind, document length
third, position in the document, number of selection parts and the gold passage's rank in its part;
SHALL report requirements whose fact quote is split over two passages apart; and SHALL count selection
part failures, the passages kept because of them, and the size of each part. Serves NFO-011, FO-014.

#### Scenario: Selection drops a gold passage

- **WHEN** the select role does not keep the only gold passage of a requirement
- **THEN** the requirement counts as found after `candidates` and missed after `select_passages`

#### Scenario: A part fails

- **WHEN** one selection part fails and its first candidates are kept
- **THEN** the report counts one part failure and the passages kept because of it

### Requirement: The scan record holds the passage keys after each step, without text

The system SHALL record per requirement the `passage_key` hashes of the passages after `candidates` and
after selection, and SHALL NOT record their text there. Serves NFO-011, NFO-004.

#### Scenario: A stored run

- **WHEN** recall is computed for a stored run
- **THEN** it needs no model call and the record holds no passage text

### Requirement: Large scans are tested in a haystack

The evaluation SHALL build, deterministically from a seed, sets of 250 and 1,000 documents in which a
lab company's documents are mixed with distractors, none of the same company, in two kinds reported
apart (off-topic material, and same-subject documents of other organisations with their names
changed); SHALL measure step 1 recall there without a model call first; and SHALL measure end recall
with the current count, with a pre-filter when one exists, and, where step 1 loses gold, without any
cut (the unfiltered reference, with a second selection round so that the merge discards no part).
Serves NFO-011, FO-023.

#### Scenario: The cut applies

- **WHEN** a company is scanned inside the 1,000-document haystack
- **THEN** every requirement's candidates exceed `TRIAGE_MAX_PASSAGES` and the cut is recorded

#### Scenario: The reference with many parts

- **WHEN** the unfiltered reference reads more than 24 selection parts
- **THEN** a second selection round runs over the merged picks and no part's picks are discarded unread

### Requirement: A pre-filter becomes the default only on measured recall

The system SHALL keep the current candidate count as the default and SHALL make a pre-filter (BM25
with a code-built context line, and local embeddings only if BM25 alone falls short) the default for
scans whose candidates exceed the cap only when a report shows, at 250 and 1,000 documents over five
runs, end recall within run-to-run variance of the unfiltered reference (also per length third), higher
end recall than the current count, and the time it adds. Below the cap no pre-filter SHALL run. The
query and the passages SHALL both be original text. Serves NFO-011, FO-023.

#### Scenario: A small scan

- **WHEN** a scan's candidates for a requirement are at or below the cap
- **THEN** every passage goes to selection and no pre-filter or embedding call runs

#### Scenario: A failed embedding

- **WHEN** the embedding service fails for a requirement
- **THEN** that requirement uses the BM25 list, the scan record says so for that requirement, and no zero vector is used
