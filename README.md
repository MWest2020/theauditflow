# theauditflow

Read-only landscaping, triage and audit preparation, on the policies and
procedures an organisation already has, wherever they are.

- **Landscape:** what the documents say, per topic, and where they contradict.
- **Triage:** how that compares to a standard, and what matters most.
- **Preparation:** what to do before the audit, and what to ask whom.

Every finding carries a quote that code has checked against the source; the
auditor decides.

**Building this? Start at [the handover](docs/how-to/start-here.md).**

**Status: specification.** There is no application code yet. What gets built is
decided in [`openspec/changes/`](openspec/changes/).

- [Requirements](docs/reference/requirements.md) and [where each one lands](docs/reference/coverage.md)
- [Architecture](docs/explanation/architecture.md) and [threat model](docs/explanation/threat-model.md)
- [Hosting](docs/reference/hosting.md)
- [Roadmap](docs/reference/roadmap.yml)

## Working here

`bash verify.sh` runs every check; CI runs exactly the same script. It needs
Python 3 and Node.js. Changes are decided in `openspec/changes/<id>/` first, then built.

This repository never contains customer documents or the text of ISO, NEN or VCA
standards.

License: [EUPL-1.2](LICENSE).
