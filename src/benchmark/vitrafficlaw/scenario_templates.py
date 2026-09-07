"""Linguistic templates for generating natural Vietnamese traffic incident scenarios.

Designed to prevent label leakage while supporting diverse lexical variants and
guaranteeing 100% text-fact consistency.
"""

from typing import Any, Dict, Iterable, Tuple

from .answer_leakage import find_prohibited_patterns


LOCATIONS = [
    "đoạn Km 85+200 Quốc lộ 1A qua địa phận tỉnh Ninh Bình",
    "đường Phạm Văn Đồng, quận Cầu Giấy, thành phố Hà Nội",
    "đại lộ Võ Văn Kiệt, Quận 1, Thành phố Hồ Chí Minh",
    "đường Nguyễn Trãi, quận Thanh Xuân, thành phố Hà Nội",
    "tuyến cao tốc Pháp Vân - Cầu Giẽ (Km 192)",
    "đoạn đường Hùng Vương, thành phố Đà Nẵng",
    "đường Lê Lợi, quận Hải Châu, thành phố Đà Nẵng",
    "đường Trần Hưng Đạo, thành phố Cần Thơ",
    "Quốc lộ 51 đoạn qua thị xã Phú Mỹ, tỉnh Bà Rịa - Vũng Tàu",
    "tuyến đường tránh thành phố Vinh, tỉnh Nghệ An",
]

VEHICLE_DESCRIPTIONS = {
    "car": ["xe ô tô con 5 chỗ", "xe ô tô 7 chỗ gia đình", "xe ô tô bán tải", "xe ô tô con 4 chỗ"],
    "motorcycle": ["xe mô tô hai bánh", "xe mô tô tay ga", "xe mô tô phân khối 150cc", "xe mô tô"],
    "moped": ["xe gắn máy", "xe máy điện", "xe gắn máy dưới 50cc"],
    "tractor": ["xe máy kéo", "xe máy chuyên dùng thi công công trình"],
    "pedestrian": ["người đi bộ qua đường"],
}


