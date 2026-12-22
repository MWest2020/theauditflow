# Add overview, audit place and organisation style

## Why

The owner's feedback after the first sign-in (2026-12-22): a screen before the dashboard that says
in one look whether the organisation is in control per standard, and only then what is and is not in
order; a clear place for the audit itself; room for each organisation's own look; and the SaaS shape,
where a person lands in their own organisation and switching tenants sits behind a profile button.

Serves: FO-024 (workspaces), NFO-005 (audit log), NFO-018 (accessibility).

## What Changes

- An overview as the first screen: per standard one verdict (in control, not yet, unknown) from a
  rule in code with a version, the conditions that fail with links to their lists, and the audit.
- A planned audit per workspace (date, auditor, firm, scope), set by owner or consultant (new
  permission `plan`), shown on the overview and on a new Audit page with the auditor's confirmations,
  the report, the export and the audit log.
- Organisation style per workspace (owner): display name, logo (PNG, JPEG or sanitised SVG, at most
  200 KB) and primary colour, refused when any pair falls below WCAG AA 4.5:1 in the light or the dark
  theme; the dark colour is derived unless given. Stored in the database, logged.
- Header: no workspace switcher; organisation brand top left; a profile button with identity, role,
  organisation switching (only with more than one), new organisation, members, style, audit log and
  sign-out.
- "Confirmed by the auditor" now counts auditor confirmations; decisions by a person are counted
  separately.

Out of scope: a second logo for the dark theme, custom fonts, per-organisation domains.

## Impact

- Code: `analysis/glance.py`, `style.py`, `workspace_profile.py`, API routes, web views
  `view-overview.ts`, `view-audit.ts`, `view-style.ts`, header in `main.ts`.
- Data: migration 0003 (`audit` plan columns, `workspace_style` with row-level security).
