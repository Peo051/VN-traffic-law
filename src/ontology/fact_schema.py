#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Controlled actors, vehicles, contexts, families, and normalized fact types."""

from __future__ import annotations

from typing import Any

from src.ontology.models import ONTOLOGY_VERSION


VIOLATION_FAMILIES = [
    {"family_id": "alcohol_and_substances", "name_vi": "Nồng độ cồn và chất bị cấm", "description_vi": "Hành vi điều khiển phương tiện có nồng độ cồn hoặc chất bị cấm trong cơ thể."},
    {"family_id": "driver_distraction", "name_vi": "Mất tập trung khi lái xe", "description_vi": "Hành vi sử dụng thiết bị làm phân tán sự chú ý khi phương tiện đang di chuyển."},
    {"family_id": "driver_documents", "name_vi": "Giấy tờ người lái", "description_vi": "Điều kiện về sự tồn tại, hiệu lực và hạng phù hợp của giấy phép lái xe."},
    {"family_id": "intersection_and_right_of_way", "name_vi": "Giao nhau và quyền ưu tiên", "description_vi": "Nghĩa vụ nhường đường tại nơi giao nhau, đường sắt, khi tránh nhau và đối với xe ưu tiên."},
    {"family_id": "lane_and_direction", "name_vi": "Làn đường và hướng đi", "description_vi": "Hành vi sử dụng làn, phần đường, hướng đi và làn dừng khẩn cấp."},
    {"family_id": "overtaking", "name_vi": "Vượt xe", "description_vi": "Điều kiện vượt xe và nghĩa vụ của xe được xin vượt."},
    {"family_id": "pedestrian_and_crossing", "name_vi": "Người đi bộ và qua đường", "description_vi": "Nghĩa vụ của người đi bộ và người điều khiển phương tiện tại nơi qua đường."},
    {"family_id": "road_sign_compliance", "name_vi": "Biển báo và vạch kẻ đường", "description_vi": "Nghĩa vụ chấp hành biển báo, vạch kẻ đường và chỉ dẫn trên mặt đường."},
    {"family_id": "safety_equipment", "name_vi": "Thiết bị an toàn", "description_vi": "Sử dụng đèn, còi, dây đai, thiết bị trẻ em và mũ bảo hiểm."},
    {"family_id": "special_maneuvers", "name_vi": "Thao tác và tình huống đặc biệt", "description_vi": "Chuyển hướng, quay đầu, lùi xe, mở cửa và hành vi đặc thù của xe mô tô."},
    {"family_id": "speed", "name_vi": "Tốc độ và khoảng cách", "description_vi": "Tốc độ giới hạn, khoảng cách an toàn và giảm tốc trước nguy cơ."},
    {"family_id": "stopping_and_parking", "name_vi": "Dừng và đỗ xe", "description_vi": "Phân biệt hành vi dừng xe và đỗ xe tại vị trí bị hạn chế."},
    {"family_id": "traffic_signal", "name_vi": "Tín hiệu giao thông", "description_vi": "Tín hiệu đèn và hiệu lệnh của người điều khiển giao thông."},
    {"family_id": "vehicle_condition", "name_vi": "Điều kiện phương tiện", "description_vi": "An toàn kỹ thuật và tình trạng biển số của phương tiện."},
    {"family_id": "vehicle_documents", "name_vi": "Giấy tờ phương tiện", "description_vi": "Nghĩa vụ mang theo giấy tờ đăng ký, kiểm định và bảo hiểm bắt buộc."},
]


ACTOR_TYPES = [
    {"actor_id": "road_user", "name_vi": "Người tham gia giao thông", "parent": None, "abstract": True},
    {"actor_id": "driver", "name_vi": "Người lái xe", "parent": "road_user", "abstract": False},
    {"actor_id": "motorcycle_rider", "name_vi": "Người điều khiển xe mô tô, xe gắn máy", "parent": "driver", "abstract": False},
    {"actor_id": "passenger", "name_vi": "Người được chở", "parent": "road_user", "abstract": False},
    {"actor_id": "pedestrian", "name_vi": "Người đi bộ", "parent": "road_user", "abstract": False},
]