def _legacy_render_scenario_text(
    family: str,
    variant_idx: int,
    facts: Dict[str, Any],
    event_date: str,
    scenario_type: str = "positive"
) -> Tuple[str, str, str]:
    """Renders natural Vietnamese scenario text from structured facts.

    Returns:
        (scenario_text, template_id, scenario_family_id)
    """
    loc = LOCATIONS[variant_idx % len(LOCATIONS)]
    v_type = facts.get("vehicle_type", "car")
    v_descs = VEHICLE_DESCRIPTIONS.get(v_type, ["phương tiện giao thông"])
    v_desc = v_descs[variant_idx % len(v_descs)]

    # 1. SPEED FAMILY
    if family == "speed":
        template_id = f"TPL_SPEED_{variant_idx % 3 + 1}"
        scenario_family_id = "FAM_SPEED"
        speed = facts.get("vehicle_speed")
        limit = facts.get("speed_limit")

        if scenario_type == "missing_fact":
            # Scenario mentions exceeding speed without giving exact speed value
            if variant_idx % 2 == 0:
                text = (
                    f"Vào ngày {event_date}, trên {loc}, lực lượng Cảnh sát giao thông phát hiện người điều khiển {v_desc} "
                    f"chạy với tốc độ vượt quá tốc độ tối đa cho phép trên tuyến đường này, nhưng thiết bị đo tốc độ gặp sự cố kỹ thuật "
                    f"nên không ghi nhận được chỉ số vượt cụ thể là bao nhiêu km/h."
                )
            else:
                text = (
                    f"Ngày {event_date}, tổ tuần tra kiểm soát trên {loc} ghi nhận {v_desc} di chuyển nhanh hơn tốc độ quy định, "
                    f"tuy nhiên biên bản hiện trường chưa ghi rõ tốc độ xe chạy thực tế và số km/h vượt quá."
                )
            return text, "TPL_SPEED_MISSING_EXCESS", scenario_family_id

        if scenario_type == "negative":
            # Speed within limit or exactly at limit
            if variant_idx % 2 == 0:
                text = (
                    f"Ngày {event_date}, qua kiểm tra tốc độ tự động trên {loc}, {v_desc} được ghi nhận đang di chuyển với tốc độ "
                    f"{speed} km/h trên đoạn đường có biển báo tốc độ tối đa cho phép là {limit} km/h."
                )
            else:
                text = (
                    f"Vào hồi 09h15 ngày {event_date}, tổ công tác CSGT thực hiện đo tốc độ trên {loc} xác định người lái {v_desc} "
                    f"điều khiển xe chạy với vận tốc {speed} km/h, đúng quy định của đoạn đường giới hạn {limit} km/h."
                )
            return text, f"{template_id}_NEG", scenario_family_id

        # Positive / boundary speeding scenario
        if variant_idx % 3 == 0:
            text = (
                f"Vào ngày {event_date}, trên {loc}, hệ thống camera giám sát tốc độ ghi nhận {v_desc} "
                f"di chuyển với tốc độ {speed} km/h trên đoạn đường có tốc độ tối đa cho phép là {limit} km/h."
            )
        elif variant_idx % 3 == 1:
            text = (
                f"Ngày {event_date}, trong ca tuần tra kiểm soát tại {loc}, tổ CSGT dùng máy bắn tốc độ chuyên dụng "
                f"xác định người điều khiển {v_desc} chạy với vận tốc {speed} km/h (đoạn đường quy định tốc độ tối đa {limit} km/h)."
            )
        else:
            text = (
                f"Hồi 14h20 ngày {event_date}, tại {loc}, lực lượng chức năng dừng kiểm tra {v_desc} "
                f"do thiết bị giám sát hành trình báo xe chạy với tốc độ {speed} km/h trong khi biển báo chỉ cho phép tối đa {limit} km/h."
            )
        return text, template_id, scenario_family_id

    # 2. ALCOHOL AND SUBSTANCES FAMILY
    elif family == "alcohol_and_substances":
        scenario_family_id = "FAM_ALCOHOL"
        alc_type = facts.get("measurement_type", "breath")

        if scenario_type == "missing_fact":
            text = (
                f"Vào đêm ngày {event_date}, tại chốt kiểm tra nồng độ cồn trên {loc}, tổ công tác phát hiện người điều khiển {v_desc} "
                f"có mùi rượu bia rõ rệt trong hơi thở và biểu hiện không tỉnh táo, nhưng người này không hợp tác thổi vào ống định lượng "
                f"khiến cán bộ làm nhiệm vụ chưa thể đo được chỉ số nồng độ cồn cụ thể."
            )
            return text, "TPL_ALCOHOL_MISSING_METRIC", scenario_family_id

        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, tại điểm kiểm tra trên {loc}, CSGT tiến hành kiểm tra nồng độ cồn đối với người lái {v_desc}. "
                f"Kết quả máy đo hơi thở hiển thị chỉ số 0.0 mg/1 lít khí thở, tài xế hoàn toàn tỉnh táo và tuân thủ đúng quy định."
            )
            return text, "TPL_ALCOHOL_NEG", scenario_family_id

        if facts.get("substance_detected"):
            template_id = f"TPL_DRUG_{variant_idx % 2 + 1}"
            text = (
                f"Ngày {event_date}, lực lượng chức năng làm nhiệm vụ kiểm tra đột xuất tại {loc} tiến hành xét nghiệm nhanh đối với người điều khiển {v_desc}. "
                f"Kết quả xét nghiệm mẫu nước tiểu xác nhận dương tính với chất ma túy trong cơ thể."
            )
            return text, template_id, scenario_family_id

        if alc_type == "blood":
            conc = facts.get("blood_alcohol_mg_per_100ml")
            template_id = f"TPL_ALCOHOL_BLOOD_{variant_idx % 2 + 1}"
            text = (
                f"Ngày {event_date}, sau va chạm giao thông trên {loc}, người điều khiển {v_desc} được đưa vào cơ sở y tế kiểm tra. "
                f"Kết quả xét nghiệm máu từ bệnh viện xác định nồng độ cồn trong máu của người này là {conc} miligam/100 mililít máu."
            )
            return text, template_id, scenario_family_id
        else:
            conc = facts.get("breath_alcohol_mg_per_l")
            template_id = f"TPL_ALCOHOL_BREATH_{variant_idx % 3 + 1}"
            text = (
                f"Vào tối ngày {event_date}, tại chốt kiểm soát nồng độ cồn trên {loc}, CSGT tiến hành kiểm tra khí thở đối với tài xế {v_desc}. "
                f"Máy đo nồng độ cồn chuyên dụng ghi nhận kết quả là {conc} miligam/1 lít khí thở."
            )
            return text, template_id, scenario_family_id

    # 3. SAFETY EQUIPMENT (CHILD RESTRAINT, HELMET, SEATBELT)
    elif family == "safety_equipment":
        scenario_family_id = "FAM_SAFETY_EQUIPMENT"
        concept = facts.get("concept_hint", "helmet")

        if concept == "child_restraint":
            age = facts.get("child_age")
            height = facts.get("child_height")
            front_row = facts.get("child_seated_front_row", False)
            template_id = f"TPL_CHILD_RESTRAINT_{1 if not front_row else 2}"

            if scenario_type == "missing_fact":
                text = (
                    f"Ngày {event_date}, trên {loc}, cảnh sát giao thông dừng kiểm tra {v_desc} và phát hiện trên xe có chở theo một cháu bé "
                    f"nhỏ tuổi ngồi ở ghế phụ, tuy nhiên lực lượng chức năng chưa xác minh được chính xác độ tuổi và chiều cao của cháu bé."
                )
                return text, "TPL_CHILD_MISSING_SPECS", scenario_family_id

            if scenario_type == "negative":
                text = (
                    f"Vào ngày {event_date}, khi lưu thông qua {loc}, người lái {v_desc} chở theo con nhỏ {age} tuổi (chiều cao {height} m) "
                    f"ngồi ở hàng ghế sau và được trang bị, cố định an toàn bằng ghế chuyên dụng dành cho trẻ em theo đúng quy định."
                )
                return text, "TPL_CHILD_NEG", scenario_family_id

            if front_row:
                text = (
                    f"Ngày {event_date}, trên {loc}, lực lượng CSGT phát hiện người lái {v_desc} chở theo trẻ em {age} tuổi, "
                    f"chiều cao {height} m ngồi ở cùng hàng ghế với người lái xe mà không có người lớn ngồi kèm hay thiết bị an toàn bảo vệ."
                )
            else:
                text = (
                    f"Vào ngày {event_date}, tổ tuần tra kiểm soát trên {loc} phát hiện {v_desc} chở trẻ em dưới 10 tuổi (cháu bé {age} tuổi, "
                    f"chiều cao {height} m) trên xe nhưng không sử dụng thiết bị an toàn dành cho trẻ em phù hợp."
                )
            return text, template_id, scenario_family_id

        elif "helmet" in concept:
            template_id = f"TPL_HELMET_{variant_idx % 2 + 1}"
            if scenario_type == "negative":
                text = (
                    f"Ngày {event_date}, tại {loc}, người điều khiển {v_desc} và người ngồi sau chấp hành nghiêm chỉnh việc đội mũ bảo hiểm "
                    f"đạt chuẩn và cài quai đúng quy cách khi tham gia giao thông."
                )
                return text, "TPL_HELMET_NEG", scenario_family_id

            if facts.get("unfastened_strap", False):
                text = (
                    f"Ngày {event_date}, trên {loc}, CSGT dừng xe {v_desc} khi phát hiện người điều khiển có đội mũ bảo hiểm cho người đi mô tô, xe máy "
                    f"nhưng không cài quai mũ bảo hiểm theo đúng quy chuẩn."
                )
            else:
                text = (
                    f"Vào hồi 10h15 ngày {event_date}, tại {loc}, lực lượng chức năng phát hiện người điều khiển {v_desc} "
                    f"lưu thông trên đường nhưng không đội mũ bảo hiểm cho người đi mô tô, xe máy."
                )
            return text, template_id, scenario_family_id

        elif "seatbelt" in concept:
            template_id = f"TPL_SEATBELT_{variant_idx % 2 + 1}"
            if scenario_type == "negative":
                text = (
                    f"Ngày {event_date}, trên {loc}, người lái {v_desc} và tất cả hành khách ngồi tại các vị trí có trang bị dây an toàn "
                    f"đều thắt dây bảo hiểm đúng quy chuẩn trong suốt hành trình."
                )
                return text, "TPL_SEATBELT_NEG", scenario_family_id
            text = (
                f"Ngày {event_date}, qua kiểm tra phương tiện tại {loc}, CSGT ghi nhận người điều khiển {v_desc} "
                f"đang lưu thông nhưng không thắt dây an toàn tại vị trí ghế lái có trang bị dây bảo hiểm."
            )
            return text, template_id, scenario_family_id

    # 4. TRAFFIC SIGNAL FAMILY
    elif family == "traffic_signal":
        scenario_family_id = "FAM_TRAFFIC_SIGNAL"
        template_id = f"TPL_SIGNAL_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Vào ngày {event_date}, tại ngã tư có đèn tín hiệu giao thông trên {loc}, khi đèn chuyển sang màu đỏ, "
                f"người lái {v_desc} đã chủ động giảm tốc độ và dừng xe hoàn toàn trước vạch dừng chờ tín hiệu theo đúng quy định."
            )
            return text, "TPL_SIGNAL_NEG", scenario_family_id

        text = (
            f"Vào lúc 15h40 ngày {event_date}, tại nút giao thông trên {loc}, hệ thống camera giám sát phát hiện người điều khiển {v_desc} "
            f"không chấp hành hiệu lệnh của đèn tín hiệu giao thông, tiếp tục cho xe chạy qua nút giao khi đèn tín hiệu đã chuyển sang màu đỏ."
        )
        return text, template_id, scenario_family_id

    # 5. LANE AND DIRECTION FAMILY
    elif family == "lane_and_direction":
        scenario_family_id = "FAM_LANE_DIRECTION"
        is_wrong_direction = facts.get("is_wrong_direction", False)
        template_id = f"TPL_LANE_DIR_{1 if is_wrong_direction else 2}"

        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, trên tuyến {loc}, người điều khiển {v_desc} chấp hành đúng việc đi đúng làn đường quy định "
                f"và tuân thủ chiều đi của đường một chiều có cắm biển báo hướng dẫn."
            )
            return text, "TPL_LANE_DIR_NEG", scenario_family_id

        if is_wrong_direction:
            text = (
                f"Ngày {event_date}, tại {loc}, tổ tuần tra CSGT phát hiện người điều khiển {v_desc} "
                f"đi ngược chiều trên đường có biển 'Đường một chiều' đối với phương tiện cùng loại."
            )
        else:
            text = (
                f"Vào ngày {event_date}, trên {loc} có nhiều làn đường được phân chia rõ bằng vạch kẻ và biển phân làn, "
                f"người điều khiển {v_desc} đã điều khiển xe đi không đúng làn đường quy định dành cho loại phương tiện của mình."
            )
        return text, template_id, scenario_family_id

    # 6. STOPPING AND PARKING FAMILY
    elif family == "stopping_and_parking":
        scenario_family_id = "FAM_STOP_PARK"
        is_parking = facts.get("is_parking", False)
        template_id = f"TPL_STOP_PARK_{1 if is_parking else 2}"

        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, người lái {v_desc} cần dừng đỗ xe trên {loc} đã chủ động đưa xe vào vị trí có biển cho phép đỗ xe "
                f"và bật đèn tín hiệu cảnh báo đúng quy định, không gây cản trở các phương tiện khác."
            )
            return text, "TPL_STOP_PARK_NEG", scenario_family_id

        if is_parking:
            text = (
                f"Ngày {event_date}, lực lượng trật tự giao thông làm nhiệm vụ tại {loc} phát hiện {v_desc} "
                f"đỗ xe tại nơi có biển báo 'Cấm đỗ xe' (biển P.131) và tài xế đã rời khỏi vị trí lái."
            )
        else:
            text = (
                f"Vào ngày {event_date}, trên {loc}, người điều khiển {v_desc} thực hiện dừng xe tại vị trí có biển 'Cấm dừng xe và đỗ xe' "
                f"(biển P.130), gây cản trở dòng phương tiện lưu thông."
            )
        return text, template_id, scenario_family_id

    # 7. DRIVER DISTRACTION FAMILY (PHONE USE)
    elif family == "driver_distraction":
        scenario_family_id = "FAM_DISTRACTION"
        template_id = f"TPL_PHONE_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, trong suốt lộ trình di chuyển trên {loc}, người điều khiển {v_desc} tập trung quan sát đường "
                f"và hoàn toàn không cầm nắm hay sử dụng điện thoại di động."
            )
            return text, "TPL_PHONE_NEG", scenario_family_id

        text = (
            f"Hồi 16h20 ngày {event_date}, trên {loc}, camera hành trình ghi lại cảnh người lái {v_desc} "
            f"dùng tay cầm và sử dụng điện thoại di động khi đang điều khiển phương tiện chạy trên đường."
        )
        return text, template_id, scenario_family_id

    # 8. DRIVER DOCUMENTS FAMILY
    elif family == "driver_documents":
        scenario_family_id = "FAM_DRIVER_DOCS"
        doc_issue = facts.get("document_issue", "no_license")
        template_id = f"TPL_DOCS_{doc_issue}"

        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, khi được tổ CSGT yêu cầu dừng xe kiểm soát hành chính trên {loc}, người điều khiển {v_desc} "
                f"đã xuất trình đầy đủ giấy phép lái xe hợp lệ còn hạn sử dụng và phù hợp với hạng xe đang điều khiển."
            )
            return text, "TPL_DOCS_NEG", scenario_family_id

        if doc_issue == "no_license":
            text = (
                f"Ngày {event_date}, tại chốt kiểm soát trên {loc}, CSGT tiến hành kiểm tra giấy tờ đối với người điều khiển {v_desc}. "
                f"Người này thừa nhận chưa từng được cấp giấy phép lái xe theo quy định pháp luật."
            )
        elif doc_issue == "forget_license":
            text = (
                f"Vào ngày {event_date}, khi kiểm tra phương tiện trên {loc}, tài xế {v_desc} có giấy phép lái xe hợp lệ "
                f"nhưng quên mang theo tại thời điểm lực lượng chức năng kiểm soát."
            )
        elif doc_issue == "wrong_class":
            text = (
                f"Ngày {event_date}, trên {loc}, lực lượng tuần tra phát hiện người điều khiển {v_desc} "
                f"sử dụng giấy phép lái xe không phù hợp với loại phương tiện đang điều khiển."
            )
        else:
            text = (
                f"Ngày {event_date}, trên {loc}, tài xế {v_desc} không xuất trình được giấy phép lái xe hợp lệ khi được kiểm tra."
            )
        return text, template_id, scenario_family_id

    # 9. SPECIAL MANEUVERS (U-TURN, REVERSING, HEADLIGHTS, HORN, ETC.)
    elif family == "special_maneuvers":
        scenario_family_id = "FAM_SPECIAL_MANEUVERS"
        concept = facts.get("concept_hint", "uturn")
        template_id = f"TPL_MANEUVER_{concept}"

        if scenario_type == "negative":
            text = (
                f"Vào ngày {event_date}, tại nút giao trên {loc}, người lái {v_desc} thực hiện quay đầu xe đúng nơi quy định, "
                f"có bật đèn báo hiệu và quan sát nhường đường an toàn."
            )
            return text, "TPL_MANEUVER_NEG", scenario_family_id

        if concept == "uturn_prohibited":
            text = (
                f"Ngày {event_date}, tại {loc}, người điều khiển {v_desc} thực hiện hành vi quay đầu xe tại nơi có biển báo cấm quay đầu xe."
            )
        elif concept == "reversing_highway":
            text = (
                f"Ngày {event_date}, camera giám sát trên {loc} ghi nhận {v_desc} thực hiện lùi xe trên đường cao tốc, "
                f"đe dọa trực tiếp an toàn của các xe chạy phía sau."
            )
        elif concept == "high_beam":
            text = (
                f"Vào lúc 20h30 ngày {event_date}, trong khu đô thị đông dân cư trên {loc}, tài xế {v_desc} bật đèn chiếu xa (đèn pha) "
                f"gây chói mắt cho các phương tiện đi ngược chiều."
            )
        elif concept == "horn_prohibited":
            text = (
                f"Vào hồi 23h45 ngày {event_date}, tại khu vực gần bệnh viện trên {loc}, người điều khiển {v_desc} bấm còi liên tục "
                f"gây mất trật tự công cộng trong khoảng thời gian từ 22 giờ ngày hôm trước đến 05 giờ ngày hôm sau."
            )
        else:
            text = (
                f"Ngày {event_date}, trên {loc}, người lái {v_desc} thực hiện thao tác chuyển hướng không an toàn và không có tín hiệu báo hướng rẽ."
            )
        return text, template_id, scenario_family_id

    # 10. INTERSECTION AND RIGHT OF WAY
    elif family == "intersection_and_right_of_way":
        scenario_family_id = "FAM_INTERSECTION"
        template_id = f"TPL_INTERSECTION_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, khi đi đến nơi đường giao nhau không có báo hiệu đi theo vòng xuyến trên {loc}, "
                f"người điều khiển {v_desc} đã giảm tốc độ và nhường đường cho xe đi đến từ bên phải theo đúng quy tắc."
            )
            return text, "TPL_INTERSECTION_NEG", scenario_family_id

        text = (
            f"Vào ngày {event_date}, tại nơi đường giao nhau cùng mức trên {loc}, người điều khiển {v_desc} "
            f"không nhường đường cho xe ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ theo quy định."
        )
        return text, template_id, scenario_family_id

    # 11. OVERTAKING FAMILY
    elif family == "overtaking":
        scenario_family_id = "FAM_OVERTAKING"
        template_id = f"TPL_OVERTAKE_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, trên {loc}, trước khi vượt xe phía trước, tài xế {v_desc} quan sát thấy đường thoáng, "
                f"bật xi nhan báo hiệu và chỉ vượt xe về bên trái theo đúng quy tắc an toàn."
            )
            return text, "TPL_OVERTAKE_NEG", scenario_family_id

        text = (
            f"Ngày {event_date}, trên đoạn đường vòng khuất tầm nhìn tại {loc}, người điều khiển {v_desc} "
            f"đã vượt xe khác tại đoạn đường có biển cấm vượt, tiềm ẩn nguy cơ gây tai nạn giao thông đối đầu."
        )
        return text, template_id, scenario_family_id

    # 12. PEDESTRIAN AND CROSSING
    elif family == "pedestrian_and_crossing":
        scenario_family_id = "FAM_PEDESTRIAN"
        template_id = f"TPL_PEDESTRIAN_{variant_idx % 2 + 1}"
        # A pedestrian is the actor for VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE;
        # do not describe that case as a driver operating a vehicle.
        if facts.get("actor_type") == "pedestrian":
            if scenario_type == "negative":
                return (
                    f"Ngày {event_date}, tại vị trí qua đường trên {loc}, người đi bộ quan sát tín hiệu và "
                    "chỉ qua đường khi được phép, bảo đảm an toàn.",
                    "TPL_PEDESTRIAN_ACTOR_NEG",
                    scenario_family_id,
                )
            return (
                f"Vào ngày {event_date}, trên {loc}, người đi bộ qua đường không đúng vị trí hoặc không chấp hành "
                "tín hiệu dành cho người đi bộ.",
                "TPL_PEDESTRIAN_ACTOR_POS",
                scenario_family_id,
            )
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, tại vị trí có vạch kẻ đường dành cho người đi bộ trên {loc}, người lái {v_desc} "
                f"chủ động giảm tốc độ và dừng xe nhường đường cho người đi bộ đang qua đường an toàn."
            )
            return text, "TPL_PEDESTRIAN_NEG", scenario_family_id

        text = (
            f"Vào ngày {event_date}, trên {loc}, người điều khiển {v_desc} không giảm tốc độ và không nhường đường "
            f"cho người đi bộ đang qua đường tại nơi có vạch kẻ đường dành cho người đi bộ qua đường."
        )
        return text, template_id, scenario_family_id

    # 13. ROAD SIGN COMPLIANCE
    elif family == "road_sign_compliance":
        scenario_family_id = "FAM_SIGN"
        template_id = f"TPL_SIGN_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, khi điều khiển {v_desc} qua {loc}, tài xế chấp hành tuyệt đối hiệu lệnh "
                f"của hệ thống biển báo hiệu đường bộ và vạch kẻ đường."
            )
            return text, "TPL_SIGN_NEG", scenario_family_id

        text = (
            f"Ngày {event_date}, trên tuyến đường {loc}, người điều khiển {v_desc} không chấp hành hiệu lệnh, "
            f"chỉ dẫn của biển báo hiệu đường bộ cấm rẽ được đặt công khai và rõ ràng trên đoạn đường."
        )
        return text, template_id, scenario_family_id

    # 14. VEHICLE CONDITION
    elif family == "vehicle_condition":
        scenario_family_id = "FAM_VEHICLE_CONDITION"
        template_id = f"TPL_CONDITION_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, khi kiểm tra kỹ thuật phương tiện {v_desc} tại {loc}, xe có đầy đủ gương chiếu hậu, "
                f"còi, đèn chiếu sáng đạt tiêu chuẩn an toàn kỹ thuật theo thiết kế nhà sản xuất."
            )
            return text, "TPL_CONDITION_NEG", scenario_family_id

        text = (
            f"Vào ngày {event_date}, tại chốt tuần tra trên {loc}, CSGT phát hiện {v_desc} tham gia giao thông "
            f"nhưng không có bộ phận giảm thanh (ống xả) hoặc đã đục khoét ống xả để phát ra tiếng ồn lớn vượt mức cho phép."
        )
        return text, template_id, scenario_family_id

    # 15. VEHICLE DOCUMENTS
    elif family == "vehicle_documents":
        scenario_family_id = "FAM_VEHICLE_DOCS"
        template_id = f"TPL_VEH_DOCS_{variant_idx % 2 + 1}"
        if scenario_type == "negative":
            text = (
                f"Ngày {event_date}, khi được yêu cầu kiểm tra tại {loc}, người lái {v_desc} đã xuất trình đầy đủ "
                f"chứng nhận đăng ký xe và giấy chứng nhận kiểm định an toàn kỹ thuật còn hiệu lực."
            )
            return text, "TPL_VEH_DOCS_NEG", scenario_family_id

        text = (
            f"Ngày {event_date}, trên {loc}, qua kiểm tra hành chính, tài xế điều khiển {v_desc} không xuất trình được "
            f"chứng nhận đăng ký xe theo quy định pháp luật."
        )
        return text, template_id, scenario_family_id

    # FALLBACK DEFAULT
    scenario_family_id = "FAM_GENERAL"
    template_id = "TPL_GENERAL_1"
    text = (
        f"Vào ngày {event_date}, trên đoạn đường {loc}, cơ quan chức năng tiến hành kiểm tra phương tiện {v_desc} "
        f"và ghi nhận các thông số vận hành của phương tiện."
    )
    return text, template_id, scenario_family_id


