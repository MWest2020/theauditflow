# theauditflow

Read-only landscaping, triage and audit preparation, on the policies and
procedures an organisation already has, wherever they are.

- **Landscape:** what the documents say, per topic, and where they contradict.
- **Triage:** how that compares to a standard, and what matters most.
- **Preparation:** what to do before the audit, and what to ask whom.

Every finding carries a quote that code has checked against the source; the
auditor decides.

**Building this? Start at [the handover](docs/how-to/start-here.md).**

**Status: demo.** The scan pipeline runs end to end on synthetic documents of a fictional company:
read-only sources, extraction with anchors, duplicates, claims, contradictions, triage and audit
preparation, stored in PostgreSQL, with every quote verified by code. In CI and on the dev cluster
the model's part replays hand-written answers; a real model runs on the operator's machine and is
measured in [the evaluation report](docs/reference/eval-2026-12-22.md). What gets built is decided in [`openspec/changes/`](openspec/changes/).
[Run it locally](docs/how-to/run-locally.md).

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