VEHICLE_TYPES = [
    {"vehicle_id": "vehicle", "name_vi": "Phương tiện", "parent": None, "abstract": True},
    {"vehicle_id": "motor_vehicle", "name_vi": "Xe cơ giới", "parent": "vehicle", "abstract": True},
    {"vehicle_id": "car", "name_vi": "Xe ô tô", "parent": "motor_vehicle", "abstract": False},
    {"vehicle_id": "motorcycle", "name_vi": "Xe mô tô", "parent": "motor_vehicle", "abstract": False},
    {"vehicle_id": "moped", "name_vi": "Xe gắn máy", "parent": "motor_vehicle", "abstract": False},
]


CONTEXT_ENUMS = {
    "action_type": ["stopping", "parking"],
    "alcohol_measurement_type": ["breath", "blood"],
    "approach_priority": ["has_priority", "must_yield", "undetermined"],
    "device_type": ["phone", "electronic_device", "other"],
    "driver_license_class": ["A1", "A", "B1", "B", "C1", "C", "D1", "D2", "D", "other"],
    "evidence_source": ["user_reported", "visual_observation", "document", "sensor", "derived", "unknown"],
    "fact_confidence": ["confirmed", "probable", "uncertain", "missing"],
    "intersection_control_type": ["priority_road", "uncontrolled", "roundabout", "rail_crossing", "other"],
    "lane": ["left", "right", "center", "dedicated", "emergency", "unknown"],
    "location_type": ["ordinary_road", "intersection", "pedestrian_crossing", "rail_crossing", "bridge", "tunnel", "expressway", "one_way_road", "curve", "slope", "other"],
    "maneuver_type": ["left_turn", "right_turn", "u_turn", "reverse", "lane_change", "overtake", "other"],
    "movement_direction": ["straight", "left", "right", "u_turn", "stationary", "unknown"],
    "overtaking_side": ["left", "right", "none"],
    "passenger_exception": ["none", "emergency_patient", "law_enforcement", "child_under_12", "elderly_or_disabled"],
    "pedestrian_location": ["sidewalk", "road_edge", "marked_crossing", "unmarked_crossing", "median", "roadway", "other"],
    "plate_state": ["normal", "obscured", "altered", "wrong_position", "unauthorized"],
    "road_instruction": ["prohibition", "mandatory", "direction", "lane_boundary", "stop_line", "other"],
    "signal_state": ["red", "yellow", "green", "flashing_yellow", "unknown"],
    "stopping_location": ["permitted_area", "left_side_one_way", "limited_visibility", "bridge", "under_overpass", "pedestrian_crossing", "intersection", "bus_stop", "rail_safety_zone", "obscures_signal", "sidewalk", "other_restricted"],
    "stunt_action": ["no_hands", "wheelie", "side_sitting", "standing_or_lying", "dragging_object", "other"],
    "time_period": ["day", "night_18_to_06", "restricted_horn_22_to_05"],
    "vehicle_document_type": ["registration", "inspection_certificate", "mandatory_insurance"],
}


def _fact(
    fact_id: str,
    name_vi: str,
    description: str,
    data_type: str,
    *,
    unit: str | None = None,
    allowed_values: list[Any] | None = None,
    minimum: float | int | None = None,
    nullable: bool = True,
    source: str = "normalized_scenario",
    notes: str = "Giá trị null biểu thị chưa biết; không đồng nghĩa với false.",
) -> dict[str, Any]:
    return {
        "fact_id": fact_id,
        "name_vi": name_vi,
        "description": description,
        "data_type": data_type,
        "unit": unit,
        "allowed_values": allowed_values,
        "minimum": minimum,
        "nullable": nullable,
        "unknown_representation": None,
        "source": source,
        "normalization_notes": notes,
    }


def _bool(fact_id: str, name_vi: str, description: str) -> dict[str, Any]:
    return _fact(fact_id, name_vi, description, "boolean")


