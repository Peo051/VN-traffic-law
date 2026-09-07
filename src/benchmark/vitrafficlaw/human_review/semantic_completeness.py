"""Deterministic scenario-text versus structured-fact completeness audit."""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

from ..scenario_templates import (
    _BOOLEAN_PHRASES,
    _FIELD_ALIASES as RENDERER_FIELD_ALIASES,
    _conditional_required_fields,
    canonical_concept,
    render_scenario_for_concepts,
    ScenarioRendererUnavailable,
)

ROOT = Path(__file__).resolve().parents[4]
ONTOLOGY_PATH = ROOT / "ontology" / "violation_concepts.jsonl"

GENERIC_FALLBACK_MARKERS = (
    "ghi nhận các thông số vận hành",
    "ghi nhan cac thong so van hanh",
    "biến thể dữ liệu hiện trường",
    "bien the du lieu hien truong",
)
_CONCEPT_HINT_MAP = {
    "child_restraint": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
    "vio_child_restraint_noncompliance": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
    "speed": "VIO_SPEED_EXCEED_LIMIT",
    "alcohol": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "vio_fail_yield_to_pedestrian": "VIO_FAIL_YIELD_TO_PEDESTRIAN",
}
_FACT_ALIASES = {
    field: tuple(dict.fromkeys((field,) + tuple(aliases)))
    for field, aliases in RENDERER_FIELD_ALIASES.items()
}
_FACT_ALIASES.update(
    {
        "measured_speed": ("measured_speed", "vehicle_speed"),
        "vehicle_speed": ("vehicle_speed", "measured_speed"),
        "speed_limit": ("speed_limit",),
        "alcohol_measurement_type": ("alcohol_measurement_type", "measurement_type", "measurement"),
        "measurement_available": ("measurement_available", "measurement", "breath_alcohol_mg_per_l", "blood_alcohol_mg_per_100ml"),
        "phone_used_while_driving": ("phone_used_while_driving", "device_in_use"),
        "seatbelt_used": ("seatbelt_used", "driver_seatbelt_fastened"),
        "current_lane": ("current_lane", "lane_current"),
        "allowed_lane": ("allowed_lane", "lane_allowed"),
    }
)

_VALUE_TEXT_ALIASES = {
    "night": ("ban đêm", "ban dem"),
    "day": ("ban ngày", "ban ngay"),
    "breath": ("hơi thở", "hoi tho"),
    "blood": ("trong máu", "trong mau"),
    "mobile_phone": ("điện thoại di động", "dien thoai di dong"),
    "turning_left": ("rẽ trái", "re trai"),
    "turning_right": ("rẽ phải", "re phai"),
    "u_turn": ("quay đầu", "quay dau"),
    "no_stopping_zone": ("khu vực cấm dừng", "khu vuc cam dung"),
    "no_parking_sign": ("khu vực cấm đỗ", "khu vuc cam do"),
    "permitted_parking_area": ("khu vực được phép đỗ", "khu vuc duoc phep do"),
    "permitted_stopping_area": ("khu vực được phép dừng", "khu vuc duoc phep dung"),
    "permitted_reversing_area": ("khu vực được phép lùi", "khu vuc duoc phep lui"),
    "no_u_turn_zone": ("nơi có biển cấm quay đầu", "noi co bien cam quay dau"),
    "marked_crossing": ("vạch qua đường", "vach qua duong"),
    "outside_crossing": ("ngoài vị trí qua đường được phép", "ngoai vi tri qua duong duoc phep"),
    "car_lane": ("làn dành cho ô tô", "lan danh cho o to"),
    "motorcycle_only": ("làn dành cho mô tô, xe gắn máy", "lan danh cho mo to"),
    "forward": ("chiều đi được phép", "chieu di duoc phep"),
    "opposite": ("chiều ngược lại", "chieu nguoc lai"),
    "proceed": ("tiếp tục đi", "tiep tuc di"),
    "stopped": ("đã dừng", "da dung"),
    "no_signal": ("không có tín hiệu", "khong co tin hieu"),
    "right": ("bên phải", "ben phai"),
    "left": ("bên trái", "ben trai"),
    "registration": ("đăng ký xe", "dang ky xe"),
    "solid_line": ("vạch liền", "vach lien"),
    "no_entry": ("cấm đi vào", "cam di vao"),
    "speed_limit": ("giới hạn tốc độ", "gioi han toc do"),
    "stop": ("dừng", "dung"),
    "red": ("đỏ", "do"),
    "green": ("xanh", "xanh"),
    "yellow": ("vàng", "vang"),
    "obscured": ("che khuất", "che khuat"),
    "clear": ("rõ ràng", "ro rang"),
    "normal_riding": ("đi xe bình thường", "di xe binh thuong"),
    "parking": ("đỗ xe", "do xe"),
    "stopping": ("dừng xe", "dung xe"),
    "u_turn_permitted_area": ("khu vực được phép quay đầu", "khu vuc duoc phep quay dau"),
    "expressway": ("đường cao tốc", "duong cao toc"),
    "wheelie": ("biểu diễn/lạng lách", "bieu dien/lang lach"),
}


