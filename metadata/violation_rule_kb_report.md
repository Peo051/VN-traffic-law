# ViTrafficLaw Sanction Rule Knowledge Base — Validation Report

- **Overall Status**: `PASS`
- **Timestamp**: `2026-09-06T05:06:00.384149+00:00`
- **Total Rules**: `104`
- **Total Penalty Versions**: `106`
- **Total License Point Rules**: `9`
- **Errors**: `0`
- **Warnings**: `0`

## Detailed Checks

| Check Name | Result |
| :--- | :--- |
| `concept_id_exists` | ✅ PASS |
| `coverage_completeness` | ✅ PASS |
| `evaluator_resilience` | ✅ PASS |
| `fine_ranges_valid` | ✅ PASS |
| `gold_benchmark_consistency` | ✅ PASS |
| `license_point_behavior_provenance` | ✅ PASS |
| `license_point_schema_valid` | ✅ PASS |
| `mutation_tests_detected` | ✅ PASS |
| `no_condition_overlaps` | ✅ PASS |
| `no_temporal_overlaps` | ✅ PASS |
| `penalty_version_schema_valid` | ✅ PASS |
| `points_valid` | ✅ PASS |
| `provenance_anchors_exist` | ✅ PASS |
| `rule_schema_valid` | ✅ PASS |
| `speed_sanction_provenance_exact` | ✅ PASS |
| `temporal_intervals_valid` | ✅ PASS |
| `unique_point_rule_ids` | ✅ PASS |
| `unique_rule_ids` | ✅ PASS |
| `unique_version_ids` | ✅ PASS |
| `valid_actor_types` | ✅ PASS |
| `valid_fact_types` | ✅ PASS |
| `valid_operators` | ✅ PASS |
| `valid_vehicle_categories` | ✅ PASS |

## License-point scope

- **Whole-decree point provisions**: `not exhaustively enumerated in Phase C1.1`
- **Current Rule KB target provisions**: `53` distinct behavior provisions
- **Runtime point-rule records**: `9`
- **Distinct point values in current Rule KB**: `[2, 4, 6, 10]`

The current Rule KB is a scoped runtime subset; these figures must not be read as an exhaustive inventory of every point provision in NĐ 168/2024.

## Speed sanction provenance

| Rule | Vehicle | Numeric condition | Document | Provision | Point rule | Fine (VND) |
| :--- | :--- | :--- | :--- | :--- | :--- | ---: |
| `RULE_SPEED_CAR_TIER_01` | `car` | `5 <= speed_excess < 10` | `ND_168_2024` | `ND_168_2024_ART_6_CL_3_PT_A` | `none` | 800000–1000000 |
| `RULE_SPEED_CAR_TIER_02` | `car` | `10 <= speed_excess <= 20` | `ND_168_2024` | `ND_168_2024_ART_6_CL_5_PT_DD` | `RULE_PT_ND168_ART6_CL16_PT_A` | 4000000–6000000 |
| `RULE_SPEED_CAR_TIER_03` | `car` | `20 < speed_excess <= 35` | `ND_168_2024` | `ND_168_2024_ART_6_CL_6_PT_A` | `RULE_PT_ND168_ART6_CL16_PT_B` | 6000000–8000000 |
| `RULE_SPEED_CAR_TIER_04` | `car` | `speed_excess > 35` | `ND_168_2024` | `ND_168_2024_ART_6_CL_7_PT_A` | `RULE_PT_ND168_ART6_CL16_PT_C` | 12000000–14000000 |
| `RULE_SPEED_MOTO_TIER_01` | `motorcycle` | `5 <= speed_excess < 10` | `ND_168_2024` | `ND_168_2024_ART_7_CL_2_PT_B` | `none` | 400000–600000 |
| `RULE_SPEED_MOTO_TIER_02` | `motorcycle` | `10 <= speed_excess <= 20` | `ND_168_2024` | `ND_168_2024_ART_7_CL_4_PT_A` | `none` | 800000–1000000 |
| `RULE_SPEED_MOTO_TIER_03` | `motorcycle` | `speed_excess > 20` | `ND_168_2024` | `ND_168_2024_ART_7_CL_8_PT_A` | `RULE_PT_ND168_ART7_CL13_PT_B` | 6000000–8000000 |

### Legacy report labels audited

The following four labels are retained only as audit inputs; they are not canonical speed sources.

| Mapping | Legacy report provision | Canonical provision | Status |
| :--- | :--- | :--- | :--- |
| `car_tier2` | `ND_168_2024_ART_6_CL_5_PT_I` | `ND_168_2024_ART_6_CL_5_PT_DD` | `report_only_mismatch` |
| `car_tier4` | `ND_168_2024_ART_6_CL_9_PT_A` | `ND_168_2024_ART_6_CL_7_PT_A` | `report_only_mismatch` |
| `moto_tier1` | `ND_168_2024_ART_7_CL_2_PT_A` | `ND_168_2024_ART_7_CL_2_PT_B` | `report_only_mismatch` |
| `moto_tier3` | `ND_168_2024_ART_7_CL_7_PT_A` | `ND_168_2024_ART_7_CL_8_PT_A` | `report_only_mismatch` |

