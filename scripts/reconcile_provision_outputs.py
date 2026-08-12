#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reconcile canonical, per-document, QCVN, appendix, and metadata outputs."""

import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from typing import Any, Dict, List


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.extraction.reconciliation import (  # noqa: E402
    AMENDMENT_DOCUMENTS,
    build_snapshot,
    collect_worktree_snapshot,
)


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT_DIR,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def _git_text(revision: str, path: str) -> str:
    try:
        return _git("show", f"{revision}:{path}")
    except subprocess.CalledProcessError:
        return ""


def _json_text(value: str, default: Any) -> Any:
    return json.loads(value) if value.strip() else default


def _jsonl_text(value: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    for line in value.splitlines():
        # The initial milestone contains NUL padding after the valid ND_165
        # page-cache records. Ignore padding only in this historical Git
        # snapshot; current worktree JSONL remains strictly validated.
        clean_line = line.replace("\x00", "").strip()
        if clean_line:
            records.append(json.loads(clean_line))
    return records


def _baseline_snapshot(revision: str) -> Dict[str, Any]:
    registry = _json_text(_git_text(revision, "metadata/documents.json"), {"documents": []})
    document_ids = [doc["document_id"] for doc in registry.get("documents", [])]
    per_document = {
        document_id: _jsonl_text(
            _git_text(revision, f"normalized/documents/{document_id}.jsonl")
        )
        for document_id in document_ids
    }
    qcvn = {
        "QCVN_41_2024_BGTVT": _jsonl_text(
            _git_text(revision, "normalized/qcvn/QCVN_41_2024_BGTVT.jsonl")
        )
    }
    appendices = {
        "ND_165_2024": _jsonl_text(
            _git_text(revision, "normalized/appendices/ND_165_2024.jsonl")
        )
    }
    page_stats: Dict[str, Dict[str, int]] = {}
    for document_id in document_ids:
        pages = _jsonl_text(
            _git_text(revision, f"normalized/pages/{document_id}.jsonl")
        )
        methods = Counter(page.get("extraction", {}).get("method", "unknown") for page in pages)
        page_stats[document_id] = {
            "pages": len(pages),
            "pages_native_text": methods.get("native_text", 0),
            "pages_layout_text": methods.get("layout_text", 0),
            "pages_ocr": methods.get("ocr_fallback", 0),
        }

    return build_snapshot(
        registry=registry,
        master_records=_jsonl_text(
            _git_text(revision, "normalized/legal_provisions.jsonl")
        ),
        per_document_records=per_document,
        qcvn_records=qcvn,
        appendix_records=appendices,
        review_items=_json_text(
            _git_text(revision, "metadata/provision_review_required.json"), []
        ),
        page_stats=page_stats,
        report=_json_text(
            _git_text(revision, "metadata/provision_extraction_report.json"), {}
        ),
        manifest=_json_text(
            _git_text(revision, "metadata/provision_dataset_manifest.json"), {}
        ),
    )


def _article_numbers(snapshot: Dict[str, Any], document_id: str) -> List[str]:
    path = os.path.join(ROOT_DIR, "normalized", "documents", f"{document_id}.jsonl")
    numbers: List[str] = []
    if not os.path.exists(path):
        return numbers
    with open(path, "r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("provision_type") == "article":
                numbers.append(str(record.get("hierarchy", {}).get("article")))
    return numbers


def _outer_clause_sequence(records: List[Dict[str, Any]], article: str) -> List[int]:
    return [
        record.get("hierarchy", {}).get("clause")
        for record in records
        if record.get("provision_type") == "clause"
        and str(record.get("hierarchy", {}).get("article")) == article
        and isinstance(record.get("hierarchy", {}).get("clause"), int)
    ]


def _additional_invariants(after: Dict[str, Any]) -> List[str]:
    failures: List[str] = []
    tt51_articles = _article_numbers(after, "TT_51_2024")
    if tt51_articles != ["1", "2"]:
        failures.append(f"TT_51 outer Articles are {tt51_articles!r}, expected ['1', '2']")
    for document_id in sorted(AMENDMENT_DOCUMENTS):
        if not _article_numbers(after, document_id):
            failures.append(f"{document_id} has no canonical outer Articles")
    if after["master"]["legal_provision_records"] != after["master"]["total_records"]:
        failures.append("master contains non-legal QCVN/appendix node types")
    return failures


def _findings(before: Dict[str, Any]) -> List[str]:
    findings = list(before["mismatches"])
    for document_id in sorted(AMENDMENT_DOCUMENTS):
        article_count = before["per_document"].get(document_id, {}).get(
            "by_provision_type", {}
        ).get("article", 0)
        if article_count == 0:
            findings.append(f"{document_id} had zero canonical outer Articles")
    before_tt51 = before["per_document"].get("TT_51_2024", {}).get(
        "by_provision_type", {}
    ).get("article", 0)
    if before_tt51 != 2:
        findings.append(f"TT_51 reported {before_tt51} outer Articles instead of source-verified 2")
    return sorted(set(findings))


def _write_markdown(report: Dict[str, Any], path: str) -> None:
    before = report["before"]
    after = report["after"]
    totals_before = before["expected_totals"]
    totals_after = after["expected_totals"]
    lines = [
        "# Provision Extraction Reconciliation Report",
        "",
        f"Initial Git HEAD: `{report['initial_git_head']}`",
        "",
        "## Count Reconciliation",
        "",
        "| metric | old report | actual before | corrected after |",
        "|---|---:|---:|---:|",
    ]
    metric_keys = [
        ("legal_provision_records", "legal provisions"),
        ("articles", "articles"),
        ("clauses", "clauses"),
        ("points", "points"),
        ("qcvn_nodes", "QCVN nodes"),
        ("appendix_nodes", "appendix nodes"),
    ]
    old_totals = before.get("report_totals", {})
    for key, label in metric_keys:
        old_value = old_totals.get(key)
        if old_value is None and key == "legal_provision_records":
            old_value = old_totals.get("total_provisions")
        if old_value is None and key == "legal_provision_records":
            old_value = before.get("manifest_totals", {}).get("total_provisions")
        lines.append(
            f"| {label} | {old_value if old_value is not None else 'n/a'} | "
            f"{totals_before.get(key, 0)} | {totals_after.get(key, 0)} |"
        )

    lines.extend([
        "",
        "## Mismatches Found",
        "",
    ])
    lines.extend(f"- {finding}" for finding in report["mismatches_found"])
    lines.extend(["", "## Corrections", ""])
    lines.extend(f"- {correction}" for correction in report["corrections"])
    structural = report.get("law118_article8_correction", {})
    if structural:
        lines.extend([
            "",
            "## LAW_118 Article 8 Structural Correction",
            "",
            f"- Before outer clauses: `{structural.get('before_outer_clauses', [])}`",
            f"- Corrected outer clauses: `{structural.get('after_outer_clauses', [])}`",
            f"- Missing after correction: `{structural.get('missing_after', [])}`",
            f"- Duplicate after correction: `{structural.get('duplicates_after', [])}`",
            f"- Root cause: {structural.get('root_cause', '')}",
            f"- Parser fix: {structural.get('parser_fix', '')}",
            f"- Quoted structures ignored: `{structural.get('quoted_heading_counts', {})}`",
        ])
    lines.extend([
        "",
        "## Per-document Final Table",
        "",
        "| document_id | pages | articles | clauses | points | other_legal_nodes | total_legal_provisions | qcvn_nodes | appendix_nodes | review_info | review_warning | review_error |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in report["per_document_final_table"]:
        lines.append(
            "| {document_id} | {pages} | {articles} | {clauses} | {points} | "
            "{other_legal_nodes} | {total_legal_provisions} | {qcvn_nodes} | "
            "{appendix_nodes} | {review_info} | {review_warning} | {review_error} |".format(**row)
        )
    lines.extend([
        "",
        "## Status",
        "",
        f"`RECONCILIATION = {report['status']}`",
        "",
    ])
    with open(path, "w", encoding="utf-8") as stream:
        stream.write("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-write", action="store_true", help="Audit without updating reconciliation reports.")
    parser.add_argument(
        "--baseline-ref",
        help="Git revision containing the pre-correction artifacts (preserved in the report).",
    )
    args = parser.parse_args()

    report_path = os.path.join(ROOT_DIR, "metadata", "provision_reconciliation_report.json")
    existing = {}
    if os.path.exists(report_path):
        with open(report_path, "r", encoding="utf-8") as stream:
            existing = json.load(stream)
    initial_head = (
        args.baseline_ref
        or existing.get("initial_git_head")
        or _git("rev-parse", "HEAD").strip()
    )

    before = _baseline_snapshot(initial_head)
    after = collect_worktree_snapshot(ROOT_DIR)
    invariant_failures = _additional_invariants(after)
    status = "PASS" if after["consistent"] and not invariant_failures else "FAIL"

    extraction_report_path = os.path.join(
        ROOT_DIR, "metadata", "provision_extraction_report.json"
    )
    with open(extraction_report_path, "r", encoding="utf-8") as stream:
        extraction_report = json.load(stream)

    before_law118 = _jsonl_text(
        _git_text(initial_head, "normalized/documents/LAW_118_2025.jsonl")
    )
    with open(
        os.path.join(ROOT_DIR, "normalized", "documents", "LAW_118_2025.jsonl"),
        "r",
        encoding="utf-8",
    ) as stream:
        after_law118 = _jsonl_text(stream.read())
    before_sequence = _outer_clause_sequence(before_law118, "8")
    after_sequence = _outer_clause_sequence(after_law118, "8")
    after_counts = Counter(after_sequence)
    review_summary = after.get("review", {}).get("by_issue_type", {})

    report = {
        "schema_version": "0.2",
        "initial_git_head": initial_head,
        "dataset_semantics": extraction_report.get("dataset_semantics", {}),
        "before": before,
        "after": after,
        "mismatches_found": sorted(set([
            *_findings(before),
            *(
                [
                    "LAW_118 Article 8 outer clause hierarchy was "
                    f"{before_sequence} instead of source-verified {list(range(1, 11))}."
                ]
                if before_sequence != list(range(1, 11))
                else []
            ),
        ])),
        "corrections": [
            "Separated canonical legal provisions from QCVN and document appendix nodes.",
            "Rebuilt report and manifest totals directly from canonical JSONL artifacts.",
            "Added targeted OCR cache refresh for scanned legal source pages.",
            "Made Article selection sequential and quote-aware to exclude amendment payload headings.",
            "Added explicit review severity summaries and readiness policy enforcement.",
            "Added master/per-document, duplicate-ID, report, manifest, and legal-anchor validation.",
            "Separated quoted target hierarchy from outer amendment hierarchy when OCR omitted quote boundaries.",
            "Restored source-backed LAW_118 Article 8 outer Clauses 2 through 6 through generic parsing.",
            "Added amendment-document structural audit and exact LAW_118 Article 8 regression invariants.",
        ],
        "law118_article8_correction": {
            "before_outer_clauses": before_sequence,
            "after_outer_clauses": after_sequence,
            "missing_after": [value for value in range(1, 11) if value not in after_counts],
            "duplicates_after": [
                value for value, count in sorted(after_counts.items()) if count > 1
            ],
            "root_cause": (
                "OCR omitted an opening amendment-payload quote, so its inner Clause 6 "
                "was promoted and later genuine outer clauses were rejected as out of order."
            ),
            "parser_fix": (
                "Combined amendment payload-introduction context, quote-closure lookahead, "
                "operation-heading detection, and expected sequence recovery."
            ),
            "quoted_heading_counts": {
                issue_type: review_summary.get(issue_type, 0)
                for issue_type in (
                    "quoted_article_heading_ignored",
                    "quoted_clause_heading_ignored",
                    "quoted_point_heading_ignored",
                )
            },
        },
        "invariant_failures": invariant_failures,
        "per_document_final_table": list(extraction_report.get("documents", {}).values()),
        "status": status,
    }

    if not args.no_write:
        with open(report_path, "w", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        _write_markdown(
            report,
            os.path.join(ROOT_DIR, "metadata", "provision_reconciliation_report.md"),
        )

    totals = after["expected_totals"]
    per_document_total = sum(
        summary["total_records"] for summary in after["per_document"].values()
    )
    print(f"Master legal provisions: {totals['legal_provision_records']}")
    print(f"Per-document legal provisions: {per_document_total}")
    print()
    print(f"Articles: {totals['articles']}")
    print(f"Clauses: {totals['clauses']}")
    print(f"Points: {totals['points']}")
    print()
    print(f"Unique IDs: {after['master']['unique_ids']}")
    print(f"Duplicate IDs: {len(after['master']['duplicate_ids'])}")
    print()
    print(f"QCVN nodes: {totals['qcvn_nodes']}")
    print(f"Appendix nodes: {totals['appendix_nodes']}")
    print()
    print(f"Report mismatches: {len(after['mismatches'])}")
    print(f"Invariant failures: {len(invariant_failures)}")
    print(f"Reconciliation: {status}")
    if after["mismatches"] or invariant_failures:
        for message in [*after["mismatches"], *invariant_failures]:
            print(f"[ERROR] {message}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
