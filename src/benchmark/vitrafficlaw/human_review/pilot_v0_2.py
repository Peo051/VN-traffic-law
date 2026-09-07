"""Pilot v0.2 human-review import and diagnostic helpers.

This module is deliberately separate from the v0.1 review protocol.  It
adapts the two reviewer export shapes into the existing conservative
normalizer, while retaining raw vocabulary and uncertainty in the derived
record.  Nothing in this module reads benchmark expected labels or promotes a
reviewer decision to Human Gold.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

from .annotation_normalizer import (
    _citation,
    _load_ontology,
    _normalize_points,
    _normalize_violation,
    normalize_record,
)

ROOT = Path(__file__).resolve().parents[4]
PILOT_REL = Path("benchmark/vitrafficlaw/human_review/pilot_v0.2")
GUIDELINE_VERSION = "0.2"
CASE_COUNT = 25
REVIEWERS = ("R01", "R02")

EXPECTED_RAW_SHA256 = {
    "R01": "96b85b9fdfed80abf2e32fc21afbd9aef4d1425c1631870a0685748fc56265f0",
    "R02": "f610c7e1760bb490e7a61a91a44d36a23c43e0cd6b22796b856c5f9baef0c1d5",
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_jsonl_bytes(raw_bytes: bytes) -> list[dict[str, Any]]:
    """Parse JSONL without ever reserializing the supplied bytes."""
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(raw_bytes.splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSONL at line {line_number}: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"JSONL line {line_number} is not an object")
        rows.append(value)
    return rows


def record_id(raw: Mapping[str, Any]) -> str | None:
    return raw.get("review_case_id") or raw.get("opaque_review_id")


def _reviewer_shape(raw: Mapping[str, Any], reviewer_id: str) -> tuple[Mapping[str, Any], list[Mapping[str, Any]], list[Any]]:
    if reviewer_id == "R01":
        decision = raw.get("stage_b") if isinstance(raw.get("stage_b"), Mapping) else {}
        supported = decision.get("supported_violations") or []
        unresolved = decision.get("candidate_issues_not_established") or []
    else:
        decision = raw.get("open_world_decision") if isinstance(raw.get("open_world_decision"), Mapping) else {}
        supported = decision.get("supported_violations") or []
        unresolved = decision.get("unresolved_potential_violations") or []
    return decision, [item for item in supported if isinstance(item, Mapping)], list(unresolved) if isinstance(unresolved, list) else [unresolved]


def _citation_input(value: Any) -> Any:
    """Make R02 ``provision`` citations consumable by the shared helper."""
    if not isinstance(value, Mapping) or "provision" not in value:
        return value
    document = value.get("document_id") or value.get("document") or ""
    provision = str(value.get("provision") or "").strip()
    return f"{document} {provision}".strip()


def _point_state(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "unknown"
    if isinstance(value, (int, float)) and float(value).is_integer() and value >= 0:
        return "zero" if int(value) == 0 else "positive"
    folded = str(value).strip().casefold().replace(" ", "_")
    if folded in {"not_applicable", "not-applicable", "n/a", "na"}:
        return "not_applicable"
    if folded in {"unknown", "undetermined", "not_determined"}:
        return "unknown"
    return "unknown"


def _fine_item(value: Any) -> dict[str, Any]:
    """Preserve exact, conditional, and unknown fine claims distinctly."""
    if value is None:
        return {"kind": "null", "min_vnd": None, "max_vnd": None, "conditional_ranges": []}
    if not isinstance(value, Mapping):
        return {"kind": "unknown", "raw": value, "min_vnd": None, "max_vnd": None, "conditional_ranges": []}
    direct_min = value.get("min_vnd", value.get("min"))
    direct_max = value.get("max_vnd", value.get("max"))
    ranges = value.get("conditional_ranges") or value.get("possible_ranges")
    if isinstance(ranges, list):
        normalized_ranges = []
        for item in ranges:
            if not isinstance(item, Mapping):
                normalized_ranges.append({"raw": item})
                continue
            normalized_ranges.append({
                "condition": item.get("condition"),
                "min_vnd": item.get("min_vnd", item.get("min")),
                "max_vnd": item.get("max_vnd", item.get("max")),
                "sanction_citation": item.get("sanction_citation"),
            })
        return {"kind": "conditional", "min_vnd": None, "max_vnd": None, "conditional_ranges": normalized_ranges}
    if direct_min is not None or direct_max is not None:
        return {"kind": "exact_range", "min_vnd": direct_min, "max_vnd": direct_max, "conditional_ranges": []}
    if str(value.get("status", "")).casefold() in {"unknown", "undetermined", "undetermined_tier"}:
        return {"kind": "unknown", "min_vnd": None, "max_vnd": None, "conditional_ranges": [], "raw_status": value.get("status")}
    return {"kind": "unknown", "min_vnd": None, "max_vnd": None, "conditional_ranges": [], "raw": dict(value)}


def _adapt_record(raw: Mapping[str, Any], reviewer_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Adapt R01/R02 exports to the existing normalizer's input contract."""
    decision, supported, unresolved = _reviewer_shape(raw, reviewer_id)
    if reviewer_id == "R01":
        stage_a = raw.get("stage_a") if isinstance(raw.get("stage_a"), Mapping) else {}
        actor = stage_a.get("actor_type", stage_a.get("actor"))
        vehicle = stage_a.get("vehicle_type", stage_a.get("vehicle"))
        explicit = stage_a.get("explicit_facts") or {}
        missing = stage_a.get("missing_facts") or []
        ambiguous = bool(stage_a.get("ambiguous", False))
    else:
        actor = raw.get("actor_type")
        vehicle = raw.get("vehicle_type")
        explicit = raw.get("facts_explicit") or {}
        missing = decision.get("material_missing_facts") or []
        ambiguous = bool(decision.get("ambiguous", False))

    violation_values: list[Any] = []
    normative: list[Any] = []
    sanctions: list[Any] = []
    for item in supported:
        value = item.get("violation_id") if reviewer_id == "R01" else item.get("reviewer_concept")
        if value is None:
            value = item.get("concept") or item.get("reviewer_concept")
        violation_values.append(value)
        normative.extend(_citation_input(v) for v in (item.get("normative_citations") or []))
        sanctions.extend(_citation_input(v) for v in (item.get("sanction_citations") or []))

    raw_status = decision.get("status")
    if reviewer_id == "R02":
        # R02's ``open_world_decision`` is authoritative for the structure of
        # the answer.  A positive decision with two supported items is a
        # multiple-violation record even when the reviewer used the generic
        # ``violation_supported`` label.
        if len(supported) >= 2:
            raw_status = "multiple_violations"
        elif len(supported) == 1 and raw_status == "violation_supported":
            raw_status = "violation"
        elif len(supported) == 0 and raw_status == "no_supported_violation":
            raw_status = "no_violation"
    if raw_status is None:
        raw_status = "multiple_violations" if len(supported) >= 2 else "violation" if supported else "no_violation"
    # A per-violation fine/points value is safe to expose to the legacy
    # adapter only when there is one supported violation.  Multi-violation
    # values are retained below and never collapsed into an aggregate.
    one = supported[0] if len(supported) == 1 else None
    fine = None
    points = None
    if one is not None:
        fine = one.get("fine") if reviewer_id == "R01" else one.get("fine_vnd")
        points = one.get("license_points")
    temporal = decision.get("temporal_applicability") or raw.get("temporal_applicability")
    adapter = {
        "review_case_id": record_id(raw),
        "stage_a": {
            "actor_type": actor,
            "vehicle_type": vehicle,
            "explicit_facts": explicit,
            "missing_facts": missing,
            "ambiguous": ambiguous,
        },
        "stage_b": {
            "status": raw_status,
            "violation_ids": violation_values,
            "normative_citations": normative,
            "sanction_citations": sanctions,
            "license_points": points,
            "fine": fine,
            "temporal_applicability": temporal,
            "needs_source_check": bool(decision.get("needs_source_check", False)),
        },
        "confidence": raw.get("confidence") if isinstance(raw.get("confidence"), Mapping) else {},
        "reviewer_notes": raw.get("reviewer_notes"),
    }
    return adapter, [dict(item) for item in supported]


