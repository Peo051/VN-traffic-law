"""Temporal minimal pair and triplet builder for ViTrafficLawBench v0.1.

Constructs controlled groups where facts remain identical and only event_date changes,
verifying that expected legal decisions change only where statutory law changes.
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


def build_temporal_pairs() -> List[ViTrafficLawCase]:
    """Generates temporal diagnostic minimal pairs and triplets."""
    cases: List[ViTrafficLawCase] = []

    # -------------------------------------------------------------
    # 1. CHILD RESTRAINT NONCOMPLIANCE TRIPLET
    # Group: PAIR_TEMP_CHILD_RESTRAINT_NONCOMPLIANCE
    # Facts: Car, child age 8, child height 1.25m, child_restraint_used=False
    # Dates:
    #   T-1: 2025-06-15 (ND 168 Art 6 Cl 3 Pt m NOT YET EFFECTIVE -> no_violation)
    #   T:   2026-03-10 (ND 168 active -> fine 800k-1tr, 0 points)
    #   T+1: 2026-09-01 (ND 238 active -> warning penalty, 0 points)
    # -------------------------------------------------------------
    group_id = "PAIR_TEMP_CHILD_RESTRAINT_NONCOMPLIANCE"
    facts = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "child_age": 8,
        "child_height": 1.25,
        "child_restraint_used": False,
        "concept_hint": "child_restraint",
    }

    # T-1: 2025-06-15
    scen_t1, tpl_id, fam_id = render_scenario_text("safety_equipment", 0, facts, "2025-06-15", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_CHILD_RESTRAINT_2025",
            case_origin="generated_candidate",
            scenario=scen_t1,
            event_date="2025-06-15",
            structured_facts=dict(facts),
            derived_facts={"age_under_10": True, "height_under_1_35": True},
            expected=ExpectedDecision(
                status="no_violation",
                violation_ids=[],
                missing_facts=[],
                sanctions=[],
            ),
            diagnostic_tags=["temporal_pair", "temporal_triplet", "child_restraint", "effective_boundary_nd168"],
            minimal_pair_group_id=group_id,
            generation=GenerationMeta(scenario_family_id=fam_id, template_id=tpl_id, lexical_variant_id="V1"),
            review=ReviewMeta(status="not_reviewed"),
        )
    )

    # T: 2026-03-10
    scen_t2, _, _ = render_scenario_text("safety_equipment", 0, facts, "2026-03-10", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_CHILD_RESTRAINT_2026_ND168",
            case_origin="generated_candidate",
            scenario=scen_t2,
            event_date="2026-03-10",
            structured_facts=dict(facts),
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
                        fine=FineExpected(applicable=True, min=800000, max=1000000, warning_penalty=False),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_3"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_M"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["temporal_pair", "temporal_triplet", "child_restraint", "effective_boundary_nd168"],
            minimal_pair_group_id=group_id,
            generation=GenerationMeta(scenario_family_id=fam_id, template_id=tpl_id, lexical_variant_id="V1"),
            review=ReviewMeta(status="not_reviewed"),
        )
    )

    # T+1: 2026-09-01
    scen_t3, _, _ = render_scenario_text("safety_equipment", 0, facts, "2026-09-01", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_CHILD_RESTRAINT_2026_ND238",
            case_origin="generated_candidate",
            scenario=scen_t3,
            event_date="2026-09-01",
            structured_facts=dict(facts),
            derived_facts={"age_under_10": True, "height_under_1_35": True},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
                        rule_id="RULE_CHILD_RESTRAINT_CAR_RESTRAINT",
                        rule_version_id="RULE_CHILD_RESTRAINT_CAR_RESTRAINT_V2",
                        fine=FineExpected(applicable=True, min=None, max=None, warning_penalty=True),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_3"],
                            sanction=["ND_238_2026_ART_2_CL_1"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["temporal_pair", "temporal_triplet", "child_restraint", "amendment_boundary_nd238"],
            minimal_pair_group_id=group_id,
            generation=GenerationMeta(scenario_family_id=fam_id, template_id=tpl_id, lexical_variant_id="V1"),
            review=ReviewMeta(status="not_reviewed"),
        )
    )

    # -------------------------------------------------------------
    # 2. CHILD IN FRONT ROW SEAT TRIPLET
    # Group: PAIR_TEMP_CHILD_FRONT_ROW
    # Facts: Car, child age 7, height 1.20m, child_seated_front_row=True
    # -------------------------------------------------------------
    group_id_front = "PAIR_TEMP_CHILD_FRONT_ROW"
    facts_front = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "child_age": 7,
        "child_height": 1.20,
        "child_seated_front_row": True,
        "concept_hint": "child_restraint",
    }

    # T-1: 2025-06-15 -> not yet effective
    scen_f1, tpl_f, fam_f = render_scenario_text("safety_equipment", 1, facts_front, "2025-06-15", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_CHILD_FRONT_2025",
            case_origin="generated_candidate",
            scenario=scen_f1,
            event_date="2025-06-15",
            structured_facts=dict(facts_front),
            derived_facts={"age_under_10": True, "height_under_1_35": True},
            expected=ExpectedDecision(status="no_violation", violation_ids=[], missing_facts=[], sanctions=[]),
            diagnostic_tags=["temporal_pair", "temporal_triplet", "child_restraint", "effective_boundary_nd168"],
            minimal_pair_group_id=group_id_front,
            generation=GenerationMeta(scenario_family_id=fam_f, template_id=tpl_f, lexical_variant_id="V1"),
        )
    )

    # T: 2026-03-10 -> ND 168 fine 800k-1tr
    scen_f2, _, _ = render_scenario_text("safety_equipment", 1, facts_front, "2026-03-10", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_CHILD_FRONT_2026_ND168",
            case_origin="generated_candidate",
            scenario=scen_f2,
            event_date="2026-03-10",
            structured_facts=dict(facts_front),
            derived_facts={"age_under_10": True, "height_under_1_35": True},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
                        rule_id="RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT",
                        rule_version_id="RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000, warning_penalty=False),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_3"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_M"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["temporal_pair", "temporal_triplet", "child_restraint", "effective_boundary_nd168"],
            minimal_pair_group_id=group_id_front,
            generation=GenerationMeta(scenario_family_id=fam_f, template_id=tpl_f, lexical_variant_id="V1"),
        )
    )

    # T+1: 2026-09-01 -> ND 238 retains fine 800k-1tr under amended provision
    scen_f3, _, _ = render_scenario_text("safety_equipment", 1, facts_front, "2026-09-01", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_CHILD_FRONT_2026_ND238",
            case_origin="generated_candidate",
            scenario=scen_f3,
            event_date="2026-09-01",
            structured_facts=dict(facts_front),
            derived_facts={"age_under_10": True, "height_under_1_35": True},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_CHILD_RESTRAINT_NONCOMPLIANCE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
                        rule_id="RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT",
                        rule_version_id="RULE_CHILD_RESTRAINT_CAR_FRONT_SEAT_V2",
                        fine=FineExpected(applicable=True, min=800000, max=1000000, warning_penalty=False),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_3"],
                            sanction=["ND_238_2026_ART_2_CL_2"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["temporal_pair", "temporal_triplet", "child_restraint", "amendment_boundary_nd238"],
            minimal_pair_group_id=group_id_front,
            generation=GenerationMeta(scenario_family_id=fam_f, template_id=tpl_f, lexical_variant_id="V1"),
        )
    )

    # -------------------------------------------------------------
    # 3. SPEED TEMPORAL INVARIANCE PAIR
    # Group: PAIR_TEMP_SPEED_CAR_INVARIANCE
    # Facts: Car speed 65 km/h on 50 km/h limit -> excess 15 km/h (Tier 2)
    # Dates: 2025-05-10 vs 2026-09-20 (Outcome unchanged: fine 4tr-6tr, 2 points)
    # -------------------------------------------------------------
    group_speed = "PAIR_TEMP_SPEED_CAR_INVARIANCE"
    facts_speed = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "vehicle_speed": 65,
        "speed_limit": 50,
    }
    scen_s1, tpl_s, fam_s = render_scenario_text("speed", 0, facts_speed, "2025-05-10", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_SPEED_CAR_2025",
            case_origin="generated_candidate",
            scenario=scen_s1,
            event_date="2025-05-10",
            structured_facts=dict(facts_speed),
            derived_facts={"speed_excess": 15},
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
            diagnostic_tags=["temporal_pair", "temporal_invariance", "speed"],
            minimal_pair_group_id=group_speed,
            generation=GenerationMeta(scenario_family_id=fam_s, template_id=tpl_s),
        )
    )

    scen_s2, _, _ = render_scenario_text("speed", 0, facts_speed, "2026-09-20", "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_TEMP_SPEED_CAR_2026",
            case_origin="generated_candidate",
            scenario=scen_s2,
            event_date="2026-09-20",
            structured_facts=dict(facts_speed),
            derived_facts={"speed_excess": 15},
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
            diagnostic_tags=["temporal_pair", "temporal_invariance", "speed"],
            minimal_pair_group_id=group_speed,
            generation=GenerationMeta(scenario_family_id=fam_s, template_id=tpl_s),
        )
    )

    return cases
