---
status: current
last_reviewed: 2026-12-25
---

# Own standards: bring your own standard

A customer loads the standard they hold a licence for into their own workspace, checks the list of
requirements read from it, confirms the licence and activates it. From then on it is in that workspace's
scope next to the [starter packs](norm-packs.md); no other workspace can see it. Decision:
[ADR 0012](../explanation/adr/0012-customer-loaded-standards.md).

## How it works

1. **Upload** (owner or consultant): PDF, DOCX, XLSX, Markdown or text, at most 5 MB, on the Standards
   page (profile menu) or `POST /v1/workspaces/{id}/standards`. The file is not kept; a SHA-256 of it is.
2. **Read without a model** (`src/theauditflow/packs/importer.py`):
   - a line that starts with a clause number (`5.2`, `A.5.1`, `REQ-04`, `ORG.3`, `Article 7`) opens a
     requirement; the lines after it up to the next number or heading are its text;
   - a number that is the start of other numbers (`5` before `5.1`) is a section: its title is the theme;
   - table rows (XLSX, a table in DOCX or Markdown) with a header row naming the number, title, text and
     theme columns in English or Dutch; without a header: number, title, text;
   - contents lists (dotted leaders with a page number) are skipped; scope, normative references, terms,
     foreword, introduction and annexes are listed but switched off;
   - "documented information asked for" is proposed from words such as *record, documented, written,
     vastgelegd, legt ... vast*; the customer corrects it.
3. **Check and edit**: number, section, title, text, the documented-information flag, and on or off per
   requirement. Each save is a new revision; a save on top of someone else's newer save is refused
   (`stale_revision`).
4. **Activate** (owner only): only with the confirmation that the licence allows this use, including processing by
   the model provider during a scan. Who confirmed it and when is recorded. For ISO and NEN standards that
   is usually not allowed: replace the text with your own wording first.
5. **Scope**: tick the standard on the Standards page, or `PUT /v1/workspaces/{id}/scope`
   (`{"items": [{"pack": "<id>"}]}`; `clauses` for a subset). Requirements switched off cannot be in scope.
6. **Scan** as usual. The model gets the clause number, title, the requirement text (introduced as the
   organisation's own standard) and the flag.

## Where the text lives, and when it goes away

| What | Where | Who can read it | Deleted |
|---|---|---|---|
| Requirement list and text | `own_requirement` | members of that workspace only (forced row-level security); the full text only the roles the owner allows (next section) | with the standard, and with the workspace (`theauditflow delete-workspace`) |
| Name, status, revision, licence confirmation, upload hash | `own_standard` | idem | idem |
| The uploaded file | nowhere | nobody | never stored |
| The text in a model request | the model provider, during that workspace's scan | the provider's terms | per the provider's retention (none on the planned EU route) |

Earlier scans keep their answers when a standard is edited or deleted; the overview lists only
requirements that still exist and are switched on.

## Who reads the full text: the owner's choice

Whether the read-only roles may read a licensed standard's text depends on the customer's licence, so
the owner decides (owner's decision of 25 December 2026, issue #16). One setting per workspace,
`workspace.norm_text_readers` (migration `0009_norm_text_access.sql`):

| Setting | Full text for | Everyone else |
|---|---|---|
| `editors` (default) | owner and consultant | number, section, title and the flags; the text is an empty string and `text_hidden` / `question_hidden` is true |
| `all_members` | every member, also auditor and viewer | |

- **Only the owner changes it**: `PUT /v1/workspaces/{id}/norm-text-access` with
  `{"readers": "editors" | "all_members"}` (permission `manage`; logged as `standard.text_access`, a
  refused attempt as `denied`). Every member can read it with `GET` (`readers` and `you_see_text`). On
  screen: the Standards page, card "Who reads the full text".
- **Enforced in the API, per request**, wherever the text would leave the server: the standard itself
  (`GET .../standards/{standard_id}`, and the answers of import, save and activation), the overview
  (`triage.requirements[].question` of an own standard), the xlsx export (built from that overview), and
  the requirement returned after a decision or a confirmation. The starter packs' questions are our own
  words and are always shown. The list of standards and the scope carry no text.
- **The model's own sentences**, shown to every member:
  - actions and interview questions: the request that writes them carries the requirement's number and
    title only, never an own standard's text (`prepare_requirement` in `src/theauditflow/analysis/pipeline.py`);
  - the rationale is written with the text in view (the triage step needs it); its prompt tells the model
    not to quote or paraphrase the standard, but no code checks that. This is the accepted limitation: a
    rationale may echo a few words of the text.
- Tests: `tests/test_own_standards.py` (`test_read_only_roles_see_number_and_title_until_the_owner_opens_the_text`,
  `test_overview_export_and_confirmations_hide_the_text_from_read_only_roles`,
  `test_the_roles_that_always_read_the_text_are_the_editing_roles`),
  `tests/test_pipeline.py::test_the_prepare_request_never_carries_an_own_standards_text`, and the role
  matrix in `tests/test_access.py`.

## Operator CLI

```
uv run theauditflow standard <workspace> import <file> [--name "..."]
uv run theauditflow standard <workspace> show <id> --out review.yaml   # edit this file
uv run theauditflow standard <workspace> apply <id> review.yaml
uv run theauditflow standard <workspace> activate <id> --licence-confirmed
uv run theauditflow scope <workspace> --set <id>
uv run theauditflow standard <workspace> list
uv run theauditflow standard <workspace> delete <id>
```

## Tested

- Import of Markdown (the fictional [Nordkade baseline](../../eval/own-standard/nordkade-baseline-2.1.md):
  27 numbered entries, 24 requirements on, the contents list skipped), DOCX headings and tables, XLSX with a
  header row; refusals for unsupported, empty, unnumbered and too-large files
  (`tests/test_own_standards.py`).
- The API end to end with the fake provider: upload, edit, stale save refused, activation refused without
  the confirmation, scope, scan, overview with the edited text, deletion out of scope and overview, events.
- Isolation: another workspace's list is empty, the id answers 404, a scope naming it is refused, the
  database returns no rows across workspaces and refuses a write across them.
- Deletion with the workspace, and only that workspace's rows.
- Hostile uploads: the import runs in a child process with a 30-second limit and 1 GB of memory, lines are
  cut to 2,000 characters before any pattern runs, and parsing stops past 5,000 numbered lines.
- Two saves on the same revision: one wins, the other is refused, also at the same moment (the check is in
  the update). Activation names the revision the owner looked at; only the owner may activate.
- The accuracy of a scan against an own standard on three fictional companies, two runs each:
  [report of 24 December 2026](eval-2026-12-24-own-standard.md): 93 % of proposals within the accepted
  states, runs agree on 97 %, 4 of 5 planted contradictions found; [the lab](../how-to/own-standards-lab.md).
