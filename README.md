# theauditflow

Read-only landscaping, triage and audit preparation, on the policies and
procedures an organisation already has, wherever they are.

- **Landscape:** what the documents say, per topic, and where they contradict.
- **Triage:** how that compares to a standard, and what matters most.
- **Preparation:** what to do before the audit, and what to ask whom.

Every finding carries a quote that code has checked against the source; the
auditor decides.

**Building this? Start at [the handover](docs/how-to/start-here.md).**

**Status: skeleton.** The API and one screen run on sample data: made-up documents of a fictional
company and fixed example answers, clearly labelled. The scan pipeline and the Google Drive and
Nextcloud connectors come next. What gets built is decided in [`openspec/changes/`](openspec/changes/).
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