# ---------------------------------------------------------------------------
# Phase 7.3b concept-aware renderer
# ---------------------------------------------------------------------------


class ScenarioRendererUnavailable(RuntimeError):
    """Raised when a benchmark case has no safe renderer for its concept."""

    code = "SCENARIO_RENDERER_UNAVAILABLE"


_CONCEPT_ALIASES = {
    "child_restraint": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
    "helmet": "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE",
    "seatbelt": "VIO_SEATBELT_NONCOMPLIANCE",
    "speed": "VIO_SPEED_EXCEED_LIMIT",
    "wrong_lane": "VIO_WRONG_LANE",
    "wrong_direction": "VIO_WRONG_DIRECTION",
    "uturn": "VIO_ILLEGAL_U_TURN",
    "uturn_prohibited": "VIO_ILLEGAL_U_TURN",
    "reversing_highway": "VIO_REVERSING_IN_PROHIBITED_LOCATION",
    "high_beam": "VIO_IMPROPER_HIGH_BEAM_USE",
    "horn_prohibited": "VIO_IMPROPER_HORN_USE",
}


_REQUIRED_FIELDS_BY_CONCEPT = {
    "VIO_CHILD_RESTRAINT_NONCOMPLIANCE": ("actor_type", "vehicle_type", "child_age", "child_height", "child_seated_front_row", "child_restraint_used"),
    "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE": ("actor_type", "vehicle_type", "driver_license_present"),
    "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION": ("actor_type", "vehicle_type", "measurement_available", "alcohol_measurement_type"),
    "VIO_DRIVE_WITH_INVALID_LICENSE": ("actor_type", "vehicle_type", "driver_license_present", "driver_license_valid"),
    "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE": ("actor_type", "vehicle_type", "prohibited_substance_detected"),
    "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS": ("actor_type", "vehicle_type", "driver_license_present", "driver_license_valid", "driver_license_class", "required_license_class"),
    "VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE": ("actor_type", "vehicle_type", "emergency_lane_in_use", "emergency_condition"),
    "VIO_FAIL_REDUCE_SPEED_FOR_HAZARD": ("actor_type", "vehicle_type", "hazard_present", "speed_reduced"),
    "VIO_FAIL_USE_REQUIRED_HEADLIGHTS": ("actor_type", "vehicle_type", "headlights_on", "time_period", "visibility_limited"),
    "VIO_FAIL_YIELD_AT_INTERSECTION": ("actor_type", "vehicle_type", "intersection_control_type", "approach_priority", "conflicting_vehicle_present", "required_yield_satisfied"),
    "VIO_FAIL_YIELD_TO_OVERTAKING_VEHICLE": ("actor_type", "vehicle_type", "overtaking", "overtaking_safe", "lead_vehicle_yielded"),
    "VIO_FAIL_YIELD_TO_PEDESTRIAN": ("actor_type", "vehicle_type", "pedestrian_present", "yielded_to_pedestrian"),
    "VIO_FAIL_YIELD_TO_PRIORITY_VEHICLE": ("actor_type", "vehicle_type", "priority_vehicle_signal_active", "required_yield_satisfied"),
    "VIO_FAIL_YIELD_WHEN_MEETING_ONCOMING": ("actor_type", "vehicle_type", "oncoming_vehicle_present", "required_yield_satisfied"),
    "VIO_FAIL_YIELD_WHEN_TURNING": ("actor_type", "vehicle_type", "maneuver_type", "required_yield_satisfied"),
    "VIO_ILLEGAL_OVERTAKE": ("actor_type", "vehicle_type", "overtaking", "overtaking_side", "overtaking_permitted", "overtaking_safe"),
    "VIO_ILLEGAL_PARKING": ("actor_type", "vehicle_type", "action_type", "stopping_location", "parking_permitted"),
    "VIO_ILLEGAL_STOPPING": ("actor_type", "vehicle_type", "action_type", "stopping_location", "stopping_permitted"),
    "VIO_ILLEGAL_U_TURN": ("actor_type", "vehicle_type", "maneuver_type", "u_turn_permitted", "location_type"),
    "VIO_IMPROPER_HIGH_BEAM_USE": ("actor_type", "vehicle_type", "high_beam_on", "low_beam_required"),
    "VIO_IMPROPER_HORN_USE": ("actor_type", "vehicle_type", "horn_used", "horn_use_permitted", "time_period"),
    "VIO_LICENSE_PLATE_OBSCURED_OR_ALTERED": ("actor_type", "vehicle_type", "registration_plate_state"),
    "VIO_MOTORCYCLE_EXCESS_PASSENGERS": ("actor_type", "vehicle_type", "passenger_count", "passenger_exception"),
    "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE": ("actor_type", "vehicle_type", "helmet_worn", "helmet_standard_compliant", "helmet_fastened"),
    "VIO_MOTORCYCLE_STUNT_RIDING": ("actor_type", "vehicle_type", "stunt_action"),
    "VIO_OPERATE_UNROADWORTHY_VEHICLE": ("actor_type", "vehicle_type", "vehicle_roadworthy"),
    "VIO_PEDESTRIAN_CROSSING_NONCOMPLIANCE": ("actor_type", "vehicle_type", "pedestrian_crossing", "pedestrian_location", "pedestrian_signal_followed"),
    "VIO_PHONE_USE_WHILE_DRIVING": ("actor_type", "vehicle_type", "device_type", "device_in_use", "hand_held", "vehicle_moving"),
    "VIO_RAIL_CROSSING_NONCOMPLIANCE": ("actor_type", "vehicle_type", "rail_warning_active", "train_approaching", "stopped_before_rail_crossing"),
    "VIO_REQUIRED_VEHICLE_DOCUMENT_NOT_CARRIED": ("actor_type", "vehicle_type", "vehicle_document_type", "vehicle_document_present"),
    "VIO_REVERSING_IN_PROHIBITED_LOCATION": ("actor_type", "vehicle_type", "reversing", "reversing_permitted", "location_type"),
    "VIO_ROAD_MARKING_NONCOMPLIANCE": ("actor_type", "vehicle_type", "road_marking_present", "road_marking_instruction", "road_marking_followed"),
    "VIO_ROAD_SIGN_NONCOMPLIANCE": ("actor_type", "vehicle_type", "sign_present", "sign_type", "sign_applicable", "sign_instruction_followed"),
    "VIO_SEATBELT_NONCOMPLIANCE": ("actor_type", "vehicle_type", "seatbelt_available", "seatbelt_used"),
    "VIO_SPEED_EXCEED_LIMIT": ("actor_type", "vehicle_type", "measured_speed", "speed_limit"),
    "VIO_TRAFFIC_CONTROLLER_NONCOMPLIANCE": ("actor_type", "vehicle_type", "traffic_controller_instruction", "instruction_applicable", "instruction_followed"),
    "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE": ("actor_type", "vehicle_type", "traffic_signal_state", "signal_applicable", "vehicle_movement"),
    "VIO_UNSAFE_DOOR_OPENING": ("actor_type", "vehicle_type", "vehicle_stationary", "door_opened", "door_opening_safe"),
    "VIO_UNSAFE_FOLLOWING_DISTANCE": ("actor_type", "vehicle_type", "following_distance", "minimum_safe_distance"),
    "VIO_UNSAFE_LANE_CHANGE": ("actor_type", "vehicle_type", "lane_change_permitted", "lane_change_signal_used", "lane_change_safe"),
    "VIO_UNSAFE_REVERSING": ("actor_type", "vehicle_type", "reversing", "maneuver_safe"),
    "VIO_UNSAFE_TURN_OR_NO_SIGNAL": ("actor_type", "vehicle_type", "maneuver_type", "turn_signal_used", "maneuver_safe"),
    "VIO_WRONG_DIRECTION": ("actor_type", "vehicle_type", "travel_direction", "allowed_direction"),
    "VIO_WRONG_LANE": ("actor_type", "vehicle_type", "current_lane", "allowed_lane"),
}