def normalize_v02_record(
    raw: Mapping[str, Any],
    *,
    reviewer_id: str,
    source_raw_sha256: str | None = None,
    source_file: str | None = None,
) -> dict[str, Any]:
    """Normalize one v0.2 reviewer record into a diagnostic-only record."""
    adapter, supported = _adapt_record(raw, reviewer_id)
    result = normalize_record(
        adapter,
        reviewer_id=reviewer_id,
        source_raw_sha256=source_raw_sha256,
        source_file=source_file,
    )
    canonical = result.record
    warnings = list(canonical.get("normalization_warnings") or [])
    unmapped = dict(canonical.get("unmapped_raw_values") or {})
    ontology_ids, aliases = _load_ontology()
    normalized_items: list[dict[str, Any]] = []
    for item in supported:
        raw_identifier = item.get("violation_id") if reviewer_id == "R01" else None
        raw_concept = item.get("concept") or item.get("reviewer_concept")
        candidates = [value for value in (raw_identifier, raw_concept) if value not in (None, "")]
        normalized_id = None
        for value in candidates:
            local_warnings: list[str] = []
            local_unmapped: dict[str, Any] = {}
            normalized_id = _normalize_violation(value, ontology_ids, aliases, local_warnings, local_unmapped)
            if normalized_id:
                break
        if normalized_id is None:
            warnings.append(f"violation_unresolved:{raw_identifier or raw_concept}")
            unmapped.setdefault("per_violation", []).append(raw_identifier or raw_concept)
        norm_citations: list[str] = []
        sanction_citations: list[str] = []
        citation_statuses: list[str] = []
        for kind, target in (("normative_citations", norm_citations), ("sanction_citations", sanction_citations)):
            for citation in item.get(kind) or []:
                provision, status = _citation(_citation_input(citation), warnings, unmapped)
                citation_statuses.append(status)
                if provision and provision not in target:
                    target.append(provision)
        raw_fine = item.get("fine") if reviewer_id == "R01" else item.get("fine_vnd")
        points_raw = item.get("license_points")
        points, point_text = _normalize_points(points_raw, warnings, unmapped)
        normalized_items.append({
            "violation_id": normalized_id,
            "reviewer_violation_id": raw_identifier,
            "reviewer_concept": raw_concept,
            "normative_provision_ids": norm_citations,
            "sanction_provision_ids": sanction_citations,
            "citation_status": "unresolved" if "unresolved" in citation_statuses else "partial" if "partial" in citation_statuses else "exact",
            "fine": _fine_item(raw_fine),
            "license_points": points,
            "license_points_state": _point_state(points_raw),
            "suspension_or_other_text": point_text,
            "raw_license_points": points_raw,
            "raw_fine": raw_fine,
        })

    # Keep canonical fields useful for agreement while preserving reviewer
    # supplied per-violation detail and uncertainty.
    canonical.update({
        "review_case_id": record_id(raw),
        "guideline_version": raw.get("guideline_version"),
        "event_date": raw.get("event_date"),
        "scenario_quality_status": raw.get("scenario_quality_status"),
        "generation_defect": raw.get("scenario_quality_status") == "generation_defect",
        "raw_status": (raw.get("stage_b") or {}).get("status") if reviewer_id == "R01" else (raw.get("open_world_decision") or {}).get("status"),
        "raw_supported_violations": supported,
        "per_violation": normalized_items,
        "unresolved_potential_violations": _reviewer_shape(raw, reviewer_id)[2],
        "guideline_issue_categories": list(raw.get("guideline_issue_categories") or []),
        "raw_scenario": raw.get("scenario"),
        "raw_instructions": raw.get("instructions"),
        "raw_reviewer_notes": raw.get("reviewer_notes"),
        "normalization_warnings": warnings,
        "unmapped_raw_values": unmapped,
        "license_points_state": (
            normalized_items[0]["license_points_state"] if len(normalized_items) == 1 else "multiple" if normalized_items else "null"
        ),
        "fine_summary": {
            "exact": sum(item["fine"]["kind"] == "exact_range" for item in normalized_items),
            "conditional": sum(item["fine"]["kind"] == "conditional" for item in normalized_items),
            "unknown_or_null": sum(item["fine"]["kind"] in {"unknown", "null"} for item in normalized_items),
        },
    })
    return canonical


