# 1. Phase 7.3b Summary

Initial SHA: `6610a491d69fccab1b8c1d20ff3ff467d2c87f86`  
Final SHA: `7dd2f5b` (implementation commit; documentation commit may follow)

Pre-repair benchmark version: `0.1-pre-repair`  
Post-repair benchmark version: `0.2-candidate`

The upstream Layer A generator now materializes canonical structured facts and renders every generated case through the deterministic concept renderer. Source Gold remains an independent protected layer, and the old pre-repair Pilot v0.2 draft is retained only as superseded history.

# 2. Root Cause Audit

Original generation defects: **827**

By root-cause category:

| Category | Count |
| :-- | --: |
| `MISSING_CONCEPT_RENDERER` | 0 |
| `GENERIC_FALLBACK_USED` | 0 |
| `STRUCTURED_FACT_MISSING` | 17 |
| `STRUCTURED_FACT_NOT_RENDERED` | 0 |
| `WRONG_TEMPLATE_SELECTED` | 0 |
| `STATUS_TEMPLATE_MISMATCH` | 0 |
| `NEGATIVE_TEMPLATE_MISMATCH` | 0 |
| `INSUFFICIENT_CASE_NOT_MARKED_INTENTIONAL` | 0 |
| `SCENARIO_CONTRADICTS_FACTS` | 0 |
| `PLACEHOLDER_OR_VARIANT_RESIDUE` | 798 |
| `OTHER` | 0 |

Affected concepts: **44/44**. Secondary evidence recorded 798 generic-fallback/placeholder residues and 653 structured-fact gaps in the pre-repair layer.

# 3. Generator Repair

Concept renderers before: family-only branches with a generic fallback; positive/negative coverage was incomplete across all 44 concepts.  
Concept renderers after: **44/44 concept-aware required-fact contracts**, with deterministic positive, negative, intentional-missing, and applicable temporal roles.

The child-restraint renderer now states the child age, height, seat location, device state, vehicle, and temporal role across pre-effectiveness, the original effective regime, and the post-NĐ238 amendment cases.

Generic fallback: **disabled for benchmark-eligible generation** (legacy compatibility construction is not eligible for final cases).  
Fail-closed behavior: unknown, incomplete, or unsupported material paths raise `SCENARIO_RENDERER_UNAVAILABLE`; no filler scenario is emitted.

# 4. Raw Human Evidence

R01 SHA: `55b21d9cda6ff46d2cc197646741679bf0ff02d68228e58f9d120f051f66b019` — **preserved**  
R02 candidate SHA: `8afacca20100802bb5173b903d8f3245e147f1f5ff3855d330f4aa5d9d7c79cd` — **preserved**  
R02 alternate SHA: `e53f57bb2a7f854bb5fc334e3b8fc5b23e5f48d5903932ffacff79a6683b0d7b` — **preserved**  
R01 summary SHA: `9871235d217a20fdcdd0592f578823390c5e68d4893f09d6fc7dff7453501e43` — **preserved**

Raw modifications: **0** (`True`). R02 authority remains `unresolved`; no artifact was selected as authoritative.

# 5. Semantic Completeness After Rebuild

Total: **950**  
Valid positive: **742**  
Valid negative: **152**  
Intentional insufficient: **42**  
Generation defects: **0**  
Expected generation defects: **0**

Source Gold defects are reported separately: **14**, with `source_gold_protected=true`.

# 6. Concept Coverage

Concepts: **44/44**; family count: **15/15**.

For each concept (positive / negative / intentional insufficient / Source Gold):

