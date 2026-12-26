# pseudonymisation-evaluation

## ADDED Requirements

### Requirement: A gold set of planted personal data

The system SHALL provide a gold set built from the three lab companies' documents in which a
deterministic planter inserts synthetic direct identifiers at recorded offsets (gold JSONL with type
and offsets): at least 300 independent values of each type (e-mail, phone, IBAN, BSN, postcode with
house number, street with house number) and at least 1,000 person names, in running text, tables,
headers, sign-offs and document names, with names from a source that no detector list is built from,
including names with particles, initials, bare surnames, double surnames, odd casing and a line break
inside the value. The names the writer role already wrote SHALL be labelled once and added. One lab
company SHALL be held out: the never-mask list and any detector setting are tuned on the other two and
the framework sets, then frozen before the held-out company is measured. Serves NFO-007.

#### Scenario: The planter is checked

- **WHEN** the gold set is built
- **THEN** every gold span is in range, spans do not overlap, every BSN passes the 11-proof, every IBAN passes mod-97, and no planted name is in a detector list

### Requirement: Leak rate at span level and in the payloads the model would receive

The evaluation SHALL count a span leak for each gold identifier of which any character lies outside a
placeholder in the masked passage or document name (one count per gold identifier; the masker is
deterministic, so this is measured once, not per run), per type and per layer, with a Wilson 95 %
interval; and SHALL, as a backstop, capture every request of five full scans (recording fake provider,
and the real runs) and count a payload leak for each gold value found whole, after normalisation, in a
request, which catches re-exposure through later roles. It SHALL print no value. The target is zero
span leaks and zero payload leaks of direct identifiers; the report states the interval's upper bound,
never "zero risk". Serves NFO-007.

#### Scenario: Zero leaks

- **WHEN** no gold identifier leaks at span level and no captured request holds a gold value
- **THEN** the report states 0 of N with the interval's upper bound, per type, for the held-out company and for all

#### Scenario: A leak

- **WHEN** one planted name reaches a request
- **THEN** the report names its type, layer and document position, not its value, and the evaluation fails

### Requirement: Over-masking is measured

The evaluation SHALL count masked spans that overlap no gold identifier, per type, on the gold set and
on the unplanted framework sets, and SHALL list how often the never-mask list was needed. Serves no id.

#### Scenario: Role words

- **WHEN** a passage names the role "Chief Information Security Officer" and the recogniser masks it
- **THEN** the report counts one over-masked span of that type

### Requirement: Audit quality masked against unmasked

The evaluation SHALL run the nine framework packs and the three lab companies five times masked and
five times unmasked side by side, on the same day, model and prompts; masking SHALL ship only when
every pack and company still meets its thresholds masked, when the paired per-requirement agreement
between masked and unmasked runs is not lower than the agreement among the unmasked runs by more than
the bootstrap 95 % interval allows, and when the quote verification rate drops by at most two
percentage points. Breakdown cells with fewer than ten requirements SHALL be shown and not concluded
from. Serves FO-014, FO-013, FO-015.

#### Scenario: Within the variance band

- **WHEN** masked and unmasked runs agree on states as often as unmasked runs agree among themselves
- **THEN** the report says masking did not change the audit beyond run-to-run variance

#### Scenario: A requirement that turns on a masked word

- **WHEN** a requirement is conform unmasked and an interview question masked in all five runs
- **THEN** the report lists it with the masked type, and the evaluation fails unless the never-mask list fixes it

### Requirement: Cost and time are reported for 250 documents

The evaluation SHALL report, on the real-size synthetic set scaled to 250 documents, the recogniser's
time per scan and per rescan with 5 % changed, the extra input tokens from placeholders, and the
change in scan duration, against the measured cost model. Serves FO-023, NFO-009.

#### Scenario: The report

- **WHEN** the cost run finishes
- **THEN** the report gives recogniser minutes, extra tokens and duration change for a first scan and a rescan

### Requirement: The site names masking only after the evaluation passed

The product site SHALL carry a claim about masking only with a row in the claims table whose evidence
is the evaluation report, and the claim SHALL name the replaced identifier types and the measured
result, never "anonymous". Serves FO-029.

#### Scenario: A claim before the report

- **WHEN** a page says personal data is replaced before the model and no claims row with a report exists
- **THEN** the site test fails
