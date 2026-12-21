---
status: current
last_reviewed: 2026-12-21
---

# Run it locally

Needs Python 3.12 with [uv](https://docs.astral.sh/uv/) and Node.js 20.

```
cd web && npm ci && npm run build && cd ..
DEMO_PASSWORD='choose-a-local-password' SESSION_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" \
  COOKIE_SECURE=false uv run theauditflow api --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` and sign in with the password. The screen shows the sample: made-up
documents of the fictional Noordwal Demo B.V. and fixed example answers, with a banner that says so.

- `bash verify.sh` runs every check (CI runs the same script).
- `uv run theauditflow openapi` rewrites `openapi/openapi.json`; then `npm run gen` in `web/`
  regenerates the typed client. Both are checked for drift.
- The sample answers are in `eval/demo/sample.yaml`; the document texts in
  `eval/demo/documents/text/`. Every quote in the sample must be found literally in its document,
  or the API refuses to start.
