#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Integrity and boundary validation for the Legal Temporal Graph v0.1."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from typing import Any, Mapping, Sequence

from src.temporal.builder import sha256_text
from src.temporal.resolver import resolve_provision


def validate_temporal_graph(
    events: Sequence[Mapping[str, Any]],
    versions: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    canonical_provisions: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    errors: list[str] = []
    version_ids = [str(row["version_id"]) for row in versions]
    edge_ids = [str(row["edge_id"]) for row in edges]
    duplicate_versions = sorted(value for value, count in Counter(version_ids).items() if count > 1)
    duplicate_edges = sorted(value for value, count in Counter(edge_ids).items() if count > 1)
    if duplicate_versions:
        errors.append(f"duplicate version IDs: {duplicate_versions}")
    if duplicate_edges:
        errors.append(f"duplicate edge IDs: {duplicate_edges}")

    canonical = {str(row["provision_id"]): row for row in canonical_provisions}
    event_ids = {str(event["amendment_id"]) for event in events}
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in versions:
        grouped[str(row["provision_id"])].append(row)

    invalid_intervals = 0
    overlaps = 0
    multiple_active = 0
    source_hash_errors = 0
    provenance_errors = 0
    for provision_id, rows in grouped.items():
        ordered = sorted(rows, key=lambda row: (row["effective_from"], row["version_number"]))
        numbers = [row["version_number"] for row in ordered]
        if len(numbers) != len(set(numbers)):
            errors.append(f"{provision_id}: duplicate version number")
        for index, row in enumerate(ordered):
            start = date.fromisoformat(str(row["effective_from"]))
            end = date.fromisoformat(str(row["effective_to"])) if row.get("effective_to") else None
            if end is not None and start >= end:
                invalid_intervals += 1
            if index:
                previous = ordered[index - 1]
                previous_end = date.fromisoformat(str(previous["effective_to"])) if previous.get("effective_to") else None
                if previous_end is None or start < previous_end:
                    overlaps += 1
                    multiple_active += 1
            if not row.get("provenance"):
                provenance_errors += 1
            unknown_amendments = set(row.get("amendment_ids", [])) - event_ids
            if unknown_amendments:
                errors.append(f"{row['version_id']}: unknown amendment IDs {sorted(unknown_amendments)}")
            if row["source_kind"] == "phase2_original":
                original = canonical.get(provision_id)
                if (
                    not original
                    or row["text"] != original["text"]
                    or row["text_sha256"] != sha256_text(str(original["text"]))
                    or row["effective_from"] != original["temporal"]["effective_from"]
                ):
                    source_hash_errors += 1

    if invalid_intervals:
        errors.append(f"invalid intervals: {invalid_intervals}")
    if overlaps:
        errors.append(f"interval overlaps: {overlaps}")
    if provenance_errors:
        errors.append(f"versions without provenance: {provenance_errors}")
    if source_hash_errors:
        errors.append(f"V1 source hash/integrity errors: {source_hash_errors}")

    new_events = [event for event in events if event["target"]["preexistence"] == "new"]
    new_before_errors = 0
    for event in new_events:
        effective = date.fromisoformat(str(event["effective_from"]))
        result = resolve_provision(str(event["target"]["target_provision_id"]), effective - timedelta(days=1), versions)
        if result["status"] != "not_yet_effective":
            new_before_errors += 1
    if new_before_errors:
        errors.append(f"new targets active before effective date: {new_before_errors}")

    repeals = [
        event for event in events
        if event["operation"] == "repeal" and event["payload"].get("kind") == "repeal"
        and event["target"]["preexistence"] == "existing"
    ]
    repeal_errors = 0
    for event in repeals:
        result = resolve_provision(
            str(event["target"]["target_provision_id"]), str(event["effective_from"]), versions
        )
        if result["status"] != "repealed":
            repeal_errors += 1
    if repeal_errors:
        errors.append(f"repealed targets still active: {repeal_errors}")

    edge_amendments = [str(edge["amendment_id"]) for edge in edges]
    missing_edges = sorted(event_ids - set(edge_amendments))
    unknown_edges = sorted(set(edge_amendments) - event_ids)
    if missing_edges:
        errors.append(f"amendments without temporal edges: {missing_edges[:10]}")
    if unknown_edges:
        errors.append(f"edges with unknown amendments: {unknown_edges[:10]}")

    # Required real boundary regressions.
    nd238_date = date(2026, 8, 15)
    point_l = "ND_168_2024_ART_3_CL_3_PT_L"
    existing_boundary = [
        resolve_provision(point_l, nd238_date + timedelta(days=offset), versions)["status"]
        for offset in (-1, 0, 1)
    ]
    if existing_boundary != ["effective", "effective", "effective"]:
        errors.append(f"ND_238 existing boundary statuses are {existing_boundary}")
    point_l_versions = sorted(grouped.get(point_l, []), key=lambda row: row["version_number"])
    if len(point_l_versions) < 2:
        errors.append("ND_238 Point-L does not have old and new versions")
    else:
        before_version = resolve_provision(point_l, nd238_date - timedelta(days=1), versions)["version"]
        exact_version = resolve_provision(point_l, nd238_date, versions)["version"]
        after_version = resolve_provision(point_l, nd238_date + timedelta(days=1), versions)["version"]
        if not before_version or not exact_version or not after_version:
            errors.append("ND_238 Point-L boundary has a missing active version")
        elif not (
            before_version["version_number"] == 1
            and exact_version["version_number"] == 2
            and after_version["version_number"] == 2
        ):
            errors.append("ND_238 Point-L boundary did not switch V1 -> V2 at the exact date")

    nd238_new = next(
        (event for event in new_events if event["source"]["document_id"] == "ND_238_2026"), None
    )
    new_boundary: list[str] = []
    if nd238_new:
        new_id = str(nd238_new["target"]["target_provision_id"])
        new_boundary = [
            resolve_provision(new_id, nd238_date + timedelta(days=offset), versions)["status"]
            for offset in (-1, 0, 1)
        ]
        if new_boundary != ["not_yet_effective", "effective", "effective"]:
            errors.append(f"ND_238 new-target boundary statuses are {new_boundary}")
    else:
        errors.append("no ND_238 new target available for boundary validation")

    # Frozen effective-date regressions carried into every original version.
    temporal_regression_errors = 0
    law36 = next((row for row in grouped.get("LAW_36_2024_ART_10_CL_3", []) if row["source_kind"] == "phase2_original"), None)
    if not law36 or law36["effective_from"] != "2026-01-01":
        temporal_regression_errors += 1
    law118_exception = next(
        (event for event in events if event["source"]["provision_id"] == "LAW_118_2025_ART_7_CL_20_PT_A"), None
    )
    if not law118_exception or law118_exception["effective_from"] != "2026-01-01":
        temporal_regression_errors += 1
    for row in versions:
        original = canonical.get(str(row["provision_id"]))
        if row["source_kind"] == "phase2_original" and original and original["document_id"] == "LAW_35_2024":
            if original["temporal"]["effective_from"] == "2024-10-01" and row["effective_from"] != "2024-10-01":
                temporal_regression_errors += 1
    if temporal_regression_errors:
        errors.append(f"frozen effective-date regression errors: {temporal_regression_errors}")

    return {
        "versions": len(versions),
        "edges": len(edges),
        "duplicate_versions": len(duplicate_versions),
        "duplicate_edges": len(duplicate_edges),
        "invalid_intervals": invalid_intervals,
        "interval_overlaps": overlaps,
        "multiple_active": multiple_active,
        "v1_source_hash_errors": source_hash_errors,
        "provenance_errors": provenance_errors,
        "new_before_effective_errors": new_before_errors,
        "repeal_errors": repeal_errors,
        "missing_edges": len(missing_edges),
        "temporal_regression_errors": temporal_regression_errors,
        "nd238_existing_boundary": existing_boundary,
        "nd238_new_boundary": new_boundary,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }
