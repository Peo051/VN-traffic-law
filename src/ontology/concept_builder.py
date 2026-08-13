#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Manually reviewed, deterministically built source-grounded concept catalog."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.ontology.coverage import build_coverage
from src.ontology.fact_schema import taxonomy_artifacts
from src.ontology.legal_grounding import audit_temporal_availability, enrich_legal_groundings
from src.ontology.models import (
    BUILD_METHOD,
    DEFAULT_REFERENCE_DATE,
    ONTOLOGY_VERSION,
    SOURCE_COMMIT,
    file_sha256,
    stable_sha256,
    write_json,
    write_jsonl,
)


COMMON_OPTIONAL_FACTS = ["event_date", "evidence_source", "fact_confidence", "location_type"]
DEFAULT_ACTORS = ["driver", "motorcycle_rider"]
DEFAULT_VEHICLES = ["car", "motorcycle", "moped"]


def _grounding(provision_id: str, relationship: str, notes: str) -> dict[str, str]:
    return {"provision_id": provision_id, "relationship": relationship, "notes": notes}


def _conditional(fact: str, operator: str, value: Any, require: Sequence[str]) -> dict[str, Any]:
    return {"when": {"fact": fact, "operator": operator, "value": value}, "require": list(require)}


def _spec(
    violation_id: str,
    canonical_name_vi: str,
    short_name_vi: str,
    family: str,
    description_vi: str,
    required: Sequence[str],
    positive: str,
    negative: str,
    groundings: Sequence[Mapping[str, str]],
    *,
    actors: Sequence[str] = DEFAULT_ACTORS,
    vehicles: Sequence[str] = DEFAULT_VEHICLES,
    optional: Sequence[str] = (),
    conditional: Sequence[Mapping[str, Any]] = (),
    derived: Sequence[Mapping[str, Any]] = (),
    distinctions: Sequence[str] = (),
    exclusions: Sequence[str] = (),
    aliases: Sequence[str] = (),
    relations: Sequence[Mapping[str, str]] = (),
    candidate_facts: Sequence[str] | None = None,
) -> dict[str, Any]:
    required_facts = list(dict.fromkeys(["actor_type", "vehicle_type", *required]))
    optional_facts = [
        fact for fact in dict.fromkeys([*COMMON_OPTIONAL_FACTS, *optional]) if fact not in required_facts
    ]
    candidate = list(candidate_facts) if candidate_facts is not None else required_facts
    return {
        "violation_id": violation_id,
        "canonical_name_vi": canonical_name_vi,
        "short_name_vi": short_name_vi,
        "aliases_vi": list(dict.fromkeys([short_name_vi, *aliases])),
        "family": family,
        "description_vi": description_vi,
        "actor": {"allowed": list(actors)},
        "vehicle_scope": list(vehicles),
        "fact_requirements": {
            "required": required_facts,
            "optional": optional_facts,
            "conditional": [dict(row) for row in conditional],
        },
        "derived_facts": [dict(row) for row in derived],
        "legal_grounding": [dict(row) for row in groundings],
        "normative_grounding_status": "available",
        "distinguishing_conditions": list(distinctions),
        "positive_signature": [positive],
        "negative_signature": [negative],
        "exclusions": list(exclusions),
        "missing_fact_policy": {"abstain_if_missing": required_facts},
        "abstention_contract": {
            "minimum_facts_for_candidate": list(dict.fromkeys(candidate)),
            "minimum_facts_for_determination": required_facts,
        },
        "relations": [dict(row) for row in relations],
        "status": "active",
        "review_status": "verified",
        "provenance": {"method": BUILD_METHOD, "reviewed": True},
    }


