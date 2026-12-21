---
status: current
last_reviewed: 2026-12-21
---

# Start here: handover for the agent that builds and runs this

You own this project from here: build the demo, deploy it on the home cluster, keep it running.
There is no application code yet. The first goal is a working demo, as soon as possible, that reads
a Google Drive folder and a Nextcloud share.

## Read, in this order

1. `AGENTS.md` and the [handbook](https://github.com/MWest2020/handbook) working agreements.
2. `openspec/changes/add-demo/`: proposal, design, specs, tasks. This is what you build now.
3. [Threat model](../explanation/threat-model.md) and [hosting](../reference/hosting.md).
4. [Coverage](../reference/coverage.md) when you wonder why a requirement is missing or changed.

The decisions in `docs/explanation/adr/` are proposals the owner has not confirmed one by one.
Build on them; ask before you reverse one.

## Order of work

1. **Task groups 1 to 5 of `add-demo` need no key and no account.** Start there. They end in a full
   scan of the synthetic documents with the fake AI provider.
2. **Arrange access in parallel** (next section), so that it is not what you wait for later.
3. Groups 6 to 9: real AI provider, export and screen, image, deployment, docs.
4. Then `add-platform-foundation`, then `add-source-onboarding`. Not before the demo has been shown.

## Access to arrange

Secrets go straight into the cluster as out-of-band Secrets. Never in git, an issue or a mail.

| What | How | Who |
|---|---|---|
| Nextcloud | On the owner's existing Nextcloud: a new account without groups or other shares, and one new folder shared to it with read permission only. App password made while logged in as that account. Never an app password of the owner: no read-only app password was found, so it would open all their files. | Agent; owner if admin rights are missing |
| Google Drive | Project with the Drive API on, a service account, JSON key. One new folder shared with the service account as Viewer. | Owner, or agent if it can already manage a project |
| AI provider, now | None needed: `claude -p` under the owner's own login on the machine, in a worker outside the cluster (task 6.0). Synthetic data only, runs started by the owner or by you for them. Do not copy that login into the cluster. | Agent |
| AI provider, before others can start a scan | A key for the Anthropic API (synthetic data only), or Bedrock in an EU region. | Owner |
| Database | Own database and role on the shared PostgreSQL cluster. | Agent |
| Domain | `theauditflow.nl` is registered and parked at its registrar. Zone as code in `homelab`, like the other domains; turn DNSSEC off at the registrar before the nameservers move. | Agent prepares, owner switches at the registrar |
| Deployment | An application in `homelab`, following the existing pattern: tunnel, digest-pinned image. | Agent |

The connectors cannot write. Someone else puts the synthetic documents in both folders.

## Rules that do not bend

- Synthetic documents only on the home cluster. Never a customer's, never the owner's own.
- The earlier audit tool is reference only: copy no code, prompts or norm texts from it. It has
  another copyright holder.
- No text of ISO, NEN or VCA standards in this repository, in a prompt or on the screen.
- A finding without a quote that code has verified is never shown as supported.
- The demo is not reachable without a login.
- The product name is provisional. Keep the display name and base URL in one configuration value each,
  and out of table names, routes and API fields.

## The demo is done when

- One scan reads both the Drive folder and the Nextcloud share.
- It shows all three parts: landscape, triage and audit preparation. Two out of three is not a demo.
- The planted contradictions, duplicate and gaps are found, within the thresholds of the
  `demo-evaluation` spec, with a real AI provider.
- An override with a note survives a second scan, and the xlsx export opens.
- It runs on the cluster behind the login, and [the roadmap](../reference/roadmap.yml) carries the evidence.

Mail the owner then, with the address and what does not work yet. Before that, mail only for a step
that only the owner can do, all of them in one message.
