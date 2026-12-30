-- `scan.cache_salt`: a salt for this scan's model-answer cache and selection memory, in place of the
-- instance's LLM_CACHE_SALT. Set by the evaluation, so each run asks the model again whichever worker
-- runs it (the deployment's worker included). Null for every other scan: the instance's salt applies.

alter table scan add column cache_salt text;
