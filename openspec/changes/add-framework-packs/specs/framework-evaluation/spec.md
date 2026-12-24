# framework-evaluation

## ADDED Requirements

### Requirement: A pack is tested on a synthetic set before it is named as tested

The system SHALL evaluate a framework set (`kind: framework`) per pack against its gold answers: at least
80% of the pack's requirements within the accepted states, zero conform on a must-not-be-conform
requirement, every conform proposal quoting a gold evidence document, at most 10% not assessed, an
interview question for every requirement only an interview can settle, every planted contradiction that
touches the pack found, and two runs agreeing on at least 80% of the states; per set at most two
contradictions the gold set does not list and every run within its token budget. A pack passes only
when all of them hold.

#### Scenario: Gold answers

- **WHEN** a framework set is evaluated with the fake provider that replays its gold answers
- **THEN** every pack of the set passes

#### Scenario: One threshold missed

- **WHEN** one pack has a conform proposal on a must-not-be-conform requirement
- **THEN** that pack is reported as not passed and the command exits non-zero
