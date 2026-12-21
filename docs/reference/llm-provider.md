---
status: current
last_reviewed: 2026-12-21
---

# Model provider port

Every model call goes through one port, `LlmProvider.complete(LlmRequest) -> LlmResponse`
(`src/theauditflow/llm/port.py`, [ADR 0003](../explanation/adr/0003-llm-provider-port-eu-default.md)).
A request carries a role (`claims`, `summarize`, `compare`, `triage`, `prepare`), a system prompt,
the untrusted document text as user content, and a closed JSON schema. A response carries the parsed
object, token counts, stop reason and model id. Failures are typed: `truncated`, `schema`,
`usage_limit`, `provider_error`, `timeout`.

| Provider | State | Use |
|---|---|---|
| `fake` | built | Tests and CI; answers from a script, with scripted misbehaviour |
| `claude_cli` | built | The operator's own development and evaluation runs, on synthetic data |
| `anthropic` | to do (task 6.1) | Scans that other people start, synthetic data only |
| `bedrock` | to do (task 6.2) | Customer data: EU region, no provider-side retention |

Another vendor is one more implementation of the same protocol and must pass the same evaluation
thresholds before it is offered.

## The `claude_cli` worker

Runs on the operator's machine, outside the cluster, under the operator's own Claude Code login.
It is for the operator's own development and tests only, never to serve other people. Before
anyone else can start a scan, the deployment switches to `anthropic` or `bedrock`.

The provider refuses to start inside the container image or unless `DATA_CLASS=synthetic`. Each
call runs:

```
claude -p --model <id from LLM_MODEL_<ROLE>> --tools "" --setting-sources "" --strict-mcp-config \
  --no-session-persistence --system-prompt <prompt> --output-format json --json-schema <schema>
```

Document text goes in on standard input, never as an argument. The child process gets only the
environment it needs to find the login (`HOME`, `PATH` and the like); the login itself is never
read, copied or stored. The answer must match the schema; a usage-limit message is recorded as
`usage_limit`.

Smoke test, one synthetic passage, quote verified by code:

```
LLM_PROVIDER=claude_cli LLM_MODEL_CLAIMS=<model id> DEMO_PASSWORD=... SESSION_SECRET=... \
  uv run theauditflow worker --smoke
```

The scan pipeline that will drive the worker is `add-demo` groups 2 to 5.