_FIELD_ALIASES = {
    "measured_speed": ("measured_speed", "vehicle_speed"),
    "measurement_available": ("measurement_available",),
    "alcohol_measurement_type": ("alcohol_measurement_type", "measurement_type"),
    "prohibited_substance_detected": ("prohibited_substance_detected", "substance_detected"),
    "driver_license_present": ("driver_license_present",),
    "driver_license_valid": ("driver_license_valid",),
    "phone_used": ("phone_used", "phone_used_while_driving"),
    "device_in_use": ("device_in_use", "phone_used_while_driving"),
    "hand_held": ("hand_held",),
    "vehicle_moving": ("vehicle_moving",),
    "lane_change_signal_used": ("lane_change_signal_used",),
    "seatbelt_used": ("seatbelt_used", "driver_seatbelt_fastened"),
    "seatbelt_available": ("seatbelt_available",),
    "current_lane": ("current_lane",),
    "allowed_lane": ("allowed_lane",),
    "travel_direction": ("travel_direction",),
    "allowed_direction": ("allowed_direction",),
    "vehicle_stationary": ("vehicle_stationary",),
}


_FIELD_LABELS = {
    "child_age": "tuổi của trẻ",
    "child_height": "chiều cao của trẻ",
    "child_seated_front_row": "vị trí ghế của trẻ",
    "child_restraint_used": "thiết bị an toàn trẻ em",
    "measurement_available": "kết quả đo nồng độ cồn",
    "alcohol_measurement_type": "phương pháp đo nồng độ cồn",
    "prohibited_substance_detected": "kết quả xét nghiệm chất bị cấm",
    "driver_license_present": "sự tồn tại của giấy phép lái xe",
    "driver_license_valid": "hiệu lực của giấy phép lái xe",
    "driver_license_class": "hạng giấy phép đã cấp",
    "required_license_class": "hạng giấy phép bắt buộc",
    "emergency_lane_in_use": "việc sử dụng làn dừng khẩn cấp",
    "emergency_condition": "tình huống khẩn cấp",
    "hazard_present": "tình huống nguy hiểm",
    "speed_reduced": "việc giảm tốc độ",
    "headlights_on": "đèn chiếu sáng phía trước",
    "time_period": "thời điểm trong ngày",
    "visibility_limited": "tầm nhìn bị hạn chế",
    "intersection_control_type": "kiểu tổ chức giao nhau",
    "approach_priority": "thứ tự ưu tiên khi đến giao nhau",
    "conflicting_vehicle_present": "xe có xung đột",
    "required_yield_satisfied": "việc nhường đường bắt buộc",
    "overtaking": "hành vi vượt xe",
    "overtaking_safe": "việc vượt xe an toàn",
    "lead_vehicle_yielded": "xe phía trước đã nhường",
    "pedestrian_present": "người đi bộ hiện diện",
    "yielded_to_pedestrian": "việc nhường người đi bộ",
    "priority_vehicle_signal_active": "tín hiệu ưu tiên của xe ưu tiên",
    "oncoming_vehicle_present": "xe đi ngược chiều hiện diện",
    "maneuver_type": "loại thao tác",
    "overtaking_side": "phía vượt xe",
    "overtaking_permitted": "việc được phép vượt",
    "action_type": "hành động dừng hoặc đỗ",
    "stopping_location": "vị trí dừng đỗ",
    "parking_permitted": "việc được phép đỗ",
    "stopping_permitted": "việc được phép dừng",
    "u_turn_permitted": "việc được phép quay đầu",
    "location_type": "loại vị trí",
    "high_beam_on": "đèn chiếu xa",
    "low_beam_required": "nghĩa vụ dùng đèn chiếu gần",
    "horn_used": "việc sử dụng còi",
    "horn_use_permitted": "việc được phép sử dụng còi",
    "registration_plate_state": "tình trạng biển số",
    "passenger_count": "số người ngồi trên xe",
    "passenger_exception": "ngoại lệ về số người",
    "helmet_worn": "việc đội mũ bảo hiểm",
    "helmet_standard_compliant": "tiêu chuẩn mũ bảo hiểm",
    "helmet_fastened": "việc cài quai mũ",
    "stunt_action": "hành vi biểu diễn hoặc lạng lách",
    "vehicle_roadworthy": "tình trạng an toàn kỹ thuật của xe",
    "pedestrian_crossing": "việc qua đường của người đi bộ",
    "pedestrian_location": "vị trí qua đường",
    "pedestrian_signal_followed": "việc chấp hành tín hiệu người đi bộ",
    "device_type": "loại thiết bị",
    "device_in_use": "việc sử dụng thiết bị",
    "hand_held": "việc cầm thiết bị bằng tay",
    "vehicle_moving": "trạng thái xe đang di chuyển",
    "rail_warning_active": "tín hiệu cảnh báo đường sắt",
    "train_approaching": "tàu đang đến",
    "stopped_before_rail_crossing": "việc dừng trước đường sắt",
    "vehicle_document_type": "loại giấy tờ xe",
    "vehicle_document_present": "việc mang theo giấy tờ xe",
    "reversing": "việc lùi xe",
    "reversing_permitted": "việc được phép lùi",
    "road_marking_present": "vạch kẻ đường",
    "road_marking_instruction": "chỉ dẫn của vạch kẻ đường",
    "road_marking_followed": "việc chấp hành vạch kẻ đường",
    "sign_present": "biển báo",
    "sign_type": "loại biển báo",
    "sign_applicable": "việc áp dụng biển báo",
    "sign_instruction_followed": "việc chấp hành biển báo",
    "seatbelt_available": "việc xe có dây an toàn",
    "seatbelt_used": "việc thắt dây an toàn",
    "speed_limit": "tốc độ tối đa cho phép",
    "traffic_controller_instruction": "hiệu lệnh của người điều khiển giao thông",
    "instruction_applicable": "việc hiệu lệnh được áp dụng",
    "instruction_followed": "việc chấp hành hiệu lệnh",
    "traffic_signal_state": "màu đèn tín hiệu",
    "signal_applicable": "việc tín hiệu được áp dụng",
    "vehicle_movement": "chuyển động của xe",
    "vehicle_stationary": "trạng thái dừng của xe",
    "door_opened": "việc mở cửa xe",
    "door_opening_safe": "mức độ an toàn khi mở cửa",
    "following_distance": "khoảng cách thực tế với xe trước",
    "minimum_safe_distance": "khoảng cách an toàn tối thiểu",
    "lane_change_permitted": "việc được phép chuyển làn",
    "lane_change_signal_used": "tín hiệu chuyển làn",
    "lane_change_safe": "mức độ an toàn khi chuyển làn",
    "maneuver_safe": "mức độ an toàn của thao tác",
    "turn_signal_used": "tín hiệu chuyển hướng",
    "travel_direction": "hướng di chuyển thực tế",
    "allowed_direction": "hướng di chuyển được phép",
    "current_lane": "làn xe đang đi",
    "allowed_lane": "làn xe được phép đi",
}


