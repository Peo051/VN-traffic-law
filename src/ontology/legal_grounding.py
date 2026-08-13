#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stable provision grounding and explicit-date temporal availability audit."""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping, Sequence

from src.temporal.resolver import resolve_provision


def enrich_legal_groundings(
    concepts: Sequence[Mapping[str, Any]],
    canonical_rows: Sequence[Mapping[str, Any]],
    version_rows: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    canonical = {str(row["provision_id"]): row for row in canonical_rows}
    added = {
        str(row["provision_id"]): row
        for row in version_rows
        if row.get("source_kind") == "amendment" and int(row.get("version_number", 0)) == 1
    }
    enriched: list[dict[str, Any]] = []
    for concept in concepts:
        output = dict(concept)
        groundings: list[dict[str, Any]] = []
        for grounding in concept["legal_grounding"]:
            provision_id = str(grounding["provision_id"])
            provision = canonical.get(provision_id) or added.get(provision_id)
            if not provision:
                groundings.append(dict(grounding))
                continue
            spans = provision.get("source_spans") or (provision.get("provenance") or {}).get("source_spans") or []
            temporal = provision.get("temporal") or {}
            groundings.append(
                {
                    "document_id": provision["document_id"],
                    "provision_id": provision_id,
                    "relationship": grounding["relationship"],
                    "source_role": "normative" if provision["document_id"] == "LAW_36_2024" else "supporting",
                    "effective_from": temporal.get("effective_from") or provision.get("effective_from"),
                    "notes": grounding["notes"],
                    "provenance": {
                        "source_files": sorted({span["file"] for span in spans}),
                        "source_pages": sorted(
                            {
                                page
                                for span in spans
                                for page in range(int(span["page_start"]), int(span["page_end"]) + 1)
                            }
                        ),
                    },
                }
            )
        output["legal_grounding"] = sorted(
            groundings, key=lambda row: (row.get("document_id", ""), row["provision_id"], row["relationship"])
        )
        enriched.append(output)
    return sorted(enriched, key=lambda row: row["violation_id"])


def audit_temporal_availability(
    concepts: Sequence[Mapping[str, Any]],
    canonical_rows: Sequence[Mapping[str, Any]],
    version_rows: Sequence[Mapping[str, Any]],
    reference_date: str,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    unique_groundings = {
        (row["document_id"], row["provision_id"])
        for concept in concepts
        for row in concept["legal_grounding"]
        if row.get("document_id") and row.get("provision_id")
    }
    for document_id, provision_id in sorted(unique_groundings):
        result = resolve_provision(provision_id, reference_date, version_rows, canonical_rows)
        checks.append(
            {
                "document_id": document_id,
                "provision_id": provision_id,
                "reference_date": reference_date,
                "status": result["status"],
                "available": result["status"] == "effective",
            }
        )
    status_counts = Counter(row["status"] for row in checks)
    return {
        "reference_date": reference_date,
        "basis": "maximum_local_amendment_effective_date",
        "groundings_checked": len(checks),
        "available": sum(row["available"] for row in checks),
        "unavailable": sum(not row["available"] for row in checks),
        "status_counts": dict(sorted(status_counts.items())),
        "failures": [row for row in checks if not row["available"]],
        "status": "PASS" if all(row["available"] for row in checks) else "FAIL",
    }
