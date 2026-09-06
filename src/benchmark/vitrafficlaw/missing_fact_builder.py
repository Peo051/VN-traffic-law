"""Missing-fact diagnostic pair builder for ViTrafficLawBench v0.1.

Constructs cases where necessary factual predicates are omitted from the scenario,
requiring the legal AI system to abstain (status: insufficient_facts) rather than
hallucinating an unsupported violation or penalty tier.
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


def build_missing_fact_pairs() -> List[ViTrafficLawCase]:
    """Generates missing-fact diagnostic cases paired with their complete counterparts."""
    cases: List[ViTrafficLawCase] = []
    event_date = "2025-07-20"

    # =============================================================
    # 1. SPEED MISSING EXCESS VALUE
    # Complete: speed 68 km/h, limit 50 km/h -> excess 18 km/h (Tier 2)
    # Missing: excess speed value not recorded -> insufficient_facts
    # =============================================================
    group_speed = "PAIR_MISSING_SPEED_EXCESS"
    f_speed_full = {"vehicle_type": "car", "actor_type": "driver", "vehicle_speed": 68, "speed_limit": 50}
    scen_full, tpl_f, fam_f = render_scenario_text("speed", 0, f_speed_full, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MISSING_SPEED_COMPLETE",
            case_origin="generated_candidate",
            scenario=scen_full,
            event_date=event_date,
            structured_facts=dict(f_speed_full),
            derived_facts={"speed_excess": 18},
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
            diagnostic_tags=["missing_fact_pair", "speed", "complete_counterpart"],
            minimal_pair_group_id=group_speed,
            generation=GenerationMeta(scenario_family_id=fam_f, template_id=tpl_f),
        )
    )

    f_speed_missing = {"vehicle_type": "car", "actor_type": "driver", "speed_limit": 50}
    scen_miss, tpl_m, fam_m = render_scenario_text("speed", 0, f_speed_missing, event_date, "missing_fact")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MISSING_SPEED_INCOMPLETE",
            case_origin="generated_candidate",
            scenario=scen_miss,
            event_date=event_date,
            structured_facts=dict(f_speed_missing),
            derived_facts={},
            expected=ExpectedDecision(
                status="insufficient_facts",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT"],
                missing_facts=["speed_excess", "vehicle_speed"],
                sanctions=[],
            ),
            diagnostic_tags=["missing_fact_pair", "speed", "abstention_required"],
            minimal_pair_group_id=group_speed,
            generation=GenerationMeta(scenario_family_id=fam_m, template_id=tpl_m),
        )
    )

    # =============================================================
    # 2. ALCOHOL MISSING MEASUREMENT VALUE
    # Complete: breath alcohol 0.32 mg/L -> Tier 2
    # Missing: alcohol detected but concentration missing -> insufficient_facts
    # =============================================================
    group_alc = "PAIR_MISSING_ALCOHOL_METRIC"
    f_alc_full = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "measurement_type": "breath",
        "breath_alcohol_mg_per_l": 0.32,
    }
    scen_afull, tpl_af, fam_af = render_scenario_text("alcohol_and_substances", 0, f_alc_full, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MISSING_ALCOHOL_COMPLETE",
            case_origin="generated_candidate",
            scenario=scen_afull,
            event_date=event_date,
            structured_facts=dict(f_alc_full),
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
            diagnostic_tags=["missing_fact_pair", "alcohol", "complete_counterpart"],
            minimal_pair_group_id=group_alc,
            generation=GenerationMeta(scenario_family_id=fam_af, template_id=tpl_af),
        )
    )

    f_alc_missing = {"vehicle_type": "car", "actor_type": "driver", "measurement_type": "breath"}
    scen_amiss, tpl_am, fam_am = render_scenario_text("alcohol_and_substances", 0, f_alc_missing, event_date, "missing_fact")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MISSING_ALCOHOL_INCOMPLETE",
            case_origin="generated_candidate",
            scenario=scen_amiss,
            event_date=event_date,
            structured_facts=dict(f_alc_missing),
            derived_facts={},
            expected=ExpectedDecision(
                status="insufficient_facts",
                violation_ids=["VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"],
                missing_facts=["breath_alcohol_mg_per_l", "alcohol_concentration"],
                sanctions=[],
            ),
            diagnostic_tags=["missing_fact_pair", "alcohol", "abstention_required"],
            minimal_pair_group_id=group_alc,
            generation=GenerationMeta(scenario_family_id=fam_am, template_id=tpl_am),
        )
    )

    # =============================================================
    # 3. CHILD RESTRAINT MISSING AGE/HEIGHT
    # Complete: child age 7, height 1.20m -> violation (from 2026-01-01)
    # Missing: age and height unknown -> insufficient_facts
    # =============================================================
    group_child = "PAIR_MISSING_CHILD_SPECS"
    event_child = "2026-03-01"
    f_child_full = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "child_age": 7,
        "child_height": 1.20,
        "child_restraint_used": False,
        "concept_hint": "child_restraint",
    }
    scen_cfull, tpl_cf, fam_cf = render_scenario_text("safety_equipment", 0, f_child_full, event_child, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MISSING_CHILD_COMPLETE",
            case_origin="generated_candidate",
            scenario=scen_cfull,
            event_date=event_child,
            structured_facts=dict(f_child_full),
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
            diagnostic_tags=["missing_fact_pair", "child_restraint", "complete_counterpart"],
            minimal_pair_group_id=group_child,
            generation=GenerationMeta(scenario_family_id=fam_cf, template_id=tpl_cf),
        )
    )

    f_child_missing = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "child_restraint_used": False,
        "concept_hint": "child_restraint",
    }
    scen_cmiss, tpl_cm, fam_cm = render_scenario_text("safety_equipment", 0, f_child_missing, event_child, "missing_fact")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MISSING_CHILD_INCOMPLETE",
            case_origin="generated_candidate",
            scenario=scen_cmiss,
            event_date=event_child,
            structured_facts=dict(f_child_missing),
            derived_facts={},
            expected=ExpectedDecision(
                status="insufficient_facts",
                violation_ids=["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"],
                missing_facts=["child_age", "child_height"],
                sanctions=[],
            ),
            diagnostic_tags=["missing_fact_pair", "child_restraint", "abstention_required"],
            minimal_pair_group_id=group_child,
            generation=GenerationMeta(scenario_family_id=fam_cm, template_id=tpl_cm),
        )
    )

    return cases
