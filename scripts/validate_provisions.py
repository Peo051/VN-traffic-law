#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Strict validator for canonical legal provision extraction artifacts."""

import json
import os
import sys
from collections import Counter, defaultdict
from typing import Any, Dict, List


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.extraction.reconciliation import (  # noqa: E402
    AMENDMENT_DOCUMENTS,
    LEGAL_PROVISION_TYPES,
    collect_worktree_snapshot,
    read_json,
    read_jsonl,
)
from src.extraction.amendment_structure import (  # noqa: E402
    audit_amendment_corpus,
    load_amendment_structure_gold,
)
from src.extraction.amendment_targets import (  # noqa: E402
    audit_target_structure,
    build_target_reference_inventory,
    load_target_structure_gold,
    summarize_target_references,
)


TEMPORAL_CHECKS = [
    ("LAW_36_2024_ART_10_CL_3", "2026-01-01", "document_effective_exception"),
    ("LAW_35_2024_ART_42_CL_2_PT_A", "2024-10-01", "document_effective_exception"),
    ("LAW_35_2024_ART_42_CL_2_PT_B", "2024-10-01", "document_effective_exception"),
    ("LAW_35_2024_ART_43", "2024-10-01", "document_effective_exception"),
    ("LAW_35_2024_ART_50", "2024-10-01", "document_effective_exception"),
    ("LAW_35_2024_ART_84_CL_1", "2024-10-01", "document_effective_exception"),
    ("LAW_118_2025_ART_7_CL_20_PT_A", "2026-01-01", "document_effective_exception"),
    ("ND_168_2024_ART_6_CL_3_PT_M", "2026-01-01", "document_effective_exception"),
    ("ND_168_2024_ART_26_CL_4_PT_E", "2026-01-01", "document_effective_exception"),
    ("ND_168_2024_ART_27_CL_1_PT_B", "2026-01-01", "document_effective_exception"),
]


def _numeric_article_sequence(records: List[Dict[str, Any]]) -> List[int]:
    numbers: List[int] = []
    for record in records:
        if record.get("provision_type") != "article":
            continue
        value = str(record.get("hierarchy", {}).get("article", ""))
        if value.isdigit():
            numbers.append(int(value))
    return numbers