def _fold(value: Any) -> str:
    text = str(value or "").casefold()
    text = text.replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return re.sub(r"\s+", " ", text)


def load_ontology(path: Path = ONTOLOGY_PATH) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            result[row["violation_id"]] = row
    return result


def _target_concepts(case: Mapping[str, Any]) -> list[str]:
    concepts: list[str] = []
    for value in case.get("expected", {}).get("violation_ids", []):
        resolved = canonical_concept(value)
        if resolved and resolved not in concepts:
            concepts.append(resolved)
    facts = case.get("structured_facts", {})
    hint = str(facts.get("concept_hint", ""))
    mapped = canonical_concept(hint) or _CONCEPT_HINT_MAP.get(_fold(hint))
    if mapped and mapped not in concepts:
        concepts.append(mapped)
    haystack = f"{case.get('case_id', '')} {' '.join(case.get('diagnostic_tags', []))}".casefold()
    token_map = (
        ("child", "VIO_CHILD_RESTRAINT_NONCOMPLIANCE"),
        ("alcohol", "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"),
        ("substance", "VIO_DRIVE_WITH_PROHIBITED_SUBSTANCE"),
        ("speed", "VIO_SPEED_EXCEED_LIMIT"),
        ("wrong_lane", "VIO_WRONG_LANE"),
        ("wrong_direction", "VIO_WRONG_DIRECTION"),
        ("stopping", "VIO_ILLEGAL_STOPPING"),
        ("parking", "VIO_ILLEGAL_PARKING"),
    )
    if not concepts:
        for token, concept in token_map:
            if token in haystack:
                concepts.append(concept)
                break
    return concepts


def _field_rendered(field: str, value: Any, text: str) -> bool:
    folded = _fold(text)
    if value is None:
        return False
    if isinstance(value, bool) and field in _BOOLEAN_PHRASES:
        positive, negative = (_fold(phrase) for phrase in _BOOLEAN_PHRASES[field])
        # Negated phrases often contain the affirmative phrase as a suffix.
        # Remove the complete negative span before accepting the positive.
        return positive in folded.replace(negative, "") if value else negative in folded
    if field == "actor_type":
        # A scenario describing a moving/controlled vehicle explicitly entails
        # a driver even when the Vietnamese sentence omits the noun "driver".
        return any(token in folded for token in ("nguoi lai xe", "nguoi dieu khien", "tai xe", "nguoi di bo", "phat hien xe", "xe o to", "xe mo to"))
    if field == "vehicle_type":
        return any(token in folded for token in ("o to", "mo to", "xe gan may", "xe may", "nguoi di bo"))
    if field == "child_age":
        return bool(re.search(rf"\b{re.escape(str(value)).replace(chr(92) + '.', '[.,]')}\s*tuoi\b", folded))
    if field == "child_height":
        return bool(re.search(rf"\b{re.escape(str(value)).replace(chr(92) + '.', '[.,]')}\s*m(?:et)?\b", folded))
    if field == "child_seated_front_row":
        return any(token in folded for token in ("hang ghe dau", "hang ghe truoc", "hang ghe sau", "ghe phu", "cung hang ghe voi nguoi lai", "hang ghe voi nguoi lai"))
    if field == "child_restraint_used":
        return any(token in folded for token in ("thiet bi an toan", "ghe chuyen dung", "ghe an toan", "bao ve"))
    if field in {"vehicle_speed", "measured_speed", "speed_limit"}:
        number = re.escape(str(value)).replace(r"\.", "[.,]")
        return bool(re.search(rf"\b{number}\s*km/?h\b", folded))
    if field in {"traffic_signal_state", "signal_state"}:
        return any(token in folded for token in ("den do", "den xanh", "den vang", "den tin hieu"))
    if field in {"breath_alcohol_mg_per_l", "blood_alcohol_mg_per_100ml"}:
        return bool(re.search(r"\b\d+(?:[.,]\d+)?\s*mg", folded)) and ("nong do con" in folded or "mg/l" in folded or "mg/100" in folded)
    if field == "alcohol_measurement_type":
        return any(token in folded for token in ("phuong phap do", "hoi tho", "trong mau", "mg/l", "mg/100"))
    if field == "measurement_available":
        return any(token in folded for token in ("ket qua do", "chua co ket qua do", "nong do con"))
    if field in {"driver_license_present", "driver_license_valid", "driver_license_class", "required_license_class"}:
        return any(token in folded for token in ("giay phep lai xe", "gplx", "bang lai", "hang giay phep", "hang bang"))
    if field in {"current_lane", "allowed_lane"}:
        return "lan" in folded
    if field in {"vehicle_movement", "vehicle_moving"}:
        return any(token in folded for token in ("tiep tuc cho xe", "tiep tuc di", "cho xe chay", "xe di", "luu thong", "di chuyen", "chay tren duong"))
    if field in {"travel_direction", "allowed_direction"}:
        return any(token in folded for token in ("nguoc chieu", "duong mot chieu", "chieu di"))
    if field in {"pedestrian_present", "yielded_to_pedestrian"}:
        return "nguoi di bo" in folded or "qua duong" in folded or "nhuong" in folded
    if field in {"phone_used", "phone_use", "device_used"}:
        return "dien thoai" in folded or "thiet bi dien tu" in folded
    if field in {"seatbelt_used", "seat_belt_used"}:
        return "day dai" in folded or "day an toan" in folded
    if isinstance(value, bool):
        phrases = _BOOLEAN_PHRASES.get(field)
        if phrases:
            return _fold(phrases[0 if value else 1]) in folded
        return False
    if isinstance(value, (int, float)):
        if field in {"following_distance", "minimum_safe_distance", "child_height"}:
            number = f"{value:g}".replace(".", "[.,]")
            unit = "m" if field != "child_height" else "m(?:et)?"
            if re.search(rf"\b{number}\s*{unit}\b", folded):
                return True
        normalized = str(value).replace(".", ",")
        return normalized in folded or str(value) in folded
    if isinstance(value, str):
        aliases = _VALUE_TEXT_ALIASES.get(value, ())
        if any(_fold(alias) in folded for alias in aliases):
            return True
    return _fold(value) in folded


