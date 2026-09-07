"""Deterministic scenario-text versus structured-fact completeness audit."""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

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
    "measured_speed": ("measured_speed", "vehicle_speed"),
    "speed_limit": ("speed_limit",),
    "alcohol_measurement_type": ("alcohol_measurement_type", "measurement"),
    "measurement_available": ("measurement_available", "measurement", "breath_alcohol_mg_per_l"),
    "pedestrian_present": ("pedestrian_present",),
    "yielded_to_pedestrian": ("yielded_to_pedestrian",),
    "vehicle_movement": ("vehicle_movement", "vehicle_moving"),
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
    expected_ids = list(case.get("expected", {}).get("violation_ids", []))
    if expected_ids:
        return expected_ids
    hint = str(case.get("structured_facts", {}).get("concept_hint", ""))
    mapped = _CONCEPT_HINT_MAP.get(_fold(hint))
    return [mapped] if mapped else []


def _field_rendered(field: str, value: Any, text: str) -> bool:
    folded = _fold(text)
    if value is None:
        return False
    if field == "actor_type":
        # A scenario describing a moving/controlled vehicle explicitly entails
        # a driver even when the Vietnamese sentence omits the noun "driver".
        return any(token in folded for token in ("nguoi lai xe", "nguoi dieu khien", "tai xe", "nguoi di bo", "phat hien xe", "xe o to", "xe mo to"))
    if field == "vehicle_type":
        return any(token in folded for token in ("o to", "mo to", "xe gan may", "xe may", "nguoi di bo"))
    if field == "child_age":
        return bool(re.search(r"\b\d+(?:[.,]\d+)?\s*tuoi\b", folded))
    if field == "child_height":
        return bool(re.search(r"\b\d+(?:[.,]\d+)?\s*m(?:et)?\b", folded))
    if field == "child_seated_front_row":
        return any(token in folded for token in ("hang ghe dau", "ghe phu", "cung hang ghe voi nguoi lai", "hang ghe voi nguoi lai"))
    if field == "child_restraint_used":
        return any(token in folded for token in ("thiet bi an toan", "ghe chuyen dung", "ghe an toan", "bao ve"))
    if field in {"vehicle_speed", "speed_limit"}:
        return bool(re.search(r"\b\d+(?:[.,]\d+)?\s*km/?h\b", folded))
    if field in {"traffic_signal_state", "signal_state"}:
        return any(token in folded for token in ("den do", "den xanh", "den vang", "den tin hieu"))
    if field in {"breath_alcohol_mg_per_l", "alcohol_measurement_type", "measurement_available"}:
        return "nong do con" in folded or "mg/l" in folded or "miligam" in folded
    if field in {"driver_license_present", "license_valid", "license_class", "required_license_class"}:
        return any(token in folded for token in ("giay phep lai xe", "gplx", "bang lai", "hang bang"))
    if field in {"current_lane", "allowed_lane"}:
        return "lan" in folded
    if field in {"vehicle_movement", "vehicle_moving"}:
        return any(token in folded for token in ("tiep tuc cho xe", "cho xe chay", "xe di", "luu thong", "di chuyen", "chay tren duong"))
    if field in {"travel_direction", "allowed_direction"}:
        return any(token in folded for token in ("nguoc chieu", "duong mot chieu", "chieu di"))
    if field in {"pedestrian_present", "yielded_to_pedestrian"}:
        return "nguoi di bo" in folded or "qua duong" in folded or "nhuong" in folded
    if field in {"phone_used", "phone_use", "device_used"}:
        return "dien thoai" in folded or "thiet bi dien tu" in folded
    if field in {"seatbelt_used", "seat_belt_used"}:
        return "day dai" in folded or "day an toan" in folded
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        normalized = str(value).replace(".", ",")
        return normalized in folded or str(value) in folded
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
    return bool(
        expected.get("status") == "insufficient_facts"
        or "missing_fact_case" in tags
        or "missing_fact_pair" in tags
        or expected.get("missing_facts")
    )


def audit_case(case: Mapping[str, Any], ontology: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    ontology = ontology or load_ontology()
    scenario = str(case.get("scenario", ""))
    facts = case.get("structured_facts", {}) if isinstance(case.get("structured_facts"), Mapping) else {}
    concepts = _target_concepts(case)
    required = sorted(_required_fields(concepts, ontology))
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
    mismatch = bool(missing_from_text or generic_fallback or placeholder_residue or contradictions)
    if intentional:
        classification = "INTENTIONAL_INSUFFICIENT_FACTS"
    elif mismatch and (generic_fallback or placeholder_residue or core_missing):
        classification = "GENERATION_DEFECT"
    elif expected_status == "no_violation":
        classification = "VALID_NEGATIVE"
    elif expected_status in {"violation", "multiple_violations"}:
        # Source Gold is audited against the rendered legal facts and is
        # protected from mutation; its provenance records may not enumerate
        # every fact that is explicit in the source-derived prose. Generated
        # candidates, however, must carry the required fact assignment.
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
        "generic_fallback_detected": generic_fallback,
        "template_placeholder_residue": placeholder_residue,
        "classification": classification,
        "source_gold_protected": source_gold,
        "audit_note": (
            "Source Gold row is protected; defect is reported for explicit adjudication."
            if source_gold and classification == "GENERATION_DEFECT" else None
        ),
    }


def audit_cases(cases: Iterable[Mapping[str, Any]], ontology: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    ontology = ontology or load_ontology()
    results = [audit_case(case, ontology) for case in cases]
    concept_summary: dict[str, dict[str, int]] = {
        concept: {key: 0 for key in ("case_count", "valid_positive", "valid_negative", "intentional_insufficient", "generation_defect", "scenario_structured_mismatch")}
        for concept in ontology
    }
    for result in results:
        classes = {
            "VALID_POSITIVE": "valid_positive",
            "VALID_NEGATIVE": "valid_negative",
            "INTENTIONAL_INSUFFICIENT_FACTS": "intentional_insufficient",
            "GENERATION_DEFECT": "generation_defect",
        }
        for concept in result["target_concepts"]:
            bucket = concept_summary.setdefault(concept, {key: 0 for key in ("case_count", "valid_positive", "valid_negative", "intentional_insufficient", "generation_defect", "scenario_structured_mismatch")})
            bucket["case_count"] += 1
            bucket[classes[result["classification"]]] += 1
            bucket["scenario_structured_mismatch"] += int(result["structured_text_mismatch"])
    class_counts = Counter(result["classification"] for result in results)
    defects = [result for result in results if result["classification"] == "GENERATION_DEFECT"]
    child_defects = [result for result in defects if "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in result["target_concepts"]]
    source_gold_defects = [result for result in defects if result["source_gold_protected"]]
    return {
        "benchmark_cases_audited": len(results),
        "classification_counts": dict(sorted(class_counts.items())),
        "valid_positive": class_counts.get("VALID_POSITIVE", 0),
        "valid_negative": class_counts.get("VALID_NEGATIVE", 0),
        "intentional_insufficient": class_counts.get("INTENTIONAL_INSUFFICIENT_FACTS", 0),
        "generation_defects": class_counts.get("GENERATION_DEFECT", 0),
        "concepts_audited": len(ontology),
        "concept_summary": dict(sorted(concept_summary.items())),
        "defect_gap_list": defects,
        "child_restraint_defects": child_defects,
        "source_gold_defects": source_gold_defects,
        "source_gold_protected": True,
        "results": results,
    }
