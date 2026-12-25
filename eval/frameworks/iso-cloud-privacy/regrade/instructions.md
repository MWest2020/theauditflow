# Blind grading task (read-only)

You are an experienced information-security and privacy auditor. Grade a fictional Dutch SaaS provider
("Wolkenveld Diensten B.V.", fictitious) against the requirements in `requirements.yaml`, using ONLY the
nine documents in `documents/`. Read only files in this folder. Do not modify or create any files.
Do not use any other source. The requirement labels and questions are a pack author's own wording,
not the text of any standard; grade against the question as written.

## States (pick exactly one per requirement)

- `conform`: the documents show the arrangement asked about is in place, and they are consistent about it.
- `minor`: the arrangement exists but is incomplete, partly planned, out of date, or two documents
  contradict each other on it.
- `major`: the documents themselves show that the arrangement is missing or explicitly not in place
  for something central to the question (for example a document says it "has not yet been drawn up").
- `unclear_interview`: the documents do not address the question (only neighbouring subjects); only an
  interview can settle it. Absence rule: when nothing in the documents addresses the question, the state
  is `unclear_interview`, even when you suspect it is missing. Exception: when
  `documented_information_required` is true, a proven absence may be `minor` or `major`.

Where a fair reader could defensibly pick a neighbouring state, name it under `also_acceptable`
(at most one; leave empty when only one state is defensible).

## Output

Return ONLY one YAML document, no prose before or after, in exactly this shape:

```yaml
requirements:
  - pack: <pack id>
    clause: "<clause>"
    state: conform|minor|major|unclear_interview
    also_acceptable: [<state>]     # or []
    evidence: ["<document file name>", ...]   # documents your grade rests on; [] when none
    quotes:                        # 1-2 quotes; [] for unclear_interview with no relevant passage
      - doc: "<document file name>"
        text: "<one sentence copied EXACTLY, character for character, from the document>"
    rationale: "<1-3 sentences in English>"
    action: "<what the organisation should do; omit when conform>"
    interview_question: "<question for the auditor to ask; omit when conform>"
contradictions:                    # every pair of statements in two different documents that contradict each other
  - topic: "<short topic>"
    explanation: "<one sentence>"
    requirements: ["<pack id>:<clause>", ...]   # the in-scope requirements it touches
    a: {doc: "<file name>", text: "<exact sentence>"}
    b: {doc: "<file name>", text: "<exact sentence>"}
```

Quotes must be copied literally (same words, punctuation and capitals) from a single line of the
document; do not join sentences from different lines, do not translate. Grade all 36 requirements.
