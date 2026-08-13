#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exact-match comparison and metrics for temporal benchmark results."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Mapping, Sequence


METRIC_FIELDS = {
    "status_accuracy": "status",
    "version_id_accuracy": "version_id",
    "effective_from_accuracy": "effective_from",
    "effective_to_accuracy": "effective_to",
    "text_hash_accuracy": "text_sha256",
    "provenance_accuracy": "provenance",
}


def compare_expected(expected: Mapping[str, Any], actual: Mapping[str, Any]) -> dict[str, bool]:
    checks = {
        "status": expected.get("status") == actual.get("status"),
        "version_id": expected.get("version_id") == actual.get("version_id"),
        "effective_from": expected.get("effective_from") == actual.get("effective_from"),
        "effective_to": expected.get("effective_to") == actual.get("effective_to"),
        "text_sha256": expected.get("text_sha256") == actual.get("text_sha256"),
        "provenance": bool(actual.get("provenance_valid")),
    }
    return checks


def _accuracy(rows: Sequence[Mapping[str, Any]], check_name: str) -> float:
    if not rows:
        return 1.0
    return sum(bool(row["checks"][check_name]) for row in rows) / len(rows)


def _summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    metrics = {name: _accuracy(rows, check) for name, check in METRIC_FIELDS.items()}
    boundary_rows = [row for row in rows if row.get("boundary_position")]
    metrics["boundary_accuracy"] = (
        sum(bool(row["passed"]) for row in boundary_rows) / len(boundary_rows)
        if boundary_rows
        else 1.0
    )
    return {"cases": len(rows), **metrics, "failures": sum(not bool(row["passed"]) for row in rows)}


def aggregate_metrics(results: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    scored = [row for row in results if row.get("scored")]
    categories: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    sources: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    operations: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in scored:
        for category in row.get("metric_categories", [row["category"]]):
            categories[str(category)].append(row)
        for source in row.get("source_document_ids", []):
            if source in {"LAW_118_2025", "ND_238_2026", "ND_241_2026"}:
                sources[str(source)].append(row)
        for operation in row.get("operations", []):
            operations[str(operation)].append(row)
    return {
        "overall": _summary(scored),
        "per_category": {key: _summary(value) for key, value in sorted(categories.items())},
        "per_source": {key: _summary(value) for key, value in sorted(sources.items())},
        "per_operation": {key: _summary(value) for key, value in sorted(operations.items())},
        "case_type_counts": dict(sorted(Counter(row["case_type"] for row in results).items())),
    }


def mutation_detection_checks() -> dict[str, bool]:
    base = {
        "status": "effective",
        "version_id": "PROVISION_V2",
        "effective_from": "2026-08-15",
        "effective_to": None,
        "text_sha256": "correct-hash",
    }
    correct = {**base, "provenance_valid": True}
    boundary_mutant = {
        **correct,
        "version_id": "PROVISION_V1",
        "effective_from": "2025-01-01",
        "effective_to": "2026-08-15",
        "text_sha256": "old-hash",
    }
    not_yet = {
        "status": "not_yet_effective",
        "version_id": None,
        "effective_from": None,
        "effective_to": None,
        "text_sha256": None,
    }
    repealed = {**not_yet, "status": "repealed"}
    active_mutant = {**correct, "version_id": "PROVISION_V1"}
    wrong_version = {**correct, "version_id": "PROVISION_V9"}
    wrong_hash = {**correct, "text_sha256": "wrong-hash"}
    return {
        "boundary_mutation_detected": not all(compare_expected(base, boundary_mutant).values()),
        "addition_mutation_detected": not all(compare_expected(not_yet, active_mutant).values()),
        "repeal_mutation_detected": not all(compare_expected(repealed, active_mutant).values()),
        "version_mutation_detected": not all(compare_expected(base, wrong_version).values()),
        "text_hash_mutation_detected": not all(compare_expected(base, wrong_hash).values()),
    }
