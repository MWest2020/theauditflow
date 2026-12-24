-- An audit's scope set by the operator (`theauditflow scope`) stays as set: seeding the demo scope no
-- longer overwrites it. Any pack on disk can be in a scope, not only the two ISO packs.

alter table audit add column scope_custom boolean not null default false;

-- Deleting a whole workspace on request (`theauditflow delete-workspace`): decisions are append-only,
-- except in the one transaction that deletes their entire workspace and says so. Events keep their own
-- floor (365 days, no content), so the audit log of who did what outlives the deletion until then.
create or replace function refuse_change() returns trigger language plpgsql as $$
begin
  if tg_op = 'DELETE' and tg_table_name = 'decision'
     and current_setting('app.workspace_delete', true) = old.workspace_id::text then
    return old;
  end if;
  raise exception '% is append-only', tg_table_name;
end $$;