## Runtime license-point provenance

Each row reports the statutory point clause, behavior source references, mapped runtime rules, and vehicle scope.

| Point rule | Points | Source | Behavior source refs | Mapped concepts | Mapped rule IDs | Vehicle scope |
| :--- | ---: | :--- | :--- | :--- | :--- | :--- |
| `RULE_PT_ND168_ART6_CL16_PT_A` | 2 | `ND_168_2024::ND_168_2024_ART_6_CL_16_PT_A` | `ND_168_2024_ART_6_CL_3_PT_H, ND_168_2024_ART_6_CL_3_PT_I, ND_168_2024_ART_6_CL_4_PT_A, ND_168_2024_ART_6_CL_4_PT_B, ND_168_2024_ART_6_CL_4_PT_C, ND_168_2024_ART_6_CL_4_PT_D, ND_168_2024_ART_6_CL_4_PT_DD, ND_168_2024_ART_6_CL_4_PT_E, ND_168_2024_ART_6_CL_5_PT_A, ND_168_2024_ART_6_CL_5_PT_B, ND_168_2024_ART_6_CL_5_PT_C, ND_168_2024_ART_6_CL_5_PT_D, ND_168_2024_ART_6_CL_5_PT_DD, ND_168_2024_ART_6_CL_5_PT_E, ND_168_2024_ART_6_CL_5_PT_G, ND_168_2024_ART_6_CL_5_PT_I, ND_168_2024_ART_6_CL_5_PT_K, ND_168_2024_ART_6_CL_5_PT_N, ND_168_2024_ART_6_CL_5_PT_O` | `VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE, VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE, VIO_ILLEGAL_OVERTAKE, VIO_SPEED_EXCEED_LIMIT, VIO_UNSAFE_FOLLOWING_DISTANCE, VIO_UNSAFE_LANE_CHANGE, VIO_WRONG_LANE` | `RULE_EMERGENCY_LANE_CAR, RULE_FOLLOWING_DISTANCE_CAR_EXPRESSWAY, RULE_LANE_CHANGE_CAR_EXPRESSWAY, RULE_OVERTAKE_CAR, RULE_SPEED_CAR_TIER_02, RULE_WRONG_LANE_CAR, RULE_YIELD_PRIORITY_CAR` | `car` |
| `RULE_PT_ND168_ART6_CL16_PT_B` | 4 | `ND_168_2024::ND_168_2024_ART_6_CL_16_PT_B` | `ND_168_2024_ART_6_CL_5_PT_H, ND_168_2024_ART_6_CL_6_PT_A, ND_168_2024_ART_6_CL_6_PT_B, ND_168_2024_ART_6_CL_6_PT_C, ND_168_2024_ART_6_CL_7_PT_B, ND_168_2024_ART_6_CL_9_PT_B, ND_168_2024_ART_6_CL_9_PT_C, ND_168_2024_ART_6_CL_9_PT_D` | `VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION, VIO_PHONE_USE_WHILE_DRIVING, VIO_RAIL_CROSSING_NONCOMPLIANCE, VIO_SPEED_EXCEED_LIMIT, VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE, VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE` | `RULE_ALCOHOL_BLOOD_CAR_TIER_01, RULE_ALCOHOL_BREATH_CAR_TIER_01, RULE_CONTROLLER_CAR, RULE_PHONE_USE_CAR, RULE_RAIL_CROSSING_CAR, RULE_RED_SIGNAL_CAR, RULE_SPEED_CAR_TIER_03` | `car` |
| `RULE_PT_ND168_ART6_CL16_PT_C` | 6 | `ND_168_2024::ND_168_2024_ART_6_CL_16_PT_C` | `ND_168_2024_ART_6_CL_5_PT_P, ND_168_2024_ART_6_CL_7_PT_A, ND_168_2024_ART_6_CL_7_PT_C, ND_168_2024_ART_6_CL_8` | `VIO_ILLEGAL_PARKING, VIO_ILLEGAL_STOPPING, VIO_SPEED_EXCEED_LIMIT, VIO_WRONG_DIRECTION` | `RULE_PARKING_CAR_EXPRESSWAY, RULE_SPEED_CAR_TIER_04, RULE_STOPPING_CAR_EXPRESSWAY, RULE_WRONG_DIRECTION_CAR_NORMAL` | `car` |
| `RULE_PT_ND168_ART6_CL16_PT_D` | 10 | `ND_168_2024::ND_168_2024_ART_6_CL_16_PT_D` | `ND_168_2024_ART_6_CL_9_PT_A, ND_168_2024_ART_6_CL_10_PT_A, ND_168_2024_ART_6_CL_11_PT_DD` | `VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION, VIO_ILLEGAL_U_TURN, VIO_REVERSING_IN_PROHIBITED_LOCATION, VIO_WRONG_DIRECTION` | `RULE_ALCOHOL_BLOOD_CAR_TIER_02, RULE_ALCOHOL_BLOOD_CAR_TIER_03, RULE_ALCOHOL_BREATH_CAR_TIER_02, RULE_ALCOHOL_BREATH_CAR_TIER_03, RULE_REVERSING_CAR_EXPRESSWAY, RULE_U_TURN_CAR_EXPRESSWAY, RULE_WRONG_DIRECTION_CAR_EXPRESSWAY` | `car` |
| `RULE_PT_ND168_ART7_CL13_PT_A` | 2 | `ND_168_2024::ND_168_2024_ART_7_CL_13_PT_A` | `ND_168_2024_ART_7_CL_3_PT_B, ND_168_2024_ART_7_CL_5_PT_A, ND_168_2024_ART_7_CL_5_PT_C, ND_168_2024_ART_7_CL_6_PT_B, ND_168_2024_ART_7_CL_6_PT_C, ND_168_2024_ART_7_CL_6_PT_D, ND_168_2024_ART_7_CL_7_PT_A` | `VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE, VIO_MOTORCYCLE_EXCESS_PASSENGERS, VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE` | `RULE_CONTROLLER_MOTO, RULE_EXCESS_PASSENGERS_MOTO_03_PLUS, RULE_YIELD_PRIORITY_MOTO` | `motorcycle, moped` |
| `RULE_PT_ND168_ART7_CL13_PT_B` | 4 | `ND_168_2024::ND_168_2024_ART_7_CL_13_PT_B` | `ND_168_2024_ART_7_CL_4_PT_DD, ND_168_2024_ART_7_CL_6_PT_A, ND_168_2024_ART_7_CL_7_PT_C, ND_168_2024_ART_7_CL_7_PT_D, ND_168_2024_ART_7_CL_7_PT_DD, ND_168_2024_ART_7_CL_8_PT_A` | `VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION, VIO_PHONE_USE_WHILE_DRIVING, VIO_SPEED_EXCEED_LIMIT, VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE, VIO_WRONG_DIRECTION` | `RULE_ALCOHOL_BLOOD_MOTO_TIER_01, RULE_ALCOHOL_BREATH_MOTO_TIER_01, RULE_PHONE_USE_MOTO, RULE_RED_SIGNAL_MOTO, RULE_SPEED_MOTO_TIER_03, RULE_WRONG_DIRECTION_MOTO` | `motorcycle, moped` |
| `RULE_PT_ND168_ART7_CL13_PT_C` | 6 | `ND_168_2024::ND_168_2024_ART_7_CL_13_PT_C` | `ND_168_2024_ART_7_CL_7_PT_B, ND_168_2024_ART_7_CL_9_PT_A, ND_168_2024_ART_7_CL_9_PT_C` | `VIO_MOTORCYCLE_STUNT_RIDING, VIO_RAIL_CROSSING_NONCOMPLIANCE` | `RULE_RAIL_CROSSING_MOTO, RULE_STUNT_RIDING_MOTO` | `motorcycle, moped` |
| `RULE_PT_ND168_ART7_CL13_PT_D` | 10 | `ND_168_2024::ND_168_2024_ART_7_CL_13_PT_D` | `ND_168_2024_ART_7_CL_8_PT_B, ND_168_2024_ART_7_CL_10` | `VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION` | `RULE_ALCOHOL_BLOOD_MOTO_TIER_02, RULE_ALCOHOL_BLOOD_MOTO_TIER_03, RULE_ALCOHOL_BREATH_MOTO_TIER_02, RULE_ALCOHOL_BREATH_MOTO_TIER_03` | `motorcycle, moped` |
| `RULE_PT_ND168_ART13_CL13_PT_B` | 6 | `ND_168_2024::ND_168_2024_ART_13_CL_13_PT_B` | `ND_168_2024_ART_13_CL_8_PT_B` | `VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED` | `RULE_LICENSE_PLATE_OBSCURED_CAR` | `car` |

## Article 13 Clause 13 scope audit

- **Requested ID**: `RULE_PT_ND168_ART13_CL13_PT_A` (present: `False`)
- **Runtime ID**: `RULE_PT_ND168_ART13_CL13_PT_B` (present: `True`)
- **Runtime violation concepts**: `['VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED']`
- **Article title**: Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô
- **Runtime vehicle scope**: `['car']`
- **Assessment**: Runtime uses Article 13 Clause 13(b) for the car-scoped Article 13 Clause 8(b) behavior. The requested Clause 13(a) runtime ID is not present; no broader máy kéo/xe máy chuyên dùng classification is asserted.
