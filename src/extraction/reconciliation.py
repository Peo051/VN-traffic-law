#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Artifact counting, reporting, and readiness policy for extraction v0.1."""

import json
import os
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Mapping, Optional


LEGAL_PROVISION_TYPES = frozenset({"article", "clause", "point"})
AMENDMENT_DOCUMENTS = frozenset({
    "LAW_112_2025",
    "LAW_118_2025",
    "ND_238_2026",
    "ND_241_2026",
})


def read_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as stream:
        return json.load(stream)


def read_jsonl(path: str) -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        return []
    records: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}: {exc}") from exc
    return records


def summarize_records(
    records: Iterable[Mapping[str, Any]],
    id_field: Optional[str] = "provision_id",
) -> Dict[str, Any]:
    rows = list(records)
    type_counts = Counter(str(row.get("provision_type", "record")) for row in rows)
    document_counts = Counter(str(row.get("document_id", "")) for row in rows)
    document_type_counts: Dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        document_type_counts[str(row.get("document_id", ""))][
            str(row.get("provision_type", "record"))
        ] += 1

    ids = [str(row.get(id_field)) for row in rows if id_field and row.get(id_field) is not None]
    duplicate_ids = sorted(value for value, count in Counter(ids).items() if count > 1)
    return {
        "total_records": len(rows),
        "legal_provision_records": sum(type_counts[value] for value in LEGAL_PROVISION_TYPES),
        "by_provision_type": dict(sorted(type_counts.items())),
        "by_document": dict(sorted(document_counts.items())),
        "by_document_and_provision_type": {
            document_id: dict(sorted(counts.items()))
            for document_id, counts in sorted(document_type_counts.items())
        },
        "unique_ids": len(set(ids)),
        "duplicate_ids": duplicate_ids,
    }


def summarize_reviews(items: Iterable[Mapping[str, Any]]) -> Dict[str, Any]:
    rows = list(items)
    by_severity = Counter(str(item.get("severity", "warning")).lower() for item in rows)
    by_issue_type = Counter(str(item.get("issue_type", "unknown")) for item in rows)
    by_document = Counter(str(item.get("document_id", "")) for item in rows)
    by_document_and_severity: Dict[str, Counter] = defaultdict(Counter)
    for item in rows:
        by_document_and_severity[str(item.get("document_id", ""))][
            str(item.get("severity", "warning")).lower()
        ] += 1
    return {
        "review_items_total": len(rows),
        "review_items_info": by_severity.get("info", 0),
        "review_items_warning": by_severity.get("warning", 0),
        "review_items_error": by_severity.get("error", 0),
        "by_issue_type": dict(sorted(by_issue_type.items())),
        "by_document": dict(sorted(by_document.items())),
        "by_document_and_severity": {
            document_id: {
                "info": counts.get("info", 0),
                "warning": counts.get("warning", 0),
                "error": counts.get("error", 0),
            }
            for document_id, counts in sorted(by_document_and_severity.items())
        },
    }


