---
status: current
last_reviewed: 2026-12-22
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
| cryptography | Drive service-account signing; ID-token signature checks | Apache-2.0 or BSD-3-Clause |
| PyJWT | Verifying OIDC ID tokens against the issuer's keys | MIT |

Development only: pytest, ruff, mypy, and hypothesis (property tests of the quote normalisation; MPL-2.0, not shipped in the image).

DOCX is parsed directly from its XML (no python-docx). There is no OCR: a PDF without a text layer
is recorded as `unreadable: no_text_layer` and gets a "read by hand" action. A licence-clean OCR
engine (for example Tesseract, Apache-2.0) would add a large native dependency and a sandbox; it is
not in the demo.

The demo set's binary forms are built by `scripts/build_demo_set.py` with the standard library and
openpyxl only.