_BOOLEAN_PHRASES = {
    "child_restraint_used": ("đã sử dụng thiết bị an toàn dành cho trẻ em", "không sử dụng thiết bị an toàn dành cho trẻ em"),
    "measurement_available": ("đã có kết quả đo", "chưa có kết quả đo"),
    "prohibited_substance_detected": ("xét nghiệm dương tính với chất bị cấm", "xét nghiệm không phát hiện chất bị cấm"),
    "driver_license_present": ("có giấy phép lái xe", "không có giấy phép lái xe"),
    "driver_license_valid": ("giấy phép lái xe còn hiệu lực", "giấy phép lái xe không còn hiệu lực"),
    "emergency_lane_in_use": ("đang sử dụng làn dừng khẩn cấp", "không sử dụng làn dừng khẩn cấp"),
    "emergency_condition": ("có tình huống khẩn cấp", "không có tình huống khẩn cấp"),
    "hazard_present": ("có tình huống nguy hiểm", "không có tình huống nguy hiểm"),
    "speed_reduced": ("đã giảm tốc độ", "không giảm tốc độ"),
    "headlights_on": ("đã bật đèn chiếu sáng", "không bật đèn chiếu sáng"),
    "visibility_limited": ("tầm nhìn bị hạn chế", "tầm nhìn không bị hạn chế"),
    "conflicting_vehicle_present": ("có xe xung đột", "không có xe xung đột"),
    "required_yield_satisfied": ("đã nhường đường theo yêu cầu", "không nhường đường theo yêu cầu"),
    "overtaking": ("có thực hiện vượt xe", "không thực hiện vượt xe"),
    "overtaking_safe": ("việc vượt xe bảo đảm an toàn", "việc vượt xe không bảo đảm an toàn"),
    "lead_vehicle_yielded": ("xe phía trước đã nhường đường", "xe phía trước chưa nhường đường"),
    "pedestrian_present": ("có người đi bộ", "không có người đi bộ"),
    "yielded_to_pedestrian": ("đã nhường người đi bộ", "không nhường người đi bộ"),
    "priority_vehicle_signal_active": ("xe ưu tiên đang phát tín hiệu", "xe ưu tiên không phát tín hiệu"),
    "oncoming_vehicle_present": ("có xe đi ngược chiều", "không có xe đi ngược chiều"),
    "overtaking_permitted": ("được phép vượt", "không được phép vượt"),
    "parking_permitted": ("được phép đỗ", "không được phép đỗ"),
    "stopping_permitted": ("được phép dừng", "không được phép dừng"),
    "u_turn_permitted": ("được phép quay đầu", "không được phép quay đầu"),
    "high_beam_on": ("đang bật đèn chiếu xa", "không bật đèn chiếu xa"),
    "low_beam_required": ("đang thuộc trường hợp phải dùng đèn chiếu gần", "không thuộc trường hợp phải dùng đèn chiếu gần"),
    "horn_used": ("có sử dụng còi", "không sử dụng còi"),
    "horn_use_permitted": ("được phép sử dụng còi", "không được phép sử dụng còi"),
    "passenger_exception": ("có ngoại lệ về số người", "không có ngoại lệ về số người"),
    "helmet_worn": ("đã đội mũ bảo hiểm", "không đội mũ bảo hiểm"),
    "helmet_standard_compliant": ("mũ đạt tiêu chuẩn", "mũ không đạt tiêu chuẩn"),
    "helmet_fastened": ("đã cài quai mũ", "chưa cài quai mũ"),
    "stunt_action": ("có thực hiện biểu diễn hoặc lạng lách", "không thực hiện biểu diễn hoặc lạng lách"),
    "vehicle_roadworthy": ("xe bảo đảm an toàn kỹ thuật", "xe không bảo đảm an toàn kỹ thuật"),
    "pedestrian_crossing": ("người đi bộ đang qua đường", "người đi bộ không qua đường"),
    "pedestrian_signal_followed": ("đã chấp hành tín hiệu dành cho người đi bộ", "không chấp hành tín hiệu dành cho người đi bộ"),
    "device_in_use": ("đang sử dụng thiết bị", "không sử dụng thiết bị"),
    "hand_held": ("đang cầm thiết bị bằng tay", "không cầm thiết bị bằng tay"),
    "vehicle_moving": ("xe đang di chuyển", "xe đã dừng"),
    "rail_warning_active": ("tín hiệu cảnh báo đường sắt đang hoạt động", "không có tín hiệu cảnh báo đường sắt"),
    "train_approaching": ("có tàu đang đến", "không có tàu đang đến"),
    "stopped_before_rail_crossing": ("đã dừng trước đường sắt", "chưa dừng trước đường sắt"),
    "vehicle_document_present": ("có mang theo giấy tờ xe", "không mang theo giấy tờ xe"),
    "reversing": ("đang lùi xe", "không lùi xe"),
    "reversing_permitted": ("được phép lùi xe", "không được phép lùi xe"),
    "road_marking_present": ("có vạch kẻ đường", "không có vạch kẻ đường"),
    "road_marking_followed": ("đã chấp hành vạch kẻ đường", "không chấp hành vạch kẻ đường"),
    "sign_present": ("có biển báo", "không có biển báo"),
    "sign_applicable": ("biển báo được áp dụng", "biển báo không được áp dụng"),
    "sign_instruction_followed": ("đã chấp hành chỉ dẫn biển báo", "không chấp hành chỉ dẫn biển báo"),
    "seatbelt_available": ("vị trí có trang bị dây an toàn", "vị trí không trang bị dây an toàn"),
    "seatbelt_used": ("đã thắt dây an toàn", "không thắt dây an toàn"),
    "instruction_applicable": ("hiệu lệnh đang được áp dụng", "hiệu lệnh không được áp dụng"),
    "instruction_followed": ("đã chấp hành hiệu lệnh", "không chấp hành hiệu lệnh"),
    "signal_applicable": ("tín hiệu đang áp dụng cho hướng đi", "tín hiệu không áp dụng cho hướng đi"),
    "vehicle_stationary": ("xe đã dừng", "xe chưa dừng"),
    "door_opened": ("đã mở cửa xe", "không mở cửa xe"),
    "door_opening_safe": ("mở cửa bảo đảm an toàn", "mở cửa không bảo đảm an toàn"),
    "lane_change_permitted": ("được phép chuyển làn", "không được phép chuyển làn"),
    "lane_change_signal_used": ("đã bật tín hiệu chuyển làn", "không bật tín hiệu chuyển làn"),
    "lane_change_safe": ("chuyển làn bảo đảm an toàn", "chuyển làn không bảo đảm an toàn"),
    "maneuver_safe": ("thao tác bảo đảm an toàn", "thao tác không bảo đảm an toàn"),
    "turn_signal_used": ("đã bật tín hiệu chuyển hướng", "không bật tín hiệu chuyển hướng"),
}


