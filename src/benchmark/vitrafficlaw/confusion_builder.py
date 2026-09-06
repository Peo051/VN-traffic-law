"""Confusion pair diagnostic builder for ViTrafficLawBench v0.1.

Constructs minimal pairs that test an AI model's ability to distinguish closely related,
confusable legal concepts based on discriminating factual predicates.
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


def build_confusion_pairs() -> List[ViTrafficLawCase]:
    """Generates minimal confusion pairs for ontology-related violation concepts."""
    cases: List[ViTrafficLawCase] = []
    event_date = "2025-06-10"

    # =============================================================
    # 1. WRONG LANE vs WRONG DIRECTION
    # Discriminating fact: is_wrong_direction (False -> wrong lane; True -> wrong direction)
    # =============================================================
    group_lane_dir = "PAIR_CONF_LANE_VS_DIRECTION"

    # 1.1 Wrong lane
    f_lane = {"vehicle_type": "car", "actor_type": "driver", "is_wrong_direction": False}
    scen_l, tpl_l, fam_l = render_scenario_text("lane_and_direction", 0, f_lane, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_WRONG_LANE",
            case_origin="generated_candidate",
            scenario=scen_l,
            event_date=event_date,
            structured_facts=dict(f_lane),
            derived_facts={"violation_type": "wrong_lane"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_WRONG_LANE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_WRONG_LANE",
                        rule_id="RULE_WRONG_LANE_CAR",
                        rule_version_id="RULE_WRONG_LANE_CAR_V1",
                        fine=FineExpected(applicable=True, min=4000000, max=6000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=2, rule_id="RULE_PT_ND168_ART6_CL16_PT_A"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_13_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_5_PT_D"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "lane_vs_direction", "wrong_lane"],
            minimal_pair_group_id=group_lane_dir,
            generation=GenerationMeta(scenario_family_id=fam_l, template_id=tpl_l),
        )
    )

    # 1.2 Wrong direction (đi ngược chiều)
    f_dir = {"vehicle_type": "car", "actor_type": "driver", "is_wrong_direction": True}
    scen_d, tpl_d, fam_d = render_scenario_text("lane_and_direction", 0, f_dir, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_WRONG_DIRECTION",
            case_origin="generated_candidate",
            scenario=scen_d,
            event_date=event_date,
            structured_facts=dict(f_dir),
            derived_facts={"violation_type": "wrong_direction"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_WRONG_DIRECTION"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_WRONG_DIRECTION",
                        rule_id="RULE_WRONG_DIRECTION_CAR_NORMAL",
                        rule_version_id="RULE_WRONG_DIRECTION_CAR_NORMAL_V1",
                        fine=FineExpected(applicable=True, min=12000000, max=14000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=6, rule_id="RULE_PT_ND168_ART6_CL16_PT_C"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_11_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_7_PT_C"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "lane_vs_direction", "wrong_direction"],
            minimal_pair_group_id=group_lane_dir,
            generation=GenerationMeta(scenario_family_id=fam_d, template_id=tpl_d),
        )
    )

    # =============================================================
    # 2. STOPPING vs PARKING
    # Discriminating fact: is_parking (False -> stopping; True -> parking)
    # =============================================================
    group_stop_park = "PAIR_CONF_STOPPING_VS_PARKING"

    # 2.1 Stopping (dừng xe)
    f_stop = {"vehicle_type": "car", "actor_type": "driver", "is_parking": False}
    scen_s, tpl_s, fam_s = render_scenario_text("stopping_and_parking", 0, f_stop, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_ILLEGAL_STOPPING",
            case_origin="generated_candidate",
            scenario=scen_s,
            event_date=event_date,
            structured_facts=dict(f_stop),
            derived_facts={"action_type": "stopping"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_ILLEGAL_STOPPING"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_ILLEGAL_STOPPING",
                        rule_id="RULE_STOPPING_CAR_NORMAL",
                        rule_version_id="RULE_STOPPING_CAR_NORMAL_V1",
                        fine=FineExpected(applicable=True, min=600000, max=800000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_18_CL_1"],
                            sanction=["ND_168_2024_ART_6_CL_2_PT_DD"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "stopping_vs_parking", "stopping"],
            minimal_pair_group_id=group_stop_park,
            generation=GenerationMeta(scenario_family_id=fam_s, template_id=tpl_s),
        )
    )

    # 2.2 Parking (đỗ xe)
    f_park = {"vehicle_type": "car", "actor_type": "driver", "is_parking": True}
    scen_p, tpl_p, fam_p = render_scenario_text("stopping_and_parking", 0, f_park, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_ILLEGAL_PARKING",
            case_origin="generated_candidate",
            scenario=scen_p,
            event_date=event_date,
            structured_facts=dict(f_park),
            derived_facts={"action_type": "parking"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_ILLEGAL_PARKING"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_ILLEGAL_PARKING",
                        rule_id="RULE_PARKING_CAR_NORMAL",
                        rule_version_id="RULE_PARKING_CAR_NORMAL_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_18_CL_2"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_E"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "stopping_vs_parking", "parking"],
            minimal_pair_group_id=group_stop_park,
            generation=GenerationMeta(scenario_family_id=fam_p, template_id=tpl_p),
        )
    )

    # =============================================================
    # 3. NO LICENSE vs FORGET LICENSE vs WRONG CLASS
    # Discriminating fact: document_issue
    # =============================================================
    group_docs = "PAIR_CONF_DRIVER_LICENSE_STATUS"

    # 3.1 No license (không có GPLX)
    f_no = {"vehicle_type": "car", "actor_type": "driver", "document_issue": "no_license"}
    scen_no, tpl_no, fam_no = render_scenario_text("driver_documents", 0, f_no, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_NO_DRIVER_LICENSE",
            case_origin="generated_candidate",
            scenario=scen_no,
            event_date=event_date,
            structured_facts=dict(f_no),
            derived_facts={"license_status": "none"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_DRIVE_WITHOUT_REQUIRED_LICENSE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
                        rule_id="RULE_LICENSE_MISSING_CAR",
                        rule_version_id="RULE_LICENSE_MISSING_CAR_V1",
                        fine=FineExpected(applicable=True, min=8000000, max=10000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_56_CL_1"],
                            sanction=["ND_168_2024_ART_18_CL_8_PT_DD"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "driver_license_status", "no_license"],
            minimal_pair_group_id=group_docs,
            generation=GenerationMeta(scenario_family_id=fam_no, template_id=tpl_no),
        )
    )

    # 3.2 Invalid license (GPLX hết hạn hoặc không hợp lệ)
    f_forg = {"vehicle_type": "car", "actor_type": "driver", "document_issue": "invalid_license"}
    scen_forg, tpl_forg, fam_forg = render_scenario_text("driver_documents", 0, f_forg, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_INVALID_DRIVER_LICENSE",
            case_origin="generated_candidate",
            scenario=scen_forg,
            event_date=event_date,
            structured_facts=dict(f_forg),
            derived_facts={"license_status": "invalid"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_DRIVE_WITH_INVALID_LICENSE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_DRIVE_WITH_INVALID_LICENSE",
                        rule_id="RULE_LICENSE_INVALID_CAR",
                        rule_version_id="RULE_LICENSE_INVALID_CAR_V1",
                        fine=FineExpected(applicable=True, min=8000000, max=10000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_56_CL_2"],
                            sanction=["ND_168_2024_ART_18_CL_8_PT_DD"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "driver_license_status", "invalid_license"],
            minimal_pair_group_id=group_docs,
            generation=GenerationMeta(scenario_family_id=fam_forg, template_id=tpl_forg),
        )
    )

    # 3.3 Wrong class (GPLX không phù hợp hạng xe)
    f_wc = {"vehicle_type": "car", "actor_type": "driver", "document_issue": "wrong_class"}
    scen_wc, tpl_wc, fam_wc = render_scenario_text("driver_documents", 0, f_wc, event_date, "positive")
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_CONF_WRONG_CLASS_LICENSE",
            case_origin="generated_candidate",
            scenario=scen_wc,
            event_date=event_date,
            structured_facts=dict(f_wc),
            derived_facts={"license_status": "wrong_class"},
            expected=ExpectedDecision(
                status="violation",
                violation_ids=["VIO_DRIVE_WITH_WRONG_LICENSE_CLASS"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_DRIVE_WITH_WRONG_LICENSE_CLASS",
                        rule_id="RULE_LICENSE_WRONG_CLASS_CAR",
                        rule_version_id="RULE_LICENSE_WRONG_CLASS_CAR_V1",
                        fine=FineExpected(applicable=True, min=8000000, max=10000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_56_CL_1"],
                            sanction=["ND_168_2024_ART_18_CL_8_PT_A"],
                        ),
                    )
                ],
            ),
            diagnostic_tags=["confusion_pair", "driver_license_status", "wrong_class"],
            minimal_pair_group_id=group_docs,
            generation=GenerationMeta(scenario_family_id=fam_wc, template_id=tpl_wc),
        )
    )


    return cases