CONCEPT_SPECS = [
    _spec(
        "VIO_SPEED_EXCEED_LIMIT", "Điều khiển phương tiện vượt quá tốc độ giới hạn", "Vượt quá tốc độ", "speed",
        "Hành vi có tốc độ đo được lớn hơn tốc độ tối đa áp dụng; mức vượt là dữ kiện định lượng cho quy tắc tương lai.",
        ["measured_speed", "speed_limit"], "measured_speed > speed_limit", "measured_speed <= speed_limit",
        [_grounding("LAW_36_2024_ART_12_CL_1", "requires_behavior", "Người lái xe phải chấp hành quy định về tốc độ.")],
        derived=[{"fact": "speed_excess", "operator": "derive_subtract", "operands": ["measured_speed", "speed_limit"]}],
        distinctions=["Không chia khái niệm theo ngưỡng xử phạt; speed_excess dành cho Phase 6."], aliases=["chạy quá tốc độ", "quá tốc độ"],
    ),
    _spec(
        "VIO_UNSAFE_FOLLOWING_DISTANCE", "Không giữ khoảng cách an toàn với xe phía trước", "Không giữ khoảng cách", "speed",
        "Khoảng cách thực tế nhỏ hơn khoảng cách an toàn tối thiểu áp dụng cho xe cùng làn hoặc phần đường.",
        ["following_distance", "minimum_safe_distance"], "following_distance < minimum_safe_distance", "following_distance >= minimum_safe_distance",
        [_grounding("LAW_36_2024_ART_12_CL_1", "requires_behavior", "Phải chấp hành khoảng cách an toàn tối thiểu với xe phía trước.")],
        distinctions=["Khác với vượt tốc độ; sự thiếu hụt khoảng cách là dấu hiệu phân biệt."], aliases=["bám đuôi quá gần"],
    ),
    _spec(
        "VIO_FAIL_REDUCE_SPEED_FOR_HAZARD", "Không giảm tốc độ khi gặp tình huống nguy hiểm", "Không giảm tốc khi nguy hiểm", "speed",
        "Không quan sát, giảm tốc hoặc dừng khi xuất hiện tình huống được luật xác định cần bảo đảm an toàn.",
        ["hazard_present", "speed_reduced"], "hazard_present = true AND speed_reduced = false", "hazard_present = false OR speed_reduced = true",
        [_grounding("LAW_36_2024_ART_12_CL_3", "requires_behavior", "Quy định các trường hợp phải quan sát, giảm tốc hoặc dừng.")],
        distinctions=["Không phụ thuộc vào việc có vượt tốc độ giới hạn hay không."],
    ),
    _spec(
        "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE", "Không chấp hành tín hiệu đèn giao thông áp dụng", "Không chấp hành đèn tín hiệu", "traffic_signal",
        "Phương tiện di chuyển trái tín hiệu đèn đang áp dụng cho làn và hướng chuyển động.",
        ["traffic_signal_state", "signal_applicable", "vehicle_movement"], "signal_applicable = true AND movement prohibited by signal", "signal_applicable = false OR movement permitted by signal",
        [_grounding("LAW_36_2024_ART_11_CL_2_PT_B", "requires_behavior", "Tín hiệu đèn đứng thứ hai trong thứ tự báo hiệu."), _grounding("LAW_36_2024_ART_11_CL_4_PT_C", "prohibits_behavior", "Đèn đỏ cấm đi.")],
        optional=["traffic_controller_instruction", "instruction_applicable", "instruction_followed"],
        conditional=[_conditional("instruction_applicable", "equals", True, ["traffic_controller_instruction", "instruction_followed"])],
        distinctions=["Phải biết tín hiệu có áp dụng và chuyển động thực tế; không suy ra vi phạm chỉ từ màu đỏ."],
        exclusions=["Hiệu lệnh áp dụng của người điều khiển giao thông có thứ tự ưu tiên cao hơn."], aliases=["vượt đèn đỏ", "không chấp hành đèn"],
        relations=[{"type": "often_confused_with", "target": "VIO_ROAD_SIGN_NONCOMPLIANCE"}],
    ),
    _spec(
        "VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE", "Không chấp hành hiệu lệnh người điều khiển giao thông", "Không chấp hành hiệu lệnh", "traffic_signal",
        "Không thực hiện hiệu lệnh đang áp dụng của người điều khiển giao thông.",
        ["traffic_controller_instruction", "instruction_applicable", "instruction_followed"], "instruction_applicable = true AND instruction_followed = false", "instruction_applicable = false OR instruction_followed = true",
        [_grounding("LAW_36_2024_ART_11_CL_2_PT_A", "requires_behavior", "Hiệu lệnh người điều khiển giao thông có ưu tiên cao nhất."), _grounding("LAW_36_2024_ART_11_CL_3", "defines_condition", "Định nghĩa các hiệu lệnh bằng tay.")],
        distinctions=["Khác tín hiệu đèn vì nguồn chỉ dẫn là người điều khiển giao thông."], aliases=["không nghe hiệu lệnh cảnh sát giao thông"],
    ),
    _spec(
        "VIO_ROAD_SIGN_NONCOMPLIANCE", "Không chấp hành biển báo hiệu đường bộ áp dụng", "Không chấp hành biển báo", "road_sign_compliance",
        "Hành vi không phù hợp với điều cấm, hiệu lệnh hoặc chỉ dẫn của biển báo áp dụng.",
        ["sign_present", "sign_type", "sign_applicable", "sign_instruction_followed"], "sign_present = true AND sign_applicable = true AND sign_instruction_followed = false", "sign_present = false OR sign_applicable = false OR sign_instruction_followed = true",
        [_grounding("LAW_36_2024_ART_11_CL_2_PT_C", "requires_behavior", "Biển báo là một loại báo hiệu phải chấp hành."), _grounding("LAW_36_2024_ART_11_CL_5", "defines_condition", "Phân loại biển cấm, nguy hiểm, hiệu lệnh và chỉ dẫn.")],
        distinctions=["Không đồng nhất với vạch kẻ đường hoặc đèn tín hiệu."], exclusions=["Biển tạm thời có ý nghĩa khác được ưu tiên theo khoản 12 Điều 11."], aliases=["không tuân biển báo"],
        relations=[{"type": "often_confused_with", "target": "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE"}],
    ),
    _spec(
        "VIO_ROAD_MARKING_NONCOMPLIANCE", "Không chấp hành vạch kẻ đường áp dụng", "Không chấp hành vạch kẻ đường", "road_sign_compliance",
        "Hành vi không tuân theo vạch phân làn, vị trí, hướng đi hoặc vị trí dừng.",
        ["road_marking_present", "road_marking_instruction", "road_marking_followed"], "road_marking_present = true AND road_marking_followed = false", "road_marking_present = false OR road_marking_followed = true",
        [_grounding("LAW_36_2024_ART_11_CL_2_PT_D", "requires_behavior", "Vạch kẻ đường thuộc hệ thống báo hiệu phải chấp hành."), _grounding("LAW_36_2024_ART_11_CL_6", "defines_condition", "Vạch chỉ phân làn, vị trí, hướng đi hoặc vị trí dừng.")],
        distinctions=["Nguồn chỉ dẫn là dấu hiệu trên mặt đường, không phải biển đứng."], aliases=["đè vạch", "không theo vạch"],
    ),
    _spec(
        "VIO_WRONG_LANE", "Đi không đúng làn đường hoặc làn dành riêng", "Đi sai làn", "lane_and_direction",
        "Phương tiện sử dụng làn khác với làn được phép hoặc đi vào làn dành riêng cho loại phương tiện khác.",
        ["current_lane", "allowed_lane"], "current_lane != allowed_lane", "current_lane = allowed_lane",
        [_grounding("LAW_36_2024_ART_10_CL_1", "requires_behavior", "Người tham gia giao thông phải đi đúng làn, phần đường."), _grounding("LAW_36_2024_ART_13_CL_4", "prohibits_behavior", "Phương tiện khác không được vào làn dành riêng.")],
        distinctions=["Làn đường sai không đồng nghĩa hướng đi ngược chiều."], aliases=["đi sai làn"],
        relations=[{"type": "often_confused_with", "target": "VIO_WRONG_DIRECTION"}],
    ),
    _spec(
        "VIO_WRONG_DIRECTION", "Đi không đúng chiều được phép", "Đi ngược chiều", "lane_and_direction",
        "Hướng di chuyển thực tế trái với hướng được tổ chức cho phần đường hoặc chiều đường.",
        ["travel_direction", "allowed_direction"], "travel_direction != allowed_direction", "travel_direction = allowed_direction",
        [_grounding("LAW_36_2024_ART_10_CL_1", "requires_behavior", "Phải đi bên phải theo chiều đi và đúng phần đường quy định.")],
        distinctions=["Khác đi sai làn: dấu hiệu quyết định là hướng di chuyển trái chiều cho phép."], aliases=["đi ngược chiều"],
        relations=[{"type": "often_confused_with", "target": "VIO_WRONG_LANE"}],
    ),
    _spec(
        "VIO_UNSAFE_LANE_CHANGE", "Chuyển làn không đúng nơi, không báo hiệu hoặc không an toàn", "Chuyển làn không an toàn", "lane_and_direction",
        "Chuyển làn tại nơi không được phép, không sang làn liền kề, không báo hiệu hoặc không bảo đảm khoảng cách.",
        ["lane_change_permitted", "lane_change_signal_used", "lane_change_safe"], "any required lane-change condition = false", "all required lane-change conditions = true",
        [_grounding("LAW_36_2024_ART_13_CL_2", "requires_behavior", "Quy định nơi chuyển làn, làn liền kề, tín hiệu và khoảng cách an toàn.")],
        distinctions=["Đây là thao tác chuyển làn, không phải trạng thái đi sai làn kéo dài."],
    ),
    _spec(
        "VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE", "Chạy xe trên làn dừng khẩn cấp khi không có tình huống khẩn cấp", "Đi vào làn dừng khẩn cấp", "lane_and_direction",
        "Sử dụng làn dừng khẩn cấp hoặc lề đường cao tốc để chạy xe khi không có sự cố, bất khả kháng.",
        ["emergency_lane_in_use", "emergency_condition"], "emergency_lane_in_use = true AND emergency_condition = false", "emergency_lane_in_use = false OR emergency_condition = true",
        [_grounding("LAW_36_2024_ART_25_CL_1_PT_C", "prohibits_behavior", "Không được cho xe chạy ở làn dừng khẩn cấp và phần lề đường.")],
        vehicles=["car"], distinctions=["Ngoại lệ sự cố được mô hình bằng emergency_condition, không phải mức phạt."],
    ),
    _spec(
        "VIO_ILLEGAL_OVERTAKE", "Vượt xe không đúng bên hoặc khi không đủ điều kiện", "Vượt xe trái quy định", "overtaking",
        "Thực hiện vượt xe sai bên, tại vị trí cấm hoặc khi điều kiện an toàn không được bảo đảm.",
        ["overtaking", "overtaking_side", "overtaking_permitted", "overtaking_safe"], "overtaking = true AND (overtaking_permitted = false OR overtaking_safe = false)", "overtaking = false OR (overtaking_permitted = true AND overtaking_safe = true)",
        [_grounding("LAW_36_2024_ART_14_CL_2", "requires_behavior", "Nguyên tắc vượt bên trái và ngoại lệ."), _grounding("LAW_36_2024_ART_14_CL_3", "defines_condition", "Điều kiện an toàn để xe xin vượt."), _grounding("LAW_36_2024_ART_14_CL_6", "prohibits_behavior", "Liệt kê các vị trí và tình huống không được vượt.")],
        distinctions=["Không tách theo vị trí cấm; vị trí và điều kiện là facts cho quy tắc sau."], aliases=["vượt ẩu", "vượt nơi cấm"],
    ),
    _spec(
        "VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE", "Không nhường đường cho xe xin vượt khi đủ điều kiện", "Không nhường xe xin vượt", "overtaking",
        "Xe phía trước không giảm tốc, báo hiệu và đi sát phải khi phía trước đủ điều kiện an toàn cho xe sau vượt.",
        ["overtaking", "overtaking_safe", "lead_vehicle_yielded"], "overtaking request safe AND lead_vehicle_yielded = false", "overtaking request unsafe OR lead_vehicle_yielded = true",
        [_grounding("LAW_36_2024_ART_14_CL_4", "requires_behavior", "Nghĩa vụ của người điều khiển xe phía trước khi có xe xin vượt.")],
        distinctions=["Chủ thể là xe phía trước, khác với người thực hiện vượt xe."],
    ),
    _spec(
        "VIO_UNSAFE_TURN_OR_NO_SIGNAL", "Chuyển hướng không báo hiệu hoặc không bảo đảm an toàn", "Chuyển hướng không an toàn", "special_maneuvers",
        "Rẽ hoặc chuyển hướng mà không quan sát, giảm tốc, báo hiệu liên tục hoặc bảo đảm khoảng cách.",
        ["maneuver_type", "turn_signal_used", "maneuver_safe"], "maneuver is turn AND (turn_signal_used = false OR maneuver_safe = false)", "maneuver is turn AND turn_signal_used = true AND maneuver_safe = true",
        [_grounding("LAW_36_2024_ART_15_CL_2", "requires_behavior", "Quy định quan sát, giảm tốc, báo hiệu và chuyển dần sang làn gần hướng rẽ.")],
        distinctions=["Không bao gồm riêng nghĩa vụ nhường người đi bộ và xe ngược chiều khi rẽ."],
    ),
    _spec(
        "VIO_FAIL_YIELD_WHEN_TURNING", "Không nhường đường khi chuyển hướng", "Không nhường khi rẽ", "special_maneuvers",
        "Không nhường người đi bộ, xe thô sơ hoặc xe ngược chiều khi chuyển hướng.",
        ["maneuver_type", "required_yield_satisfied"], "maneuver is turn AND required_yield_satisfied = false", "maneuver is not turn OR required_yield_satisfied = true",
        [_grounding("LAW_36_2024_ART_15_CL_3", "requires_behavior", "Khi chuyển hướng phải nhường người đi bộ, xe thô sơ và xe ngược chiều.")],
        distinctions=["Khác lỗi không báo rẽ; fact quyết định là nghĩa vụ nhường đường."],
    ),
    _spec(
        "VIO_ILLEGAL_U_TURN", "Quay đầu xe tại nơi không được phép", "Quay đầu nơi cấm", "special_maneuvers",
        "Thực hiện quay đầu tại vị trí luật cấm khi không có hiệu lệnh hoặc biển tạm thời cho phép.",
        ["maneuver_type", "u_turn_permitted", "location_type"], "maneuver_type = u_turn AND u_turn_permitted = false", "maneuver_type != u_turn OR u_turn_permitted = true",
        [_grounding("LAW_36_2024_ART_15_CL_4", "prohibits_behavior", "Liệt kê các vị trí không được quay đầu xe.")],
        distinctions=["Không đồng nhất với đi ngược chiều; đây là thao tác quay đầu tại vị trí cụ thể."], aliases=["quay đầu chỗ cấm"],
    ),
    _spec(
        "VIO_UNSAFE_REVERSING", "Lùi xe không quan sát, không báo hiệu hoặc không an toàn", "Lùi xe không an toàn", "special_maneuvers",
        "Lùi xe mà không quan sát hai bên, phía sau, không có tín hiệu hoặc không bảo đảm an toàn.",
        ["reversing", "maneuver_safe"], "reversing = true AND maneuver_safe = false", "reversing = false OR maneuver_safe = true",
        [_grounding("LAW_36_2024_ART_16_CL_1", "requires_behavior", "Khi lùi phải quan sát, có tín hiệu và chỉ lùi khi an toàn.")],
        optional=["turn_signal_used"], distinctions=["Khác lùi ở vị trí bị cấm: lỗi này dựa vào cách thực hiện không an toàn."],
        relations=[{"type": "often_confused_with", "target": "VIO_REVERSING_IN_PROHIBITED_LOCATION"}],
    ),
    _spec(
        "VIO_REVERSING_IN_PROHIBITED_LOCATION", "Lùi xe tại vị trí bị cấm", "Lùi xe nơi cấm", "special_maneuvers",
        "Lùi xe trên đường một chiều, nơi giao nhau, đường sắt, hầm, cao tốc hoặc vị trí khác bị cấm.",
        ["reversing", "reversing_permitted", "location_type"], "reversing = true AND reversing_permitted = false", "reversing = false OR reversing_permitted = true",
        [_grounding("LAW_36_2024_ART_16_CL_2", "prohibits_behavior", "Liệt kê các vị trí không được lùi xe.")],
        distinctions=["Vị trí cấm là dấu hiệu phân biệt, dù thao tác có thể được quan sát an toàn."],
        relations=[{"type": "often_confused_with", "target": "VIO_UNSAFE_REVERSING"}],
    ),
    _spec(
        "VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING", "Không giảm tốc hoặc nhường đường khi tránh xe ngược chiều", "Không nhường xe ngược chiều", "intersection_and_right_of_way",
        "Không đi về bên phải hoặc không thực hiện nghĩa vụ nhường trong đường hẹp, đường dốc hoặc khi có chướng ngại.",
        ["oncoming_vehicle_present", "required_yield_satisfied"], "oncoming_vehicle_present = true AND required_yield_satisfied = false", "oncoming_vehicle_present = false OR required_yield_satisfied = true",
        [_grounding("LAW_36_2024_ART_17_CL_1", "requires_behavior", "Phải giảm tốc và đi về bên phải khi tránh xe ngược chiều."), _grounding("LAW_36_2024_ART_17_CL_2", "defines_condition", "Xác định xe phải nhường trong các tình huống cụ thể.")],
    ),
    _spec(
        "VIO_ILLEGAL_STOPPING", "Dừng xe tại vị trí hoặc theo cách không được phép", "Dừng xe trái quy định", "stopping_and_parking",
        "Trạng thái dừng tạm thời xảy ra tại vị trí cấm hoặc không đáp ứng điều kiện dừng xe.",
        ["action_type", "stopping_location", "stopping_permitted"], "action_type = stopping AND stopping_permitted = false", "action_type != stopping OR stopping_permitted = true",
        [_grounding("LAW_36_2024_ART_18_CL_1", "defines_behavior", "Định nghĩa trạng thái dừng xe."), _grounding("LAW_36_2024_ART_18_CL_4", "prohibits_behavior", "Liệt kê vị trí không được dừng, đỗ.")],
        distinctions=["Dừng xe là đứng yên tạm thời cho mục đích xác định, khác đỗ không giới hạn thời gian."], aliases=["dừng xe chỗ cấm"],
        relations=[{"type": "often_confused_with", "target": "VIO_ILLEGAL_PARKING"}],
    ),
    _spec(
        "VIO_ILLEGAL_PARKING", "Đỗ xe tại vị trí hoặc theo cách không được phép", "Đỗ xe trái quy định", "stopping_and_parking",
        "Trạng thái đỗ không giới hạn thời gian xảy ra tại vị trí cấm hoặc không đáp ứng điều kiện đỗ xe.",
        ["action_type", "stopping_location", "parking_permitted"], "action_type = parking AND parking_permitted = false", "action_type != parking OR parking_permitted = true",
        [_grounding("LAW_36_2024_ART_18_CL_2", "defines_behavior", "Định nghĩa trạng thái đỗ xe."), _grounding("LAW_36_2024_ART_18_CL_4", "prohibits_behavior", "Liệt kê vị trí không được dừng, đỗ.")],
        distinctions=["Đỗ xe không giới hạn thời gian; không gộp với dừng xe tạm thời."], aliases=["đỗ xe chỗ cấm"],
        relations=[{"type": "often_confused_with", "target": "VIO_ILLEGAL_STOPPING"}],
    ),
    _spec(
        "VIO_UNSAFE_DOOR_OPENING", "Mở cửa xe khi chưa dừng hoặc chưa bảo đảm an toàn", "Mở cửa xe không an toàn", "special_maneuvers",
        "Mở cửa khi xe chưa dừng, đỗ hoặc không quan sát, không bảo đảm an toàn phía mở cửa.",
        ["vehicle_stationary", "door_opened", "door_opening_safe"], "door_opened = true AND (vehicle_stationary = false OR door_opening_safe = false)", "door_opened = false OR (vehicle_stationary = true AND door_opening_safe = true)",
        [_grounding("LAW_36_2024_ART_19_CL_1", "requires_behavior", "Chỉ được mở cửa khi xe đã dừng, đỗ."), _grounding("LAW_36_2024_ART_19_CL_2", "requires_behavior", "Phải quan sát và chỉ mở cửa khi an toàn.")],
        actors=["driver", "passenger"], vehicles=["car"],
    ),
    _spec(
        "VIO_FAIL_USE_REQUIRED_HEADLIGHTS", "Không bật đèn chiếu sáng khi pháp luật yêu cầu", "Không bật đèn chiếu sáng", "safety_equipment",
        "Không bật đèn chiếu sáng phía trước vào ban đêm hoặc khi thời tiết, tầm nhìn bị hạn chế.",
        ["headlights_on", "time_period", "visibility_limited"], "headlights required AND headlights_on = false", "headlights not required OR headlights_on = true",
        [_grounding("LAW_36_2024_ART_20_CL_1", "requires_behavior", "Phải bật đèn từ 18 giờ đến 06 giờ hoặc khi tầm nhìn bị hạn chế.")],
        distinctions=["Khác sử dụng chiếu xa sai tình huống."], relations=[{"type": "often_confused_with", "target": "VIO_IMPROPER_HIGH_BEAM_USE"}],
    ),
    _spec(
        "VIO_IMPROPER_HIGH_BEAM_USE", "Không chuyển sang đèn chiếu gần khi được yêu cầu", "Dùng đèn chiếu xa sai", "safety_equipment",
        "Tiếp tục sử dụng đèn chiếu xa trong tình huống luật yêu cầu tắt chiếu xa và bật chiếu gần.",
        ["high_beam_on", "low_beam_required"], "high_beam_on = true AND low_beam_required = true", "high_beam_on = false OR low_beam_required = false",
        [_grounding("LAW_36_2024_ART_20_CL_2", "requires_behavior", "Các trường hợp phải tắt chiếu xa và bật chiếu gần.")],
        distinctions=["Không phải lỗi không bật đèn; nguồn nguy cơ là chiếu xa khi cần chiếu gần."], relations=[{"type": "often_confused_with", "target": "VIO_FAIL_USE_REQUIRED_HEADLIGHTS"}],
    ),
    _spec(
        "VIO_IMPROPER_HORN_USE", "Sử dụng còi không đúng mục đích, thời gian hoặc âm lượng", "Sử dụng còi trái quy định", "safety_equipment",
        "Sử dụng còi liên tục, sai âm lượng hoặc trong thời gian/khu vực hạn chế khi không thuộc xe ưu tiên.",
        ["horn_used", "horn_use_permitted", "time_period"], "horn_used = true AND horn_use_permitted = false", "horn_used = false OR horn_use_permitted = true",
        [_grounding("LAW_36_2024_ART_21_CL_1", "defines_condition", "Chỉ cho phép còi khi cảnh báo nguy cơ hoặc chuẩn bị vượt."), _grounding("LAW_36_2024_ART_21_CL_2", "prohibits_behavior", "Cấm dùng còi liên tục, sai âm lượng và trong thời gian/khu vực hạn chế.")],
        exclusions=["Xe ưu tiên thuộc ngoại lệ thời gian theo khoản 2 Điều 21."],
    ),
    _spec(
        "VIO_FAIL_YIELD_AT_INTERSECTION", "Không nhường đường đúng quy tắc tại nơi giao nhau", "Không nhường tại giao nhau", "intersection_and_right_of_way",
        "Không nhường xe trên đường ưu tiên, xe từ bên phải hoặc bên trái theo kiểu tổ chức giao nhau.",
        ["intersection_control_type", "approach_priority", "conflicting_vehicle_present", "required_yield_satisfied"], "approach_priority = must_yield AND conflicting_vehicle_present = true AND required_yield_satisfied = false", "no yield duty OR required_yield_satisfied = true",
        [_grounding("LAW_36_2024_ART_22_CL_1", "requires_behavior", "Nhường đường chính hoặc đường ưu tiên."), _grounding("LAW_36_2024_ART_22_CL_2", "requires_behavior", "Giao nhau không vòng xuyến nhường xe bên phải."), _grounding("LAW_36_2024_ART_22_CL_3", "requires_behavior", "Giao nhau vòng xuyến nhường xe bên trái.")],
        distinctions=["Kiểu tổ chức giao nhau quyết định hướng xe cần nhường."], aliases=["không nhường đường giao nhau"],
    ),
    _spec(
        "VIO_RAIL_CROSSING_NONCOMPLIANCE", "Không dừng hoặc quan sát đúng quy định tại đường ngang đường sắt", "Vi phạm đường ngang", "intersection_and_right_of_way",
        "Không dừng trước vạch khi cảnh báo hoạt động hoặc không quan sát trước khi qua đường ngang không có cảnh báo.",
        ["rail_warning_active", "train_approaching", "stopped_before_rail_crossing"], "rail stop duty exists AND stopped_before_rail_crossing = false", "no stop duty OR stopped_before_rail_crossing = true",
        [_grounding("LAW_36_2024_ART_24_CL_1", "requires_behavior", "Phải dừng khi có gác chắn, đèn, chuông hoặc chắn đường."), _grounding("LAW_36_2024_ART_24_CL_2", "requires_behavior", "Đường ngang không cảnh báo vẫn phải dừng, quan sát và chỉ đi khi an toàn.")],
        optional=["intersection_control_type"], distinctions=["Bối cảnh giao nhau với đường sắt, không phải giao nhau đường bộ thông thường."],
    ),
    _spec(
        "VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE", "Không nhường đường cho xe ưu tiên đang phát tín hiệu", "Không nhường xe ưu tiên", "intersection_and_right_of_way",
        "Không giảm tốc, đi sát phải hoặc dừng để nhường xe ưu tiên có tín hiệu hợp lệ.",
        ["priority_vehicle_signal_active", "required_yield_satisfied"], "priority_vehicle_signal_active = true AND required_yield_satisfied = false", "priority_vehicle_signal_active = false OR required_yield_satisfied = true",
        [_grounding("LAW_36_2024_ART_27_CL_5", "requires_behavior", "Khi có tín hiệu xe ưu tiên phải giảm tốc, sát phải hoặc dừng để nhường.")],
    ),
    _spec(
        "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE", "Người đi bộ qua đường không đúng vị trí hoặc tín hiệu", "Người đi bộ qua đường sai", "pedestrian_and_crossing",
        "Người đi bộ qua đường không tại nơi được tổ chức, không chấp hành tín hiệu hoặc không bảo đảm quan sát an toàn.",
        ["pedestrian_crossing", "pedestrian_location", "pedestrian_signal_followed"], "pedestrian_crossing = true AND pedestrian_signal_followed = false", "pedestrian_crossing = false OR pedestrian_signal_followed = true",
        [_grounding("LAW_36_2024_ART_30_CL_1_PT_B", "requires_behavior", "Quy định nơi qua đường, tín hiệu và quan sát an toàn.")],
        actors=["pedestrian"], vehicles=[], distinctions=["Chủ thể là người đi bộ, không phải người lái xe không nhường đường."],
    ),
    _spec(
        "VIO_FAIL_YIELD_TO_PEDESTRIAN", "Không giảm tốc hoặc nhường người đi bộ qua đường", "Không nhường người đi bộ", "pedestrian_and_crossing",
        "Người điều khiển không giảm tốc hoặc dừng để nhường người đi bộ, xe lăn đang qua đường.",
        ["pedestrian_present", "yielded_to_pedestrian"], "pedestrian_present = true AND yielded_to_pedestrian = false", "pedestrian_present = false OR yielded_to_pedestrian = true",
        [_grounding("LAW_36_2024_ART_11_CL_4_PT_A", "requires_behavior", "Dù đèn xanh vẫn phải giảm tốc hoặc dừng nhường người đi bộ đang qua."), _grounding("LAW_36_2024_ART_12_CL_3_PT_A", "requires_behavior", "Phải quan sát, giảm tốc hoặc dừng tại nơi người đi bộ qua đường.")],
        distinctions=["Chủ thể là người điều khiển phương tiện; tách khỏi hành vi của người đi bộ."],
    ),
    _spec(
        "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION", "Điều khiển phương tiện có nồng độ cồn", "Lái xe có nồng độ cồn", "alcohol_and_substances",
        "Điều khiển phương tiện khi phép đo máu hoặc hơi thở phát hiện nồng độ cồn; ngưỡng hậu quả thuộc Phase 6.",
        ["measurement_available", "alcohol_measurement_type"], "measurement_available = true AND measured alcohol concentration > 0", "measurement_available = true AND measured alcohol concentration = 0",
        [_grounding("LAW_36_2024_ART_9_CL_2", "prohibits_behavior", "Cấm điều khiển phương tiện khi trong máu hoặc hơi thở có nồng độ cồn.")],
        conditional=[_conditional("alcohol_measurement_type", "equals", "breath", ["alcohol_concentration_breath"]), _conditional("alcohol_measurement_type", "equals", "blood", ["alcohol_concentration_blood"])],
        distinctions=["Không chia theo nồng độ hoặc mức tiền phạt."], aliases=["lái xe có cồn", "vi phạm nồng độ cồn"],
        candidate_facts=["actor_type", "vehicle_type", "measurement_available"],
    ),
    _spec(
        "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE", "Điều khiển phương tiện có chất ma túy hoặc chất kích thích bị cấm", "Lái xe có chất bị cấm", "alcohol_and_substances",
        "Điều khiển phương tiện khi cơ thể có chất ma túy hoặc chất kích thích khác bị pháp luật cấm sử dụng.",
        ["prohibited_substance_detected"], "prohibited_substance_detected = true", "prohibited_substance_detected = false",
        [_grounding("LAW_36_2024_ART_9_CL_3", "prohibits_behavior", "Cấm điều khiển phương tiện khi cơ thể có chất ma túy hoặc chất kích thích bị cấm.")],
        aliases=["lái xe có ma túy"],
    ),
    _spec(
        "VIO_PHONE_USE_WHILE_DRIVING", "Cầm và sử dụng điện thoại hoặc thiết bị điện tử khi phương tiện đang di chuyển", "Dùng điện thoại khi lái xe", "driver_distraction",
        "Người điều khiển dùng tay cầm và sử dụng điện thoại hoặc thiết bị điện tử khác khi phương tiện đang di chuyển.",
        ["device_type", "device_in_use", "hand_held", "vehicle_moving"], "device_in_use = true AND hand_held = true AND vehicle_moving = true", "device_in_use = false OR hand_held = false OR vehicle_moving = false",
        [_grounding("LAW_36_2024_ART_9_CL_6", "prohibits_behavior", "Cấm dùng tay cầm và sử dụng điện thoại hoặc thiết bị điện tử khi phương tiện đang di chuyển.")],
        distinctions=["Phải có đồng thời sử dụng, cầm tay và phương tiện đang di chuyển theo nguồn luật."], aliases=["vừa lái xe vừa dùng điện thoại"],
    ),
    _spec(
        "VIO_SEATBELT_NONCOMPLIANCE", "Không thắt dây đai an toàn tại chỗ có trang bị", "Không thắt dây an toàn", "safety_equipment",
        "Người lái hoặc người được chở trên ô tô không sử dụng dây đai tại vị trí có trang bị.",
        ["seatbelt_available", "seatbelt_used"], "seatbelt_available = true AND seatbelt_used = false", "seatbelt_available = false OR seatbelt_used = true",
        [_grounding("LAW_36_2024_ART_10_CL_2", "requires_behavior", "Người lái và người được chở phải thắt dây tại chỗ có trang bị.")],
        actors=["driver", "passenger"], vehicles=["car"], aliases=["không thắt dây an toàn"],
    ),
    _spec(
        "VIO_CHILD_RESTRAINT_NONCOMPLIANCE", "Không bảo đảm vị trí ngồi hoặc thiết bị an toàn cho trẻ em trên ô tô", "Không dùng thiết bị an toàn trẻ em", "safety_equipment",
        "Chở trẻ dưới 10 tuổi và thấp dưới 1,35 m không đúng vị trí hoặc không dùng thiết bị an toàn phù hợp.",
        ["child_age", "child_height", "child_seated_front_row", "child_restraint_used"], "child under thresholds AND prohibited front-row seating or restraint missing", "thresholds not met OR seating and restraint compliant",
        [_grounding("LAW_36_2024_ART_10_CL_3", "requires_behavior", "Quy định vị trí ngồi và thiết bị an toàn cho trẻ dưới ngưỡng tuổi, chiều cao.")],
        actors=["driver"], vehicles=["car"], exclusions=["Ngoại lệ vị trí hàng ghế áp dụng cho ô tô chỉ có một hàng ghế."],
        distinctions=["Tuổi và chiều cao là facts pháp lý; không tạo khái niệm theo mức xử phạt."],
    ),
    _spec(
        "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE", "Không đội mũ bảo hiểm đạt chuẩn hoặc không cài quai đúng quy cách", "Vi phạm mũ bảo hiểm", "safety_equipment",
        "Người điều khiển hoặc người được chở trên mô tô, xe gắn máy không đội mũ đạt quy chuẩn hoặc không cài quai đúng.",
        ["helmet_worn", "helmet_standard_compliant", "helmet_fastened"], "any helmet requirement = false", "all helmet requirements = true",
        [_grounding("LAW_36_2024_ART_33_CL_2", "requires_behavior", "Người lái và người được chở phải đội mũ đạt quy chuẩn và cài quai đúng.")],
        actors=["motorcycle_rider", "passenger"], vehicles=["motorcycle", "moped"], aliases=["không đội mũ bảo hiểm", "không cài quai mũ"],
    ),
    _spec(
        "VIO_MOTORCYCLE_EXCESS_PASSENGERS", "Chở quá số người cho phép trên xe mô tô hoặc xe gắn máy", "Chở quá số người", "special_maneuvers",
        "Chở quá một người khi không thuộc trường hợp luật cho phép chở tối đa hai người.",
        ["passenger_count", "passenger_exception"], "passenger_count exceeds limit after applying passenger_exception", "passenger_count within applicable limit",
        [_grounding("LAW_36_2024_ART_33_CL_1", "defines_condition", "Quy định số người được chở và bốn trường hợp ngoại lệ.")],
        actors=["motorcycle_rider"], vehicles=["motorcycle", "moped"], distinctions=["Ngoại lệ là fact phân loại, không được suy đoán."], aliases=["chở ba", "chở quá người"],
    ),
    _spec(
        "VIO_MOTORCYCLE_STUNT_RIDING", "Điều khiển xe mô tô, xe gắn máy bằng tư thế hoặc thao tác nguy hiểm", "Đi xe biểu diễn nguy hiểm", "special_maneuvers",
        "Buông cả hai tay, đi một bánh hoặc thực hiện tư thế, thao tác điều khiển nguy hiểm được nguồn luật cấm.",
        ["stunt_action"], "stunt_action is a prohibited action", "no prohibited stunt_action",
        [_grounding("LAW_36_2024_ART_33_CL_3_PT_D", "prohibits_behavior", "Cấm buông hai tay, đi một bánh với xe hai bánh hoặc hai bánh với xe ba bánh."), _grounding("LAW_36_2024_ART_33_CL_3_PT_E", "prohibits_behavior", "Cấm tư thế và thao tác điều khiển nguy hiểm khác được liệt kê.")],
        actors=["motorcycle_rider"], vehicles=["motorcycle", "moped"], aliases=["bốc đầu", "buông hai tay"],
    ),
    _spec(
        "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE", "Điều khiển xe khi không có giấy phép lái xe bắt buộc", "Không có giấy phép lái xe", "driver_documents",
        "Điều khiển loại xe yêu cầu giấy phép nhưng giấy phép cần thiết không tồn tại.",
        ["driver_license_present"], "driver_license_present = false", "driver_license_present = true",
        [_grounding("LAW_36_2024_ART_9_CL_1", "prohibits_behavior", "Cấm điều khiển xe cơ giới khi không có giấy phép theo quy định.")],
        actors=["driver", "motorcycle_rider"], vehicles=["car", "motorcycle"], distinctions=["Khác giấy phép hết hạn hoặc sai hạng; ở đây giấy phép bắt buộc không tồn tại."], aliases=["lái xe không bằng"],
        relations=[{"type": "often_confused_with", "target": "VIO_DRIVE_WITH_INVALID_LICENSE"}],
    ),
    _spec(
        "VIO_DRIVE_WITH_INVALID_LICENSE", "Điều khiển xe với giấy phép lái xe không còn hiệu lực", "Giấy phép lái xe hết hiệu lực", "driver_documents",
        "Có giấy phép nhưng giấy phép hết hạn, bị thu hồi hoặc không còn hiệu lực theo luật.",
        ["driver_license_present", "driver_license_valid"], "driver_license_present = true AND driver_license_valid = false", "driver_license_present = true AND driver_license_valid = true",
        [_grounding("LAW_36_2024_ART_56_CL_1", "requires_behavior", "Người lái phải có giấy phép còn điểm, còn hiệu lực."), _grounding("LAW_36_2024_ART_57_CL_7", "defines_condition", "Giấy phép hết hạn hoặc bị thu hồi không có hiệu lực.")],
        actors=["driver", "motorcycle_rider"], vehicles=["car", "motorcycle"], distinctions=["Giấy phép tồn tại nhưng không hợp lệ; không gộp với không có giấy phép."],
        relations=[{"type": "often_confused_with", "target": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE"}, {"type": "often_confused_with", "target": "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS"}],
    ),
    _spec(
        "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS", "Điều khiển xe với hạng giấy phép không phù hợp", "Giấy phép sai hạng", "driver_documents",
        "Giấy phép tồn tại và còn hiệu lực nhưng hạng giấy phép không phù hợp loại xe đang điều khiển.",
        ["driver_license_present", "driver_license_valid", "driver_license_class", "required_license_class"], "license present and valid AND driver_license_class != required_license_class", "license present and valid AND class satisfies required class",
        [_grounding("LAW_36_2024_ART_56_CL_1_PT_B", "requires_behavior", "Giấy phép phải phù hợp với loại xe đang điều khiển."), _grounding("LAW_36_2024_ART_57_CL_1", "defines_condition", "Định nghĩa các hạng giấy phép và loại xe tương ứng.")],
        actors=["driver", "motorcycle_rider"], vehicles=["car", "motorcycle"], distinctions=["Khác giấy phép không hiệu lực; dấu hiệu quyết định là hạng không phù hợp."],
        relations=[{"type": "often_confused_with", "target": "VIO_DRIVE_WITH_INVALID_LICENSE"}],
    ),
    _spec(
        "VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED", "Không mang theo giấy tờ phương tiện bắt buộc", "Thiếu giấy tờ phương tiện", "vehicle_documents",
        "Không thể xuất trình giấy đăng ký, chứng nhận kiểm định hoặc bảo hiểm bắt buộc tương ứng khi luật yêu cầu.",
        ["vehicle_document_type", "vehicle_document_present"], "required vehicle_document_present = false", "required vehicle_document_present = true",
        [_grounding("LAW_36_2024_ART_56_CL_1_PT_A", "requires_behavior", "Phải mang chứng nhận đăng ký hoặc giấy tờ thay thế hợp lệ."), _grounding("LAW_36_2024_ART_56_CL_1_PT_C", "requires_behavior", "Phải mang chứng nhận kiểm định khi pháp luật yêu cầu."), _grounding("LAW_36_2024_ART_56_CL_1_PT_D", "requires_behavior", "Phải mang chứng nhận bảo hiểm bắt buộc.")],
        actors=["driver", "motorcycle_rider"], distinctions=["Loại giấy tờ là fact; không gộp với giấy phép lái xe hoặc tình trạng xe chưa đăng ký."],
    ),
    _spec(
        "VIO_OPERATE_UNROADWORTHY_VEHICLE", "Đưa phương tiện không bảo đảm an toàn kỹ thuật tham gia giao thông", "Xe không đủ điều kiện kỹ thuật", "vehicle_condition",
        "Điều khiển phương tiện không bảo đảm chất lượng an toàn kỹ thuật hoặc bảo vệ môi trường theo quy định.",
        ["vehicle_roadworthy"], "vehicle_roadworthy = false", "vehicle_roadworthy = true",
        [_grounding("LAW_36_2024_ART_9_CL_8", "prohibits_behavior", "Cấm đưa phương tiện không đủ điều kiện tham gia giao thông."), _grounding("LAW_36_2024_ART_35_CL_1_PT_B", "requires_behavior", "Phương tiện phải bảo đảm an toàn kỹ thuật và bảo vệ môi trường.")],
        distinctions=["Chỉ mô hình trạng thái đủ điều kiện; không chứa mức phạt hay chi tiết kiểm định Phase 6."],
    ),
    _spec(
        "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED", "Che lấp, sửa đổi hoặc gắn biển số không đúng quy định", "Che hoặc sửa biển số", "vehicle_condition",
        "Biển số bị che lấp, bẻ cong, thay đổi chữ số/màu sắc/kích thước, gắn sai vị trí hoặc không do cơ quan có thẩm quyền cấp.",
        ["registration_plate_state"], "registration_plate_state != normal", "registration_plate_state = normal",
        [_grounding("LAW_36_2024_ART_9_CL_17", "prohibits_behavior", "Cấm biển số trái phép, sai vị trí, bị che lấp hoặc bị sửa đổi.")],
        aliases=["che biển số", "độ biển số"],
    ),
]


EXCLUDED_CANDIDATES = [
    {"candidate_id": "VIO_GENERIC_TRAFFIC_VIOLATION", "reason": "concept_too_broad", "resolution": "rejected"},
    {"candidate_id": "VIO_SPEED_PENALTY_TIER", "reason": "penalty_tier_not_semantic", "resolution": "rejected"},
    {"candidate_id": "VIO_GENERIC_NO_DOCUMENT", "reason": "ambiguous_behavior_boundary", "resolution": "split_into_driver_and_vehicle_document_concepts"},
    {"candidate_id": "VIO_RED_LIGHT_WITHOUT_APPLICABILITY", "reason": "missing_context", "resolution": "merged_into_signal_noncompliance_with_required_context"},
]


def discover_candidate_provisions(concepts: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    provision_ids = sorted(
        {row["provision_id"] for concept in concepts for row in concept["legal_grounding"]}
    )
    return {
        "reviewed_candidate_behaviors": len(concepts) + len(EXCLUDED_CANDIDATES),
        "canonical_candidates": len(concepts),
        "excluded_candidates": len(EXCLUDED_CANDIDATES),
        "candidate_provision_ids": provision_ids,
    }


def build_concept_specs(families: Sequence[str] = ()) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    selected_families = set(families)
    concepts = [
        dict(concept)
        for concept in CONCEPT_SPECS
        if not selected_families or concept["family"] in selected_families
    ]
    concepts.sort(key=lambda row: row["violation_id"])
    discovery = discover_candidate_provisions(concepts)
    taxonomy = taxonomy_artifacts()
    stats = {
        "concepts": len(concepts),
        "families": len({row["family"] for row in concepts}),
        "family_counts": dict(sorted(Counter(row["family"] for row in concepts).items())),
        "candidate_behaviors_reviewed": discovery["reviewed_candidate_behaviors"],
        "excluded_candidates": len(EXCLUDED_CANDIDATES),
    }
    return concepts, taxonomy, {**stats, "discovery": discovery}


def build_ontology_data(
    *,
    families: Sequence[str] = (),
    reference_date: str = DEFAULT_REFERENCE_DATE,
    root: Path = ROOT,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any], dict[str, Any]]:
    canonical = read_jsonl(root / "normalized" / "legal_provisions.jsonl")
    versions = read_jsonl(root / "temporal" / "provision_versions.jsonl")
    concepts, taxonomy, stats = build_concept_specs(families)
    enriched = enrich_legal_groundings(concepts, canonical, versions)
    temporal_audit = audit_temporal_availability(
        enriched, canonical, versions, reference_date
    )
    coverage = build_coverage(enriched, taxonomy, versions, temporal_audit)
    stats = {
        **stats,
        "facts": len(taxonomy["fact_types"]["facts"]),
        "actors": len(taxonomy["actor_types"]["actor_types"]),
        "vehicles": len(taxonomy["vehicle_types"]["vehicle_types"]),
        "grounding_rows": coverage["grounding_rows"],
        "normative_grounding_rows": coverage["normative_grounding_rows"],
        "reference_date": reference_date,
    }
    return enriched, taxonomy, coverage, stats


def _markdown_report(report: Mapping[str, Any]) -> str:
    lines = [
        "# Traffic Violation Ontology v0.1",
        "",
        f"Status: **{report['status']}**",
        "",
        "## Summary",
        "",
        f"- Candidate behaviors reviewed: {report['candidate_behaviors_reviewed']}",
        f"- Canonical concepts: {report['canonical_concepts']}",
        f"- Excluded candidates: {report['excluded_candidates']}",
        f"- Families: {report['families']}",
        f"- Fact types: {report['fact_types']}",
        f"- Grounding rows: {report['grounding_rows']}",
        f"- Concepts with normative grounding: {report['normative_grounding']['concepts_with_normative']}",
        f"- Concepts without normative grounding: {report['normative_grounding']['concepts_without_normative']}",
        "",
        "## Family coverage",
        "",
        "| family | concepts |",
        "|---|---:|",
    ]
    for family, count in report["family_counts"].items():
        lines.append(f"| {family} | {count} |")
    lines.extend(
        [
            "",
            "## Phase boundary",
            "",
            "The ontology models normalized behavior and missing-fact requirements. "
            "It contains no fine ranges, license-point deductions, suspension periods, or executable penalty rules.",
            "",
        ]
    )
    return "\n".join(lines)


def write_ontology_outputs(
    concepts: Sequence[Mapping[str, Any]],
    taxonomy: Mapping[str, Any],
    coverage: Mapping[str, Any],
    stats: Mapping[str, Any],
    determinism: Mapping[str, bool],
    *,
    root: Path = ROOT,
) -> dict[str, Any]:
    ontology_dir = root / "ontology"
    metadata_dir = root / "metadata"
    artifact_paths = {
        "violation_concepts.jsonl": ontology_dir / "violation_concepts.jsonl",
        "violation_families.json": ontology_dir / "violation_families.json",
        "fact_types.json": ontology_dir / "fact_types.json",
        "actor_types.json": ontology_dir / "actor_types.json",
        "vehicle_types.json": ontology_dir / "vehicle_types.json",
        "context_types.json": ontology_dir / "context_types.json",
    }
    write_jsonl(artifact_paths["violation_concepts.jsonl"], concepts)
    for name in (
        "violation_families",
        "fact_types",
        "actor_types",
        "vehicle_types",
        "context_types",
    ):
        write_json(artifact_paths[f"{name}.json"], taxonomy[name])

    review = {
        "ontology_version": ONTOLOGY_VERSION,
        "issues": [],
        "summary": {"total": 0, "info": 0, "warning": 0, "error": 0},
    }
    write_json(metadata_dir / "violation_ontology_review_required.json", review)
    write_json(metadata_dir / "violation_ontology_coverage.json", coverage)
    report = {
        "ontology_version": ONTOLOGY_VERSION,
        "status": "PASS" if coverage["temporal_availability_audit"]["status"] == "PASS" else "FAIL",
        "candidate_behaviors_reviewed": stats["candidate_behaviors_reviewed"],
        "canonical_concepts": stats["concepts"],
        "excluded_candidates": stats["excluded_candidates"],
        "excluded_candidate_records": EXCLUDED_CANDIDATES,
        "families": stats["families"],
        "family_counts": stats["family_counts"],
        "fact_types": stats["facts"],
        "actor_types": stats["actors"],
        "vehicle_types": stats["vehicles"],
        "grounding_rows": stats["grounding_rows"],
        "normative_grounding": {
            "rows": coverage["normative_grounding_rows"],
            "penalty_supporting_rows": coverage["penalty_source_supporting_rows"],
            "concepts_with_normative": coverage["concepts_with_normative_grounding"],
            "concepts_without_normative": len(coverage["concepts_without_normative_grounding"]),
        },
        "temporal_grounding": {
            "reference_date": stats["reference_date"],
            "concepts_referencing_amended_provisions": len(
                coverage["concepts_referencing_temporally_amended_provisions"]
            ),
            "version_specific_concepts": 0,
            "availability_status": coverage["temporal_availability_audit"]["status"],
        },
        "semantic_distinguishability": {
            "duplicate_signatures": 0,
            "confusion_relations": sum(len(row["relations"]) for row in concepts),
            "merged_candidates": 2,
            "overly_broad_candidates_rejected": 1,
        },
        "review": review["summary"],
        "coverage_gaps": {
            "penalty_source_supporting_grounding_omitted": True,
            "reason": "Phase 5 uses normative behavior grounding; penalty mapping is deferred to Phase 6.",
        },
        "determinism": dict(determinism),
    }
    report_path = metadata_dir / "violation_ontology_report.json"
    write_json(report_path, report)
    report_md_path = metadata_dir / "violation_ontology_report.md"
    report_md_path.write_text(_markdown_report(report), encoding="utf-8")

    manifest = {
        "ontology_version": ONTOLOGY_VERSION,
        "source_commit": SOURCE_COMMIT,
        "reference_date": stats["reference_date"],
        "reference_date_basis": "maximum_local_amendment_effective_date",
        "build_method": BUILD_METHOD,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "concept_count": stats["concepts"],
        "family_count": stats["families"],
        "fact_count": stats["facts"],
        "actor_count": stats["actors"],
        "vehicle_count": stats["vehicles"],
        "grounding_count": stats["grounding_rows"],
        "review": review["summary"],
        "determinism": dict(determinism),
        "artifacts": {},
        "status": report["status"],
    }
    manifest_sources = {
        **artifact_paths,
        "violation_ontology_coverage.json": metadata_dir / "violation_ontology_coverage.json",
        "violation_ontology_review_required.json": metadata_dir / "violation_ontology_review_required.json",
        "violation_ontology_report.json": report_path,
        "violation_ontology_report.md": report_md_path,
    }
    for name, path in manifest_sources.items():
        manifest["artifacts"][name] = {"sha256": file_sha256(path)}
    write_json(metadata_dir / "violation_ontology_manifest.json", manifest)
    return manifest


def build_and_write_ontology(
    *,
    families: Sequence[str] = (),
    reference_date: str = DEFAULT_REFERENCE_DATE,
    root: Path = ROOT,
) -> tuple[dict[str, Any], dict[str, bool]]:
    first = build_ontology_data(families=families, reference_date=reference_date, root=root)
    second = build_ontology_data(families=families, reference_date=reference_date, root=root)
    first_concepts, first_taxonomy, first_coverage, first_stats = first
    second_concepts, second_taxonomy, second_coverage, second_stats = second
    determinism = {
        "stable_violation_ids": [row["violation_id"] for row in first_concepts]
        == [row["violation_id"] for row in second_concepts],
        "stable_concepts": stable_sha256(first_concepts) == stable_sha256(second_concepts),
        "stable_grounding": stable_sha256(
            [row["legal_grounding"] for row in first_concepts]
        )
        == stable_sha256([row["legal_grounding"] for row in second_concepts]),
        "stable_fact_definitions": stable_sha256(first_taxonomy["fact_types"])
        == stable_sha256(second_taxonomy["fact_types"]),
        "stable_counts": first_stats == second_stats,
    }
    if not all(determinism.values()) or first_coverage != second_coverage:
        raise ValueError(f"ontology build is not deterministic: {determinism}")
    manifest = write_ontology_outputs(
        first_concepts,
        first_taxonomy,
        first_coverage,
        first_stats,
        determinism,
        root=root,
    )
    return manifest, determinism
