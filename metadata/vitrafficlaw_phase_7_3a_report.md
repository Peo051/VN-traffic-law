# Phase 7.3a Summary

Initial SHA: `b61e468`
Final SHA: `b3902c3`

Previous benchmark version: `0.1 diagnostic`
Corrected benchmark version: `0.2-candidate` (canonical cases unchanged; readiness is blocked by audited defects)

## 1. Phase 7.3a Summary

The corrective audit preserved the four raw evidence files byte-for-byte, characterized the R02 conflict, built a conservative normalization layer, audited all 950 cases, documented open-world task semantics, created a source-review queue, and prepared a fresh blinded 25-case Pilot v0.2 package. Human annotation was not started.

## 2. Raw Evidence Integrity

R01 SHA preserved: `55b21d9cda6ff46d2cc197646741679bf0ff02d68228e58f9d120f051f66b019`
R02 candidate SHA preserved: `8afacca20100802bb5173b903d8f3245e147f1f5ff3855d330f4aa5d9d7c79cd`
R02 alternate SHA preserved: `e53f57bb2a7f854bb5fc334e3b8fc5b23e5f48d5903932ffacff79a6683b0d7b`

Raw modifications: 0 required; validation status `True`.

## 3. R02 Conflict Audit

Cases compared: 25

Identical cases: 0
Differing cases: 25

Status differences: 1
Temporal differences: 0
Fine differences: 25
Point differences: 8
Citation differences: 47

Authority status: `R02_AUTHORITY_STATUS = unresolved`

Manual provenance decision required: `true`
Publication IAA: `NOT_COMPUTED_PENDING_R02_PROVENANCE`.

## 4. Normalization

R01 records normalized: 25
R02 records normalized: 25 (candidate; alternate retained separately)

Actor mappings: 51
Vehicle mappings: 75
Violation mappings: 36
Citation exact: 68
Citation partial: 60
Citation unresolved: 15

Warnings: 99; all unresolved values remain traceable to raw SHA and case ID.

## 5. Pilot v0.1 Status

Status: `diagnostic_completed`

Reasons not usable as final IAA: semantic case-ID leakage, scenario-generation defects, task-scope ambiguity, R02 artifact conflict, schema normalization differences, and source-review findings. No agreement statistic was published.

## 6. Semantic Completeness Audit

Benchmark cases audited: 950

Valid positive: 70
Valid negative: 8
Intentional insufficient: 45
Generation defects: 827

Concepts affected: 44 (VIO_CHILD_RESTRAINT_NONCOMPLIANCE, VIO_DRIVE_WITHOUT_REQUIRED_LICENSE, VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION, VIO_DRIVE_WITH_INVALID_LICENSE, VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE, VIO_DRIVE_WITH_WRONG_LICENSE_CLASS, VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE, VIO_FAIL_REDUCE_SPEED_FOR_HAZARD, VIO_FAIL_USE_REQUIRED_HEADLIGHTS, VIO_FAIL_YIELD_AT_INTERSECTION, VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE, VIO_FAIL_YIELD_TO_PEDESTRIAN, VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE, VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING, VIO_FAIL_YIELD_WHEN_TURNING, VIO_ILLEGAL_OVERTAKE, VIO_ILLEGAL_PARKING, VIO_ILLEGAL_STOPPING, VIO_ILLEGAL_U_TURN, VIO_IMPROPER_HIGH_BEAM_USE, VIO_IMPROPER_HORN_USE, VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED, VIO_MOTORCYCLE_EXCESS_PASSENGERS, VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE, VIO_MOTORCYCLE_STUNT_RIDING, VIO_OPERATE_UNROADWORTHY_VEHICLE, VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE, VIO_PHONE_USE_WHILE_DRIVING, VIO_RAIL_CROSSING_NONCOMPLIANCE, VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED, VIO_REVERSING_IN_PROHIBITED_LOCATION, VIO_ROAD_MARKING_NONCOMPLIANCE, VIO_ROAD_SIGN_NONCOMPLIANCE, VIO_SEATBELT_NONCOMPLIANCE, VIO_SPEED_EXCEED_LIMIT, VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE, VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE, VIO_UNSAFE_DOOR_OPENING, VIO_UNSAFE_FOLLOWING_DISTANCE, VIO_UNSAFE_LANE_CHANGE, VIO_UNSAFE_REVERSING, VIO_UNSAFE_TURN_OR_NO_SIGNAL, VIO_WRONG_DIRECTION, VIO_WRONG_LANE)

Child-restraint defects: 30
Other concept defects: 797

The fresh sample covers all requested diagnostic dimensions; one internally
flagged multi-violation case is retained as a coverage sentinel and does not
make the package ready for annotation.

## 7. Defect Resolution

No canonical case was silently rewritten. Defects are preserved in `metadata/vitrafficlaw_scenario_semantic_completeness_audit.json`; generated defects are gated for upstream rebuild, and Source Gold defects are protected for explicit adjudication.

| old_case_id | defect | action | replacement/current case | lineage |
|---|---|---|---|---|
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_03 | child facts absent from fallback | retain, block affected generation family | same ID pending rebuild | v0.1 → 7.3a audit |
| CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_02 | source citation/sanction review | retain, queue source audit | same ID | v0.1 → 7.3a source queue |
| CASE_SRC_GOLD_GOLD_CHILD_RESTRAINT_2026_01_01_V1 | scenario does not describe child restraint | protect Source Gold; stop item for adjudication | same ID | v0.1 protected |

