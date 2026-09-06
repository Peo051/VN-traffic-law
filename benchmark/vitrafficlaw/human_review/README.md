# ViTrafficLawBench — Human Review Package (Phase 7.2 / 7.2a)

This is a deterministic, publication-oriented preparation package. No human
annotation has been performed and no case has been promoted to
`human_reviewed_gold`.

`review_sample.jsonl` is an internal sample/audit view preserving split and origin.
`reviewer_A_assignments.jsonl` and `reviewer_B_assignments.jsonl` are blind first
pass forms: only `review_case_id`, `scenario`, `event_date` and instructions are
shown. They do not expose origin, expected labels, rules, citations, fines or
points. `pilot_assignments.jsonl` is a 25-case pilot with no results.

`adjudication_queue.jsonl` remains empty until two real annotations disagree.
`review_progress.json` contains workflow counts and pseudonymous IDs only. Original
train/dev/test membership is preserved in the internal sample and never changed.

Phase 7.2a keeps the canonical 950-case corpus while separating model-eligible
splits (`train=615`, `dev=247`, `test_source_gold=74`) from
`splits/quarantine.jsonl` (`14` generated cases). Quarantine rows are excluded
from training, tuning, retrieval, few-shot selection and model selection, but
may remain in this internal human-review sample. The blind assignment files do
not expose split, origin or quarantine status; those fields exist only in
`review_sample.jsonl` and `pilot_metadata.jsonl` for audit reconciliation.

The sample uses seed `20260906` and algorithm version
`vitrafficlaw-review-sampler-v1`. Once review starts, difficult cases are not
replaced. Reviewers complete Stage A (facts, missing/unknown, actor, vehicle,
ambiguity) before Stage B (status, violations, temporal applicability,
normative/sanction citations, fine and points). Confidence is 1–3. No actual review
duration is asserted; workload planning is pilot count plus full sample count and
the required fields in the annotation schema.

The manifest includes the average scenario length, required Stage A/B fields, pilot
coverage, sampling hash and deterministic selected IDs. It intentionally does not
invent a person-hour estimate before the pilot is reviewed.