def canonical_concept(value: Any) -> str | None:
    """Resolve an ontology ID or documented short alias without fuzzy matching."""
    text = str(value or "").strip()
    upper = text.upper()
    if upper in _REQUIRED_FIELDS_BY_CONCEPT:
        return upper
    return _CONCEPT_ALIASES.get(text.casefold()) or _CONCEPT_ALIASES.get(text.casefold().removeprefix("vio_"))


def _lookup_fact(facts: Dict[str, Any], field: str) -> Any:
    for key in _FIELD_ALIASES.get(field, (field,)):
        if key in facts and facts[key] is not None:
            return facts[key]
    return None


def _conditional_required_fields(concept: str, facts: Dict[str, Any]) -> tuple[str, ...]:
    """Resolve ontology conditional fields that become material for a case."""
    if concept != "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION":
        return ()
    measurement_type = _lookup_fact(facts, "alcohol_measurement_type")
    return ("blood_alcohol_mg_per_100ml",) if measurement_type == "blood" else ("breath_alcohol_mg_per_l",)


def _format_value(value: Any) -> str:
    if isinstance(value, float):
        # Preserve the deterministic lexical representation (notably 55.0 in
        # threshold fixtures) so numeric fact-text validation can round-trip
        # the structured value exactly.
        return str(value)
    return str(value)


