#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent generator for violation rule gold test cases.

This generator derives all expected values strictly from static statutory fixtures,
raw decrees, and official effective dates. It DOES NOT import condition_builder,
temporal_rule_builder, rule_resolver, or any runtime rule evaluation code.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Independent statutory contract for the seven speed tiers.  The generated
# cases carry these fields so Gold checks document/provision provenance and the
# point-rule relationship without importing runtime builders or resolvers.
SPEED_TIER_PROVENANCE = {
    "RULE_SPEED_CAR_TIER_01": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_A",
        "expected_numeric_condition": "5 <= speed_excess < 10",
        "expected_vehicle": "car",
        "expected_point_rule_source": None,
    },
    "RULE_SPEED_CAR_TIER_02": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
        "expected_numeric_condition": "10 <= speed_excess <= 20",
        "expected_vehicle": "car",
        "expected_point_rule_source": "RULE_PT_ND168_ART6_CL16_PT_A",
    },
    "RULE_SPEED_CAR_TIER_03": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_6_CL_6_PT_A",
        "expected_numeric_condition": "20 < speed_excess <= 35",
        "expected_vehicle": "car",
        "expected_point_rule_source": "RULE_PT_ND168_ART6_CL16_PT_B",
    },
    "RULE_SPEED_CAR_TIER_04": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_6_CL_7_PT_A",
        "expected_numeric_condition": "speed_excess > 35",
        "expected_vehicle": "car",
        "expected_point_rule_source": "RULE_PT_ND168_ART6_CL16_PT_C",
    },
    "RULE_SPEED_MOTO_TIER_01": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_7_CL_2_PT_B",
        "expected_numeric_condition": "5 <= speed_excess < 10",
        "expected_vehicle": "motorcycle",
        "expected_point_rule_source": None,
    },
    "RULE_SPEED_MOTO_TIER_02": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_7_CL_4_PT_A",
        "expected_numeric_condition": "10 <= speed_excess <= 20",
        "expected_vehicle": "motorcycle",
        "expected_point_rule_source": None,
    },
    "RULE_SPEED_MOTO_TIER_03": {
        "expected_document_id": "ND_168_2024",
        "expected_provision_id": "ND_168_2024_ART_7_CL_8_PT_A",
        "expected_numeric_condition": "speed_excess > 20",
        "expected_vehicle": "motorcycle",
        "expected_point_rule_source": "RULE_PT_ND168_ART7_CL13_PT_B",
    },
}

