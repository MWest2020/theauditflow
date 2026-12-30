# model-spend

## ADDED Requirements

### Requirement: Every billed model call and every scan records its cost

The system SHALL compute the cost of each model call of a billed provider from its input and output
tokens and the price list per model id (with the price step by prompt length), SHALL store it with the
call and the scan's total with the scan, and SHALL add it to the month's total per provider in a table
that holds amounts only. A model id without a price SHALL be priced at the most expensive listed model.
Serves FO-023.

#### Scenario: A priced call

- **WHEN** a billed call of a listed model returns with its token counts
- **THEN** its cost is tokens times the listed price, and the scan's cost and the month's total grow by the same amount

#### Scenario: A provider that is not billed

- **WHEN** the call goes through `fake` or `claude_cli`
- **THEN** its cost is zero and the month's billed total does not change

### Requirement: Cloud scans stop at a monthly cap

The system SHALL refuse a full scan or a model step with a billed provider when the month's billed
spend is at or above `LLM_MONTHLY_BUDGET_USD`, SHALL stop a running scan as partial with reason
`monthly_budget` when its calls reach the cap, and SHALL always allow ingest-only scans. Serves FO-023.

#### Scenario: Above the cap

- **WHEN** the month's billed spend is at or above the cap and a member starts a full scan
- **THEN** the request is refused with 409 `monthly_budget` and no scan is created

#### Scenario: The cap is reached during a scan

- **WHEN** a scan's calls bring the month's spend to the cap
- **THEN** the scan makes no further call and ends partial with reason `monthly_budget`

### Requirement: The operator can read the month's use against the credit

The system SHALL print, on request of the operator, one line with the month's billed spend, the
monthly credit, the cap and the number of calls and scans. Serves FO-023.

#### Scenario: Report line

- **WHEN** the operator runs `theauditflow spend`
- **THEN** it prints one line naming the month, the spend in USD, the credit and the cap