def _vehicle_label(value: Any) -> str:
    return {
        "car": "xe ô tô",
        "motorcycle": "xe mô tô",
        "moped": "xe gắn máy",
        "tractor": "xe máy kéo",
        "pedestrian": "người đi bộ",
        "not_applicable": "phương tiện không áp dụng",
        "no_primary_vehicle": "phương tiện không áp dụng",
    }.get(str(value), f"phương tiện loại {value}")


def _actor_label(value: Any) -> str:
    return {
        "driver": "người điều khiển",
        "motorcycle_rider": "người điều khiển",
        "pedestrian": "người đi bộ",
        "passenger": "hành khách",
    }.get(str(value), "người tham gia giao thông")


def _fact_phrase(field: str, value: Any) -> str:
    if field == "child_age":
        return f"trẻ em { _format_value(value) } tuổi"
    if field == "child_height":
        return f"chiều cao của trẻ { _format_value(value) } m"
    if field == "child_seated_front_row":
        return "trẻ ngồi ở hàng ghế trước" if value else "trẻ ngồi ở hàng ghế sau"
    if field in {"measured_speed", "vehicle_speed"}:
        return f"tốc độ đo được {_format_value(value)} km/h"
    if field == "speed_limit":
        return f"tốc độ tối đa cho phép {_format_value(value)} km/h"
    if field == "following_distance":
        return f"khoảng cách thực tế {_format_value(value)} m"
    if field == "minimum_safe_distance":
        return f"khoảng cách an toàn tối thiểu {_format_value(value)} m"
    if field in {"breath_alcohol_mg_per_l", "alcohol_concentration_breath"}:
        return f"nồng độ cồn trong hơi thở {_format_value(value)} mg/l"
    if field in {"blood_alcohol_mg_per_100ml", "alcohol_concentration_blood"}:
        return f"nồng độ cồn trong máu {_format_value(value)} mg/100 ml"
    if field == "passenger_count":
        return f"số người ngồi trên xe là {_format_value(value)} người"
    if field == "stunt_action":
        return "hành vi biểu diễn/lạng lách: có" if value == "wheelie" else f"hành vi biểu diễn/lạng lách: {_format_value(value)}"
    if field == "registration_plate_state":
        state = {"obscured": "bị che khuất hoặc sửa đổi", "clear": "rõ ràng, không bị che khuất"}.get(str(value), _format_value(value))
        return f"tình trạng biển số: {state}"
    if isinstance(value, bool) and field in _BOOLEAN_PHRASES:
        return _BOOLEAN_PHRASES[field][0 if value else 1]
    label = _FIELD_LABELS.get(field, field.replace("_", " "))
    value_map = {
        "breath": "hơi thở",
        "blood": "máu",
        "night": "ban đêm",
        "day": "ban ngày",
        "red": "đỏ",
        "green": "xanh",
        "yellow": "vàng",
        "front": "hàng ghế trước",
        "rear": "hàng ghế sau",
        "car_lane": "làn dành cho ô tô",
        "motorcycle_only": "làn dành cho mô tô, xe gắn máy",
        "forward": "chiều đi được phép",
        "opposite": "chiều ngược lại",
        "no_stopping_zone": "khu vực cấm dừng",
        "no_parking_sign": "khu vực cấm đỗ",
        "permitted_parking_area": "khu vực được phép đỗ",
        "marked_crossing": "vạch qua đường",
        "outside_crossing": "ngoài vị trí qua đường được phép",
        "mobile_phone": "điện thoại di động",
        "registration": "đăng ký xe",
        "expressway": "đường cao tốc",
        "no_u_turn_zone": "nơi có biển cấm quay đầu",
        "turning_left": "rẽ trái",
        "turning_right": "rẽ phải",
        "straight": "đi thẳng",
        "proceed": "tiếp tục đi",
        "stopped": "đã dừng",
        "no_signal": "không có tín hiệu",
        "right": "bên phải",
        "left": "bên trái",
        "stop": "dừng",
        "normal_riding": "đi xe bình thường",
        "parking": "đỗ xe",
        "stopping": "dừng xe",
        "u_turn_permitted_area": "khu vực được phép quay đầu",
        "permitted_stopping_area": "khu vực được phép dừng",
        "permitted_reversing_area": "khu vực được phép lùi",
        "no_entry": "cấm đi vào",
        "solid_line": "vạch liền",
    }
    return f"{label}: {value_map.get(str(value), _format_value(value))}"


