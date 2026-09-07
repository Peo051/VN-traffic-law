# Phase 7.3d — ViTrafficLawBench methodology correction report

## 1. Phase 7.3d Summary

- Initial SHA: `65fd8ab` (Pilot v0.2 report finalized).
- Required implementation SHA: `bac72a2beda70c04e2f12e3fb5f21131b1b191fe`; final implementation SHA after evidence hardening: `17ecb2c`.
- Previous version: `ViTrafficLawBench v0.2-candidate`.
- Current candidate: `ViTrafficLawBench v0.3-candidate`.
- Scope: wording leakage repair, open-world guideline correction, source-audit preparation, and a fresh confirmation-pilot package. No human review was started.

## 2. Human Evidence Integrity

Pilot v0.1 and v0.2 raw bytes were re-hashed before and after the repair and remain unchanged. v0.2 normalization, diagnostics, disagreement evidence, and reviewer forms were not adjudicated or promoted. `HUMAN_GOLD=0`.

## 3. Answer-Leakage Audit

All **950** scenarios were audited using scenario text only (expected answers were not used for classification). Final counts are: `CLEAN_OBSERVATIONAL=950`, `POTENTIAL_META_LANGUAGE=0`, `ANSWER_LIKE_LEAKAGE=0`, `LEGAL_CONCLUSION_LEAKAGE=0`. The pre-repair audit found 41 materiality/answer-direction cases and 13 direct temporal conclusions; the known Pilot v0.2 defects HR2_0004, HR2_0005, HR2_0006, and HR2_0021 are all covered (`known 4/4`).

## 4. Root Causes

The shared concept renderer appended evaluator language to missing-fact cases and a legal conclusion to temporal-negative cases. The v0.2 guideline also left positive-license scope, materiality, sanction resolution, and zero/null points under-specified.

## 5. Repair

The upstream renderer now emits observations such as a record not recording a field, without asserting materiality or a legal result. **54** generated scenarios changed; structured facts and event dates changed **0**. Source Gold changed **0** and remains protected. Final generated eligible leakage is **0** and generation defects are **0**. Fail-closed validation rejects prohibited wording before generated artifacts are eligible.

## 6. Guideline v0.3

Created `benchmark/vitrafficlaw/annotation/annotation_guideline_v0.3.md`; v0.2 is untouched. The new guide defines `OPEN_WORLD_FULL_CASE_LEGAL_DECISION`, the exact count/status algorithm, directly-implicated materiality, asserted-attribute license policy, violation/sanction separation, conditional fine ranges, and distinct zero/null points versus suspension/deprivation. Changelog: `metadata/vitrafficlaw_guideline_v0_3_changelog.md`.

## 7. Pilot v0.2 Disagreement Classification

The four status disagreements (HR2_0016, HR2_0019, HR2_0022, HR2_0025) are classified as `GUIDELINE_AMBIGUITY`. This is a diagnostic classification only; v0.2 raw annotations and Human Gold remain unchanged.

## 8. Legal Source Audit

`metadata/vitrafficlaw_pilot_v0_2_source_audit.json` audits all eight source-review candidates. HR2_0008 and HR2_0009 are `SCENARIO_FACT_MISSING`/`LEGAL_CLASSIFICATION_AMBIGUOUS` until the exact road segment is established from a primary source. HR2_0023 records an established violation with an unresolved conditional fine branch; it does not force 18–20 million VND. `adjudication_started=false`.

## 9. Corrected Benchmark

The corrected benchmark has **950** total cases: **625 train**, **251 dev**, **74 Source Gold test**, and **0 quarantine**. Source Gold remains 74 protected cases. Split/contamination audits are blocking-clean (`0` blocking findings).

## 10. Confirmation Pilot v0.3

`benchmark/vitrafficlaw/human_review/pilot_v0.3/` contains 20 cases HR3_0001–HR3_0020 with exact preregistered coverage counts, a fresh/overlap audit, opaque reviewer forms, and an integrity manifest. Freshness overlap is **0**, wording leakage is **0**, and generation defects are **0**. Guideline v0.3 is frozen for the package. Both raw-annotation directories contain **0** JSONL records.

## 11. Blindness

R01 and R02 forms expose only `opaque_review_id`, scenario, event date, instructions, and guideline help. They expose 0 semantic case IDs, 0 target concepts, 0 split/origin labels, 0 expected labels, and 0 reviewer-input leakage.

## 12. Determinism

Two complete rebuild/audit/preparation runs produced identical generated scenario hashes, splits, leakage audit, Pilot v0.3 mapping, sampling/freshness artifacts, forms, and freeze manifest. See `metadata/vitrafficlaw_phase73d_determinism.json` (`PASS`).

## 13. Tests

- `pytest`: **251 passed in 82.85s** (`python -m pytest -q`).
- Changed-file Ruff checks: **PASS** (`python -m ruff check ...`).
- Full-repository Ruff remains a baseline diagnostic: 73 pre-existing findings outside the changed files; no unrelated cleanup was included.
- Validators: benchmark validation `PASS`, semantic completeness `950/950` with 0 generated defects, answer-leakage audit `PASS`, benchmark leakage `PASS`, v0.2 freeze validator `PASS`, Phase 7.3d gates `PASS`.

## 14. Git

- Initial SHA: `65fd8ab`.
- Required commit message: `fix: refine ViTrafficLaw methodology after Pilot v0.2`.
- Push target: `origin/main`, no force push.
- Required implementation commit: `bac72a2beda70c04e2f12e3fb5f21131b1b191fe` — `fix: refine ViTrafficLaw methodology after Pilot v0.2`.
- Follow-up hardening commit: `17ecb2c` — `fix: harden ViTrafficLaw v0.3 evidence gates`.
- Final implementation SHA: `17ecb2c` (this report is updated in a subsequent documentation commit).
- Push: `PASS` to `origin/main` (no force push; required and follow-up commits are published).
- Working tree: clean after the report update commit; branch tracks `origin/main`.

## 15. Readiness

`READY_FOR_CONFIRMATION_PILOT_V0_3=true` only after all gates pass. The package explicitly keeps `PILOT_V0_3_STARTED=false`, `READY_FOR_FULL_HUMAN_REVIEW=false`, `HUMAN_GOLD=0`, and `FINAL_BENCHMARK_FROZEN=false`. No annotation, adjudication, or Phase 8 work was started.
