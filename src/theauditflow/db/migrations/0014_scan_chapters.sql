-- `scan.chapters`: the scan's plan of its triage step, written when the step starts: per chapter (a
-- standard's `theme`) the pack, its short name, the chapter's name and the requirement keys, in the
-- order they are triaged. A chapter is ready when its proposals are stored; they are stored together.
-- Null for scans from before this migration and until the triage step starts.

alter table scan add column chapters jsonb;