def _enum(fact_id: str, name_vi: str, description: str, enum_id: str) -> dict[str, Any]:
    return _fact(fact_id, name_vi, description, "string", allowed_values=CONTEXT_ENUMS[enum_id])


FACT_TYPES = [
    _fact("event_date", "Ngày xảy ra sự kiện", "Ngày pháp lý của hành vi hoặc tình huống.", "date"),
    _fact("actor_type", "Loại chủ thể", "Loại chủ thể thực hiện hành vi.", "string", allowed_values=[row["actor_id"] for row in ACTOR_TYPES if not row["abstract"]]),
    _fact("vehicle_type", "Loại phương tiện", "Loại phương tiện được điều khiển hoặc liên quan.", "string", allowed_values=[row["vehicle_id"] for row in VEHICLE_TYPES if not row["abstract"]]),
    _enum("evidence_source", "Nguồn chứng cứ", "Nguồn cung cấp giá trị sự kiện.", "evidence_source"),
    _enum("fact_confidence", "Mức tin cậy", "Trạng thái tin cậy của giá trị sự kiện.", "fact_confidence"),
    _enum("location_type", "Loại vị trí", "Bối cảnh vị trí đường bộ.", "location_type"),
    _fact("measured_speed", "Tốc độ đo được", "Tốc độ thực tế đo được của phương tiện.", "number", unit="km/h", minimum=0),
    _fact("speed_limit", "Tốc độ giới hạn", "Tốc độ tối đa áp dụng tại vị trí và thời điểm.", "number", unit="km/h", minimum=0),
    _fact("speed_excess", "Mức vượt tốc độ", "Hiệu giữa tốc độ đo được và tốc độ giới hạn.", "number", unit="km/h", source="derived"),
    _fact("following_distance", "Khoảng cách thực tế", "Khoảng cách với xe phía trước cùng làn.", "number", unit="m", minimum=0),
    _fact("minimum_safe_distance", "Khoảng cách an toàn tối thiểu", "Khoảng cách an toàn tối thiểu áp dụng.", "number", unit="m", minimum=0),
    _bool("hazard_present", "Có nguy cơ cần giảm tốc", "Có tình huống luật yêu cầu quan sát, giảm tốc hoặc dừng."),
    _bool("speed_reduced", "Đã giảm tốc", "Người điều khiển đã giảm tốc phù hợp với nguy cơ."),
    _enum("traffic_signal_state", "Trạng thái đèn tín hiệu", "Màu hoặc chế độ của đèn tín hiệu giao thông.", "signal_state"),
    _bool("signal_applicable", "Tín hiệu áp dụng", "Tín hiệu có áp dụng cho hướng và làn di chuyển hay không."),
    _enum("vehicle_movement", "Hướng/chuyển động của xe", "Chuyển động dự kiến hoặc thực tế của phương tiện.", "movement_direction"),
    _fact("traffic_controller_instruction", "Hiệu lệnh người điều khiển", "Hiệu lệnh áp dụng của người điều khiển giao thông.", "string"),
    _bool("instruction_applicable", "Hiệu lệnh áp dụng", "Hiệu lệnh có áp dụng cho chủ thể hay không."),
    _bool("instruction_followed", "Đã chấp hành hiệu lệnh", "Chủ thể đã thực hiện đúng hiệu lệnh."),
    _bool("sign_present", "Có biển báo", "Có biển báo tại vị trí xem xét."),
    _enum("sign_type", "Loại/chỉ dẫn biển báo", "Nội dung điều cấm, hiệu lệnh hoặc chỉ dẫn của biển.", "road_instruction"),
    _bool("sign_applicable", "Biển báo áp dụng", "Biển báo áp dụng cho phương tiện, hướng và thời gian."),
    _bool("sign_instruction_followed", "Đã chấp hành biển báo", "Hành vi phù hợp với chỉ dẫn biển báo."),
    _bool("road_marking_present", "Có vạch kẻ đường", "Có vạch hoặc dấu hiệu mặt đường liên quan."),
    _enum("road_marking_instruction", "Chỉ dẫn vạch kẻ đường", "Chức năng chỉ dẫn của vạch kẻ đường.", "road_instruction"),
    _bool("road_marking_followed", "Đã chấp hành vạch kẻ đường", "Hành vi phù hợp với vạch kẻ đường."),
    _enum("current_lane", "Làn đang đi", "Làn đường phương tiện đang sử dụng.", "lane"),
    _enum("allowed_lane", "Làn được phép", "Làn đường được phép cho phương tiện.", "lane"),
    _enum("travel_direction", "Hướng đang đi", "Hướng di chuyển thực tế.", "movement_direction"),
    _enum("allowed_direction", "Hướng được phép", "Hướng di chuyển hợp lệ theo tổ chức giao thông.", "movement_direction"),
    _bool("lane_change_permitted", "Được phép chuyển làn", "Vị trí và tình huống cho phép chuyển làn."),
    _bool("lane_change_signal_used", "Có tín hiệu chuyển làn", "Đã báo hiệu trước khi chuyển làn."),
    _bool("lane_change_safe", "Chuyển làn an toàn", "Khoảng cách và quan sát bảo đảm an toàn."),
    _bool("emergency_lane_in_use", "Đang dùng làn dừng khẩn cấp", "Phương tiện đang chạy trên làn dừng khẩn cấp."),
    _bool("emergency_condition", "Có tình huống khẩn cấp", "Có sự cố hoặc bất khả kháng hợp lệ."),
    _bool("overtaking", "Đang vượt xe", "Phương tiện đang thực hiện hành vi vượt."),
    _enum("overtaking_side", "Bên vượt", "Bên mà xe xin vượt sử dụng.", "overtaking_side"),
    _bool("overtaking_permitted", "Được phép vượt", "Vị trí và điều kiện cho phép vượt."),
    _bool("overtaking_safe", "Vượt xe an toàn", "Không có chướng ngại và xe ngược chiều gây nguy hiểm."),
    _bool("lead_vehicle_yielded", "Xe trước đã nhường", "Xe phía trước đã giảm tốc, báo hiệu và đi sát phải khi an toàn."),
    _enum("maneuver_type", "Loại thao tác", "Loại thao tác điều khiển đang thực hiện.", "maneuver_type"),
    _bool("turn_signal_used", "Có tín hiệu chuyển hướng", "Đã sử dụng tín hiệu liên tục trước và trong khi chuyển hướng."),
    _bool("maneuver_safe", "Thao tác an toàn", "Thao tác không gây trở ngại hoặc nguy hiểm."),
    _bool("required_yield_satisfied", "Đã nhường đường", "Nghĩa vụ nhường đường trong tình huống đã được thực hiện."),
    _bool("u_turn_permitted", "Được phép quay đầu", "Vị trí và chỉ dẫn cho phép quay đầu."),
    _bool("reversing", "Đang lùi xe", "Phương tiện đang thực hiện lùi xe."),
    _bool("reversing_permitted", "Được phép lùi", "Vị trí không thuộc trường hợp cấm lùi."),
    _bool("oncoming_vehicle_present", "Có xe ngược chiều", "Có phương tiện đang đi ngược chiều cần tránh hoặc nhường."),
    _enum("action_type", "Loại dừng/đỗ", "Phân biệt dừng xe tạm thời và đỗ xe không giới hạn thời gian.", "action_type"),
    _enum("stopping_location", "Vị trí dừng/đỗ", "Loại vị trí nơi xe dừng hoặc đỗ.", "stopping_location"),
    _bool("stopping_permitted", "Được phép dừng", "Vị trí và điều kiện cho phép dừng xe."),
    _bool("parking_permitted", "Được phép đỗ", "Vị trí và điều kiện cho phép đỗ xe."),
    _bool("vehicle_stationary", "Xe đã đứng yên", "Xe ở trạng thái đứng yên trước khi mở cửa hoặc dừng/đỗ."),
    _bool("door_opened", "Đã mở cửa xe", "Cửa xe được mở hoặc để mở."),
    _bool("door_opening_safe", "Mở cửa an toàn", "Đã quan sát và bảo đảm an toàn trước khi mở cửa."),
    _bool("headlights_on", "Đèn chiếu sáng đang bật", "Đèn chiếu sáng phía trước đang được sử dụng."),
    _bool("visibility_limited", "Tầm nhìn bị hạn chế", "Sương, khói, bụi, mưa hoặc thời tiết làm hạn chế tầm nhìn."),
    _enum("time_period", "Khoảng thời gian", "Khoảng thời gian pháp lý liên quan đến đèn hoặc còi.", "time_period"),
    _bool("high_beam_on", "Đèn chiếu xa đang bật", "Phương tiện đang sử dụng đèn chiếu xa."),
    _bool("low_beam_required", "Phải dùng đèn chiếu gần", "Tình huống luật yêu cầu tắt chiếu xa và bật chiếu gần."),
    _bool("horn_used", "Đã sử dụng còi", "Người điều khiển đã sử dụng tín hiệu còi."),
    _bool("horn_use_permitted", "Được phép sử dụng còi", "Mục đích, thời gian và khu vực cho phép sử dụng còi."),
    _enum("intersection_control_type", "Kiểu tổ chức giao nhau", "Kiểu ưu tiên hoặc tổ chức tại nơi giao nhau.", "intersection_control_type"),
    _enum("approach_priority", "Quyền ưu tiên tiếp cận", "Xe có quyền ưu tiên hay phải nhường tại giao nhau.", "approach_priority"),
    _bool("conflicting_vehicle_present", "Có xe xung đột", "Có xe từ hướng được ưu tiên hoặc hướng cần nhường."),
    _bool("priority_vehicle_signal_active", "Tín hiệu xe ưu tiên đang hoạt động", "Xe ưu tiên đang phát tín hiệu hợp lệ."),
    _bool("rail_warning_active", "Cảnh báo đường sắt đang hoạt động", "Đèn, chuông, chắn hoặc nhân viên gác đang báo dừng."),
    _bool("train_approaching", "Có tàu đang đến", "Phương tiện đường sắt đang tới đường ngang."),
    _bool("stopped_before_rail_crossing", "Đã dừng trước đường sắt", "Chủ thể đã dừng đúng phía và trước vạch dừng."),
    _bool("pedestrian_crossing", "Đang qua đường", "Người đi bộ đang thực hiện qua đường."),
    _enum("pedestrian_location", "Vị trí người đi bộ", "Vị trí đi bộ hoặc qua đường.", "pedestrian_location"),
    _bool("pedestrian_signal_followed", "Người đi bộ chấp hành tín hiệu", "Người đi bộ tuân thủ tín hiệu và vị trí qua đường."),
    _bool("pedestrian_present", "Có người đi bộ", "Có người đi bộ hoặc xe lăn đang qua đường."),
    _bool("yielded_to_pedestrian", "Đã nhường người đi bộ", "Người điều khiển giảm tốc hoặc dừng để nhường."),
    _enum("alcohol_measurement_type", "Loại phép đo cồn", "Đo trong hơi thở hoặc trong máu.", "alcohol_measurement_type"),
    _fact("alcohol_concentration_breath", "Nồng độ cồn trong hơi thở", "Giá trị nồng độ cồn đo trong hơi thở.", "number", unit="mg/L breath", minimum=0),
    _fact("alcohol_concentration_blood", "Nồng độ cồn trong máu", "Giá trị nồng độ cồn đo trong máu.", "number", unit="mg/100mL blood", minimum=0),
    _bool("measurement_available", "Có kết quả đo", "Có kết quả đo nồng độ hoặc kiểm tra liên quan."),
    _bool("prohibited_substance_detected", "Phát hiện chất bị cấm", "Có chất ma túy hoặc chất kích thích bị pháp luật cấm."),
    _enum("device_type", "Loại thiết bị", "Điện thoại hoặc thiết bị điện tử đang sử dụng.", "device_type"),
    _bool("device_in_use", "Thiết bị đang được sử dụng", "Chủ thể đang sử dụng thiết bị."),
    _bool("hand_held", "Thiết bị được cầm bằng tay", "Thiết bị được cầm và sử dụng bằng tay."),
    _bool("vehicle_moving", "Phương tiện đang di chuyển", "Phương tiện đang chuyển động trên đường bộ."),
    _bool("seatbelt_available", "Có trang bị dây đai", "Vị trí ngồi có trang bị dây đai an toàn."),
    _bool("seatbelt_used", "Đã thắt dây đai", "Người ngồi đã sử dụng dây đai an toàn."),
    _fact("child_age", "Tuổi trẻ em", "Tuổi của trẻ em được chở trên xe.", "integer", unit="years", minimum=0),
    _fact("child_height", "Chiều cao trẻ em", "Chiều cao của trẻ em được chở trên xe.", "number", unit="m", minimum=0),
    _bool("child_seated_front_row", "Trẻ ngồi cùng hàng ghế lái", "Trẻ được bố trí cùng hàng ghế với người lái."),
    _bool("child_restraint_used", "Có thiết bị an toàn trẻ em", "Thiết bị an toàn phù hợp cho trẻ em đã được sử dụng."),
    _bool("helmet_worn", "Đã đội mũ bảo hiểm", "Người điều khiển hoặc người được chở đã đội mũ."),
    _bool("helmet_standard_compliant", "Mũ đạt quy chuẩn", "Mũ bảo hiểm phù hợp quy chuẩn kỹ thuật quốc gia."),
    _bool("helmet_fastened", "Quai mũ cài đúng", "Quai mũ được cài đúng quy cách."),
    _fact("passenger_count", "Số người được chở", "Số người được chở trên xe mô tô hoặc xe gắn máy.", "integer", minimum=0),
    _enum("passenger_exception", "Ngoại lệ chở thêm người", "Trường hợp cho phép chở tối đa hai người.", "passenger_exception"),
    _enum("stunt_action", "Hành vi điều khiển nguy hiểm", "Hành vi như buông tay, đi một bánh hoặc tư thế nguy hiểm.", "stunt_action"),
    _bool("driver_license_present", "Có giấy phép lái xe", "Giấy phép lái xe cần thiết tồn tại và có thể xuất trình."),
    _bool("driver_license_valid", "Giấy phép còn hiệu lực", "Giấy phép còn điểm, còn thời hạn và chưa bị thu hồi."),
    _enum("driver_license_class", "Hạng giấy phép thực tế", "Hạng giấy phép lái xe của người điều khiển.", "driver_license_class"),
    _enum("required_license_class", "Hạng giấy phép yêu cầu", "Hạng giấy phép phù hợp với loại xe đang điều khiển.", "driver_license_class"),
    _enum("vehicle_document_type", "Loại giấy tờ phương tiện", "Loại giấy tờ phải mang theo.", "vehicle_document_type"),
    _bool("vehicle_document_present", "Có giấy tờ phương tiện", "Giấy tờ tương ứng có thể được xuất trình hoặc tích hợp điện tử."),
    _bool("vehicle_roadworthy", "Phương tiện đủ điều kiện kỹ thuật", "Phương tiện bảo đảm an toàn kỹ thuật và bảo vệ môi trường."),
    _enum("registration_plate_state", "Tình trạng biển số", "Tình trạng gắn, che lấp hoặc sửa đổi biển số.", "plate_state"),
]


def taxonomy_artifacts() -> dict[str, Any]:
    return {
        "violation_families": {"ontology_version": ONTOLOGY_VERSION, "families": VIOLATION_FAMILIES},
        "fact_types": {
            "ontology_version": ONTOLOGY_VERSION,
            "evidence_sources": CONTEXT_ENUMS["evidence_source"],
            "confidence_levels": CONTEXT_ENUMS["fact_confidence"],
            "facts": FACT_TYPES,
        },
        "actor_types": {"ontology_version": ONTOLOGY_VERSION, "actor_types": ACTOR_TYPES},
        "vehicle_types": {"ontology_version": ONTOLOGY_VERSION, "vehicle_types": VEHICLE_TYPES},
        "context_types": {"ontology_version": ONTOLOGY_VERSION, "context_enums": CONTEXT_ENUMS},
    }
