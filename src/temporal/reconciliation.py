#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cross-artifact reconciliation for amendment and temporal outputs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.amendments.mapper import ROOT
from src.temporal.validation import validate_temporal_graph


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconcile_temporal_outputs(
    events: Sequence[Mapping[str, Any]],
    versions: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    canonical: Sequence[Mapping[str, Any]],
    mapping_report: Mapping[str, Any],
    manifest: Mapping[str, Any],
) -> dict[str, Any]:
    event_ids = [str(row["amendment_id"]) for row in events]
    version_ids = [str(row["version_id"]) for row in versions]
    edge_ids = [str(row["edge_id"]) for row in edges]
    duplicate_amendments = sum(count > 1 for count in Counter(event_ids).values())
    duplicate_versions = sum(count > 1 for count in Counter(version_ids).values())
    duplicate_edges = sum(count > 1 for count in Counter(edge_ids).values())
    canonical_ids = {str(row["provision_id"]) for row in canonical}
    missing_sources = sum(event["source"]["provision_id"] not in canonical_ids for event in events)
    version_provision_ids = {str(row["provision_id"]) for row in versions}
    missing_resolved_targets = 0
    for event in events:
        target = event["target"]
        if target["preexistence"] == "existing" and target["target_provision_id"] not in canonical_ids:
            missing_resolved_targets += 1
        if target["preexistence"] == "new" and target["target_provision_id"] not in version_provision_ids:
            missing_resolved_targets += 1

    validation = validate_temporal_graph(events, versions, edges, canonical)
    mismatches: list[str] = []
    if mapping_report.get("summary", {}).get("total", {}).get("events") != len(events):
        mismatches.append("mapping report event count")
    statistics = manifest.get("statistics", {})
    if statistics.get("versions") != len(versions):
        mismatches.append("manifest version count")
    if statistics.get("edges") != len(edges):
        mismatches.append("manifest edge count")
    artifact_paths = {
        "amendment_events.jsonl": ROOT / "temporal" / "amendment_events.jsonl",
        "provision_versions.jsonl": ROOT / "temporal" / "provision_versions.jsonl",
        "temporal_edges.jsonl": ROOT / "temporal" / "temporal_edges.jsonl",
    }
    for name, path in artifact_paths.items():
        if manifest.get("artifacts", {}).get(name, {}).get("sha256") != _sha256(path):
            mismatches.append(f"manifest hash {name}")

    blockers = (
        duplicate_amendments
        + duplicate_versions
        + duplicate_edges
        + missing_sources
        + missing_resolved_targets
        + validation["interval_overlaps"]
        + len(mismatches)
        + len(validation["errors"])
    )
    return {
        "schema_version": "0.1",
        "counts": {"events": len(events), "versions": len(versions), "edges": len(edges)},
        "duplicate_amendment_ids": duplicate_amendments,
        "duplicate_version_ids": duplicate_versions,
        "duplicate_edge_ids": duplicate_edges,
        "missing_source_refs": missing_sources,
        "missing_resolved_targets": missing_resolved_targets,
        "interval_overlaps": validation["interval_overlaps"],
        "report_mismatches": len(mismatches),
        "mismatch_details": mismatches,
        "temporal_validation_errors": len(validation["errors"]),
        "status": "PASS" if blockers == 0 else "FAIL",
    }


def write_reconciliation(report: Mapping[str, Any]) -> None:
    json_path = ROOT / "metadata" / "temporal_reconciliation_report.json"
    md_path = ROOT / "metadata" / "temporal_reconciliation_report.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(
        "# Temporal Output Reconciliation\n\n"
        f"Status: **{report['status']}**\n\n"
        f"- Amendment events: {report['counts']['events']}\n"
        f"- Provision versions: {report['counts']['versions']}\n"
        f"- Temporal edges: {report['counts']['edges']}\n"
        f"- Duplicate amendment IDs: {report['duplicate_amendment_ids']}\n"
        f"- Duplicate version IDs: {report['duplicate_version_ids']}\n"
        f"- Duplicate edge IDs: {report['duplicate_edge_ids']}\n"
        f"- Missing source references: {report['missing_source_refs']}\n"
        f"- Missing resolved targets: {report['missing_resolved_targets']}\n"
        f"- Interval overlaps: {report['interval_overlaps']}\n"
        f"- Report mismatches: {report['report_mismatches']}\n",
        encoding="utf-8",
    )
