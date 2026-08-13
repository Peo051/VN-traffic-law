#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structural and lineage validation for generated temporal benchmark data."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.benchmark.temporal_case_builder import CASE_TYPE_ORDER, MANDATORY_EXCEPTIONS
from src.benchmark.temporal_oracle import ORACLE_METHOD, ORACLE_STATUSES, TemporalOracle, stable_sha256


CASE_ID_PATTERN = re.compile(r"^TEMP_CASE_\d{6}$")
PROVISION_ID_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")
REVIEW_ISSUE_TYPES = {
    "oracle_ambiguous",
    "unexpected_status",
    "unexpected_version",
    "text_hash_mismatch",
    "effective_interval_mismatch",
    "missing_provenance",
    "boundary_failure",
    "external_version_leak",
    "noncanonical_identity_fabricated",
    "benchmark_source_defect",
}


def validate_benchmark(*, root: Path = ROOT) -> dict[str, Any]:
    benchmark_dir = root / "benchmark" / "temporal"
    cases = read_jsonl(benchmark_dir / "temporal_cases.jsonl")
    expected_rows = read_jsonl(benchmark_dir / "temporal_expected.jsonl")
    canonical_rows = read_jsonl(root / "normalized" / "legal_provisions.jsonl")
    versions = read_jsonl(root / "temporal" / "provision_versions.jsonl")
    event_rows = read_jsonl(root / "temporal" / "amendment_events.jsonl")
    events = {str(row["amendment_id"]): row for row in event_rows}
    known_ids = {str(row["provision_id"]) for row in canonical_rows} | {
        str(row["provision_id"]) for row in versions
    }
    oracle = TemporalOracle(canonical_rows, versions, event_rows)
    errors: list[str] = []
    warnings: list[str] = []

    ids = [str(row.get("case_id")) for row in cases]
    duplicate_ids = [value for value, count in Counter(ids).items() if count > 1]
    if duplicate_ids:
        errors.append(f"duplicate case IDs: {duplicate_ids[:5]}")
    if any(not CASE_ID_PATTERN.fullmatch(value) for value in ids):
        errors.append("one or more case IDs do not match TEMP_CASE_000001 format")
    expected_sequence = [f"TEMP_CASE_{index:06d}" for index in range(1, len(cases) + 1)]
    if ids != expected_sequence:
        errors.append("case IDs are not contiguous in deterministic file order")

    semantic: set[tuple[Any, ...]] = set()
    for case in cases:
        try:
            date.fromisoformat(str(case["query_date"]))
        except (KeyError, ValueError):
            errors.append(f"{case.get('case_id')}: invalid query date")
        if case.get("case_type") not in CASE_TYPE_ORDER:
            errors.append(f"{case.get('case_id')}: invalid case type {case.get('case_type')!r}")
        mode = case.get("evaluation_mode")
        if mode not in {"resolver", "artifact_integrity"}:
            errors.append(f"{case.get('case_id')}: invalid evaluation mode {mode!r}")
        provision_id = case.get("provision_id")
        if mode == "resolver":
            if not isinstance(provision_id, str) or not PROVISION_ID_PATTERN.fullmatch(provision_id):
                errors.append(f"{case.get('case_id')}: invalid resolver provision ID")
            if case.get("case_type") != "not_found_control" and provision_id not in known_ids:
                errors.append(f"{case.get('case_id')}: source-backed provision ID is absent")
        elif provision_id is not None:
            errors.append(f"{case.get('case_id')}: integrity control fabricated a provision ID")
        key = (
            provision_id,
            case.get("query_date"),
            mode,
            case.get("control_reference"),
        )
        if key in semantic:
            errors.append(f"{case.get('case_id')}: duplicate semantic case")
        semantic.add(key)
        basis = case.get("basis") or {}
        for amendment_id in basis.get("amendment_ids", []):
            event = events.get(str(amendment_id))
            if not event:
                errors.append(f"{case.get('case_id')}: unknown amendment lineage {amendment_id}")
                continue
            if event["source"]["provision_id"] not in basis.get("source_provision_ids", []):
                errors.append(f"{case.get('case_id')}: source provision missing from case lineage")
            event_files = {span["file"] for span in event["evidence"]["source_spans"]}
            if not event_files.issubset(set(basis.get("source_files", []))):
                errors.append(f"{case.get('case_id')}: source file missing from case lineage")

    expected_by_id = {str(row.get("case_id")): row for row in expected_rows}
    if len(expected_by_id) != len(expected_rows):
        errors.append("duplicate case IDs in expected output")
    if set(expected_by_id) != set(ids):
        errors.append("case and expected ID sets do not match")
    for case in cases:
        record = expected_by_id.get(str(case["case_id"]))
        if not record:
            continue
        expected = record.get("expected") or {}
        oracle_metadata = record.get("oracle") or {}
        if expected.get("status") not in ORACLE_STATUSES:
            errors.append(f"{case['case_id']}: invalid expected status")
        if oracle_metadata.get("method") != ORACLE_METHOD or oracle_metadata.get("resolver_used") is not False:
            errors.append(f"{case['case_id']}: circular or unknown oracle metadata")
        if oracle_metadata.get("basis_sha256") != stable_sha256(case["basis"]):
            errors.append(f"{case['case_id']}: oracle basis hash mismatch")
        if not oracle_metadata.get("operation_semantics_valid"):
            errors.append(f"{case['case_id']}: amendment payload does not reproduce expected text state")
        regenerated = oracle.expected_record(case)
        if regenerated != record:
            errors.append(f"{case['case_id']}: expected output is not reproducible from source artifacts")
        if expected.get("status") == "ambiguous":
            errors.append(f"{case['case_id']}: ambiguous oracle case must enter review")
        if expected.get("status") == "effective":
            if not expected.get("version_id") or not expected.get("text_sha256"):
                errors.append(f"{case['case_id']}: effective expectation lacks version or text hash")
            if not oracle_metadata.get("provenance_valid"):
                errors.append(f"{case['case_id']}: expected version lineage is invalid")

    mandatory_ids = {str(row["provision_id"]) for row in cases if row.get("provision_id")}
    for provision_id in (*MANDATORY_EXCEPTIONS, "ND_168_2024_ART_3_CL_3_PT_L", "ND_168_2024_ART_6_CL_1A"):
        if provision_id not in mandatory_ids:
            errors.append(f"mandatory provision coverage missing: {provision_id}")
    for provision_id in ("ND_168_2024_ART_3_CL_3_PT_L", "ND_168_2024_ART_6_CL_1A"):
        rows = [row for row in cases if row.get("provision_id") == provision_id]
        if {row.get("boundary_position") for row in rows} != {"T-1", "T", "T+1"}:
            errors.append(f"mandatory boundary triplet missing: {provision_id}")

    review_path = root / "metadata" / "temporal_benchmark_review_required.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    review_errors = 0
    for issue in review.get("issues", []):
        if issue.get("issue_type") not in REVIEW_ISSUE_TYPES:
            errors.append(f"unknown review issue type: {issue.get('issue_type')}")
        if issue.get("severity") == "ERROR":
            review_errors += 1
    if review_errors:
        errors.append(f"review queue contains {review_errors} ERROR items")

    source_counts = Counter(
        source
        for case in cases
        for source in case["basis"]["source_document_ids"]
        if source in {"LAW_118_2025", "ND_238_2026", "ND_241_2026"}
    )
    for source in ("LAW_118_2025", "ND_238_2026", "ND_241_2026"):
        if not source_counts[source]:
            errors.append(f"local amendment source coverage missing: {source}")
    operation_counts = Counter(
        operation
        for case in cases
        if case["basis"]["preexistence"] in {"existing", "new"}
        for operation in case["basis"]["operations"]
    )
    for operation in ("modify", "replace", "add", "repeal"):
        if not operation_counts[operation]:
            errors.append(f"local operation coverage missing: {operation}")
    if not 150 <= len(cases) <= 300:
        warnings.append(f"case count {len(cases)} is outside the desired 150-300 range")

    return {
        "cases": len(cases),
        "scored_cases": sum(bool(row["scored"]) for row in cases),
        "integrity_controls": sum(not bool(row["scored"]) for row in cases),
        "unique_case_ids": len(set(ids)),
        "duplicate_semantic_cases": len(cases) - len(semantic),
        "oracle_lineage_errors": sum("lineage" in message for message in errors),
        "review_errors": review_errors,
        "warnings": warnings,
        "errors": errors,
        "source_counts": dict(sorted(source_counts.items())),
        "operation_counts": dict(sorted(operation_counts.items())),
        "status": "PASS" if not errors else "FAIL",
    }