def evaluate_readiness(
    review_summary: Mapping[str, Any],
    *,
    source_structure: Optional[Mapping[str, Any]] = None,
    target_structure: Optional[Mapping[str, Any]] = None,
    target_references: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    blockers: List[str] = []
    if review_summary.get("review_items_error", 0):
        blockers.append("review queue contains ERROR items")

    amendment_warnings = 0
    by_document = review_summary.get("by_document_and_severity", {})
    for document_id in AMENDMENT_DOCUMENTS:
        amendment_warnings += by_document.get(document_id, {}).get("warning", 0)
    if amendment_warnings:
        blockers.append(
            f"amendment documents contain {amendment_warnings} unresolved WARNING items"
        )

    if source_structure and source_structure.get("structural_gold_failed", 0):
        blockers.append(
            "amendment source structural gold contains failed regions"
        )
    if target_structure and target_structure.get("target_structural_gold_failed", 0):
        blockers.append(
            "amendment target structural gold contains failed regions"
        )
    if target_references:
        if target_references.get("existing_missing", 0):
            blockers.append(
                "expected pre-existing amendment targets are missing"
            )
        if target_references.get("new_unexpectedly_existing", 0):
            blockers.append(
                "expected-new amendment targets already exist before amendment"
            )

    return {
        "policy": {
            "error": "blocking",
            "warning": "manual review required; amendment-document warnings block this milestone",
            "info": "non-blocking",
        },
        "blocking_warning_count": amendment_warnings,
        "blockers": blockers,
        "READY_FOR_AMENDMENT_MAPPING": not blockers,
        "READY_TO_RESUME_AMENDMENT_MAPPING": not blockers,
    }


def _load_page_stats(root_dir: str, document_ids: Iterable[str]) -> Dict[str, Dict[str, int]]:
    result: Dict[str, Dict[str, int]] = {}
    for document_id in document_ids:
        pages = read_jsonl(os.path.join(root_dir, "normalized", "pages", f"{document_id}.jsonl"))
        methods = Counter(page.get("extraction", {}).get("method", "unknown") for page in pages)
        result[document_id] = {
            "pages": len(pages),
            "pages_native_text": methods.get("native_text", 0),
            "pages_layout_text": methods.get("layout_text", 0),
            "pages_ocr": methods.get("ocr_fallback", 0),
        }
    return result


def collect_worktree_snapshot(root_dir: str) -> Dict[str, Any]:
    registry = read_json(os.path.join(root_dir, "metadata", "documents.json"), {"documents": []})
    document_ids = [doc["document_id"] for doc in registry.get("documents", [])]

    master_records = read_jsonl(os.path.join(root_dir, "normalized", "legal_provisions.jsonl"))
    per_document_records = {
        document_id: read_jsonl(
            os.path.join(root_dir, "normalized", "documents", f"{document_id}.jsonl")
        )
        for document_id in document_ids
    }
    qcvn_records: Dict[str, List[Dict[str, Any]]] = {}
    qcvn_dir = os.path.join(root_dir, "normalized", "qcvn")
    if os.path.isdir(qcvn_dir):
        for filename in sorted(os.listdir(qcvn_dir)):
            if filename.endswith(".jsonl"):
                qcvn_records[filename[:-6]] = read_jsonl(os.path.join(qcvn_dir, filename))

    appendix_records: Dict[str, List[Dict[str, Any]]] = {}
    appendix_dir = os.path.join(root_dir, "normalized", "appendices")
    if os.path.isdir(appendix_dir):
        for filename in sorted(os.listdir(appendix_dir)):
            if filename.endswith(".jsonl"):
                appendix_records[filename[:-6]] = read_jsonl(os.path.join(appendix_dir, filename))

    review_items = read_json(
        os.path.join(root_dir, "metadata", "provision_review_required.json"), []
    )
    report = read_json(
        os.path.join(root_dir, "metadata", "provision_extraction_report.json"), {}
    )
    manifest = read_json(
        os.path.join(root_dir, "metadata", "provision_dataset_manifest.json"), {}
    )

    return build_snapshot(
        registry=registry,
        master_records=master_records,
        per_document_records=per_document_records,
        qcvn_records=qcvn_records,
        appendix_records=appendix_records,
        review_items=review_items,
        page_stats=_load_page_stats(root_dir, document_ids),
        report=report,
        manifest=manifest,
    )


def build_snapshot(
    *,
    registry: Mapping[str, Any],
    master_records: List[Dict[str, Any]],
    per_document_records: Mapping[str, List[Dict[str, Any]]],
    qcvn_records: Mapping[str, List[Dict[str, Any]]],
    appendix_records: Mapping[str, List[Dict[str, Any]]],
    review_items: List[Dict[str, Any]],
    page_stats: Mapping[str, Mapping[str, int]],
    report: Mapping[str, Any],
    manifest: Mapping[str, Any],
) -> Dict[str, Any]:
    document_meta = {
        doc["document_id"]: doc for doc in registry.get("documents", [])
    }
    master = summarize_records(master_records)
    per_document = {
        document_id: summarize_records(records)
        for document_id, records in sorted(per_document_records.items())
    }
    qcvn = {
        document_id: summarize_records(records)
        for document_id, records in sorted(qcvn_records.items())
    }
    appendices = {
        document_id: summarize_records(records, id_field="appendix_id")
        for document_id, records in sorted(appendix_records.items())
    }
    reviews = summarize_reviews(review_items)

    master_ids = {record.get("provision_id") for record in master_records}
    per_document_ids = {
        record.get("provision_id")
        for records in per_document_records.values()
        for record in records
        if record.get("provision_type") in LEGAL_PROVISION_TYPES
    }
    per_document_duplicate_ids = sorted(
        summary_id
        for summary in per_document.values()
        for summary_id in summary["duplicate_ids"]
    )

    qcvn_total = sum(value["total_records"] for value in qcvn.values())
    appendix_total = sum(value["total_records"] for value in appendices.values())
    report_totals = report.get("dataset_totals", {})
    manifest_totals = manifest.get("dataset_totals", {})

    expected_totals = {
        "legal_provision_records": master["legal_provision_records"],
        "articles": master["by_provision_type"].get("article", 0),
        "clauses": master["by_provision_type"].get("clause", 0),
        "points": master["by_provision_type"].get("point", 0),
        "other_legal_nodes": master["total_records"] - master["legal_provision_records"],
        "qcvn_nodes": qcvn_total,
        "appendix_nodes": appendix_total,
        "total_structured_records": master["legal_provision_records"] + qcvn_total + appendix_total,
        "review_items_total": reviews["review_items_total"],
        "review_items_info": reviews["review_items_info"],
        "review_items_warning": reviews["review_items_warning"],
        "review_items_error": reviews["review_items_error"],
    }

    mismatches: List[str] = []
    if master["duplicate_ids"]:
        mismatches.append(f"master contains {len(master['duplicate_ids'])} duplicate provision IDs")
    if per_document_duplicate_ids:
        mismatches.append(
            f"per-document outputs contain {len(per_document_duplicate_ids)} duplicate provision IDs"
        )
    if master_ids != per_document_ids:
        mismatches.append("master and per-document canonical provision ID sets differ")
    for key, expected in expected_totals.items():
        if report_totals.get(key) != expected:
            mismatches.append(
                f"extraction report {key}={report_totals.get(key)!r}, actual={expected}"
            )
        if manifest_totals.get(key) != expected:
            mismatches.append(
                f"dataset manifest {key}={manifest_totals.get(key)!r}, actual={expected}"
            )

    matrix: List[Dict[str, Any]] = []
    report_documents = report.get("documents", {})
    for document_id in document_meta:
        master_count = master["by_document"].get(document_id, 0)
        per_document_count = per_document.get(document_id, {}).get("total_records", 0)
        qcvn_count = qcvn.get(document_id, {}).get("total_records", 0)
        appendix_count = appendices.get(document_id, {}).get("total_records", 0)
        report_count = report_documents.get(document_id, {}).get("total_legal_provisions", 0)
        matrix.append({
            "document_id": document_id,
            "master_count": master_count,
            "per_document_count": per_document_count,
            "qcvn_count": qcvn_count,
            "appendix_count": appendix_count,
            "report_count": report_count,
            "master_minus_per_document": master_count - per_document_count,
            "actual_minus_report": per_document_count - report_count,
        })

    return {
        "master": master,
        "per_document": per_document,
        "qcvn": qcvn,
        "appendices": appendices,
        "review": reviews,
        "pages": {key: dict(value) for key, value in page_stats.items()},
        "expected_totals": expected_totals,
        "report_totals": dict(report_totals),
        "manifest_totals": dict(manifest_totals),
        "matrix": matrix,
        "mismatches": mismatches,
        "consistent": not mismatches,
    }


def generate_extraction_metadata(
    root_dir: str,
    *,
    pipeline_version: str,
    parser_versions: Mapping[str, str],
) -> Dict[str, Any]:
    registry_path = os.path.join(root_dir, "metadata", "documents.json")
    registry = read_json(registry_path, {"documents": []})
    document_ids = [doc["document_id"] for doc in registry.get("documents", [])]
    document_meta = {doc["document_id"]: doc for doc in registry.get("documents", [])}

    master_records = read_jsonl(os.path.join(root_dir, "normalized", "legal_provisions.jsonl"))
    master = summarize_records(master_records)
    per_document_records = {
        document_id: read_jsonl(
            os.path.join(root_dir, "normalized", "documents", f"{document_id}.jsonl")
        )
        for document_id in document_ids
    }
    qcvn_records = {
        "QCVN_41_2024_BGTVT": read_jsonl(
            os.path.join(root_dir, "normalized", "qcvn", "QCVN_41_2024_BGTVT.jsonl")
        )
    }
    appendix_records = {
        "ND_165_2024": read_jsonl(
            os.path.join(root_dir, "normalized", "appendices", "ND_165_2024.jsonl")
        )
    }
    review_items = read_json(
        os.path.join(root_dir, "metadata", "provision_review_required.json"), []
    )
    reviews = summarize_reviews(review_items)
    from src.extraction.amendment_structure import (
        audit_amendment_corpus,
        load_amendment_structure_gold,
    )
    from src.extraction.amendment_targets import (
        audit_target_structure,
        build_target_reference_inventory,
        load_target_structure_gold,
        summarize_target_references,
    )

    source_structure = audit_amendment_corpus(
        per_document_records,
        review_items,
        load_amendment_structure_gold(root_dir),
    )
    target_structure = audit_target_structure(
        per_document_records,
        load_target_structure_gold(root_dir),
    )
    target_references = summarize_target_references(
        build_target_reference_inventory(per_document_records, per_document_records)
    )
    readiness = evaluate_readiness(
        reviews,
        source_structure=source_structure,
        target_structure=target_structure,
        target_references=target_references,
    )
    pages = _load_page_stats(root_dir, document_ids)

    qcvn_total = sum(len(records) for records in qcvn_records.values())
    appendix_total = sum(len(records) for records in appendix_records.values())
    other_legal_nodes = master["total_records"] - master["legal_provision_records"]
    dataset_totals = {
        "documents_processed": len(document_ids),
        "physical_files": sum(len(document_meta[doc_id].get("source_files", [])) for doc_id in document_ids),
        "pages": sum(stats["pages"] for stats in pages.values()),
        "pages_native_text": sum(stats["pages_native_text"] for stats in pages.values()),
        "pages_layout_text": sum(stats["pages_layout_text"] for stats in pages.values()),
        "pages_ocr": sum(stats["pages_ocr"] for stats in pages.values()),
        "legal_provision_records": master["legal_provision_records"],
        "articles": master["by_provision_type"].get("article", 0),
        "clauses": master["by_provision_type"].get("clause", 0),
        "points": master["by_provision_type"].get("point", 0),
        "other_legal_nodes": other_legal_nodes,
        "qcvn_nodes": qcvn_total,
        "appendix_nodes": appendix_total,
        "total_structured_records": master["legal_provision_records"] + qcvn_total + appendix_total,
        "review_items_total": reviews["review_items_total"],
        "review_items_info": reviews["review_items_info"],
        "review_items_warning": reviews["review_items_warning"],
        "review_items_error": reviews["review_items_error"],
    }

    documents: Dict[str, Dict[str, Any]] = {}
    review_by_document = reviews["by_document_and_severity"]
    for document_id in document_ids:
        rows = per_document_records[document_id]
        counts = summarize_records(rows)
        type_counts = counts["by_provision_type"]
        qcvn_count = len(qcvn_records.get(document_id, []))
        appendix_count = len(appendix_records.get(document_id, []))
        document_reviews = review_by_document.get(
            document_id, {"info": 0, "warning": 0, "error": 0}
        )
        documents[document_id] = {
            "document_id": document_id,
            "physical_files": len(document_meta[document_id].get("source_files", [])),
            **pages[document_id],
            "articles": type_counts.get("article", 0),
            "clauses": type_counts.get("clause", 0),
            "points": type_counts.get("point", 0),
            "other_legal_nodes": counts["total_records"] - counts["legal_provision_records"],
            "total_legal_provisions": counts["total_records"],
            "qcvn_nodes": qcvn_count,
            "appendix_nodes": appendix_count,
            "review_info": document_reviews["info"],
            "review_warning": document_reviews["warning"],
            "review_error": document_reviews["error"],
        }

    report = {
        "dataset": "Vietnam Traffic Legal Dataset",
        "schema_version": "0.2",
        "pipeline_version": pipeline_version,
        "parser_versions": dict(parser_versions),
        "dataset_semantics": {
            "legal_provision_records": "Canonical outer article, clause, and point records in normalized/legal_provisions.jsonl.",
            "qcvn_nodes": "QCVN technical Articles and appendices stored separately under normalized/qcvn/.",
            "appendix_nodes": "Document appendix records stored separately under normalized/appendices/.",
            "total_structured_records": "legal_provision_records + qcvn_nodes + appendix_nodes.",
        },
        "dataset_totals": dataset_totals,
        "documents": documents,
        "review_summary": reviews,
        "readiness": readiness,
    }

    manifest = {
        "pipeline_name": "Legal Provision Extraction Pipeline",
        "pipeline_version": pipeline_version,
        "registry_schema_version": registry.get("schema_version"),
        "provision_schema_version": "0.2",
        "parser_versions": dict(parser_versions),
        "dataset_totals": dataset_totals,
        "documents": {
            document_id: {
                "article": values["articles"],
                "clause": values["clauses"],
                "point": values["points"],
                "other_legal_nodes": values["other_legal_nodes"],
                "total_legal_provisions": values["total_legal_provisions"],
                "qcvn_nodes": values["qcvn_nodes"],
                "appendix_nodes": values["appendix_nodes"],
                "review_info": values["review_info"],
                "review_warning": values["review_warning"],
                "review_error": values["review_error"],
            }
            for document_id, values in documents.items()
        },
        "handshake": readiness,
    }

    report_path = os.path.join(root_dir, "metadata", "provision_extraction_report.json")
    manifest_path = os.path.join(root_dir, "metadata", "provision_dataset_manifest.json")
    with open(report_path, "w", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    with open(manifest_path, "w", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return report
