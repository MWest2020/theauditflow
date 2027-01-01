---
status: current
last_reviewed: 2027-01-01
---

# Masking before the model

What masking does, how to switch it on, what was measured, and what it does not do. The decision and
its details are in [ADR 0014](../explanation/adr/0014-personal-data-pseudonymised-before-model-calls.md);
the code is `src/theauditflow/masking/`.

## What it does

Before any text goes to a model, direct identifiers are replaced by placeholders on our side, and put
back in the results. The screen, the report and the export show the original text.

- **Replaced**: person names, e-mail addresses, phone numbers, IBANs, citizen service numbers (BSN),
  postcodes with house number, street addresses, URLs with a personal path, and every term in the
  organisation's own dictionary (customers, suppliers, systems, projects).
- **Three layers, in this order**: the organisation's dictionary; patterns with validation (IBAN
  checksum, BSN eleven-test, initials with a surname); a name recogniser for person names and addresses.
  The recogniser is our own instance of OpenAnonymiser Light, inside the cluster, with no outbound
  network. A never-mask list keeps role titles and product names from being taken for people.
- **Placeholders** look like `[PERSON-K7Q2XD9M3A]`: a type and a code from a keyed hash of the value,
  per organisation. The same person gets the same placeholder in every passage and every scan, so the
  model can still tell "the same person" and cached answers stay valid. No list of people is stored.
- **Restored per request.** Quotes are checked against the masked text the model saw and stored as the
  original text at the same place. Other model text gets back only the placeholders of its own request;
  anything else placeholder-shaped becomes "[unknown reference]".
- **Fails closed.** If the recogniser is unreachable, or a final check still finds an identifier in an
  outgoing request, the scan stops before that call with a reason on screen. There is no silent
  fallback.

## Optional, off by default

| Who | What |
|---|---|
| The owner | Switches masking on or off for the organisation on the **Masking** page (profile menu). Off by default. When on, every scan masks and nobody below the owner can turn it off for a scan |
| Owner and consultant | Choose per scan, when starting a full scan or the model step with a cloud model: **Mask personal data first, restore it in the results** (proposed when the instance can mask) or **Send the text as written**. Maintain the dictionary and the never-mask list; use **Try it** to see a sample text masked (nothing stored, no model called) |
| Everyone | Sees the setting, the scan's masking report (counts only, never a value) and, on a requirement, **What the model saw** next to the original |

An ingest never calls a model, so it needs no choice; it counts what would be replaced (a preview) and
keeps the detections, so the model step does not run the recogniser again.

## What the instance needs

| Setting | Meaning |
|---|---|
| `MASKING_SECRET` | At least 32 characters; each organisation's placeholder key is derived from it. Never logged. Changing it changes every placeholder, so the next masked scan asks every request again |
| `MASKING_NER_URL` | The recogniser instance; on the dev preview `lantri-recogniser` in the cluster |
| `MASKING_NER_TIMEOUT_S`, `MASKING_NER_LANGUAGE` | Timeout per call (default 120 s), `nl` or `en` |

Without both of the first two, nobody can switch masking on and the page says "This instance cannot mask
yet". `DATA_CLASS=customer` does not start without them ([configuration](configuration.md#data)).

## Measured

All on synthetic data with planted identifiers; nothing here is a claim on the product site yet.

| Question | Result | Report |
|---|---|---|
| How many planted identifiers get past the masker? | Person names: 5 of 1,000 (upper bound 1.2 %). E-mail, phone, IBAN, BSN, postcode, street: 0 of 300 each. Measured after a rule was added following the held-out result (3 of 273 names), so not held-out evidence | [26 December](eval-2026-12-26-pseudonymisation.md) |
| Does anything reach the model API? | Four full scans through the Anthropic API, every request inspected: **0 of 56** planted values, 0 of 15 people, 0 requests with the organisation's name | [29 December](eval-2026-12-29-masking-roundtrip.md) |
| Does everything come back? | 209 of 209 quotes found literally in the documents; 29 of 29 model texts restored; 0 placeholders or codes left in 348 stored texts, the overview or the export | [29 December](eval-2026-12-29-masking-roundtrip.md) |
| Does it cost audit quality? | Five scans masked against five unmasked on the demo set: planted contradictions 5 of 5 in all ten; requirements within their accepted states 23.6 against 24.0 of 27; one requirement differed in two masked runs, not a difference five runs can tell from chance (p = 0.44). **No quality loss that five runs can show** | [30 December](eval-2026-12-30-masking-5plus5.md) |
| What does it cost? | About 4 % more tokens, USD 0.014 more per demo scan (about 5 %), 7 seconds | [30 December](eval-2026-12-30-masking-5plus5.md) |

Open before the site may name masking: the 250-document run and the remaining tasks of
`add-pseudonymisation` (roadmap).

## What it does not do

- **It does not make documents anonymous.** Job titles, small teams and described events can still
  point to a person. Masked text is still personal data. Say "direct identifiers are replaced", never
  "anonymous".
- **The rest of the text still goes to the model provider.** Masking removes identifiers, not the
  content. Where the text goes depends on the provider ([models and tokens](models-and-tokens.md)):
  on the dev preview that is the Anthropic API directly, not an EU region. The Masking page's "Off"
  sentence ("inside the EU, without retention by the provider") describes the planned `bedrock` route,
  not today's dev preview.
- **Over-masking can change an answer.** The recogniser also masks role words and some system names.
  In one evaluation it masked a system name as a person and that requirement lost its evidence. Add such
  words to the never-mask list.
- **Images and scanned PDFs** are not read at all (no text layer), so they are neither masked nor sent.
- **One spelling per value.** "ANOUK BAKKER" and "Anouk Bakker" share a placeholder; model text is
  restored to the first spelling seen. Quotes keep the document's own characters.
- **Small samples.** Fifteen planted people in the round trip show no leak there, not a leak rate; the
  rate is the 1,000-name measurement.

## One recogniser base with Wordsworth

The recogniser image is the one Wordsworth runs, as a separate instance. An improvement to the image
helps both after an image update; the pattern and dictionary layers are this repository's own code. A
shared base is a draft: [shared masking base](../explanation/shared-anonymisation.md).