def _required_fields(concepts: Iterable[str], ontology: Mapping[str, Mapping[str, Any]]) -> set[str]:
    fields: set[str] = set()
    for concept in concepts:
        row = ontology.get(concept, {})
        fields.update(row.get("fact_requirements", {}).get("required", []))
    return fields


def _fact_contradictions(facts: Mapping[str, Any], text: str) -> list[str]:
    """Detect high-confidence boolean contradictions, not legal inference."""
    folded = _fold(text)
    negatives = {
        "child_restraint_used": ("khong su dung thiet bi", "khong co thiet bi", "khong duoc trang bi"),
        "seatbelt_used": ("khong that day", "khong co day an toan"),
        "device_in_use": ("khong su dung dien thoai", "khong cam dien thoai"),
        "hand_held": ("khong cam", "khong cam nam"),
        "yielded_to_pedestrian": ("khong nhuong", "khong giam toc"),
        "driver_license_present": ("khong co giay phep", "chua tung duoc cap", "khong xuat trinh"),
    }
    positives = {
        "child_restraint_used": ("duoc trang bi", "ghe chuyen dung", "thiet bi an toan"),
        "seatbelt_used": ("that day", "day an toan"),
        "device_in_use": ("su dung dien thoai", "cam va su dung dien thoai"),
        "hand_held": ("cam tay", "cam nam"),
        "yielded_to_pedestrian": ("nhuong duong", "giam toc do va nhuong"),
        "driver_license_present": ("co giay phep", "xuat trinh giay phep"),
    }
    contradictions: list[str] = []
    for field, value in facts.items():
        if not isinstance(value, bool) or field not in negatives:
            continue
        has_negative = any(token in folded for token in negatives[field])
        has_positive = any(token in folded for token in positives[field])
        if value and has_negative and not has_positive:
            contradictions.append(field)
        if value is False and has_positive and not has_negative:
            contradictions.append(field)
    return contradictions


def _intentional_missing(case: Mapping[str, Any]) -> bool:
    expected = case.get("expected", {})
    tags = set(case.get("diagnostic_tags", []))
    generation = case.get("generation", {}) if isinstance(case.get("generation"), Mapping) else {}
    explicit_omissions = generation.get("omitted_material_fact_keys") or generation.get("omitted_material_facts")
    return bool(
        expected.get("status") == "insufficient_facts"
        and (
            explicit_omissions
            or "missing_fact_case" in tags
            or "missing_fact_pair" in tags
            or expected.get("missing_facts")
        )
    )


