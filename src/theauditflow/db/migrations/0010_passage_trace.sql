-- Passage recall (openspec/changes/add-passage-recall): per requirement, the keys of the passages after
-- each step (candidates, each selection part with its picks, selected), as `passage_key` hashes. No text:
-- recall is computed from stored runs without a model call, and the record holds nothing of a document.
alter table proposal add column trace jsonb;
