---
status: current
last_reviewed: 2026-12-22
---

# theauditflow

Read-only audit preparation and triage. Stage: application skeleton with a screen on sample data
for ISO/IEC 27001:2022 and ISO 9001:2015 (dashboard, analysis, drill-down, xlsx export); the scan
pipeline comes next.

- [Start here](how-to/start-here.md): handover for the agent that builds and runs this.
- [Run it locally](how-to/run-locally.md) and [deploy to dev](how-to/deploy-dev.md)
- [Configuration](reference/configuration.md), including where the provisional name lives
- [Model provider port](reference/llm-provider.md) and the `claude -p` worker
- [Source connectors](reference/connectors.md): read-only Drive, Nextcloud and folder, allow-list, preflight
- [API](reference/api.md): endpoints, append-only decisions, writes from a browser
- [Norm packs](reference/norm-packs.md): the two standards in our own words, and why there is no standard text
- [Dashboard design](explanation/dashboard-design.md): information architecture, roles, visual system
- [What we miss for a full SaaS](reference/saas-gap-2026-12.md): ranked gaps with effort, December 2026
- [Requirements](reference/requirements.md): the owner's functional and non-functional requirements.
- [Coverage](reference/coverage.md): where each requirement lands, and what was changed.
- [Architecture](explanation/architecture.md)
- [Threat model](explanation/threat-model.md)
- [Hosting](reference/hosting.md)
- Decisions: `explanation/adr/`
- `reference/roadmap.yml`: the phases and what "done" means.
