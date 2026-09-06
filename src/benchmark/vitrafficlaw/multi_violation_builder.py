"""Multi-violation case builder for ViTrafficLawBench v0.1.

Constructs realistic traffic scenarios where an actor commits two or more independent
violations concurrently. Validates that sanctions are kept discrete without arithmetic
fine merging.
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


def build_multi_violation_cases() -> List[ViTrafficLawCase]:
    """Generates multi-violation test cases with multiple distinct expected sanctions."""
    cases: List[ViTrafficLawCase] = []
    event_date = "2025-08-15"

    # =============================================================
    # 1. CAR: SPEEDING TIER 2 + PHONE USE WHILE DRIVING
    # =============================================================
    facts_1 = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "vehicle_speed": 66,
        "speed_limit": 50,
        "phone_used_while_driving": True,
    }
    scen_1 = (
        f"Vào ngày {event_date}, trên tuyến cao tốc Pháp Vân - Cầu Giẽ, hệ thống camera giao thông ghi nhận "
        f"người điều khiển xe ô tô con 5 chỗ chạy với vận tốc 66 km/h tại đoạn đường quy định tốc độ tối đa 50 km/h. "
        f"Đồng thời, hình ảnh giám sát cận cảnh cho thấy tài xế một tay cầm vô lăng, một tay cầm điện thoại di động "
        f"nghe gọi trong khi phương tiện đang di chuyển."
    )
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MULTI_CAR_SPEED_AND_PHONE",
            case_origin="generated_candidate",
            scenario=scen_1,
            event_date=event_date,
            structured_facts=dict(facts_1),
            derived_facts={"speed_excess": 16},
            expected=ExpectedDecision(
                status="multiple_violations",
                violation_ids=["VIO_SPEED_EXCEED_LIMIT", "VIO_PHONE_USE_WHILE_DRIVING"],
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
                    ),
                    SanctionExpected(
                        violation_id="VIO_PHONE_USE_WHILE_DRIVING",
                        rule_id="RULE_PHONE_USE_CAR",
                        rule_version_id="RULE_PHONE_USE_CAR_V1",
                        fine=FineExpected(applicable=True, min=4000000, max=6000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=4, rule_id="RULE_PT_ND168_ART6_CL16_PT_B"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_2"],
                            sanction=["ND_168_2024_ART_6_CL_5_PT_H"],
                        ),
                    ),
                ],
            ),
            diagnostic_tags=["multi_violation", "speed", "driver_distraction"],
            generation=GenerationMeta(scenario_family_id="FAM_MULTI", template_id="TPL_MULTI_1"),
        )
    )

    # =============================================================
    # 2. MOTORCYCLE: RED LIGHT + NO HELMET
    # =============================================================
    facts_2 = {
        "vehicle_type": "motorcycle",
        "actor_type": "driver",
        "traffic_signal_state": "red",
        "passed_stop_line_on_red": True,
        "helmet_worn": False,
    }
    scen_2 = (
        f"Vào hồi 17h30 ngày {event_date}, tại nút giao thông ngã tư đường Phạm Văn Đồng, tổ công tác CSGT phát hiện "
        f"người điều khiển xe mô tô hai bánh không đội mũ bảo hiểm cho người đi mô tô xe máy, đồng thời không chấp hành "
        f"hiệu lệnh của đèn tín hiệu giao thông, cố tình điều khiển xe vượt qua nút giao khi đèn tín hiệu đang màu đỏ."
    )
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MULTI_MOTO_SIGNAL_AND_HELMET",
            case_origin="generated_candidate",
            scenario=scen_2,
            event_date=event_date,
            structured_facts=dict(facts_2),
            derived_facts={},
            expected=ExpectedDecision(
                status="multiple_violations",
                violation_ids=["VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE", "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE"],
                missing_facts=[],
                sanctions=[
                    SanctionExpected(
                        violation_id="VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE",
                        rule_id="RULE_RED_SIGNAL_MOTO",
                        rule_version_id="RULE_RED_SIGNAL_MOTO_V1",
                        fine=FineExpected(applicable=True, min=4000000, max=6000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=4, rule_id="RULE_PT_ND168_ART7_CL13_PT_B"),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_11_CL_3"],
                            sanction=["ND_168_2024_ART_7_CL_7_PT_C"],
                        ),
                    ),
                    SanctionExpected(
                        violation_id="VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE",
                        rule_id="RULE_HELMET_MOTO_RIDER",
                        rule_version_id="RULE_HELMET_MOTO_RIDER_V1",
                        fine=FineExpected(applicable=True, min=400000, max=600000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_33_CL_2"],
                            sanction=["ND_168_2024_ART_7_CL_2_PT_I"],
                        ),
                    ),
                ],
            ),
            diagnostic_tags=["multi_violation", "traffic_signal", "safety_equipment"],
            generation=GenerationMeta(scenario_family_id="FAM_MULTI", template_id="TPL_MULTI_2"),
        )
    )

    # =============================================================
    # 3. CAR: WRONG LANE + UNFASTENED SEATBELT
    # =============================================================
    facts_3 = {
        "vehicle_type": "car",
        "actor_type": "driver",
        "is_wrong_lane": True,
        "driver_seatbelt_fastened": False,
    }
    scen_3 = (
        f"Ngày {event_date}, trên tuyến đại lộ Võ Văn Kiệt, lực lượng chức năng phát hiện xe ô tô con 4 chỗ "
        f"lưu thông không đúng làn đường quy định dành cho xe ô tô (đi vào làn đường dành riêng cho xe mô tô, xe gắn máy). "
        f"Khi dừng xe kiểm soát, cán bộ ghi nhận tài xế điều khiển phương tiện không thắt dây an toàn tại vị trí ghế lái có trang bị dây bảo hiểm."
    )
    cases.append(
        ViTrafficLawCase(
            case_id="CASE_MULTI_CAR_LANE_AND_SEATBELT",
            case_origin="generated_candidate",
            scenario=scen_3,
            event_date=event_date,
            structured_facts=dict(facts_3),
            derived_facts={},
            expected=ExpectedDecision(
                status="multiple_violations",
                violation_ids=["VIO_WRONG_LANE", "VIO_SEATBELT_NONCOMPLIANCE"],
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
                    ),
                    SanctionExpected(
                        violation_id="VIO_SEATBELT_NONCOMPLIANCE",
                        rule_id="RULE_SEATBELT_CAR_DRIVER",
                        rule_version_id="RULE_SEATBELT_CAR_DRIVER_V1",
                        fine=FineExpected(applicable=True, min=800000, max=1000000),
                        license_points=LicensePointsExpected(applicable=True, deduct=0),
                        legal_basis=LegalBasisExpected(
                            normative=["LAW_36_2024_ART_10_CL_3"],
                            sanction=["ND_168_2024_ART_6_CL_3_PT_K"],
                        ),
                    ),
                ],
            ),
            diagnostic_tags=["multi_violation", "lane_and_direction", "safety_equipment"],
            generation=GenerationMeta(scenario_family_id="FAM_MULTI", template_id="TPL_MULTI_3"),
        )
    )


    return cases