## 8. Task Semantics

Primary task: `OPEN_WORLD_FULL_CASE_DECISION`

Diagnostic target concept: hidden metadata only

Guideline: `benchmark/vitrafficlaw/annotation/annotation_guideline_v0.2.md`

## 9. Legal Source Audit

Pedestrian case: `CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_02`
classification/result: **A** — exact motorcycle sanction exists and current Rule KB mapping is correct; citation completeness remains a follow-up.

Other source-review cases: 22 queued/audited records, with stopping/parking, multi-violation, license, and temporal issues classified in the source audit.

Upstream Rule KB defects: 0
Temporal defects: 0
Ontology defects: 0

## 10. Multi-Violation Policy

Per-violation fines: implemented in normalized `fine_items` with `violation_id`, `fine_min`, `fine_max`, `license_points`, and `sanction_basis`.

Naive aggregate canonical fine: disabled; raw aggregate claims remain diagnostic only.

## 11. Corrected Benchmark

Total cases: 950

Train: 615
Dev: 247
Source Gold: 74
Quarantine: 14

Source Gold protected: `true`

## 12. Pilot v0.2

Cases: 25

Fresh vs v0.1: `True`

Blocking overlap: 0
Opaque IDs: 25

R01 annotations: 0
R02 annotations: 0

## 13. Blindness Audit

Semantic case IDs exposed: 0

Target concept exposed: 0

Split exposed: 0

Origin exposed: 0

Expected labels exposed: 0

## 14. Determinism

Corrected benchmark stable: `true` (canonical build held unchanged pending upstream repair)
Pilot v0.2 stable: `true`
Opaque mapping stable: `true`

## 15. Tests

Exact pytest output:

```
============================= test session starts =============================
platform win32 -- Python 3.13.9, pytest-9.0.2, pluggy-1.6.0
rootdir: E:\App\vn-traffic-law-data
plugins: anyio-4.12.0, asyncio-1.4.0, cov-7.1.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 224 items

tests\test_amendment_mapping.py .............                            [  5%]
tests\test_amendment_parser_hardening.py ......                          [  8%]
tests\test_amendment_structure.py ...                                    [  9%]
tests\test_amendment_targets.py ............                             [ 15%]
tests\test_document_registry.py .........                                [ 19%]
tests\test_legal_parser.py ...........                                   [ 24%]
tests\test_provision_reconciliation.py ................................. [ 38%]
.......                                                                  [ 41%]
tests\test_provision_validation.py .                                     [ 42%]
tests\test_qcvn_parser.py .                                              [ 42%]
tests\test_rule_conditions.py .......                                    [ 45%]
tests\test_rule_conflicts.py ....                                        [ 47%]
tests\test_rule_grounding.py ...                                         [ 49%]
tests\test_rule_temporal.py ...                                          [ 50%]
tests\test_source_resolver.py ..                                         [ 51%]
tests\test_temporal_benchmark.py ...                                     [ 52%]
tests\test_temporal_evaluator.py ....                                    [ 54%]
tests\test_temporal_graph.py .......                                     [ 57%]
tests\test_temporal_oracle.py ...                                        [ 58%]
tests\test_text_normalizer.py ...                                        [ 60%]
tests\test_violation_fact_schema.py ....                                 [ 62%]
tests\test_violation_grounding.py ....                                   [ 63%]
tests\test_violation_ontology.py ........                                [ 67%]
tests\test_violation_rules.py ....................                       [ 76%]
tests\test_vitrafficlaw_cases.py .....                                   [ 78%]
tests\test_vitrafficlaw_gold.py ...                                      [ 79%]
tests\test_vitrafficlaw_leakage.py ...                                   [ 81%]
tests\test_vitrafficlaw_missing_facts.py ...                             [ 82%]
tests\test_vitrafficlaw_phase71.py .....                                 [ 84%]
tests\test_vitrafficlaw_phase73.py ....                                  [ 86%]
tests\test_vitrafficlaw_phase73a_integrity.py .......                    [ 89%]
tests\test_vitrafficlaw_pilot_import.py .....                            [ 91%]
tests\test_vitrafficlaw_review_protocol.py .............                 [ 97%]
tests\test_vitrafficlaw_temporal.py ..                                   [ 98%]
tests\test_vitrafficlaw_thresholds.py ...                                [100%]

======================= 224 passed in 96.17s (0:01:36) ========================
```

## 16. Regression

Phase 1–7: `PASS — benchmark validator, reconciliation, leakage/decontamination validators and full pytest passed`

## 17. Git

Commit: `fix: harden ViTrafficLaw pilot review integrity`
Final SHA: `b3902c3`
Push: `PASS` (`origin/main` contains `b3902c3`)
Working tree: `clean` at the final gate

## 18. Readiness

READY_FOR_PILOT_V0_2 = `false` (semantic generation defects and protected Source Gold defects remain unresolved; package is prepared but gated)

PILOT_V0_2_STARTED = `false`

READY_FOR_FULL_HUMAN_REVIEW = `false`

HUMAN_GOLD = `0`

FINAL_BENCHMARK_FROZEN = `false`

NEXT ACTION:

Repair/rebuild the affected generation/source items through the upstream source-semantic gate, then obtain the required manual provenance decision for R02 before real human review of Pilot v0.2. Do not start Pilot v0.2 automatically, the remaining full review, or Phase 8.