def _trace_errors(case: Mapping[str, Any], concepts: list[str], required: list[str]) -> list[str]:
    """Verify the exact, versioned renderer contract as well as lexical checks.

    Round-tripping the full text rejects injected facts, wrong values/actors,
    dates and polarity that a keyword test alone cannot detect. It does not
    establish legal correctness; that is checked independently against rules.
    """
    generation = case.get("generation") or {}
    if generation.get("scenario_renderer_id") != "vitrafficlaw.concept_renderer":
        return []
    facts = dict(case.get("structured_facts") or {})
    omissions = sorted(field for field in required if not any(facts.get(key) is not None for key in _FACT_ALIASES.get(field, (field,))))
    errors = []
    if sorted(generation.get("omitted_material_fact_keys", [])) != omissions:
        errors.append("omitted_fact_trace_mismatch")
    if sorted(generation.get("rendered_fact_keys", [])) != sorted(set(required) - set(omissions)):
        errors.append("rendered_fact_trace_mismatch")
    status = case.get("expected", {}).get("status")
    role = "missing_fact" if status == "insufficient_facts" else "negative" if status == "no_violation" else "positive"
    if role == "negative" and "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in concepts:
        age, height = facts.get("child_age"), facts.get("child_height")
        if isinstance(age, (int, float)) and isinstance(height, (int, float)) and age < 10 and height < 1.35 and str(case.get("event_date", "")) < "2026-01-01":
            role = "temporal_negative"
    variant = sum(ord(char) for char in str(case.get("case_id", ""))) % 1000
    family = str(generation.get("scenario_family_id", "")).removeprefix("FAM_").lower()
    try:
        rendered, template, _ = render_scenario_for_concepts(concepts, family, variant, facts, str(case.get("event_date", "")), role)
        if case.get("scenario") != rendered:
            errors.append("renderer_round_trip_mismatch")
        if generation.get("template_id") != template:
            errors.append("template_trace_mismatch")
    except ScenarioRendererUnavailable as exc:
        errors.append(str(exc))
    if generation.get("renderer_version") != "0.2.0":
        errors.append("unsupported_renderer_version")
    return errors


