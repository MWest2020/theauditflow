# site-claims

## ADDED Requirements

### Requirement: Every claim on the site has evidence or is labelled

The site SHALL carry a claim only when the claims table names its evidence in the repository, or the page
labels it as planned, as an estimate or as part of the price proposal. A test SHALL fail when a claim
sentence on a built page has no entry in the table's allowlist.

#### Scenario: A new claim without an entry

- **WHEN** a page gains a sentence with a number or a claim word that the allowlist does not hold
- **THEN** the site test fails and names the sentence