def validate_provisions() -> bool:
    registry = read_json(os.path.join(ROOT_DIR, "metadata", "documents.json"), {})
    registered_ids = {doc["document_id"] for doc in registry.get("documents", [])}
    provisions = read_jsonl(
        os.path.join(ROOT_DIR, "normalized", "legal_provisions.jsonl")
    )
    per_document = {
        document_id: read_jsonl(
            os.path.join(ROOT_DIR, "normalized", "documents", f"{document_id}.jsonl")
        )
        for document_id in registered_ids
    }
    review_items = read_json(
        os.path.join(ROOT_DIR, "metadata", "provision_review_required.json"), []
    )
    report = read_json(
        os.path.join(ROOT_DIR, "metadata", "provision_extraction_report.json"), {}
    )
    manifest = read_json(
        os.path.join(ROOT_DIR, "metadata", "provision_dataset_manifest.json"), {}
    )

    errors: List[str] = []
    warnings: List[str] = []
    provision_map: Dict[str, Dict[str, Any]] = {}
    document_provisions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for provision in provisions:
        provision_id = provision.get("provision_id")
        document_id = provision.get("document_id")
        provision_type = provision.get("provision_type")
        if not provision_id:
            errors.append("record missing provision_id")
            continue
        if provision_id in provision_map:
            errors.append(f"duplicate provision_id: {provision_id}")
        provision_map[provision_id] = provision
        document_provisions[str(document_id)].append(provision)

        if document_id not in registered_ids:
            errors.append(f"{provision_id} references unknown document_id {document_id}")
        if provision_type not in LEGAL_PROVISION_TYPES:
            errors.append(
                f"{provision_id} has non-canonical master provision_type {provision_type}"
            )
        if not str(provision.get("text", "")).strip():
            errors.append(f"{provision_id} has empty text")
        spans = provision.get("source_spans", [])
        if not spans:
            errors.append(f"{provision_id} has no source_spans")
        for span in spans:
            source_file = span.get("file")
            page_start = span.get("page_start", 0)
            page_end = span.get("page_end", 0)
            if not source_file or page_start < 1 or page_end < page_start:
                errors.append(f"{provision_id} has invalid source span {span!r}")
            elif not os.path.exists(os.path.join(ROOT_DIR, source_file.replace("/", os.sep))):
                errors.append(f"{provision_id} source file does not exist: {source_file}")

    for provision in provisions:
        provision_id = provision.get("provision_id")
        provision_type = provision.get("provision_type")
        parent_id = provision.get("parent_provision_id")
        if provision_type == "article" and parent_id is not None:
            errors.append(f"article {provision_id} unexpectedly has parent {parent_id}")
        elif provision_type == "clause":
            if parent_id not in provision_map:
                errors.append(f"clause {provision_id} references missing parent {parent_id}")
            elif provision_map[parent_id].get("provision_type") != "article":
                errors.append(f"clause {provision_id} parent is not an article")
        elif provision_type == "point":
            if parent_id not in provision_map:
                errors.append(f"point {provision_id} references missing parent {parent_id}")
            elif provision_map[parent_id].get("provision_type") != "clause":
                errors.append(f"point {provision_id} parent is not a clause")

    for document_id, records in per_document.items():
        article_numbers = [
            str(record.get("hierarchy", {}).get("article"))
            for record in records
            if record.get("provision_type") == "article"
        ]
        duplicates = [value for value, count in Counter(article_numbers).items() if count > 1]
        if duplicates:
            errors.append(
                f"{document_id} has duplicate canonical Article numbers: {sorted(duplicates)}"
            )
        numeric_sequence = _numeric_article_sequence(records)
        if numeric_sequence and numeric_sequence != list(range(1, max(numeric_sequence) + 1)):
            errors.append(
                f"{document_id} numeric Article sequence is not continuous from 1: {numeric_sequence}"
            )

    tt51_articles = _numeric_article_sequence(per_document.get("TT_51_2024", []))
    if tt51_articles != [1, 2]:
        errors.append(f"TT_51_2024 outer Articles are {tt51_articles}, expected [1, 2]")

    for document_id in AMENDMENT_DOCUMENTS:
        articles = _numeric_article_sequence(per_document.get(document_id, []))
        if not articles:
            errors.append(f"{document_id} has no canonical outer Articles")
        elif articles[0] != 1:
            errors.append(f"{document_id} canonical outer structure does not begin at Article 1")

    amendment_gold = load_amendment_structure_gold(ROOT_DIR)
    amendment_audit = audit_amendment_corpus(
        per_document, review_items, amendment_gold
    )
    errors.extend(
        f"amendment structure: {message}"
        for message in amendment_audit["blocking_errors"]
    )
    for document_id, document_audit in amendment_audit["documents"].items():
        if document_audit["sequence_jump_count"]:
            warnings.append(
                f"{document_id} has {document_audit['sequence_jump_count']} "
                "informational outer-clause sequence jumps"
            )

    target_structure_audit = audit_target_structure(
        per_document,
        load_target_structure_gold(ROOT_DIR),
    )
    target_references = build_target_reference_inventory(per_document, per_document)
    target_reference_summary = summarize_target_references(target_references)
    errors.extend(
        f"amendment target structure: {message}"
        for message in target_structure_audit["blocking_errors"]
    )
    for reference in target_references:
        if reference.get("verification_status") == "ERROR":
            errors.append(
                "amendment target reference: "
                f"{reference.get('source_provision_id')} -> "
                f"{reference.get('canonical_target_id')} "
                f"(expected_preexisting={reference.get('expected_preexisting')})"
            )

    law118_article8 = [
        record
        for record in per_document.get("LAW_118_2025", [])
        if record.get("provision_type") == "clause"
        and str(record.get("hierarchy", {}).get("article")) == "8"
    ]
    article8_sequence = [
        record.get("hierarchy", {}).get("clause") for record in law118_article8
    ]
    if article8_sequence != list(range(1, 11)):
        errors.append(
            f"LAW_118_2025 Article 8 outer clauses are {article8_sequence}, "
            "expected [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]"
        )
    article8_map = {record.get("provision_id"): record for record in law118_article8}
    clause1 = article8_map.get("LAW_118_2025_ART_8_CL_1", {})
    clause6 = article8_map.get("LAW_118_2025_ART_8_CL_6", {})
    clause1_text = str(clause1.get("text", ""))
    clause6_text = str(clause6.get("text", ""))
    if "Cơ quan quản lý đường bộ" not in clause1_text:
        errors.append("LAW_118_2025 Article 8 Clause 1 lost its quoted Clause 6 payload")
    if (
        not clause6_text.startswith("6. Sửa đổi, bổ sung")
        or "Điều 39" not in clause6_text.splitlines()[0]
        or clause6_text.startswith("6. Cơ quan quản lý đường bộ")
    ):
        errors.append(
            "LAW_118_2025 Article 8 Clause 6 is not the genuine Điều 39 amendment"
        )
    for record in law118_article8:
        provision_id = record.get("provision_id")
        spans = record.get("source_spans", [])
        if not spans or any(
            span.get("file") != "raw/laws/118-2025-qh15.pdf"
            or span.get("page_start", 0) < 22
            or span.get("page_end", 0) > 24
            for span in spans
        ):
            errors.append(f"{provision_id} has invalid Article 8 source provenance")

    for provision_id, effective_from, source in TEMPORAL_CHECKS:
        provision = provision_map.get(provision_id)
        if provision is None:
            errors.append(f"temporal regression provision missing: {provision_id}")
            continue
        temporal = provision.get("temporal", {})
        if temporal.get("effective_from") != effective_from or temporal.get("source") != source:
            errors.append(
                f"{provision_id} temporal mismatch: expected ({effective_from}, {source}), "
                f"got ({temporal.get('effective_from')}, {temporal.get('source')})"
            )

    law36_files = {
        span.get("file")
        for provision in document_provisions.get("LAW_36_2024", [])
        for span in provision.get("source_spans", [])
    }
    expected_law36_files = {
        "raw/laws/36-2024-qh15.pdf",
        "raw/laws/36-2024-qh15_tiep.pdf",
    }
    if law36_files != expected_law36_files:
        errors.append(
            f"LAW_36_2024 provenance mismatch: expected {sorted(expected_law36_files)}, "
            f"got {sorted(value for value in law36_files if value)}"
        )

    snapshot = collect_worktree_snapshot(ROOT_DIR)
    errors.extend(f"artifact reconciliation: {message}" for message in snapshot["mismatches"])

    review_errors = sum(1 for item in review_items if item.get("severity") == "error")
    amendment_warnings = sum(
        1
        for item in review_items
        if item.get("severity") == "warning"
        and item.get("document_id") in AMENDMENT_DOCUMENTS
    )
    readiness = report.get("readiness", {})
    manifest_readiness = manifest.get("handshake", {})
    qa_ready = (
        review_errors == 0
        and amendment_warnings == 0
        and amendment_audit["structural_gold_failed"] == 0
        and target_structure_audit["target_structural_gold_failed"] == 0
        and target_reference_summary["existing_missing"] == 0
        and target_reference_summary["new_unexpectedly_existing"] == 0
    )
    expected_ready = qa_ready and not errors
    if readiness.get("READY_FOR_AMENDMENT_MAPPING") != qa_ready:
        errors.append("extraction report readiness does not follow the review policy")
    if readiness.get("READY_TO_RESUME_AMENDMENT_MAPPING") != qa_ready:
        errors.append("extraction report target-readiness handshake is inconsistent")
    if manifest_readiness != readiness:
        errors.append("manifest handshake differs from extraction report readiness")
    if warnings:
        for warning in warnings:
            print(f"[WARNING] {warning}")
    for error in errors:
        print(f"[ERROR] {error}")

    print("-" * 56)
    print(f"Total legal provisions validated: {len(provisions)}")
    print(f"Unique provision IDs:             {len(provision_map)}")
    print(f"Review items:                     {len(review_items)}")
    print(f"Review ERROR items:               {review_errors}")
    print(f"Amendment WARNING items:          {amendment_warnings}")
    print(f"Validation errors:                {len(errors)}")
    print(f"Validation warnings:              {len(warnings)}")
    print(f"Structural gold Articles:         {amendment_audit['structural_gold_articles']}")
    print(f"Structural gold Clauses:          {amendment_audit['structural_gold_clauses']}")
    print(f"Structural gold Point regions:    {amendment_audit['structural_gold_point_regions']}")
    print(f"Structural gold regions:          {amendment_audit['structural_gold_regions']}")
    print(f"Structural gold passed:           {amendment_audit['structural_gold_passed']}")
    print(f"Structural gold failed:           {amendment_audit['structural_gold_failed']}")
    print(f"Unexpected gold Points:           {amendment_audit['unexpected_gold_points']}")
    print(f"Missing gold Points:              {amendment_audit['missing_gold_points']}")
    print(f"Target structural gold regions:   {target_structure_audit['target_structural_gold_regions']}")
    print(f"Target structural gold passed:    {target_structure_audit['target_structural_gold_passed']}")
    print(f"Target structural gold failed:    {target_structure_audit['target_structural_gold_failed']}")
    print(f"Expected existing targets:        {target_reference_summary['expected_existing']}")
    print(f"Existing target missing:          {target_reference_summary['existing_missing']}")
    print(f"Expected-new targets:             {target_reference_summary['expected_new']}")
    print(f"Incorrect preexistence:           {target_reference_summary['new_unexpectedly_existing']}")
    print(f"Uncertain target references:      {target_reference_summary['uncertain']}")
    print(f"Artifact reconciliation:          {'PASS' if snapshot['consistent'] else 'FAIL'}")
    print(f"Readiness policy:                 {'PASS' if expected_ready else 'FAIL'}")
    print("-" * 56)
    return not errors


if __name__ == "__main__":
    sys.exit(0 if validate_provisions() else 1)
