# Design: savings on model calls

- **A breakpoint only where the prefix repeats.** Writing a cache entry costs 1.25 times the input price, so
  marking text that no other call shares makes a scan dearer. Marked: our system prompt (every role), the
  topic list (claims), and the documents in selection when no candidate was cut.
- **Not marked:** triage passages (each requirement has its own), claims in summaries and comparisons (each
  topic has its own), and selection candidates cut per requirement (`TRIAGE_MAX_PASSAGES`), as at 250 documents.
- **A requirement's text is not a shared prefix.** Each requirement is asked once in selection and once in
  triage, with different models, and a cache entry belongs to one model.
- **Five-minute entries.** Each read renews the entry and a scan's calls follow each other within seconds.
  One-hour entries cost 2 times the input price to write; they are priced in the ledger but not used.
- **Batches sit behind the provider port.** The pipeline is unchanged: calls that arrive together become one
  batch. A step already starts its calls together, so a scan is about six batches.
- **Batch jobs belong to the evaluation's process** (`job.batch`), so the deployment's worker never waits for a
  batch. When the evaluation is gone for 15 minutes, any worker finishes the scan with direct calls.
- **Calls in a batch are held against both caps** at an estimate until they are recorded; otherwise one batch
  could pass the monthly cap by its whole size.
