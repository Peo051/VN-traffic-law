#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent validation for generated amendment events."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Sequence

from .mapper import ROOT, read_jsonl
from .operation_parser import OPERATIONS
from .target_resolver import PREEXISTENCE, RESOLUTIONS


def _qa_reference_errors(events: Sequence[Mapping[str, Any]]) -> list[str]:
    """Use the frozen QA inventory only as a post-construction oracle."""
    audit = json.loads(
        (ROOT / "metadata" / "amendment_target_reference_audit.json").read_text(encoding="utf-8")
    )
    errors: list[str] = []
    for source_id in ("ND_238_2026", "ND_241_2026"):
        source_events = [event for event in events if event["source"]["document_id"] == source_id]
        if not source_events:
            continue
        references = [row for row in audit["references"] if row["source_document_id"] == source_id]
        actual = Counter(
            (
                event["source"]["provision_id"],
                event.get("evidence", {}).get("source_referenced_target_id")
                or event["target"].get("target_provision_id"),
            )
            for event in source_events
            if event["target"]["preexistence"] != "noncanonical"
        )
        expected = Counter(
            (row["source_provision_id"], row.get("canonical_target_id"))
            for row in references
            if row.get("target_surface") != "noncanonical"
        )
        if expected - actual:
            missing = list((expected - actual).elements())
            errors.append(f"{source_id}: QA target references missing from mapping: {missing[:5]}")

        expected_classes = Counter(
            "noncanonical"
            if row.get("target_surface") == "noncanonical"
            else "existing"
            if row.get("expected_preexisting") is True
            else "new"
            if row.get("expected_preexisting") is False
            else "uncertain"
            for row in references
        )
        actual_classes = Counter(event["target"]["preexistence"] for event in source_events)
        for classification in ("existing", "new", "noncanonical"):
            if actual_classes[classification] < expected_classes[classification]:
                errors.append(
                    f"{source_id}: {classification} count {actual_classes[classification]} "
                    f"is below QA oracle minimum {expected_classes[classification]}"
                )
        if expected_classes["uncertain"]:
            errors.append(f"{source_id}: QA oracle contains uncertain target preexistence")
    return errors


def validate_amendment_events(
    events: Sequence[Mapping[str, Any]],
    report: Mapping[str, Any],
    review: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    ids = [str(event.get("amendment_id")) for event in events]
    duplicates = sorted(value for value, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"duplicate amendment IDs: {duplicates}")

    provisions = {
        row["provision_id"]: row
        for row in read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")
    }
    registry = json.loads((ROOT / "metadata" / "documents.json").read_text(encoding="utf-8"))
    documents = {row["document_id"]: row for row in registry["documents"]}

    for event in events:
        event_id = event.get("amendment_id")
        source = event.get("source", {})
        target = event.get("target", {})
        operation = event.get("operation")
        if source.get("provision_id") not in provisions:
            errors.append(f"{event_id}: missing source provision {source.get('provision_id')}")
        if source.get("document_id") not in documents:
            errors.append(f"{event_id}: missing source document {source.get('document_id')}")
        if operation not in OPERATIONS:
            errors.append(f"{event_id}: invalid operation {operation!r}")
        if target.get("resolution") not in RESOLUTIONS:
            errors.append(f"{event_id}: invalid resolution {target.get('resolution')!r}")
        if target.get("preexistence") not in PREEXISTENCE:
            errors.append(f"{event_id}: invalid preexistence {target.get('preexistence')!r}")
        try:
            date.fromisoformat(str(event.get("effective_from")))
        except ValueError:
            errors.append(f"{event_id}: invalid effective date {event.get('effective_from')!r}")
        if not event.get("effective_date_basis"):
            errors.append(f"{event_id}: missing effective date basis")
        evidence = event.get("evidence", {})
        if not evidence.get("source_spans") or not evidence.get("source_text_sha256"):
            errors.append(f"{event_id}: incomplete source provenance")

        preexistence = target.get("preexistence")
        resolution = target.get("resolution")
        target_id = target.get("target_provision_id")
        if preexistence == "existing":
            if resolution == "missing" or target_id not in provisions:
                errors.append(f"{event_id}: expected-existing target is missing: {target_id}")
        elif preexistence == "new":
            if target_id in provisions:
                errors.append(f"{event_id}: new target unexpectedly pre-exists: {target_id}")
            if not target.get("proposed_provision_id"):
                errors.append(f"{event_id}: new target has no deterministic identity proposal")
        elif preexistence == "noncanonical" and target_id is not None:
            errors.append(f"{event_id}: noncanonical target fabricated a provision ID")
        elif preexistence == "external" and resolution != "external":
            errors.append(f"{event_id}: external target has resolution {resolution}")

        match_count = event.get("payload", {}).get("fragment_match_count")
        policy = event.get("payload", {}).get("occurrence_policy")
        if match_count == 0:
            errors.append(f"{event_id}: fragment not found")
        if isinstance(match_count, int) and match_count > 1 and policy != "all_in_explicit_target_scope":
            errors.append(f"{event_id}: fragment has {match_count} matches without disambiguation")
        if operation == "unresolved" and preexistence != "external":
            errors.append(f"{event_id}: unresolved in-corpus operation")

        if target.get("document_id") in documents:
            relationships = documents[source["document_id"]].get("relationships", {}).get("amends", [])
            if target.get("document_id") not in relationships:
                errors.append(
                    f"{event_id}: source relationship conflict for {source['document_id']} -> "
                    f"{target.get('document_id')}"
                )

    errors.extend(_qa_reference_errors(events))
    law112_law35 = sum(
        event["source"]["document_id"] == "LAW_112_2025"
        and event["target"]["document_id"] == "LAW_35_2024"
        for event in events
    )
    if law112_law35:
        errors.append(f"LAW_112_2025 generated {law112_law35} canonical LAW_35_2024 events")

    review_errors = sum(row.get("severity") == "error" for row in review)
    if review_errors:
        errors.append(f"review queue contains {review_errors} error item(s)")
    expected_total = report.get("summary", {}).get("total", {}).get("events")
    if expected_total != len(events):
        errors.append(f"mapping report event count {expected_total} != JSONL count {len(events)}")

    preexistence_counts = Counter(event["target"]["preexistence"] for event in events)
    resolution_counts = Counter(event["target"]["resolution"] for event in events)
    operation_counts = Counter(event["operation"] for event in events)
    existing = [event for event in events if event["target"]["preexistence"] == "existing"]
    result = {
        "events": len(events),
        "unique_amendment_ids": len(set(ids)),
        "duplicate_amendment_ids": len(duplicates),
        "expected_existing": len(existing),
        "existing_resolved": sum(event["target"]["resolution"] in {"resolved", "partial"} for event in existing),
        "existing_missing": sum(event["target"]["resolution"] == "missing" for event in existing),
        "new_targets": preexistence_counts["new"],
        "noncanonical": preexistence_counts["noncanonical"],
        "external": preexistence_counts["external"],
        "partial": resolution_counts["partial"],
        "ambiguous": resolution_counts["ambiguous"],
        "missing": resolution_counts["missing"],
        "unresolved_in_corpus": sum(
            event["operation"] == "unresolved" and event["target"]["preexistence"] != "external"
            for event in events
        ),
        "law112_to_law35": law112_law35,
        "operations": dict(sorted(operation_counts.items())),
        "warnings": warnings,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }
    return result