def _context(event_date: str, location: str, facts: Dict[str, Any], variant_idx: int = 0) -> str:
    actor = _actor_label(facts.get("actor_type"))
    vehicle = facts.get("vehicle_type")
    if facts.get("actor_type") == "pedestrian":
        subject = actor
    else:
        subject = f"{actor} {_vehicle_label(vehicle)}"
    return f"Ngày {event_date}, tại {location}, {subject} được kiểm tra trong tình huống giao thông."


def _concept_clause(concept: str, required: Iterable[str], facts: Dict[str, Any]) -> str:
    parts: list[str] = []
    for field in required:
        if field in {"actor_type", "vehicle_type"}:
            continue
        value = _lookup_fact(facts, field)
        if value is not None:
            parts.append(_fact_phrase(field, value))
    if not parts:
        # Missing-fact cases are allowed to render an explicit abstention when
        # no non-material field is available. Complete cases still fail closed
        # in ``render_scenario_for_concepts`` before reaching this helper.
        return ""
    return "; ".join(parts)


def render_scenario_for_concepts(
    concepts: Iterable[str],
    family: str,
    variant_idx: int,
    facts: Dict[str, Any],
    event_date: str,
    scenario_type: str = "positive",
) -> Tuple[str, str, str]:
    """Render one or more concepts from structured facts, failing closed."""
    resolved = []
    for value in concepts:
        concept = canonical_concept(value)
        if concept is None:
            raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: unknown concept {value}")
        if concept and concept not in resolved:
            resolved.append(concept)
    if not resolved:
        raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: unknown concept")
    if scenario_type not in {"positive", "negative", "missing_fact", "temporal_negative"}:
        raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: unsupported scenario type {scenario_type}")

    required = []
    for concept in resolved:
        for field in _REQUIRED_FIELDS_BY_CONCEPT[concept]:
            if field not in required:
                required.append(field)
        for field in _conditional_required_fields(concept, facts):
            if field not in required:
                required.append(field)
    missing = [field for field in required if _lookup_fact(facts, field) is None]
    if scenario_type not in {"missing_fact"} and missing:
        raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: missing {','.join(missing)}")

    location = LOCATIONS[variant_idx % len(LOCATIONS)]
    context = _context(event_date, location, facts, variant_idx)
    clauses = []
    for concept in resolved:
        if missing and scenario_type != "missing_fact":
            continue
        concept_fields = list(_REQUIRED_FIELDS_BY_CONCEPT[concept])
        concept_fields.extend(_conditional_required_fields(concept, facts))
        clauses.append(_concept_clause(concept, concept_fields, facts))
    if scenario_type == "missing_fact":
        if not missing:
            raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: no material omission")
        available = "; ".join(clauses)
        omitted = ", ".join(_FIELD_LABELS.get(field, field) for field in missing)
        # State the missing observation, but never state that it is material or
        # announce the resulting legal status.  Materiality is the reviewer's
        # open-world decision under guideline v0.3.
        text = f"{context} Hồ sơ ghi nhận {available or 'sự việc đang được kiểm tra'}; biên bản chưa ghi nhận {omitted}."
        suffix = "MISSING"
    elif scenario_type == "temporal_negative":
        # Keep the event date and the observed facts while removing the
        # renderer's former legal conclusion about the temporal result.  The
        # event date remains the temporal signal; no new "unknown law" fact is
        # invented merely to replace the old conclusion.
        text = f"{context} Hồ sơ ghi nhận {'; '.join(clauses)}."
        suffix = "TEMPORAL_NEG"
    elif scenario_type == "negative":
        text = f"{context} Kết quả kiểm tra xác nhận {'; '.join(clauses)}."
        suffix = "NEG"
    else:
        text = f"{context} Biên bản ghi nhận {'; '.join(clauses)}."
        suffix = "POS"
    prohibited = find_prohibited_patterns(text)
    if prohibited:
        pattern_ids = ",".join(item["pattern_id"] for item in prohibited)
        raise ScenarioRendererUnavailable(
            f"{ScenarioRendererUnavailable.code}: prohibited scenario wording {pattern_ids}"
        )
    concept_token = "_".join(concept.removeprefix("VIO_") for concept in resolved)
    template_id = f"TPL_V73B_{concept_token}_{variant_idx % 3 + 1}_{suffix}"
    family_id = f"FAM_{family.upper()}"
    return text, template_id, family_id


def render_scenario_text(
    family: str,
    variant_idx: int,
    facts: Dict[str, Any],
    event_date: str,
    scenario_type: str = "positive",
) -> Tuple[str, str, str]:
    """Compatibility wrapper for existing builders plus fail-closed families.

    Existing diagnostic builders may call this function before their facts are
    enriched.  Complete concept-aware calls use the Phase 7.3b renderer; the
    legacy family renderer is retained only for that short construction phase.
    Final benchmark cases are always re-rendered through
    :func:`render_scenario_for_concepts` by ``BenchmarkCaseBuilder``.
    """
    supported_families = {
        "speed", "alcohol_and_substances", "safety_equipment", "traffic_signal",
        "lane_and_direction", "stopping_and_parking", "driver_distraction",
        "driver_documents", "special_maneuvers", "intersection_and_right_of_way",
        "overtaking", "pedestrian_and_crossing", "road_sign_compliance",
        "vehicle_condition", "vehicle_documents",
    }
    if family not in supported_families:
        raise ScenarioRendererUnavailable(f"{ScenarioRendererUnavailable.code}: unsupported family {family}")
    hint = facts.get("concept_hint")
    concept = canonical_concept(hint)
    if concept:
        required = _REQUIRED_FIELDS_BY_CONCEPT[concept]
        complete = all(field in {"actor_type", "vehicle_type"} or _lookup_fact(facts, field) is not None for field in required)
        # Diagnostic builders may call this compatibility wrapper before their
        # post-generation repair has materialised conditional facts.  Keep
        # that construction step on the legacy family template; the repaired
        # case is always rendered through ``render_scenario_for_concepts``.
        if complete and scenario_type != "missing_fact":
            return render_scenario_for_concepts((concept,), family, variant_idx, facts, event_date, scenario_type)
    return _legacy_render_scenario_text(family, variant_idx, facts, event_date, scenario_type)
