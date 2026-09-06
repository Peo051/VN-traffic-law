"""Linguistic templates for generating natural Vietnamese traffic incident scenarios.

Designed to prevent label leakage while supporting diverse lexical variants and
guaranteeing 100% text-fact consistency.
"""

from typing import Dict, Any, Tuple, Optional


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


def render_scenario_text(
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
