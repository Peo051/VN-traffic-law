"""Numeric threshold and boundary diagnostic pair builder for ViTrafficLawBench v0.1.

Implements exact boundary test pairs for:
- Speed (car & motorcycle tiers at 5, 10, 20, 35 km/h thresholds)
- Alcohol concentration (breath and blood tiers)
- Child age and height thresholds
"""

from typing import List
from .models import (
    ViTrafficLawCase,
    ExpectedDecision,
    SanctionExpected,
    FineExpected,
    LicensePointsExpected,
    LegalBasisExpected,
    GenerationMeta,
    ReviewMeta,
)
from .scenario_templates import render_scenario_text


def build_threshold_pairs() -> List[ViTrafficLawCase]:
    """Generates numeric threshold boundary minimal pairs."""
    cases: List[ViTrafficLawCase] = []
    event_date = "2025-05-15"

    # =============================================================
    # 1. CAR SPEED BOUNDARIES (50 km/h baseline limit)
    # =============================================================

    # 1.1 Pair at 5 km/h boundary: 54.999 km/h (excess 4.999) vs 55.0 km/h (excess 5.0)
    p_id_car_5 = "PAIR_THRESH_CAR_SPEED_5"
    f_car_4_9 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 54.999, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 0, f_car_4_9, event_date, "negative")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_4_999",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_4_9),
            derived_facts={"speed_excess": 4.999},
            expected=ExpectedDecision(status="no_violation", violation_ids=[], missing_facts=[], sanctions=[]),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "subthreshold"],
            minimal_pair_group_id=p_id_car_5,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_car_5_0 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 55.0, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 0, f_car_5_0, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_5_0",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_5_0),
            derived_facts={"speed_excess": 5.0},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_01",
                        rule_version_id="RULE_SPEED_CAR_TIER_01_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_1"],
            minimal_pair_group_id=p_id_car_5,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    # 1.2 Pair at 10 km/h boundary: 59.999 km/h (excess 9.999, Tier 1) vs 60.0 km/h (excess 10.0, Tier 2)
    p_id_car_10 = "PAIR_THRESH_CAR_SPEED_10"
    f_car_9_9 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 59.999, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 1, f_car_9_9, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_9_999",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_9_9),
            derived_facts={"speed_excess": 9.999},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_01",
                        rule_version_id="RULE_SPEED_CAR_TIER_01_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_1"],
            minimal_pair_group_id=p_id_car_10,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_car_10_0 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 60.0, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 1, f_car_10_0, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_10_0",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_10_0),
            derived_facts={"speed_excess": 10.0},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_02",
                        rule_version_id="RULE_SPEED_CAR_TIER_02_V1",
                        fine=FineExpected(applicable=True, min=4000000, max=6000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=2, rule_id="RULE_PT_ND168_ART6_CL16_PT_A"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_5_PT_I"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_2"],
            minimal_pair_group_id=p_id_car_10,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    # 1.3 Pair at 20 km/h boundary: 70.0 km/h (excess 20.0, Tier 2) vs 70.001 km/h (excess 20.001, Tier 3)
    p_id_car_20 = "PAIR_THRESH_CAR_SPEED_20"
    f_car_20_0 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 70.0, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 2, f_car_20_0, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_20_0",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_20_0),
            derived_facts={"speed_excess": 20.0},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_02",
                        rule_version_id="RULE_SPEED_CAR_TIER_02_V1",
                        fine=FineExpected(applicable=True, min=4000000, max=6000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=2, rule_id="RULE_PT_ND168_ART6_CL16_PT_A"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_5_PT_I"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_2"],
            minimal_pair_group_id=p_id_car_20,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_car_20_001 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 70.001, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 2, f_car_20_001, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_20_001",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_20_001),
            derived_facts={"speed_excess": 20.001},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_03",
                        rule_version_id="RULE_SPEED_CAR_TIER_03_V1",
                        fine=FineExpected(applicable=True, min=6000000, max=8000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=4, rule_id="RULE_PT_ND168_ART6_CL16_PT_B"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_6_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_3"],
            minimal_pair_group_id=p_id_car_20,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    # 1.4 Pair at 35 km/h boundary: 85.0 km/h (excess 35.0, Tier 3) vs 85.001 km/h (excess 35.001, Tier 4)
    p_id_car_35 = "PAIR_THRESH_CAR_SPEED_35"
    f_car_35_0 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 85.0, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 0, f_car_35_0, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_35_0",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_35_0),
            derived_facts={"speed_excess": 35.0},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_03",
                        rule_version_id="RULE_SPEED_CAR_TIER_03_V1",
                        fine=FineExpected(applicable=True, min=6000000, max=8000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=4, rule_id="RULE_PT_ND168_ART6_CL16_PT_B"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_6_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_3"],
            minimal_pair_group_id=p_id_car_35,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_car_35_001 = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 85.001, "speed_limit": 50}
    scen, tpl, fam = render_scenario_text("speed", 0, f_car_35_001, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CAR_SPEED_35_001",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_car_35_001),
            derived_facts={"speed_excess": 35.001},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_CAR_TIER_04",
                        rule_version_id="RULE_SPEED_CAR_TIER_04_V1",
                        fine=FineExpected(applicable=True, min=12000000, max=14000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=6, rule_id="RULE_PT_ND168_ART6_CL16_PT_C"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_9_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "car_speed", "tier_4"],
            minimal_pair_group_id=p_id_car_35,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    # =============================================================
    # 2. MOTORCYCLE SPEED BOUNDARIES (10 km/h and 20 km/h)
    # Crucial: Moto Tier 2 (10-20 km/h) HAS 0 POINTS!
    # =============================================================
    p_id_moto_10 = "PAIR_THRESH_MOTO_SPEED_10"
    f_moto_9_9 = {"vehicle_type": "motorcycle", "actor_type": "driver", "vehicle_speed": 49.999, "speed_limit": 40}
    scen, tpl, fam = render_scenario_text("speed", 1, f_moto_9_9, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_MOTO_SPEED_9_999",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_moto_9_9),
            derived_facts={"speed_excess": 9.999},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_MOTO_TIER_01",
                        rule_version_id="RULE_SPEED_MOTO_TIER_01_V1",
                        fine=FineExpected(applicable=True, min=400000, max=600000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_7_CL_2_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "moto_speed", "tier_1"],
            minimal_pair_group_id=p_id_moto_10,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_moto_10_0 = {"vehicle_type": "motorcycle", "actor_type": "driver", "vehicle_speed": 50.0, "speed_limit": 40}
    scen, tpl, fam = render_scenario_text("speed", 1, f_moto_10_0, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_MOTO_SPEED_10_0",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_moto_10_0),
            derived_facts={"speed_excess": 10.0},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_MOTO_TIER_02",
                        rule_version_id="RULE_SPEED_MOTO_TIER_02_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),  # 0 points!
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_7_CL_4_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "moto_speed", "tier_2", "zero_points"],
            minimal_pair_group_id=p_id_moto_10,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    p_id_moto_20 = "PAIR_THRESH_MOTO_SPEED_20"
    f_moto_20_0 = {"vehicle_type": "motorcycle", "actor_type": "driver", "vehicle_speed": 60.0, "speed_limit": 40}
    scen, tpl, fam = render_scenario_text("speed", 2, f_moto_20_0, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_MOTO_SPEED_20_0",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_moto_20_0),
            derived_facts={"speed_excess": 20.0},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_MOTO_TIER_02",
                        rule_version_id="RULE_SPEED_MOTO_TIER_02_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_7_CL_4_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "moto_speed", "tier_2", "zero_points"],
            minimal_pair_group_id=p_id_moto_20,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_moto_20_001 = {"vehicle_type": "motorcycle", "actor_type": "driver", "vehicle_speed": 60.001, "speed_limit": 40}
    scen, tpl, fam = render_scenario_text("speed", 2, f_moto_20_001, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_MOTO_SPEED_20_001",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_moto_20_001),
            derived_facts={"speed_excess": 20.001},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_SPEED_EXCEED_LIMIT",
                        rule_id="RULE_SPEED_MOTO_TIER_03",
                        rule_version_id="RULE_SPEED_MOTO_TIER_03_V1",
                        fine=FineExpected(applicable=True, min=6000000, max=8000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=4, rule_id="RULE_PT_ND168_ART7_CL13_PT_B"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_12_CL_1"],
                            sanction=["ND_168_2024_ART_7_CL_7_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "speed_boundary", "moto_speed", "tier_3"],
            minimal_pair_group_id=p_id_moto_20,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    # =============================================================
    # 3. ALCOHOL BREATH BOUNDARIES (0.25 and 0.40 mg/L)
    # Crucial: Car Tier 3 has 10 points (not 12)!
    # =============================================================
    p_id_alc_04 = "PAIR_THRESH_ALCOHOL_BREATH_04"
    f_alc_0_40 = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "measurement_type": "breath",
        "breath_alcohol_mg_per_l": 0.40,
    }
    scen, tpl, fam = render_scenario_text("alcohol_and_substances", 0, f_alc_0_40, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_ALCOHOL_BREATH_0_40",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_alc_0_40),
            derived_facts={"alcohol_tier": 2},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
                        rule_id="RULE_ALCOHOL_BREATH_CAR_TIER_02",
                        rule_version_id="RULE_ALCOHOL_BREATH_CAR_TIER_02_V1",
                        fine=FineExpected(applicable=True, min=16000000, max=18000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=4, rule_id="RULE_PT_ND168_ART6_CL16_PT_B"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_9_CL_2"],
                            sanction=["ND_168_2024_ART_6_CL_9_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "alcohol_boundary", "car_alcohol", "tier_2"],
            minimal_pair_group_id=p_id_alc_04,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_alc_0_401 = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "measurement_type": "breath",
        "breath_alcohol_mg_per_l": 0.401,
    }
    scen, tpl, fam = render_scenario_text("alcohol_and_substances", 0, f_alc_0_401, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_ALCOHOL_BREATH_0_401",
            case_origin="generated_candidate",
            scenario=scen,
            event_date=event_date,
            structured_facts=dict(f_alc_0_401),
            derived_facts={"alcohol_tier": 3},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
                        rule_id="RULE_ALCOHOL_BREATH_CAR_TIER_03",
                        rule_version_id="RULE_ALCOHOL_BREATH_CAR_TIER_03_V1",
                        fine=FineExpected(applicable=True, min=30000000, max=40000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=10, rule_id="RULE_PT_ND168_ART6_CL16_PT_D"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_9_CL_2"],
                            sanction=["ND_168_2024_ART_6_CL_11_PT_DD"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "alcohol_boundary", "car_alcohol", "tier_3", "ten_points"],
            minimal_pair_group_id=p_id_alc_04,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    # =============================================================
    # 4. CHILD AGE AND HEIGHT BOUNDARIES (Age 10, Height 1.35m)
    # =============================================================
    p_id_child_age = "PAIR_THRESH_CHILD_AGE"
    f_child_9 = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "child_age": 9,
        "child_height": 1.34,
        "child_restraint_used": False,
        "concept_hint": "child_restraint",
    }
    scen, tpl, fam = render_scenario_text("safety_equipment", 0, f_child_9, "2026-03-01", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CHILD_AGE_9",
            case_origin="generated_candidate",
            scenario=scen,
            event_date="2026-03-01",
            structured_facts=dict(f_child_9),
            derived_facts={"age_under_10": True, "height_under_1_35": True},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
                        rule_id="RULE_CHILD_RESTRAINT_CAR_RESTRAINT",
                        rule_version_id="RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_3"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_M"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["threshold_boundary", "child_restraint", "child_age"],
            minimal_pair_group_id=p_id_child_age,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    f_child_10 = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "child_age": 10,
        "child_height": 1.34,
        "child_restraint_used": False,
        "concept_hint": "child_restraint",
    }
    scen, tpl, fam = render_scenario_text("safety_equipment", 0, f_child_10, "2026-03-01", "negative")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_THRESH_CHILD_AGE_10",
            case_origin="generated_candidate",
            scenario=scen,
            event_date="2026-03-01",
            structured_facts=dict(f_child_10),
            derived_facts={"age_under_10": False, "height_under_1_35": True},
            expected=ExpectedDecision(status="no_violation", violation_ids=[], missing_facts=[], sanctions=[]),
            diagnostic_tags=["threshold_boundary", "child_restraint", "child_age", "subthreshold"],
            minimal_pair_group_id=p_id_child_age,
            generation=GenerationMeta(scenario_family_id=fam, template_id=tpl),
        )
    )

    return cases
