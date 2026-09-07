"""Normalize heterogeneous pilot annotations without mutating raw evidence.

The normalizer is deliberately conservative.  A value is mapped only when an
explicit alias or a structurally complete citation is available.  Unknown
values are retained in ``unmapped_raw_values`` and accompanied by a warning so
that a downstream adjudicator can inspect the original evidence.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[4]
ONTOLOGY_PATH = ROOT / "ontology" / "violation_concepts.jsonl"

STATUSES = {"violation", "no_violation", "insufficient_facts", "multiple_violations"}
_STATUS_ALIASES = {
    "violation": "violation",
    "co_violation": "violation",
    "no_violation": "no_violation",
    "no violation": "no_violation",
    "insufficient_facts": "insufficient_facts",
    "insufficient facts": "insufficient_facts",
    "multiple_violations": "multiple_violations",
    "multiple violations": "multiple_violations",
    "violation_supported": "violation",
    "supported_violation": "violation",
    "no_supported_violation": "no_violation",
    "no supported violation": "no_violation",
}

_ACTOR_ALIASES = {
    "driver": "driver",
    "nguoi lai xe": "driver",
    "nguoi dieu khien xe o to": "driver",
    "nguoi dieu khien xe mo to": "motorcycle_rider",
    "nguoi dieu khien": "driver",
    "tai xe o to": "driver",
    "tai xe": "driver",
    "motorcycle_rider": "motorcycle_rider",
    "pedestrian": "pedestrian",
    "nguoi di bo": "pedestrian",
}
_VEHICLE_ALIASES = {
    "car": "car",
    "o to": "car",
    "o to con": "car",
    "xe o to con": "car",
    "o to ban tai": "car",
    "xe o to ban tai": "car",
    "motorcycle": "motorcycle",
    "mo to": "motorcycle",
    "xe mo to": "motorcycle",
    "xe mo to tay ga": "motorcycle",
    "moped": "moped",
    "xe gan may": "moped",
    "pedestrian": "pedestrian",
    "not_applicable": "not_applicable",
}

_POINT_RE = re.compile(r"(?<!\d)(\d{1,2})(?:\s*điểm|\s*diem)?", re.IGNORECASE)
_SUSPENSION_TERMS = ("tước", "tuoc", "đình chỉ", "dinh chi", "thu hồi", "thu hoi")
_DOC_ALIASES = {
    "luat 36/2024/qh15": "LAW_36_2024",
    "luat trat tu, an toan giao thong duong bo 36/2024/qh15": "LAW_36_2024",
    "nghi dinh 168/2024/nd-cp": "ND_168_2024",
    "nghi dinh 238/2025/nd-cp": "ND_238_2026",
    "nd 168/2024/nd-cp": "ND_168_2024",
    "luat 118/2025/qh15": "LAW_118_2025",
}
_R02_VIOLATION_ALIASES = {
    "alcohol_breath_0.25_to_0.4mg": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "alcohol_breath_over_0.4mg": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "driver_no_seatbelt": "VIO_SEATBELT_NONCOMPLIANCE",
    "illegal_parking_no_parking_sign": "VIO_ILLEGAL_PARKING",
    "illegal_stopping_no_stopping_sign": "VIO_ILLEGAL_STOPPING",
    "motorcycle_fail_yield_pedestrian_crosswalk": "VIO_FAIL_YIELD_TO_PEDESTRIAN",
    "no_drivers_license": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
    "wrong_class_license": "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS",
    "wrong_lane": "VIO_WRONG_LANE",
    "wrong_lane_into_motorbike_lane": "VIO_WRONG_LANE",
    "wrong_way_one_way_street": "VIO_WRONG_DIRECTION",
    "car_breath_alcohol_le_0_25": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "motorcycle_breath_alcohol_0_25_to_0_4": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "moped_breath_alcohol_gt_0_4": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "motorcycle_no_driver_license": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
    "car_no_driver_license": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
    "car_speeding_10_to_20": "VIO_SPEED_EXCEED_LIMIT",
    "car_handheld_phone_while_moving": "VIO_PHONE_USE_WHILE_DRIVING",
    "car_driver_license_not_effective": "VIO_DRIVE_WITH_INVALID_LICENSE",
    "motorcycle_driver_license_not_effective": "VIO_DRIVE_WITH_INVALID_LICENSE",
}
_NATURAL_VIOLATION_ALIASES = {
    "co nong do con trong khi tho": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "khong that day dai an toan": "VIO_SEATBELT_NONCOMPLIANCE",
    "dung xe tai noi co bien p.130": "VIO_ILLEGAL_STOPPING",
    "do xe tai noi co bien p.131": "VIO_ILLEGAL_PARKING",
    "khong giam toc do khong nhuong de bao dam an toan khi nguoi di bo": "VIO_FAIL_YIELD_TO_PEDESTRIAN",
    "di khong dung lan duong": "VIO_WRONG_LANE",
    "di nguoc chieu": "VIO_WRONG_DIRECTION",
    "khong co giay phep lai xe": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
    "gplx nhung khong phu hop voi loai xe": "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS",
    "dung tay cam va su dung dien thoai khi xe dang di chuyen": "VIO_PHONE_USE_WHILE_DRIVING",
    "dieu khien xe mo to khong co giay phep lai xe": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
    "dieu khien xe o to khong co giay phep lai xe": "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
    "dieu khien xe mo to voi nong do con": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "dieu khien xe o to co nong do con": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "dieu khien xe gan may co nong do con": "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
    "dieu khien xe o to voi giay phep lai xe khong con hieu luc": "VIO_DRIVE_WITH_INVALID_LICENSE",
    "dieu khien xe mo to voi giay phep lai xe khong con hieu luc": "VIO_DRIVE_WITH_INVALID_LICENSE",
}


def _fold(value: Any) -> str:
    text = str(value or "").strip().casefold()
    text = text.replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    text = re.sub(r"[^a-z0-9_./-]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _raw_sha(path: Path | None, raw_bytes: bytes | None = None) -> str | None:
    if raw_bytes is not None:
        return hashlib.sha256(raw_bytes).hexdigest()
    if path is None or not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_ontology() -> tuple[set[str], dict[str, str]]:
    ids: set[str] = set()
    aliases: dict[str, str] = {}
    if not ONTOLOGY_PATH.exists():
        return ids, aliases
    for line in ONTOLOGY_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        concept_id = row["violation_id"]
        ids.add(concept_id)
        for value in [row.get("canonical_name_vi"), row.get("short_name_vi"), *row.get("aliases_vi", [])]:
            if value:
                aliases[_fold(value)] = concept_id
    return ids, aliases


@dataclass
class NormalizationResult:
    record: dict[str, Any]
    warnings: list[str] = field(default_factory=list)
    unmapped_raw_values: dict[str, Any] = field(default_factory=dict)
    citation_status_counts: dict[str, int] = field(default_factory=dict)


def _first(mapping: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _normalize_actor(value: Any, warnings: list[str], unmapped: dict[str, Any]) -> str | None:
    if value is None:
        warnings.append("actor_type_missing_in_raw")
        return None
    key = _fold(value)
    if key in _ACTOR_ALIASES:
        return _ACTOR_ALIASES[key]
    if "nguoi dieu khien xe o to" in key or "tai xe o to" in key or key == "tai xe":
        return "driver"
    if "nguoi dieu khien xe mo to" in key or "xe mo to" in key:
        return "motorcycle_rider"
    unmapped["actor_type"] = value
    warnings.append("actor_type_unmapped")
    return None


def _normalize_vehicle(value: Any, warnings: list[str], unmapped: dict[str, Any]) -> str | None:
    if value is None:
        warnings.append("vehicle_type_missing_in_raw")
        return None
    key = _fold(value)
    if key in _VEHICLE_ALIASES:
        return _VEHICLE_ALIASES[key]
    if "o to" in key or "ban tai" in key:
        return "car"
    if "mo to" in key:
        return "motorcycle"
    if "gan may" in key:
        return "moped"
    unmapped["vehicle_type"] = value
    warnings.append("vehicle_type_unmapped")
    return None


def _normalize_status(value: Any, warnings: list[str], unmapped: dict[str, Any]) -> str | None:
    key = _fold(value)
    if key in _STATUS_ALIASES:
        return _STATUS_ALIASES[key]
    if value is None:
        warnings.append("status_missing_in_raw")
    else:
        unmapped["status"] = value
        warnings.append("status_unmapped_no_fuzzy_conversion")
    return None


def _normalize_points(value: Any, warnings: list[str], unmapped: dict[str, Any]) -> tuple[int | None, str | None]:
    if value is None:
        warnings.append("license_points_unknown")
        return None, None
    if isinstance(value, bool):
        unmapped["license_points"] = value
        warnings.append("license_points_invalid_boolean")
        return None, None
    if isinstance(value, (int, float)) and float(value).is_integer() and value >= 0:
        return int(value), None
    text = str(value).strip()
    folded = _fold(text)
    if folded in {"khong tru diem", "0 diem", "0"}:
        return 0, None
    if any(term in folded for term in _SUSPENSION_TERMS):
        warnings.append("suspension_or_revocation_preserved_not_points")
        return None, text
    match = _POINT_RE.search(text)
    if match:
        points = int(match.group(1))
        if points <= 12:
            return points, None
    unmapped["license_points"] = value
    warnings.append("license_points_unmapped")
    return None, None


def _normalize_violation(value: Any, ontology_ids: set[str], aliases: Mapping[str, str], warnings: list[str], unmapped: dict[str, Any]) -> str | None:
    if not isinstance(value, str):
        warnings.append("violation_value_not_string")
        return None
    if value in ontology_ids:
        return value
    if value in _R02_VIOLATION_ALIASES:
        return _R02_VIOLATION_ALIASES[value]
    folded = _fold(value)
    if folded in aliases:
        return aliases[folded]
    for phrase, concept_id in _NATURAL_VIOLATION_ALIASES.items():
        if phrase in folded:
            return concept_id
    # v0.2 R02 supplied prose rather than stable IDs.  These mappings are
    # deliberately conservative, keyed by a distinctive legal fact phrase.
    if "duong cao toc" in folded and "lan dung" in folded:
        return "VIO_EXPRESSWAY_EMERGENCY_LANE_MISUSE"
    if "khong co giay phep lai xe" in folded:
        return "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE"
    if "nong do con" in folded:
        return "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION"
    if "qua toc do" in folded:
        return "VIO_SPEED_EXCEED_LIMIT"
    if "dien thoai" in folded and ("cam" in folded or "su dung" in folded):
        return "VIO_PHONE_USE_WHILE_DRIVING"
    if "khong con hieu luc" in folded and "giay phep lai xe" in folded:
        return "VIO_DRIVE_WITH_INVALID_LICENSE"
    unmapped.setdefault("violation_ids", []).append(value)
    warnings.append(f"violation_unmapped:{value}")
    return None


def _document_id(value: Any) -> str | None:
    key = _fold(value)
    if "law_36_2024" in key:
        return "LAW_36_2024"
    if "law_118_2025" in key:
        return "LAW_118_2025"
    if "nd_168_2024" in key:
        return "ND_168_2024"
    if "nd_238_2026" in key:
        return "ND_238_2026"
    if key in _DOC_ALIASES:
        return _DOC_ALIASES[key]
    if "36/2024" in key:
        return "LAW_36_2024"
    if "168/2024" in key:
        return "ND_168_2024"
    if "238/2025" in key or "238/2026" in key:
        return "ND_238_2026"
    if "118/2025" in key:
        return "LAW_118_2025"
    return None


def _citation(value: Any, warnings: list[str], unmapped: dict[str, Any]) -> tuple[str | None, str]:
    if isinstance(value, str):
        text = value
        document = _document_id(text)
        article = re.search(r"(?:Điều|Dieu|article|art(?:icle)?)[\s:.-]*(\d+)", text, re.IGNORECASE)
        clause = re.search(r"(?:Khoản|Khoan|clause|khoản)[\s:.-]*(\d+)", text, re.IGNORECASE)
        point = re.search(r"(?:Điểm|Diem|point)[\s:.-]*([a-zđ])", text, re.IGNORECASE)
        if document and article and clause:
            suffix = f"_PT_{point.group(1).upper()}" if point else ""
            return f"{document}_ART_{article.group(1)}_CL_{clause.group(1)}{suffix}", "exact" if point else "partial"
        unmapped.setdefault("citations", []).append(value)
        warnings.append("citation_unresolved")
        return None, "unresolved"
    if isinstance(value, Mapping):
        document = _document_id(value.get("document_id") or value.get("document"))
        article = value.get("article")
        clause = value.get("clause")
        point = value.get("point")
        if document and article and clause:
            suffix = f"_PT_{str(point).upper()}" if point not in (None, "", "null") else ""
            return f"{document}_ART_{article}_CL_{clause}{suffix}", "exact" if point else "partial"
        unmapped.setdefault("citations", []).append(dict(value))
        warnings.append("citation_unresolved")
        return None, "unresolved"
    warnings.append("citation_invalid")
    unmapped.setdefault("citations", []).append(value)
    return None, "unresolved"


def _facts(record: Mapping[str, Any]) -> tuple[dict[str, Any], list[Any], bool]:
    stage_a = record.get("stage_a") if isinstance(record.get("stage_a"), Mapping) else {}
    explicit = stage_a.get("explicit_facts") or stage_a.get("facts") or {}
    missing = stage_a.get("missing_facts") or []
    ambiguous = bool(stage_a.get("ambiguous", False))
    return dict(explicit) if isinstance(explicit, Mapping) else {"raw": explicit}, list(missing) if isinstance(missing, list) else [missing], ambiguous


def normalize_record(
    raw: Mapping[str, Any],
    *,
    reviewer_id: str,
    source_raw_sha256: str | None = None,
    source_file: str | None = None,
) -> NormalizationResult:
    """Return one canonical annotation and a transparent warning ledger."""
    warnings: list[str] = []
    unmapped: dict[str, Any] = {}
    stage_a = raw.get("stage_a") if isinstance(raw.get("stage_a"), Mapping) else {}
    stage_b = raw.get("stage_b") if isinstance(raw.get("stage_b"), Mapping) else {}
    ontology_ids, aliases = _load_ontology()
    actor = _normalize_actor(_first(stage_a, "actor_type", "actor"), warnings, unmapped)
    vehicle = _normalize_vehicle(_first(stage_a, "vehicle_type", "vehicle"), warnings, unmapped)
    status = _normalize_status(stage_b.get("status"), warnings, unmapped)
    facts, missing, ambiguous = _facts(raw)
    raw_violation_values = stage_b.get("violation_ids") or []
    if not isinstance(raw_violation_values, list):
        raw_violation_values = [raw_violation_values]
    violation_ids = []
    for value in raw_violation_values:
        concept_id = _normalize_violation(value, ontology_ids, aliases, warnings, unmapped)
        if concept_id and concept_id not in violation_ids:
            violation_ids.append(concept_id)
    normative_ids: list[str] = []
    sanction_ids: list[str] = []
    citation_statuses: list[str] = []
    for value in stage_b.get("normative_citations") or []:
        provision, citation_status = _citation(value, warnings, unmapped)
        citation_statuses.append(citation_status)
        if provision and provision not in normative_ids:
            normative_ids.append(provision)
    for value in stage_b.get("sanction_citations") or []:
        provision, citation_status = _citation(value, warnings, unmapped)
        citation_statuses.append(citation_status)
        if provision and provision not in sanction_ids:
            sanction_ids.append(provision)
    points, suspension_text = _normalize_points(stage_b.get("license_points"), warnings, unmapped)
    fine = stage_b.get("fine") if isinstance(stage_b.get("fine"), Mapping) else None
    fine_items: list[dict[str, Any]] = []
    if violation_ids:
        if fine and len(violation_ids) > 1:
            unmapped["raw_aggregate_fine_claim"] = dict(fine)
            warnings.append("aggregate_fine_preserved_not_distributed")
        for concept_id in violation_ids:
            min_vnd = fine.get("min") if fine and len(violation_ids) == 1 else None
            max_vnd = fine.get("max") if fine and len(violation_ids) == 1 else None
            fine_items.append({
                "violation_id": concept_id,
                "min_vnd": min_vnd,
                "max_vnd": max_vnd,
                "fine_min": min_vnd,
                "fine_max": max_vnd,
                "license_points": points if len(violation_ids) == 1 else None,
                "sanction_basis": list(sanction_ids),
            })
    elif fine:
        unmapped["raw_aggregate_fine_claim"] = dict(fine)
        warnings.append("fine_without_resolved_violation")
    confidence = raw.get("confidence") if isinstance(raw.get("confidence"), Mapping) else {}
    scenario_confidence = confidence.get("scenario")
    legal_confidence = confidence.get("legal_decision")
    canonical = {
        "review_case_id": raw.get("review_case_id"),
        "reviewer_id": reviewer_id,
        "status": status,
        "actor_type": actor,
        "vehicle_type": vehicle,
        "explicit_facts": facts,
        "missing_facts": missing,
        "ambiguous": ambiguous,
        "temporal_applicability": stage_b.get("temporal_applicability"),
        "violation_ids": violation_ids,
        "normative_provision_ids": normative_ids,
        "sanction_provision_ids": sanction_ids,
        "fine_items": fine_items,
        "license_points": points,
        "needs_source_check": bool(stage_b.get("needs_source_check", False)),
        "scenario_confidence": scenario_confidence,
        "legal_confidence": legal_confidence,
        "normalization_warnings": warnings,
        "unmapped_raw_values": unmapped,
        "source_raw_sha256": source_raw_sha256,
        "source_file": source_file,
        "raw_fields": {
            "actor_type": _first(stage_a, "actor_type", "actor"),
            "vehicle_type": _first(stage_a, "vehicle_type", "vehicle"),
            "status": stage_b.get("status"),
            "violation_ids": raw_violation_values,
            "normative_citations": stage_b.get("normative_citations") or [],
            "sanction_citations": stage_b.get("sanction_citations") or [],
            "license_points": stage_b.get("license_points"),
            "fine": stage_b.get("fine"),
        },
        "raw_aggregate_fine_claim": unmapped.get("raw_aggregate_fine_claim"),
        "suspension_text": suspension_text,
        "raw_reviewer_notes": raw.get("reviewer_notes"),
        "citation_normalization_status": (
            "unresolved" if "unresolved" in citation_statuses else "partial" if "partial" in citation_statuses else "exact"
        ),
    }
    return NormalizationResult(
        record=canonical,
        warnings=warnings,
        unmapped_raw_values=unmapped,
        citation_status_counts=dict(Counter(citation_statuses)),
    )


def normalize_jsonl(path: Path, *, reviewer_id: str, source_raw_sha256: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Normalize a JSONL file and return records plus aggregate metrics."""
    raw_bytes = path.read_bytes()
    source_raw_sha256 = source_raw_sha256 or hashlib.sha256(raw_bytes).hexdigest()
    records: list[dict[str, Any]] = []
    metrics = {
        "records_normalized": 0,
        "actor_mappings": 0,
        "vehicle_mappings": 0,
        "violation_mappings": 0,
        "citation_exact": 0,
        "citation_partial": 0,
        "citation_unresolved": 0,
        "license_point_conversions": 0,
        "fine_conversions": 0,
        "unmapped_values": 0,
        "warnings": 0,
    }
    for line in raw_bytes.splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        result = normalize_record(raw, reviewer_id=reviewer_id, source_raw_sha256=source_raw_sha256, source_file=path.as_posix())
        records.append(result.record)
        metrics["records_normalized"] += 1
        metrics["actor_mappings"] += int(result.record["actor_type"] is not None)
        metrics["vehicle_mappings"] += int(result.record["vehicle_type"] is not None)
        metrics["violation_mappings"] += len(result.record["violation_ids"])
        for status, count in result.citation_status_counts.items():
            metrics[f"citation_{status}"] += count
        metrics["license_point_conversions"] += int(result.record["license_points"] is not None)
        metrics["fine_conversions"] += len(result.record["fine_items"])
        metrics["unmapped_values"] += len(result.unmapped_raw_values)
        metrics["warnings"] += len(result.warnings)
    return records, metrics