def normalize_v02_jsonl(path: Path, *, reviewer_id: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_bytes = path.read_bytes()
    digest = sha256_bytes(raw_bytes)
    rows = read_jsonl_bytes(raw_bytes)
    normalized = [normalize_v02_record(row, reviewer_id=reviewer_id, source_raw_sha256=digest, source_file=path.as_posix()) for row in rows]
    metrics = {
        "records_normalized": len(normalized),
        "warnings": sum(len(row.get("normalization_warnings") or []) for row in normalized),
        "violation_mappings": sum(len(row.get("violation_ids") or []) for row in normalized),
        "citation_unresolved": sum(sum(item.get("citation_status") == "unresolved" for item in row.get("per_violation") or []) for row in normalized),
        "fine_exact": sum(row.get("fine_summary", {}).get("exact", 0) for row in normalized),
        "fine_conditional": sum(row.get("fine_summary", {}).get("conditional", 0) for row in normalized),
        "fine_unknown_or_null": sum(row.get("fine_summary", {}).get("unknown_or_null", 0) for row in normalized),
    }
    return normalized, metrics


def _percent(count: int, denominator: int) -> float:
    return round(100.0 * count / denominator, 4) if denominator else 0.0


def _kappa(left: Iterable[Any], right: Iterable[Any]) -> float | None:
    a, b = list(left), list(right)
    if not a or len(a) != len(b):
        return None
    categories = set(a) | set(b)
    observed = sum(x == y for x, y in zip(a, b)) / len(a)
    expected = sum((a.count(category) / len(a)) * (b.count(category) / len(b)) for category in categories)
    if math.isclose(1.0 - expected, 0.0):
        return 1.0 if math.isclose(observed, 1.0) else 0.0
    return round((observed - expected) / (1.0 - expected), 6)


def _simple_dimension(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    left = [row["r01"].get(key) for row in rows]
    right = [row["r02"].get(key) for row in rows]
    exact = sum(a == b for a, b in zip(left, right))
    return {"exact_count": exact, "denominator": len(rows), "percent": _percent(exact, len(rows)), "cohen_kappa": _kappa(left, right), "disagreement_ids": [row["opaque_review_id"] for row, a, b in zip(rows, left, right) if a != b]}


def _set_metrics(rows: list[dict[str, Any]], key: str = "violation_ids") -> dict[str, Any]:
    exact = 0
    count_agree = 0
    jaccards: list[float] = []
    f1s: list[float] = []
    unresolved = 0
    unresolved_ids: list[str] = []
    for row in rows:
        left = set(row["r01"].get(key) or [])
        right = set(row["r02"].get(key) or [])
        has_unresolved = any(item.get("violation_id") is None for reviewer in ("r01", "r02") for item in row[reviewer].get("per_violation") or [])
        if left == right and not has_unresolved:
            exact += 1
        if len(left) == len(right):
            count_agree += 1
        unresolved += int(has_unresolved)
        if has_unresolved:
            unresolved_ids.append(row["opaque_review_id"])
        else:
            union = left | right
            intersection = left & right
            jaccards.append(1.0 if not union else len(intersection) / len(union))
            f1s.append(1.0 if not left and not right else (2 * len(intersection) / (len(left) + len(right)) if left or right else 1.0))
    n = len(rows)
    return {
        "exact_count": exact,
        "denominator": n,
        "percent": _percent(exact, n),
        "count_agreement": {"exact_count": count_agree, "percent": _percent(count_agree, n)},
        "mean_jaccard": round(sum(jaccards) / len(jaccards), 6) if jaccards else None,
        "mean_f1": round(sum(f1s) / len(f1s), 6) if f1s else None,
        "unresolved_record_count": unresolved,
        "unresolved_ids": unresolved_ids,
        "comparable_denominator": n - unresolved,
    }


def _citation_metrics(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    exact = 0
    overlaps: list[float] = []
    unresolved = 0
    for row in rows:
        left = set(row["r01"].get(key) or [])
        right = set(row["r02"].get(key) or [])
        exact += int(left == right)
        union = left | right
        overlaps.append(1.0 if not union else len(left & right) / len(union))
        unresolved += int(row["r01"].get("citation_normalization_status") == "unresolved" or row["r02"].get("citation_normalization_status") == "unresolved")
    return {"exact_count": exact, "denominator": len(rows), "percent": _percent(exact, len(rows)), "mean_jaccard": round(sum(overlaps) / len(overlaps), 6) if overlaps else None, "unresolved_record_count": unresolved}


def _fine_signature(record: Mapping[str, Any]) -> list[Any]:
    return sorted(((item.get("violation_id"), item.get("fine")) for item in record.get("per_violation") or []), key=lambda x: str(x[0]))


def _points_signature(record: Mapping[str, Any]) -> list[Any]:
    return sorted(((item.get("violation_id"), item.get("license_points"), item.get("license_points_state")) for item in record.get("per_violation") or []), key=lambda x: str(x[0]))


_LEAKAGE_PATTERNS = {
    "META_MATERIAL_FACT": re.compile(r"vật chất cần thiết để kết luận|material(?:\s+fact)?\s+(?:needed|required)\s+to\s+(?:conclude|determine)", re.I),
    "META_PRESTATED_NO_VIOLATION": re.compile(r"chưa phát sinh vi phạm|no[- ]supported[- ]violation|no violation", re.I),
    "META_PRESTATED_CONCLUSION": re.compile(r"đủ/không đủ để xác định vi phạm|đủ để xác định vi phạm|insufficient to determine violation|does not establish", re.I),
}


def _leakage_findings(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for row in rows:
        for reviewer in REVIEWERS:
            record = row[reviewer.lower()]
            fields = {"scenario": record.get("raw_scenario") or "", "reviewer_notes": record.get("raw_reviewer_notes") or ""}
            for field, value in fields.items():
                text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                for pattern_id, pattern in _LEAKAGE_PATTERNS.items():
                    match = pattern.search(text)
                    if match:
                        findings.append({"opaque_review_id": row["opaque_review_id"], "reviewer": reviewer, "field": field, "pattern_id": pattern_id, "excerpt": text[max(0, match.start() - 60):match.end() + 60], "category": "ANSWER_LIKE_SCENARIO_LANGUAGE"})
    return findings


def _guideline_report(rows: list[dict[str, Any]]) -> dict[str, Any]:
    categories: Counter[str] = Counter()
    affected: dict[str, set[str]] = {}
    positive_license = re.compile(r"has_driver_license|có giấy phép lái xe|còn hiệu lực|remaining points|điểm còn lại|appropriate class|hạng phù hợp|Điều 56", re.I)
    for row in rows:
        for reviewer in REVIEWERS:
            record = row[reviewer.lower()]
            for category in record.get("guideline_issue_categories") or []:
                normalized = "OPEN_WORLD_POSITIVE_LICENSE_SCOPE" if "positive_license" in str(category) or "open_world_scope" in str(category) else str(category)
                categories[normalized] += 1
                affected.setdefault(normalized, set()).add(row["opaque_review_id"])
            notes = record.get("raw_reviewer_notes")
            note_text = notes if isinstance(notes, str) else json.dumps(notes or "", ensure_ascii=False)
            if positive_license.search(note_text) and ("có GPLX" in note_text or "có giấy phép" in note_text or "positive" in note_text.casefold()):
                categories["OPEN_WORLD_POSITIVE_LICENSE_SCOPE"] += 1
                affected.setdefault("OPEN_WORLD_POSITIVE_LICENSE_SCOPE", set()).add(row["opaque_review_id"])
    return {"categories": dict(sorted(categories.items())), "affected_cases": {key: sorted(value) for key, value in sorted(affected.items())}}


def _material_categories(row: Mapping[str, Any]) -> list[str]:
    left, right = row["r01"], row["r02"]
    categories: list[str] = []
    if left.get("scenario_quality_status") == "generation_defect" or right.get("scenario_quality_status") == "generation_defect":
        categories.append("SCENARIO_DEFECT")
    if left.get("status") != right.get("status"):
        categories.append("OPEN_WORLD_SCOPE" if any("positive_license" in str(x) or "open_world_scope" in str(x) for x in (left.get("guideline_issue_categories") or []) + (right.get("guideline_issue_categories") or [])) else "FACT_INTERPRETATION")
    if set(left.get("violation_ids") or []) != set(right.get("violation_ids") or []):
        categories.append("VIOLATION_MAPPING")
    if left.get("temporal_applicability") is not None and right.get("temporal_applicability") is not None and left.get("temporal_applicability") != right.get("temporal_applicability"):
        categories.append("TEMPORAL_INTERPRETATION")
    if set(left.get("normative_provision_ids") or []) != set(right.get("normative_provision_ids") or []):
        categories.append("NORMATIVE_CITATION")
    if set(left.get("sanction_provision_ids") or []) != set(right.get("sanction_provision_ids") or []):
        categories.append("SANCTION_CITATION")
    if _fine_signature(left) != _fine_signature(right):
        categories.append("FINE_CONDITIONALITY" if any(item.get("fine", {}).get("kind") == "conditional" for item in (left.get("per_violation") or []) + (right.get("per_violation") or [])) else "FINE_CONDITIONALITY")
    if _points_signature(left) != _points_signature(right):
        categories.append("LICENSE_POINTS")
    return sorted(set(categories or ["OTHER"]))


def diagnose_v02(records_by_reviewer: Mapping[str, list[dict[str, Any]]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Compare reviewer-derived annotations dimension by dimension."""
    left = {record["review_case_id"]: record for record in records_by_reviewer["R01"]}
    right = {record["review_case_id"]: record for record in records_by_reviewer["R02"]}
    rows = [{"opaque_review_id": case_id, "r01": left[case_id], "r02": right[case_id]} for case_id in sorted(set(left) & set(right))]
    dimensions = {
        "status": _simple_dimension(rows, "status"),
        "temporal_applicability": _simple_dimension(rows, "temporal_applicability"),
        "actor_type": _simple_dimension(rows, "actor_type"),
        "vehicle_type": _simple_dimension(rows, "vehicle_type"),
        "scenario_quality_status": _simple_dimension(rows, "scenario_quality_status"),
        "generation_defect": _simple_dimension(rows, "generation_defect"),
        "ambiguity": _simple_dimension(rows, "ambiguous"),
        "violation_set": _set_metrics(rows),
        "normative_citations": _citation_metrics(rows, "normative_provision_ids"),
        "sanction_citations": _citation_metrics(rows, "sanction_provision_ids"),
    }
    # R02's supplied first-pass schema does not include an explicit temporal
    # applicability field.  Do not turn an omitted field into a substantive
    # disagreement; report the non-comparable denominator transparently.
    temporal_rows = [row for row in rows if row["r01"].get("temporal_applicability") is not None and row["r02"].get("temporal_applicability") is not None]
    if len(temporal_rows) != len(rows):
        exact_temporal = sum(row["r01"].get("temporal_applicability") == row["r02"].get("temporal_applicability") for row in temporal_rows)
        dimensions["temporal_applicability"] = {
            "exact_count": exact_temporal,
            "denominator": len(temporal_rows),
            "percent": _percent(exact_temporal, len(temporal_rows)),
            "cohen_kappa": _kappa([row["r01"].get("temporal_applicability") for row in temporal_rows], [row["r02"].get("temporal_applicability") for row in temporal_rows]),
            "disagreement_ids": [row["opaque_review_id"] for row in temporal_rows if row["r01"].get("temporal_applicability") != row["r02"].get("temporal_applicability")],
            "r01_reported": sum(row["r01"].get("temporal_applicability") is not None for row in rows),
            "r02_reported": sum(row["r02"].get("temporal_applicability") is not None for row in rows),
            "not_reported_ids": [row["opaque_review_id"] for row in rows if row["r01"].get("temporal_applicability") is None or row["r02"].get("temporal_applicability") is None],
            "comparison_note": "R02 first-pass schema omitted temporal_applicability; no temporal value was inferred.",
        }
    fine_exact = sum(_fine_signature(row["r01"]) == _fine_signature(row["r02"]) for row in rows)
    fine_conditional = sum(any(item.get("fine", {}).get("kind") == "conditional" for item in (row["r01"].get("per_violation") or []) + (row["r02"].get("per_violation") or [])) for row in rows)
    fine_unresolved = sum(any(item.get("fine", {}).get("kind") in {"unknown", "null"} for item in (row["r01"].get("per_violation") or []) + (row["r02"].get("per_violation") or [])) for row in rows)
    points_exact = sum(_points_signature(row["r01"]) == _points_signature(row["r02"]) for row in rows)
    null_zero = [row["opaque_review_id"] for row in rows if {item.get("license_points_state") for item in row["r01"].get("per_violation") or []} & {"null", "not_applicable", "unknown"} and "zero" in {item.get("license_points_state") for item in row["r02"].get("per_violation") or []} or {item.get("license_points_state") for item in row["r02"].get("per_violation") or []} & {"null", "not_applicable", "unknown"} and "zero" in {item.get("license_points_state") for item in row["r01"].get("per_violation") or []}]
    dimensions["fine"] = {"exact_count": fine_exact, "denominator": len(rows), "percent": _percent(fine_exact, len(rows)), "conditional_case_count": fine_conditional, "unresolved_or_null_case_count": fine_unresolved}
    dimensions["license_points"] = {"exact_count": points_exact, "denominator": len(rows), "percent": _percent(points_exact, len(rows)), "null_vs_zero_disagreement_ids": sorted(set(null_zero))}

    generation = {
        "r01": sorted(row["opaque_review_id"] for row in rows if row["r01"].get("generation_defect")),
        "r02": sorted(row["opaque_review_id"] for row in rows if row["r02"].get("generation_defect")),
    }
    generation["intersection"] = sorted(set(generation["r01"]) & set(generation["r02"]))
    generation["union"] = sorted(set(generation["r01"]) | set(generation["r02"]))
    generation["consensus_scenario_defect"] = bool(generation["intersection"])

    guideline = _guideline_report(rows)
    leakage = _leakage_findings(rows)
    source_candidates: dict[str, list[str]] = {}
    for row in rows:
        reasons: list[str] = []
        for reviewer in REVIEWERS:
            record = row[reviewer.lower()]
            if record.get("needs_source_check"):
                reasons.append(f"{reviewer}:needs_source_check")
            if any(item.get("fine", {}).get("kind") in {"conditional", "unknown"} for item in record.get("per_violation") or []):
                reasons.append(f"{reviewer}:conditional_or_unknown_fine")
            if record.get("citation_normalization_status") == "unresolved":
                reasons.append(f"{reviewer}:unresolved_citation")
        if row["r01"].get("normative_provision_ids") != row["r02"].get("normative_provision_ids"):
            reasons.append("substantive_normative_citation_difference")
        if row["r01"].get("sanction_provision_ids") != row["r02"].get("sanction_provision_ids"):
            reasons.append("substantive_sanction_citation_difference")
        if reasons:
            source_candidates[row["opaque_review_id"]] = sorted(set(reasons))

    case_diagnostics: list[dict[str, Any]] = []
    for row in rows:
        categories = _material_categories(row)
        flags = []
        if row["opaque_review_id"] in source_candidates:
            flags.append("LEGAL_SOURCE_REVIEW_CANDIDATE")
        if any(item["opaque_review_id"] == row["opaque_review_id"] for item in leakage):
            flags.append("ANSWER_LIKE_SCENARIO_LANGUAGE")
        if row["opaque_review_id"] in generation["intersection"]:
            flags.append("CONSENSUS_SCENARIO_DEFECT")
        if categories != ["OTHER"] or flags:
            case_diagnostics.append({"opaque_review_id": row["opaque_review_id"], "material_fact_disagreement_categories": categories, "flags": sorted(flags), "status": {"R01": row["r01"].get("status"), "R02": row["r02"].get("status")}, "violation_ids": {"R01": row["r01"].get("violation_ids", []), "R02": row["r02"].get("violation_ids", [])}, "source_review_reasons": source_candidates.get(row["opaque_review_id"], [])})

    comparison = {
        "status": "diagnostic_only",
        "PILOT_V0_2_RAW_REVIEW_COMPLETED": True,
        "PILOT_V0_2_STATUS": "diagnostic_completed_pending_methodology_correction",
        "diagnostic_only": True,
        "not_final_iaa": True,
        "human_gold": 0,
        "adjudication_started": False,
        "human_gold_promoted": False,
        "pilot_version": "0.2",
        "guideline_version": GUIDELINE_VERSION,
        "case_count": len(rows),
        "dimensions": dimensions,
        "generation_defect_consensus": generation,
        "guideline_issues": guideline,
        "answer_like_scenario_language": {"category": "ANSWER_LIKE_SCENARIO_LANGUAGE", "findings": leakage, "finding_count": len(leakage)},
        "legal_source_review_candidates": [{"opaque_review_id": key, "reasons": value} for key, value in sorted(source_candidates.items())],
        "material_fact_disagreement_case_count": len(case_diagnostics),
        "disagreement_case_count": len(case_diagnostics),
        "normalization_policy": "Existing ontology and reviewer-provided citations/facts only; unresolved values remain unresolved.",
    }
    return comparison, case_diagnostics


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def diagnostic_markdown(comparison: Mapping[str, Any]) -> str:
    status = comparison["dimensions"]["status"]
    violations = comparison["dimensions"]["violation_set"]
    generation = comparison["generation_defect_consensus"]
    candidates = comparison["legal_source_review_candidates"]
    return "\n".join([
        "# ViTrafficLawBench Pilot v0.2 diagnostic comparison",
        "",
        "**DIAGNOSTIC ONLY — NOT FINAL IAA.** Reviewer decisions are preserved as supplied; no adjudication or Human Gold promotion occurred.",
        "",
        f"- Cases compared: {comparison['case_count']}",
        f"- Status exact agreement: {status['exact_count']}/{status['denominator']} ({status['percent']}%); Cohen's kappa: {status['cohen_kappa']}",
        f"- Violation-set exact agreement: {violations['exact_count']}/{violations['denominator']} ({violations['percent']}%); mean Jaccard/F1: {violations['mean_jaccard']}/{violations['mean_f1']}",
        f"- Scenario-defect consensus: {generation['consensus_scenario_defect']} ({', '.join(generation['intersection']) or 'none'})",
        f"- Legal-source candidates: {len(candidates)} ({', '.join(item['opaque_review_id'] for item in candidates) or 'none'})",
        f"- Guideline categories: {', '.join(comparison['guideline_issues']['categories']) or 'none'}",
        f"- Answer-like-language findings: {comparison['answer_like_scenario_language']['finding_count']}",
        "- Human Gold: 0",
        "- Adjudication started: false",
        "",
        "Per-dimension metrics are intentionally reported separately. This artifact does not compare either reviewer with Source Gold, rule-engine output, target concepts, expected fine, or expected points.",
        "",
    ])
