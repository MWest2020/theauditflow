-- Who in a workspace may read the full text of its own standards (src/theauditflow/own_standards.py,
-- docs/reference/own-standards.md). Whether the read-only roles may read it depends on the customer's
-- licence, so it is the owner's choice: 'editors' (owner and consultant, the default) or 'all_members'
-- (also auditor and viewer). Others see number and title only. Changed only through the API by the owner.

alter table workspace add column norm_text_readers text not null default 'editors'
  check (norm_text_readers in ('editors', 'all_members'));