| Concept | Positive | Negative | Insufficient | Source Gold |
| :-- | --: | --: | --: | --: |
| `VIO_CHILD_RESTRAINT_NONCOMPLIANCE` | 17 | 18 | 3 | 6 |
| `VIO_DRIVE_WITHOUT_REQUIRED_LICENSE` | 17 | 3 | 0 | 1 |
| `VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION` | 26 | 1 | 4 | 5 |
| `VIO_DRIVE_WITH_INVALID_LICENSE` | 17 | 3 | 0 | 1 |
| `VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE` | 20 | 0 | 3 | 1 |
| `VIO_DRIVE_WITH_WRONG_LICENSE_CLASS` | 17 | 3 | 0 | 1 |
| `VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE` | 16 | 3 | 0 | 1 |
| `VIO_FAIL_REDUCE_SPEED_FOR_HAZARD` | 16 | 4 | 3 | 1 |
| `VIO_FAIL_USE_REQUIRED_HEADLIGHTS` | 16 | 4 | 3 | 1 |
| `VIO_FAIL_YIELD_AT_INTERSECTION` | 16 | 3 | 0 | 1 |
| `VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE` | 16 | 3 | 0 | 1 |
| `VIO_FAIL_YIELD_TO_PEDESTRIAN` | 16 | 3 | 0 | 1 |
| `VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE` | 16 | 3 | 0 | 1 |
| `VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING` | 16 | 3 | 0 | 1 |
| `VIO_FAIL_YIELD_WHEN_TURNING` | 16 | 3 | 0 | 1 |
| `VIO_ILLEGAL_OVERTAKE` | 16 | 3 | 0 | 1 |
| `VIO_ILLEGAL_PARKING` | 14 | 3 | 3 | 1 |
| `VIO_ILLEGAL_STOPPING` | 14 | 3 | 3 | 1 |
| `VIO_ILLEGAL_U_TURN` | 16 | 3 | 0 | 1 |
| `VIO_IMPROPER_HIGH_BEAM_USE` | 16 | 4 | 3 | 1 |
| `VIO_IMPROPER_HORN_USE` | 16 | 4 | 3 | 1 |
| `VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED` | 16 | 3 | 0 | 1 |
| `VIO_MOTORCYCLE_EXCESS_PASSENGERS` | 16 | 3 | 0 | 1 |
| `VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE` | 17 | 4 | 3 | 1 |
| `VIO_MOTORCYCLE_STUNT_RIDING` | 16 | 3 | 0 | 1 |
| `VIO_OPERATE_UNROADWORTHY_VEHICLE` | 16 | 3 | 0 | 1 |
| `VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE` | 16 | 3 | 0 | 1 |
| `VIO_PHONE_USE_WHILE_DRIVING` | 17 | 3 | 0 | 1 |
| `VIO_RAIL_CROSSING_NONCOMPLIANCE` | 16 | 3 | 0 | 1 |
| `VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED` | 16 | 3 | 0 | 1 |
| `VIO_REVERSING_IN_PROHIBITED_LOCATION` | 16 | 3 | 0 | 1 |
| `VIO_ROAD_MARKING_NONCOMPLIANCE` | 16 | 3 | 0 | 1 |
| `VIO_ROAD_SIGN_NONCOMPLIANCE` | 16 | 3 | 0 | 1 |
| `VIO_SEATBELT_NONCOMPLIANCE` | 17 | 4 | 3 | 1 |
| `VIO_SPEED_EXCEED_LIMIT` | 49 | 7 | 5 | 22 |
| `VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE` | 16 | 3 | 0 | 1 |
| `VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE` | 17 | 3 | 0 | 1 |
| `VIO_UNSAFE_DOOR_OPENING` | 16 | 3 | 0 | 1 |
| `VIO_UNSAFE_FOLLOWING_DISTANCE` | 16 | 4 | 3 | 1 |
| `VIO_UNSAFE_LANE_CHANGE` | 16 | 3 | 0 | 1 |
| `VIO_UNSAFE_REVERSING` | 16 | 3 | 0 | 1 |
| `VIO_UNSAFE_TURN_OR_NO_SIGNAL` | 16 | 3 | 0 | 1 |
| `VIO_WRONG_DIRECTION` | 17 | 3 | 0 | 1 |
| `VIO_WRONG_LANE` | 18 | 3 | 0 | 1 |

# 7. Case Lineage

Changed generated scenarios: **876**  
Unchanged: **0**  
Retired: **0**  
Replacement cases: **0**  
Structured-fact changes: **876** cases; each change is documented as canonical fact materialization/legacy-residue removal, not label-preservation text injection.

# 8. Source Gold

Count: **74 expected**  
Hashes preserved: **True** (file SHA `9dcc32359b2c057ae85cf9a4151368a2b0d63166b18cd181c0aa1da84b92a355`)  
Defects discovered: **14**, reported for adjudication without rewriting Source Gold.

# 9. Legal Source Queue

Queued: **22**  
Source confirmed: **3**  
Scenario defects: **1**  
Guideline issues: **1**  
Rule KB defects: **0**  
Temporal defects: **0**  
Ontology defects: **0**  
Unresolved: **17**

The pedestrian review remains source-backed category A; its sanction mapping is preserved and a citation-enrichment follow-up is retained.

# 10. Benchmark Splits

Train: **625**  
Dev: **251**  
Source Gold: **74**  
Quarantine: **0**  
Total: **950**

# 11. Leakage

Exact: **0**  
Normalized: **0**  
Blocking template/fact: **0**  
Near duplicate: **0**  
Train↔Source test blocking: **0**  
Dev↔Source test blocking: **0**

Overall leakage audit: `PASS`, blocking findings `0`. Non-blocking family/fact warnings remain explicitly reported by the audit.

# 12. Pilot v0.2

Old pre-repair draft: **superseded** (`benchmark/vitrafficlaw/history/pilot_v0.2_pre_repair_draft/STATUS.md`)  
Fresh cases: **25**  
Freshness blocking overlap: **0**  
Semantic defects: **0**  
Opaque IDs: **25**  
R01 annotations: **0**  
R02 annotations: **0**

Fresh pilot status: `READY_FOR_PILOT_V0_2`; `human_annotations_started=false`.

# 13. Blindness

Semantic IDs exposed: **0**  
Target concepts: **0**  
Origin: **0**  
Split: **0**  
Expected labels: **0**

# 14. Determinism

Rebuild stable: **True**  
Splits stable: **True**  
Pilot sample stable: **True**  
Opaque mapping stable: **True**

Two complete rebuild/audit/prepare runs produced identical selected artifact hashes.

# 15. Regression

Phase 1–7: **PASS** (document, provision, amendment, temporal graph/benchmark, ontology, Rule KB, benchmark, decontamination, legal-source and human-review validators)  
Pytest: **234 passed** (`234 passed`)  
Ruff: repository-wide `ruff check .` reports 74 pre-existing findings; all changed Phase 7.3b files pass targeted Ruff checks.

# 16. Git

Commit: `fix: rebuild ViTrafficLawBench scenarios after human pilot`  
Final SHA: `7dd2f5b`  
Push: implementation commit pushed to origin/main; documentation commit follows  
Working tree: checked before final commit; must be clean after documentation commit.

# 17. Readiness

READY_FOR_PILOT_V0_2 = **true**

PILOT_V0_2_STARTED = **false**

READY_FOR_FULL_HUMAN_REVIEW = **false**

HUMAN_GOLD = **0**

FINAL_BENCHMARK_FROZEN = **false**

NEXT ACTION:

REAL HUMAN REVIEW OF FRESH PILOT V0.2

DO NOT START HUMAN ANNOTATION AUTOMATICALLY.  
DO NOT START FULL REVIEW.  
DO NOT START PHASE 8.
