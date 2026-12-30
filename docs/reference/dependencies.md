---
status: current
last_reviewed: 2026-12-30
---

# Dependencies and licences

Runtime dependencies, with the licence check of add-demo task 3.1. The product is distributed
under EUPL-1.2; every dependency is under a licence that allows that.

| Package | Use | Licence |
|---|---|---|
| fastapi, starlette, uvicorn, pydantic, pydantic-settings | API and configuration | MIT, BSD-3-Clause |
| psycopg (with psycopg-binary, which bundles libpq) | PostgreSQL | LGPL-3.0 (used as a library, unmodified; LGPL is on the EUPL-1.2 compatibility list); libpq: PostgreSQL licence |
| pypdf | PDF text extraction, pure Python | BSD-3-Clause |
| openpyxl | XLSX reading (and the export) | MIT |
| defusedxml | DOCX and WebDAV XML without DTDs or entity expansion | PSF-2.0 |
| pyyaml | Norm packs, sample and expected files | MIT |
| httpx | Source connectors | BSD-3-Clause |
| anthropic | The `anthropic` model provider (official SDK) | MIT |
| cryptography | Drive service-account signing; ID-token signature checks | Apache-2.0 or BSD-3-Clause |
| PyJWT | Verifying OIDC ID tokens against the issuer's keys | MIT |
| google-re2 | The workspace dictionary's patterns, on a linear-time engine (ADR 0014) | BSD-3-Clause |

**Ported code.** The validated patterns of the masking layer (`src/theauditflow/masking/patterns.py`:
BSN 11-proof, IBAN mod-97, e-mail, Dutch postcode with the post-box exception) are ported from
Wordsworth's `detectors.py`, MIT License, Copyright (c) 2026 Mark West, and changed there (grouped
IBANs, dotted BSNs, postcode with house number, phone, street with house number, personal URLs). MIT
code may be included in an EUPL-1.2 work with its notice kept.

**The recogniser service** (masking layer 3) runs as a separate, unmodified container, our own instance
in the product's namespace: OpenAnonymiser Light (EUPL-1.2), image
`ghcr.io/mwest2020/openanonymiser-light:v1.3.0`, built from its source. Its models, checked for
commercial use on 26 December 2026 against the publishers' own metadata:

| Model | Use | Licence | Commercial use |
|---|---|---|---|
| spaCy `nl_core_news_lg` 3.8.0 | Dutch NER engine in Presidio | CC BY-SA 4.0 (training data UD Dutch LassySmall and Alpino, CC BY-SA 4.0; vectors CC0) | Allowed with attribution; share-alike applies to adapted models, and the model is used unmodified |
| `urchade/gliner_multi_pii-v1` | Contextual PII recogniser (persons, street addresses) | Apache-2.0 | Allowed |
| `microsoft/mdeberta-v3-base` (tokenizer only) | GLiNER's tokenizer | MIT | Allowed |

Attribution: spaCy model by Explosion AI, trained on Universal Dependencies Dutch LassySmall and Alpino
(CC BY-SA 4.0); GLiNER by Urchade Zaratiana et al.

Development only: pytest, ruff, mypy, and hypothesis (property tests of the quote normalisation; MPL-2.0, not shipped in the image),
and Playwright with a headless Chromium (the browser test of the scan view; Apache-2.0, not shipped).

DOCX is parsed directly from its XML (no python-docx). There is no OCR: a PDF without a text layer
is recorded as `unreadable: no_text_layer` and gets a "read by hand" action. A licence-clean OCR
engine (for example Tesseract, Apache-2.0) would add a large native dependency and a sandbox; it is
not in the demo.

The demo set's binary forms are built by `scripts/build_demo_set.py` with the standard library and
openpyxl only.