def audit_case(case: Mapping[str, Any], ontology: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    ontology = ontology or load_ontology()
    scenario = str(case.get("scenario", ""))
    facts = case.get("structured_facts", {}) if isinstance(case.get("structured_facts"), Mapping) else {}
    concepts = _target_concepts(case)
    required = sorted(_required_fields(concepts, ontology))
    for concept in concepts:
        if concept == "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION":
            measurement_type = facts.get("alcohol_measurement_type", facts.get("measurement_type"))
            required.extend(_conditional_required_fields(concept, {"alcohol_measurement_type": measurement_type}))
    required = sorted(set(required))
    def fact_value(field: str) -> Any:
        for key in _FACT_ALIASES.get(field, (field,)):
            if key in facts and facts.get(key) is not None:
                return facts[key]
        # Measurement type/availability can be proven by explicit numeric
        # alcohol facts even when the generator stores only the measurement.
        return None

    rendered = sorted(field for field in required if _field_rendered(field, fact_value(field), scenario) or (field == "measurement_available" and _field_rendered("alcohol_measurement_type", True, scenario)))
    structured_present = sorted(field for field in required if fact_value(field) is not None)
    missing_from_text = sorted(set(structured_present) - set(rendered))
    generic_fallback = any(marker in _fold(scenario) for marker in GENERIC_FALLBACK_MARKERS)
    placeholder_residue = "bien the du lieu hien truong" in _fold(scenario)
    intentional = _intentional_missing(case)
    expected_status = case.get("expected", {}).get("status")
    source_gold = case.get("case_origin") == "source_derived_gold"
    # A generator may intentionally omit a field from structured_facts for a
    # negative or abstention case.  Such an omission is not evidence that the
    # renderer dropped data.  A defect is established when a known structured
    # value (or a non-empty fallback/placeholder) is not communicated.
    core_missing = sorted(set(structured_present) - set(rendered))
    structured_required_missing = sorted(set(required) - set(structured_present))
    contradictions = _fact_contradictions(facts, scenario)
    trace_errors = _trace_errors(case, concepts, required)
    # Generated positive and negative cases must carry every material fact;
    # this closes the former generic-authority loophole even when the text is
    # otherwise fluent. Source Gold is independently protected and reported in
    # its own bucket rather than being counted as an upstream defect.
    generated_required_gap = bool(structured_required_missing) if not source_gold and not intentional else False
    meaningful_omission = bool(
        intentional and structured_required_missing and concepts
        # Actor/vehicle context plus an explicit uncertainty statement is a
        # meaningful abstention even when the one required material predicate
        # for a concept (for example license presence) is precisely what is
        # unknown.  Generic authority filler is still rejected separately.
        and rendered
        and not generic_fallback
        and any(token in _fold(scenario) for token in ("chua xac dinh", "chua xac minh", "chua ghi", "chua co", "khong ghi nhan"))
    )
    mismatch = bool(missing_from_text or generic_fallback or placeholder_residue or contradictions or generated_required_gap or trace_errors)
    if not source_gold and (not concepts or (expected_status == "insufficient_facts" and not meaningful_omission)):
        mismatch = True
    if source_gold and mismatch:
        classification = "SOURCE_GOLD_DEFECT"
    elif meaningful_omission and not mismatch:
        classification = "INTENTIONAL_INSUFFICIENT_FACTS"
    elif mismatch:
        classification = "GENERATION_DEFECT"
    elif expected_status == "no_violation":
        classification = "VALID_NEGATIVE"
    elif expected_status in {"violation", "multiple_violations"}:
        effective_structured_missing = [] if source_gold else structured_required_missing
        classification = "VALID_POSITIVE" if not core_missing and not effective_structured_missing else "GENERATION_DEFECT"
    else:
        classification = "VALID_NEGATIVE" if not core_missing else "GENERATION_DEFECT"
    return {
        "case_id": case.get("case_id"),
        "case_origin": case.get("case_origin"),
        "target_concepts": concepts,
        "expected_status": expected_status,
        "required_fact_groups": required,
        "structured_facts_present": structured_present,
        "rendered_fact_groups": rendered,
        "missing_rendered_facts": core_missing,
        "missing_structured_required_facts": structured_required_missing,
        "structured_text_mismatch": mismatch,
        "fact_contradictions": contradictions,
        "renderer_trace_errors": trace_errors,
        "generic_fallback_detected": generic_fallback,
        "template_placeholder_residue": placeholder_residue,
        "classification": classification,
        "source_gold_protected": source_gold,
        "audit_note": (
            "Source Gold row is protected; defect is reported for explicit adjudication."
            if source_gold and classification == "SOURCE_GOLD_DEFECT" else None
        ),
    }


def audit_cases(cases: Iterable[Mapping[str, Any]], ontology: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    ontology = ontology or load_ontology()
    results = [audit_case(case, ontology) for case in cases]
    concept_summary: dict[str, dict[str, int]] = {
        concept: {key: 0 for key in ("case_count", "valid_positive", "valid_negative", "intentional_insufficient", "generation_defect", "source_gold_defect", "scenario_structured_mismatch")}
        for concept in ontology
    }
    for result in results:
        classes = {
            "VALID_POSITIVE": "valid_positive",
            "VALID_NEGATIVE": "valid_negative",
            "INTENTIONAL_INSUFFICIENT_FACTS": "intentional_insufficient",
            "GENERATION_DEFECT": "generation_defect",
            "SOURCE_GOLD_DEFECT": "source_gold_defect",
        }
        for concept in result["target_concepts"]:
            bucket = concept_summary.setdefault(concept, {key: 0 for key in ("case_count", "valid_positive", "valid_negative", "intentional_insufficient", "generation_defect", "source_gold_defect", "scenario_structured_mismatch")})
            bucket["case_count"] += 1
            bucket[classes[result["classification"]]] += 1
            bucket["scenario_structured_mismatch"] += int(result["structured_text_mismatch"])
    class_counts = Counter(result["classification"] for result in results)
    defects = [result for result in results if result["classification"] == "GENERATION_DEFECT"]
    child_defects = [result for result in defects if "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in result["target_concepts"]]
    source_gold_defects = [result for result in results if result["classification"] == "SOURCE_GOLD_DEFECT"]
    return {
        "benchmark_cases_audited": len(results),
        "classification_counts": dict(sorted(class_counts.items())),
        "valid_positive": class_counts.get("VALID_POSITIVE", 0),
        "valid_negative": class_counts.get("VALID_NEGATIVE", 0),
        "intentional_insufficient": class_counts.get("INTENTIONAL_INSUFFICIENT_FACTS", 0),
        "generation_defects": class_counts.get("GENERATION_DEFECT", 0),
        "source_gold_defect_count": class_counts.get("SOURCE_GOLD_DEFECT", 0),
        "concepts_audited": len(ontology),
        "concept_summary": dict(sorted(concept_summary.items())),
        "defect_gap_list": defects,
        "child_restraint_defects": child_defects,
        "source_gold_defects": source_gold_defects,
        "source_gold_protected": True,
        "results": results,
    }