GOLD_CASES = [
    # =========================================================================
    # 1. CAR SPEED EXACT BOUNDARIES (ND 168 Art 6 Cl 3, 5, 6, 7)
    # =========================================================================
    {
        "case_id": "GOLD_SPEED_CAR_BELOW_TIER1",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 4.999},
        "expected_status": "NOT_MATCHED",
        "source_phrase": "dưới 05 km/h không bị xử phạt vi phạm chạy quá tốc độ"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T1_MIN",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 5.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_01",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_A",
        "source_phrase": "từ 05 km/h đến dưới 10 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T1_JUST_ABOVE_MIN",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 5.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_01",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_A",
        "source_phrase": "từ 05 km/h đến dưới 10 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T1_JUST_BELOW_T2",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 9.999},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_01",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_A",
        "source_phrase": "từ 05 km/h đến dưới 10 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T2_EXACT_10",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 10.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_02",
        "expected_fine_min": 4000000,
        "expected_fine_max": 6000000,
        "expected_license_points": 2,
        "expected_provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T2_JUST_ABOVE_10",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 10.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_02",
        "expected_fine_min": 4000000,
        "expected_fine_max": 6000000,
        "expected_license_points": 2,
        "expected_provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T2_JUST_BELOW_20",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 19.999},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_02",
        "expected_fine_min": 4000000,
        "expected_fine_max": 6000000,
        "expected_license_points": 2,
        "expected_provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T2_EXACT_20",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 20.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_02",
        "expected_fine_min": 4000000,
        "expected_fine_max": 6000000,
        "expected_license_points": 2,
        "expected_provision_id": "ND_168_2024_ART_6_CL_5_PT_DD",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T3_JUST_ABOVE_20",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 20.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_03",
        "expected_fine_min": 6000000,
        "expected_fine_max": 8000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_6_CL_6_PT_A",
        "source_phrase": "trên 20 km/h đến 35 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T3_JUST_BELOW_35",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 34.999},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_03",
        "expected_fine_min": 6000000,
        "expected_fine_max": 8000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_6_CL_6_PT_A",
        "source_phrase": "trên 20 km/h đến 35 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T3_EXACT_35",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 35.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_03",
        "expected_fine_min": 6000000,
        "expected_fine_max": 8000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_6_CL_6_PT_A",
        "source_phrase": "trên 20 km/h đến 35 km/h"
    },
    {
        "case_id": "GOLD_SPEED_CAR_T4_JUST_ABOVE_35",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 35.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_CAR_TIER_04",
        "expected_fine_min": 12000000,
        "expected_fine_max": 14000000,
        "expected_license_points": 6,
        "expected_provision_id": "ND_168_2024_ART_6_CL_7_PT_A",
        "source_phrase": "trên 35 km/h"
    },

    # =========================================================================
    # 2. MOTORCYCLE SPEED EXACT BOUNDARIES (ND 168 Art 7 Cl 2, 4, 8)
    # =========================================================================
    {
        "case_id": "GOLD_SPEED_MOTO_BELOW_TIER1",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 4.999},
        "expected_status": "NOT_MATCHED",
        "source_phrase": "dưới 05 km/h không bị phạt"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T1_MIN",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 5.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_01",
        "expected_fine_min": 400000,
        "expected_fine_max": 600000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_2_PT_B",
        "source_phrase": "từ 05 km/h đến dưới 10 km/h"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T1_JUST_ABOVE_MIN",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 5.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_01",
        "expected_fine_min": 400000,
        "expected_fine_max": 600000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_2_PT_B",
        "source_phrase": "từ 05 km/h đến dưới 10 km/h"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T1_JUST_BELOW_10",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 9.999},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_01",
        "expected_fine_min": 400000,
        "expected_fine_max": 600000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_2_PT_B",
        "source_phrase": "từ 05 km/h đến dưới 10 km/h"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T2_EXACT_10",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 10.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_02",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_4_PT_A",
        "source_phrase": "từ 10 km/h đến 20 km/h (không trừ điểm GPLX)"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T2_JUST_ABOVE_10",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 10.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_02",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_4_PT_A",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T2_JUST_BELOW_20",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 19.999},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_02",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_4_PT_A",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T2_EXACT_20",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 20.0},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_02",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_4_PT_A",
        "source_phrase": "từ 10 km/h đến 20 km/h"
    },
    {
        "case_id": "GOLD_SPEED_MOTO_T3_JUST_ABOVE_20",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"speed_excess": 20.001},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SPEED_MOTO_TIER_03",
        "expected_fine_min": 6000000,
        "expected_fine_max": 8000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_7_CL_8_PT_A",
        "source_phrase": "trên 20 km/h (trừ 4 điểm GPLX)"
    },

    # =========================================================================
    # 3. ALCOHOL EXACT BOUNDARIES (ND 168 Art 6 Cl 6, 9, 11)
    # =========================================================================
    {
        "case_id": "GOLD_ALCOHOL_BREATH_ZERO",
        "violation_concept_id": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"alcohol_concentration_breath": 0.0},
        "expected_status": "NOT_MATCHED",
        "source_phrase": "không có nồng độ cồn"
    },
    {
        "case_id": "GOLD_ALCOHOL_BREATH_T1_UPPER",
        "violation_concept_id": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"alcohol_concentration_breath": 0.25},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_ALCOHOL_BREATH_CAR_TIER_01",
        "expected_fine_min": 6000000,
        "expected_fine_max": 8000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_6_CL_6_PT_C",
        "source_phrase": "chưa vượt quá 0,25 miligam/1 lít khí thở"
    },
    {
        "case_id": "GOLD_ALCOHOL_BREATH_T2_JUST_ABOVE_T1",
        "violation_concept_id": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"alcohol_concentration_breath": 0.251},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_ALCOHOL_BREATH_CAR_TIER_02",
        "expected_fine_min": 18000000,
        "expected_fine_max": 20000000,
        "expected_license_points": 10,
        "expected_provision_id": "ND_168_2024_ART_6_CL_9_PT_A",
        "source_phrase": "vượt quá 0,25 miligam đến 0,4 miligam/1 lít khí thở"
    },
    {
        "case_id": "GOLD_ALCOHOL_BREATH_T2_UPPER",
        "violation_concept_id": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"alcohol_concentration_breath": 0.4},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_ALCOHOL_BREATH_CAR_TIER_02",
        "expected_fine_min": 18000000,
        "expected_fine_max": 20000000,
        "expected_license_points": 10,
        "expected_provision_id": "ND_168_2024_ART_6_CL_9_PT_A",
        "source_phrase": "vượt quá 0,25 miligam đến 0,4 miligam/1 lít khí thở"
    },
    {
        "case_id": "GOLD_ALCOHOL_BREATH_T3_JUST_ABOVE_T2",
        "violation_concept_id": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"alcohol_concentration_breath": 0.401},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_ALCOHOL_BREATH_CAR_TIER_03",
        "expected_fine_min": 30000000,
        "expected_fine_max": 40000000,
        "expected_license_points": 10,
        "expected_provision_id": "ND_168_2024_ART_6_CL_11_PT_DD",
        "source_phrase": "vượt quá 0,4 miligam/1 lít khí thở (trừ 10 điểm GPLX)"
    },

    # =========================================================================
    # 4. CHILD RESTRAINT TEMPORAL TIMELINE (ND 168 Art 53 Cl 2 & ND 238)
    # =========================================================================
    {
        "case_id": "GOLD_CHILD_RESTRAINT_2025_12_31",
        "violation_concept_id": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-12-31",
        "facts": {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
        "expected_status": "NOT_MATCHED",
        "source_phrase": "Điều 53 Khoản 2 NĐ 168: có hiệu lực từ 01/01/2026"
    },
    {
        "case_id": "GOLD_CHILD_RESTRAINT_2026_01_01_V1",
        "violation_concept_id": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2026-01-01",
        "facts": {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_CHILD_RESTRAINT_CAR_RESTRAINT",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_M",
        "source_phrase": "Phạt tiền từ 800k đến 1tr (NĐ 168 V1)"
    },
    {
        "case_id": "GOLD_CHILD_RESTRAINT_2026_08_14_V1",
        "violation_concept_id": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2026-08-14",
        "facts": {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_CHILD_RESTRAINT_CAR_RESTRAINT",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_M",
        "source_phrase": "Ngày cuối cùng của NĐ 168 V1"
    },
    {
        "case_id": "GOLD_CHILD_RESTRAINT_2026_08_15_V2_RESTRAINT",
        "violation_concept_id": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2026-08-15",
        "facts": {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_CHILD_RESTRAINT_CAR_RESTRAINT",
        "expected_fine_min": None,
        "expected_fine_max": None,
        "expected_license_points": 0,
        "expected_provision_id": "ND_238_2026_ART_2_CL_1",
        "source_phrase": "Phạt cảnh cáo theo NĐ 238 V2"
    },
    {
        "case_id": "GOLD_CHILD_RESTRAINT_2026_08_16_V2_RESTRAINT",
        "violation_concept_id": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2026-08-16",
        "facts": {"child_age": 8, "child_height": 1.2, "child_restraint_used": False},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_CHILD_RESTRAINT_CAR_RESTRAINT",
        "expected_fine_min": None,
        "expected_fine_max": None,
        "expected_license_points": 0,
        "expected_provision_id": "ND_238_2026_ART_2_CL_1",
        "source_phrase": "Phạt cảnh cáo theo NĐ 238 V2"
    },
    {
        "case_id": "GOLD_CHILD_RESTRAINT_2026_08_15_V2_FRONT_SEAT",
        "violation_concept_id": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2026-08-15",
        "facts": {"child_age": 8, "child_height": 1.2, "child_seated_front_row": True},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_238_2026_ART_2_CL_2",
        "source_phrase": "Phạt tiền 800k - 1tr theo NĐ 238 V2 cho hành vi ngồi hàng ghế trước"
    },

    # =========================================================================
    # 5. OTHER REPRESENTATIVE VIOLATION CONCEPTS
    # =========================================================================
    {
        "case_id": "GOLD_RED_SIGNAL_CAR",
        "violation_concept_id": "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"traffic_signal_state": "red", "vehicle_moving": True},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_RED_SIGNAL_CAR",
        "expected_fine_min": 18000000,
        "expected_fine_max": 20000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_6_CL_9_PT_B",
        "source_phrase": "không chấp hành tín hiệu đèn giao thông (trừ 4 điểm GPLX)"
    },
    {
        "case_id": "GOLD_HELMET_MOTO",
        "violation_concept_id": "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"actor_type": "motorcycle_rider", "helmet_worn": False},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_HELMET_MOTO_RIDER",
        "expected_fine_min": 400000,
        "expected_fine_max": 600000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_7_CL_2_PT_I",
        "source_phrase": "không đội mũ bảo hiểm cho người đi mô tô, xe máy"
    },
    {
        "case_id": "GOLD_SEATBELT_CAR_DRIVER",
        "violation_concept_id": "VIO_SEATBELT_NONCOMPLIANCE",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"actor_type": "driver", "seatbelt_used": False},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_SEATBELT_CAR_DRIVER",
        "expected_fine_min": 800000,
        "expected_fine_max": 1000000,
        "expected_license_points": 0,
        "expected_provision_id": "ND_168_2024_ART_6_CL_3_PT_K",
        "source_phrase": "không thắt dây an toàn khi điều khiển xe chạy trên đường"
    },
    {
        "case_id": "GOLD_PHONE_USE_CAR",
        "violation_concept_id": "VIO_PHONE_USE_WHILE_DRIVING",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"hand_held": True, "device_in_use": True, "vehicle_moving": True},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_PHONE_USE_CAR",
        "expected_fine_min": 4000000,
        "expected_fine_max": 6000000,
        "expected_license_points": 4,
        "expected_provision_id": "ND_168_2024_ART_6_CL_5_PT_H",
        "source_phrase": "dùng tay cầm và sử dụng điện thoại khi đang điều khiển xe"
    },
    {
        "case_id": "GOLD_WRONG_WAY_EXPRESSWAY_CAR",
        "violation_concept_id": "VIO_WRONG_DIRECTION",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"travel_direction": "backward", "location_type": "expressway"},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_WRONG_DIRECTION_CAR_EXPRESSWAY",
        "expected_fine_min": 20000000,
        "expected_fine_max": 22000000,
        "expected_license_points": 10,
        "expected_provision_id": "ND_168_2024_ART_6_CL_10_PT_A",
        "source_phrase": "đi ngược chiều trên đường cao tốc (trừ 10 điểm GPLX)"
    },
    {
        "case_id": "GOLD_COVERED_PLATE_CAR",
        "violation_concept_id": "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {"registration_plate_state": "covered"},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_LICENSE_PLATE_OBSCURED_CAR",
        "expected_fine_min": 4000000,
        "expected_fine_max": 6000000,
        "expected_license_points": 6,
        "expected_provision_id": "ND_168_2024_ART_13_CL_8_PT_B",
        "source_phrase": "che dán biển số xe ô tô (trừ 6 điểm GPLX)"
    },
    {
        "case_id": "GOLD_PASSENGER_OVERLOAD_MOTO",
        "violation_concept_id": "VIO_MOTORCYCLE_EXCESS_PASSENGERS",
        "actor": "motorcycle_rider",
        "vehicle": "motorcycle",
        "on_date": "2025-06-01",
        "facts": {"passenger_count": 3},
        "expected_status": "MATCHED",
        "expected_rule_id": "RULE_EXCESS_PASSENGERS_MOTO_03_PLUS",
        "expected_fine_min": 600000,
        "expected_fine_max": 800000,
        "expected_license_points": 2,
        "expected_provision_id": "ND_168_2024_ART_7_CL_3_PT_B",
        "source_phrase": "chở từ 3 người trở lên trên xe mô tô (trừ 2 điểm GPLX)"
    },
    {
        "case_id": "GOLD_INSUFFICIENT_FACTS_SPEED",
        "violation_concept_id": "VIO_SPEED_EXCEED_LIMIT",
        "actor": "driver",
        "vehicle": "car",
        "on_date": "2025-06-01",
        "facts": {},
        "expected_status": "INSUFFICIENT_FACTS"
    }
]


for _case in GOLD_CASES:
    _expected = SPEED_TIER_PROVENANCE.get(_case.get("expected_rule_id"))
    if _expected:
        _case.update(_expected)


def main():
    target = ROOT / "metadata" / "violation_rule_gold.json"
    data = {
        "benchmark_version": "0.1",
        "description": "Independent gold benchmark test cases for ViTrafficLaw Sanction Rules and License-Point Knowledge Base",
        "total_cases": len(GOLD_CASES),
        "cases": GOLD_CASES
    }
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Generated {len(GOLD_CASES)} independent gold benchmark cases to {target}")


if __name__ == "__main__":
    main()
