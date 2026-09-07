# Pilot v0.1-diagnostic integrity report

Raw evidence import completed without normalization or agreement calculation.

## Imported evidence

- R01 completed: 25/25
- R02 candidate completed: 25/25
- Raw annotations: 50
- Human Gold: 0

## Known blockers

1. `R02_VERSION_CONFLICT` — candidate JSONL and alternate artifact are both preserved; authority is unresolved.
2. `CASE_ID_LABEL_LEAKAGE` — case IDs expose semantic information in some records.
3. `SCENARIO_SEMANTIC_COMPLETENESS` — some generated scenarios omit facts suggested by their IDs.
4. `ANNOTATION_NORMALIZATION_REQUIRED` — raw reviewer schemas differ and remain untouched.
5. `TASK_SCOPE_AMBIGUITY` — review notes identify ambiguity requiring later protocol correction.
6. `LEGAL_SOURCE_REVIEW_REQUIRED` — source/citation decisions require a later integrity phase.

Agreement, normalization, adjudication, Human Gold promotion, and Phase 8 are intentionally not started.

## Phase 7.3a classification

`PILOT_V0_1_STATUS = diagnostic_completed` (not final validation). The
diagnostic evidence exposed semantic case-ID leakage, scenario-generation
defects, task-scope ambiguity, an unresolved R02 artifact conflict, schema
normalization differences, and legal-source review items. Normalized outputs
are stored separately under `normalized_annotations/`; the raw evidence above
remains immutable and Human Gold remains zero.
