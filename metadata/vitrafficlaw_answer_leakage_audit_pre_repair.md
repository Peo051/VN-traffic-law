# ViTrafficLawBench answer-leakage audit

Classification uses scenario text only; expected answers are provenance, not matching input.

- Cases audited: **950**
- Generated eligible leakage: **54**
- Generated defects: **54**
- Protected Source Gold flagged: **0**

## Category counts

| Category | Cases |
|---|---:|
| CLEAN_OBSERVATIONAL | 896 |
| POTENTIAL_META_LANGUAGE | 0 |
| ANSWER_LIKE_LEAKAGE | 41 |
| LEGAL_CONCLUSION_LEAKAGE | 13 |

## Flagged cases

| Case | Origin | Category | Pattern(s) | Action |
|---|---|---|---|---|
| CASE_TEMP_CHILD_RESTRAINT_2025 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_TEMP_CHILD_FRONT_2025 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_MISSING_SPEED_INCOMPLETE | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_MISSING_ALCOHOL_INCOMPLETE | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_MISSING_CHILD_INCOMPLETE | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_01 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_02 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_05 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_06 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_09 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_10 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_13 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_14 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_17 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_21 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_22 | generated_candidate | LEGAL_CONCLUSION_LEAKAGE | DIRECT_LEGAL_CONCLUSION | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_FAIL_REDUCE_SPEED_FOR_HAZARD_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_FAIL_REDUCE_SPEED_FOR_HAZARD_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_FAIL_REDUCE_SPEED_FOR_HAZARD_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_FAIL_USE_REQUIRED_HEADLIGHTS_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_FAIL_USE_REQUIRED_HEADLIGHTS_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_FAIL_USE_REQUIRED_HEADLIGHTS_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_ILLEGAL_PARKING_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_ILLEGAL_PARKING_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_ILLEGAL_PARKING_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_ILLEGAL_STOPPING_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_ILLEGAL_STOPPING_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_ILLEGAL_STOPPING_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_IMPROPER_HIGH_BEAM_USE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_IMPROPER_HIGH_BEAM_USE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_IMPROPER_HIGH_BEAM_USE_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_IMPROPER_HORN_USE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_IMPROPER_HORN_USE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_IMPROPER_HORN_USE_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_SEATBELT_NONCOMPLIANCE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_SEATBELT_NONCOMPLIANCE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_SEATBELT_NONCOMPLIANCE_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_SPEED_EXCEED_LIMIT_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_SPEED_EXCEED_LIMIT_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_SPEED_EXCEED_LIMIT_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_UNSAFE_FOLLOWING_DISTANCE_04 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_UNSAFE_FOLLOWING_DISTANCE_11 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
| CASE_GEN_VIO_UNSAFE_FOLLOWING_DISTANCE_18 | generated_candidate | ANSWER_LIKE_LEAKAGE | MATERIALITY_META_LANGUAGE, ANSWER_DIRECTION_HINT | rebuild upstream renderer/template before eligibility |
