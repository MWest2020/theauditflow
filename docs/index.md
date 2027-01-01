---
status: current
last_reviewed: 2027-01-02
---

# theauditflow

Read-only audit preparation and triage. Stage: demo with a working scan pipeline (sources,
extraction, duplicates, claims, contradictions, triage, preparation, PostgreSQL, job queue) for
ISO/IEC 27001:2022 and ISO 9001:2015, on synthetic documents; dashboard, analysis, drill-down and
xlsx export read from it.

## Using it

For design partners, consultants and operators. The app's footer links here.

- [How the standard packs work, and how far each is tested](reference/norm-packs.md#status-per-pack-how-far-each-is-tested):
  one question per clause in our own words, never the standard's text; you keep your licensed copy next to
  it and the auditor judges against the real standard; what you may load yourself is your own criteria
  ([own standards](reference/own-standards.md))
- [How it works, end to end](explanation/how-lantri-works.md): sources, ingest without a model, the model
  step (landscape, triage, preparation), decisions and the audit, what is evaluated and the limits
- [Your first scan](how-to/first-scan.md): from sign-in to report, with screenshots
- [Screens and buttons](reference/screens.md): every screen, what each button does, Detail and Summary, roles
- [Models and tokens](reference/models-and-tokens.md): the providers that exist, where they are configured,
  which model does what, what counts as a token, where to see the spend, what a scan costs
- [Masking before the model](reference/masking.md): what it replaces, optional and off by default, measured
  results and limits

## For the people who build it

- [Start here](how-to/start-here.md): handover for the agent that builds and runs this.
- [Brief: the app as a story, a site, previews first](how-to/story-redesign-brief.md): the owner's redesign request of 2026-12-22.
- [Plan: the app as a story](plans/story-redesign.md): design previews per chapter, effort, open questions with defaults; nothing built before the owner's review.
- [Brief: site in pages, style variants, pricing](how-to/site-and-pricing-brief.md): the owner's request of 2026-12-23, with a first price proposal.
- [Run it locally](how-to/run-locally.md) and [deploy to dev](how-to/deploy-dev.md)
- [Configuration](reference/configuration.md), including where the provisional name lives
- [Product site](reference/site.md): seven static pages in Dutch and English under `/site/`, behind the login until the owner says it may be public
- [Cost per scan and the pricing model](reference/pricing-cost-model.md): model cost and duration per scan measured on a real-size synthetic set, per model profile; rescans; the offers capped on tokens with their margin; retention; bring-your-own-key design note
- [250-document cost run, 31 December](reference/eval-2026-12-31-cost-250.md): not run, estimate USD 12.3 against a limit of 12; demo scan on the current image succeeded at USD 0.23
- [One demo scan with the prompt cache, 30 December](reference/eval-2026-12-30-prompt-cache.md): 73 % of the input read from the cache, USD 0.22 against 0.32, same quality; one preparation call failed
- [Which model for which role](reference/model-choice.md): the model mixes tried against the evaluation thresholds, and why Haiku reads and selects while Sonnet judges
- [Model provider port](reference/llm-provider.md) and the `claude -p` worker; the cost ledger and the monthly cap
- [Model providers: design for a configurable provider](explanation/model-providers.md): the port today, Bedrock EU, an OpenAI-compatible endpoint, evaluations per provider and the owner's setup flow; draft, nothing built
- [Ingest without a model](reference/ingest-without-model.md): what ingestion does without a model, what a model would add there, and the model step with its masking choice
- [Source connectors](reference/connectors.md): read-only Drive, Nextcloud and folder, allow-list, preflight
- [API](reference/api.md): endpoints, scans, append-only decisions, writes from a browser
- [Readiness rule](reference/glance-rule.md): how the overview decides in control, not yet or unknown per standard
- [Data model](reference/data-model.md): tables, migrations, job queue
- [Evaluation 2026-12-25](reference/eval-2026-12-25.md): the final prompts of 25 December (claims-2, compare-3, triage-4) against the gold set, every threshold met
- [Run-to-run variance 2026-12-25](reference/eval-2026-12-25-variance.md): five runs per framework set and per lab company on the same inputs; what is systematic and what varies, per step
- [Evaluation 2026-12-24](reference/eval-2026-12-24.md): the default model profile (Haiku reads and selects, Sonnet judges) against the gold set, every threshold met
- [Evaluation 2026-12-22](reference/eval-2026-12-22.md): the pipeline with a real model (Sonnet for every role) against the gold set, every threshold met
- [Dependencies](reference/dependencies.md): libraries and their licences
- [Own standards](reference/own-standards.md): the organisation loads its own criteria (policies, procedures, internal controls, a customer's requirements), never the text of an ISO or NEN standard without an AI licence; checks the list, activates it; where the text lives; planned own questions per clause
- [Run the mock-company lab](how-to/own-standards-lab.md): three fictional companies written by one role and scanned through the API by another, in notebooks; how to upload the documents yourself
- [Norm packs](reference/norm-packs.md): how a pack works (one question per clause in our own words, never the standard's text), the generated status table per pack (in the pack, measured, result, licence, licensed-copy review, known gaps), and the licence terms
- [Framework evaluations](reference/framework-evals.md): how a new pack is tested end to end on a synthetic set before the site may name it
- [Claims on the site](reference/site-claims.md): every claim on the product site with its evidence, or marked planned; a test keeps it that way
- [Dashboard design](explanation/dashboard-design.md): information architecture, roles, visual system
- [What we miss for a full SaaS](reference/saas-gap-2026-12.md): ranked gaps with effort, December 2026
- [Requirements](reference/requirements.md): the owner's functional and non-functional requirements.
- [Coverage](reference/coverage.md): where each requirement lands, and what was changed.
- [Architecture](explanation/architecture.md)
- [Threat model](explanation/threat-model.md)
- [Shared masking base with Wordsworth](explanation/shared-anonymisation.md): pointer to the design note for one shared recognition base (`nl-pii-core`), draft, nothing changed yet
- [Hosting](reference/hosting.md)
- Decisions: `explanation/adr/`
- `reference/roadmap.yml`: the phases and what "done" means.
