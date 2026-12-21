# llm-provider

## ADDED Requirements

### Requirement: One provider port

The system SHALL make every model call through one port, with implementations for the Claude Code
command line (`claude -p`), the Anthropic API, Amazon Bedrock and a deterministic fake, selected by
configuration. Serves: NFO-006, FO-022 (groundwork).

#### Scenario: Swap by configuration

- **WHEN** the provider setting changes from `fake` to `bedrock`
- **THEN** the pipeline runs unchanged

#### Scenario: Tests need no key

- **WHEN** `verify.sh` runs without any provider credential
- **THEN** all tests pass using the fake provider

### Requirement: Provider allowed by data class

The system SHALL refuse to start when the Claude Code or Anthropic API provider is configured and the
data class is not `synthetic`, and when the data class is `customer` and the provider is not Bedrock in an EU region
with a model marked as having no provider-side retention. Serves: NFO-006, NFO-004.

#### Scenario: Direct API with customer data

- **WHEN** provider is `anthropic` and data class is `customer`
- **THEN** the process exits at start with a configuration error

#### Scenario: Non-EU region

- **WHEN** data class is `customer` and the Bedrock region is outside the EU list
- **THEN** the process exits at start with a configuration error

#### Scenario: Model with retention

- **WHEN** data class is `customer` and the configured model entry is marked as requiring provider-side retention
- **THEN** the process exits at start with a configuration error

### Requirement: Claude Code provider is for the operator only

The system SHALL offer the `claude_cli` provider only in a worker that the operator runs on a machine
where they signed in to the unmodified Claude Code themselves, SHALL run it without tools, project
settings or stored sessions, and SHALL never copy or store its login. Serves: NFO-003, FO-014.

#### Scenario: Container image

- **WHEN** the worker starts from the container image with provider `claude_cli`
- **THEN** it exits at start with a configuration error

#### Scenario: Document text cannot reach a tool

- **WHEN** the provider makes a call
- **THEN** the command line disables all tools, MCP servers and settings files, passes the document text on standard input, and requests the closed output schema

#### Scenario: Plan limit reached

- **WHEN** the command reports that the usage limit is reached
- **THEN** the call is recorded as failed with that reason and the scan ends `partial`

### Requirement: Model ids live in configuration

The system SHALL take the model id for each role (`claims`, `summarize`, `compare`, `triage`,
`prepare`) from configuration
and SHALL record the id used on every call. Serves: FO-023, NFO-006.

#### Scenario: Literal in code

- **WHEN** source code outside configuration examples contains a model-id-shaped string literal
- **THEN** `verify.sh` fails

#### Scenario: Scan record

- **WHEN** a scan finishes
- **THEN** its record lists the model id per role

### Requirement: Usage and failures are recorded

The system SHALL record for every call the role, provider, model id, input and output tokens, stop
reason and outcome, and SHALL treat a response cut off by the output limit or failing its schema as a
failure after one retry. Serves: FO-023.

#### Scenario: Truncated response

- **WHEN** a response stops at the output limit twice
- **THEN** the call is recorded as failed and its result is not used

#### Scenario: Totals

- **WHEN** a member opens a finished scan
- **THEN** it shows calls, input tokens, output tokens and failed calls
