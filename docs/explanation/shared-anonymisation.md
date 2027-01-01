---
status: draft
last_reviewed: 2027-01-01
---

# Shared masking base with Wordsworth (pointer)

The owner asked on 1 January 2027 for one base for the recognition of personal data, shared by this
product and Wordsworth, so that an improvement in one reaches the other. The design note lives in
the Wordsworth repository, in Dutch:
[docs/explanation/shared-anonymisation.md](https://github.com/MWest2020/wordsworth/blob/main/docs/explanation/shared-anonymisation.md).

Nothing changes here until the owner has decided. What the note says about this repository:

- **Today.** The masking layers (ADR 0014) keep their own patterns (`masking/patterns.py`, ported
  from Wordsworth's `detectors.py` and improved here since), never-mask list (`masking/never_defaults.py`)
  and recogniser adapter (`masking/detector.py`). Both products run the same OpenAnonymiser Light
  image, each its own instance. The patterns have drifted: of three BSN spellings checked, this
  product finds a different set than Wordsworth, and one BSN in two spellings gets two placeholders
  here because the value is not normalised per type before its code is derived.
- **Recommended route.** A shared MIT package, `nl-pii-core`, for everything deterministic:
  validation and patterns, normalisation per type with the spellings that belong to it, lists as
  data with a reason per entry, one recogniser client, and a synthetic regression set of cases from
  both products. The recogniser stays unmodified and model-only, on one image digest for both
  instances. Each product takes a tagged release into its own code and checks its hashes in a test.
- **What stays here.** Placeholders and their key, the workspace dictionary, the guard in front of
  every provider, restoration. None of that moves.
- **Numbers this product must keep on every version bump.** Round trip: 0 of 56 planted values whole
  in any request ([29 December](../reference/eval-2026-12-29-masking-roundtrip.md)); span leaks:
  at most 5 of 1,000 person names and 0 of 300 for each other type
  ([26 December](../reference/eval-2026-12-26-pseudonymisation.md)).
- **Rules that hold for the package.** English, no standard text (the regression set holds invented
  sentences only), no document text.
