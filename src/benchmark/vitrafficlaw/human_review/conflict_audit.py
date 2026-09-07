"""Case-by-case, provenance-only audit of competing R02 artifacts."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

FIELDS = (
    "status", "actor", "vehicle", "facts", "missing_facts", "ambiguity",
    "violation_decision", "temporal_applicability", "normative_citations",
    "sanction_citations", "fine", "license_points", "confidence", "reviewer_notes",
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _fold(value: Any) -> str:
    text = str(value or "").casefold()
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def _citation_components(value: Any) -> tuple[Any, ...]:
    if isinstance(value, Mapping):
        return (
            _fold(value.get("document_id") or value.get("document")),
            _fold(value.get("article")),
            _fold(value.get("clause")),
            _fold(value.get("point")),
        )
    text = _fold(value)
    document = ""
    if "168/2024" in text:
        document = "nd_168_2024"
    elif "36/2024" in text:
        document = "law_36_2024"
    article = re.search(r"(?:điều|dieu|article|art)\s*[:.]?\s*(\d+)", text)
    clause = re.search(r"(?:khoản|khoan|clause)\s*[:.]?\s*(\d+)", text)
    point = re.search(r"(?:điểm|diem|point)\s*[:.]?\s*([a-zđ])", text)
    return (document, article.group(1) if article else "", clause.group(1) if clause else "", point.group(1) if point else "")


def _citation_signature(values: Any) -> tuple[tuple[Any, ...], ...]:
    if not isinstance(values, list):
        values = [values] if values is not None else []
    return tuple(sorted(_citation_components(value) for value in values))


def _fine_signature(value: Any) -> Any:
    if not isinstance(value, Mapping):
        return _fold(value)
    return tuple((key, value.get(key)) for key in ("currency", "min", "max", "applicable", "warning_penalty"))


def _record_fields(record: Mapping[str, Any]) -> dict[str, Any]:
    stage_a = record.get("stage_a") if isinstance(record.get("stage_a"), Mapping) else {}
    stage_b = record.get("stage_b") if isinstance(record.get("stage_b"), Mapping) else {}
    return {
        "status": stage_b.get("status"),
        "actor": stage_a.get("actor_type", stage_a.get("actor")),
        "vehicle": stage_a.get("vehicle_type", stage_a.get("vehicle")),
        "facts": stage_a.get("explicit_facts", stage_a.get("facts", {})),
        "missing_facts": stage_a.get("missing_facts", []),
        "ambiguity": (stage_a.get("ambiguous"), stage_a.get("ambiguity_notes")),
        "violation_decision": stage_b.get("violation_ids", []),
        "temporal_applicability": stage_b.get("temporal_applicability"),
        "normative_citations": stage_b.get("normative_citations", []),
        "sanction_citations": stage_b.get("sanction_citations", []),
        "fine": stage_b.get("fine"),
        "license_points": stage_b.get("license_points"),
        "confidence": record.get("confidence", {}),
        "reviewer_notes": record.get("reviewer_notes"),
    }


def _semantic_signature(field: str, value: Any) -> Any:
    if field in {"normative_citations", "sanction_citations"}:
        return _citation_signature(value)
    if field == "fine":
        return _fine_signature(value)
    if field == "license_points":
        text = _fold(value)
        if isinstance(value, (int, float)):
            return int(value)
        match = re.search(r"(?<!\d)(\d{1,2})\s*(?:điểm|diem)", text)
        return int(match.group(1)) if match else text
    if field in {"facts", "missing_facts", "violation_decision"}:
        return json.dumps(value, ensure_ascii=False, sort_keys=True).casefold()
    if field == "ambiguity":
        return (bool(value[0]) if isinstance(value, tuple) else bool(value), _fold(value[1]) if isinstance(value, tuple) else _fold(value))
    return _fold(value)


def compare_records(candidate: Mapping[str, Any], alternate: Mapping[str, Any]) -> dict[str, Any]:
    left = _record_fields(candidate)
    right = _record_fields(alternate)
    differences: list[dict[str, Any]] = []
    for field in FIELDS:
        raw_equal = left[field] == right[field]
        if raw_equal:
            continue
        left_semantic = _semantic_signature(field, left[field])
        right_semantic = _semantic_signature(field, right[field])
        classification = "format_only" if left_semantic == right_semantic else "semantic_difference"
        differences.append({
            "field": field,
            "classification": classification,
            "candidate": left[field],
            "alternate": right[field],
        })
    return {
        "review_case_id": candidate.get("review_case_id"),
        "identical_fields": [field for field in FIELDS if field not in {item["field"] for item in differences}],
        "differences": differences,
        "semantic_difference_count": sum(item["classification"] == "semantic_difference" for item in differences),
        "format_only_difference_count": sum(item["classification"] == "format_only" for item in differences),
    }


def audit_r02_artifacts(candidate_rows: Iterable[Mapping[str, Any]], alternate_rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    candidate = {row.get("review_case_id"): row for row in candidate_rows}
    alternate = {row.get("review_case_id"): row for row in alternate_rows}
    case_ids = sorted(set(candidate) | set(alternate))
    per_case: list[dict[str, Any]] = []
    for case_id in case_ids:
        if case_id not in candidate or case_id not in alternate:
            per_case.append({"review_case_id": case_id, "status": "missing_from_one_artifact"})
            continue
        per_case.append(compare_records(candidate[case_id], alternate[case_id]))
    field_counts = Counter()
    semantic_counts = Counter()
    format_counts = Counter()
    for item in per_case:
        for field in item.get("identical_fields", []):
            field_counts[f"identical:{field}"] += 1
        for diff in item.get("differences", []):
            field_counts[f"different:{diff['field']}"] += 1
            if diff["classification"] == "semantic_difference":
                semantic_counts[diff["field"]] += 1
            else:
                format_counts[diff["field"]] += 1
    differing_cases = sum(bool(item.get("differences")) for item in per_case)
    return {
        "artifact_scope": "R02 candidate JSONL vs preserved alternate artifact",
        "cases_compared": len(case_ids),
        "aligned_case_count": len(set(candidate) & set(alternate)),
        "missing_case_ids": sorted(set(candidate) ^ set(alternate)),
        "identical_case_count": len(per_case) - differing_cases,
        "differing_case_count": differing_cases,
        "field_counts": dict(sorted(field_counts.items())),
        "semantic_difference_counts": dict(sorted(semantic_counts.items())),
        "format_only_difference_counts": dict(sorted(format_counts.items())),
        "authority": {
            "R02_AUTHORITY_STATUS": "unresolved",
            "MANUAL_PROVENANCE_DECISION_REQUIRED": True,
            "provenance_evidence": {
                "repository_history": "b61e468 records the import of both artifacts but does not identify an authoritative R02 export",
                "file_creation_metadata": "not available in the exported evidence",
                "reviewer_export_metadata": "absent",
                "annotation_ids": "absent",
                "timestamps_or_versions": "absent",
            },
            "basis": [
                "Both artifacts are preserved raw evidence with distinct SHA256 values.",
                "No reviewer export metadata, annotation version, timestamp, or repository history conclusively identifies authority.",
                "Authority was not selected using agreement, legal correctness, confidence, or detail.",
            ],
            "agreement_status": "NOT_COMPUTED_PENDING_R02_PROVENANCE",
        },
        "cases": per_case,
    }
