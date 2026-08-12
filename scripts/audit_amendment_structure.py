#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit outer structure in amendment-heavy corpus documents."""

import os
import sys


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.extraction.amendment_structure import (  # noqa: E402
    AMENDMENT_DOCUMENT_IDS,
    audit_amendment_corpus,
    load_amendment_structure_gold,
)
from src.extraction.reconciliation import read_json, read_jsonl  # noqa: E402


def main() -> int:
    per_document = {
        document_id: read_jsonl(
            os.path.join(ROOT_DIR, "normalized", "documents", f"{document_id}.jsonl")
        )
        for document_id in AMENDMENT_DOCUMENT_IDS
    }
    reviews = read_json(
        os.path.join(ROOT_DIR, "metadata", "provision_review_required.json"), []
    )
    gold = load_amendment_structure_gold(ROOT_DIR)
    audit = audit_amendment_corpus(per_document, reviews, gold)

    print("Amendment Source Structural Gold Audit")
    print("=" * 40)
    print("document | article | expected | actual | missing | unexpected | duplicates | point_mismatch | source_page_mismatch | status")
    for row in audit["matrix"]:
        expected = ",".join(str(value) for value in row["expected_outer_clauses"]) or "-"
        actual = ",".join(str(value) for value in row["actual_outer_clauses"]) or "-"
        missing = ",".join(str(value) for value in row["missing"]) or "-"
        unexpected = ",".join(str(value) for value in row["unexpected"]) or "-"
        duplicates = ",".join(str(value) for value in row["duplicates"]) or "-"
        point_mismatch = ",".join(row["point_mismatches"]) or "-"
        source_page_mismatch = "yes" if row["source_page_mismatch"] else "-"
        print(
            f"{row['document']} | ART_{row['article']} | {expected} | {actual} | "
            f"{missing} | {unexpected} | {duplicates} | {point_mismatch} | "
            f"{source_page_mismatch} | {row['status']}"
        )

    print()
    print("Point Gold Matrix")
    print("document | article | clause | expected_points | actual_points | missing | unexpected | status")
    for row in audit["point_matrix"]:
        expected = ",".join(row["expected"]) or "none"
        actual = ",".join(row["actual"]) or "none"
        missing = ",".join(row["missing"]) or "-"
        unexpected = ",".join(row["unexpected"]) or "-"
        print(
            f"{row['document']} | ART_{row['article']} | CL_{row['clause']} | "
            f"{expected} | {actual} | {missing} | {unexpected} | {row['status']}"
        )

    print()
    print("Full amendment-document audit summary")
    print()
    for document_id in AMENDMENT_DOCUMENT_IDS:
        document = audit["documents"][document_id]
        quoted = document["quoted_heading_counts"]
        recovery = document["recovery_counts"]
        print(
            f"{document_id}: inspected={document['gold_article_count']}; "
            f"canonical_articles={document['article_count']}; "
            f"missing={document['missing_outer_clause_count']}; "
            f"unexpected={document['unexpected_outer_clause_count']}; "
            f"duplicates={document['duplicate_clause_count']}; "
            f"point_mismatches={document['point_mismatch_count']}; "
            f"point_regions={document['point_region_count']}; "
            f"payload_points_ignored={document['payload_point_heading_ignored']}; "
            f"source_page_mismatches={document['source_page_mismatch_count']}; "
            f"recovered_ocr={recovery['ocr_outer_clause_number_recovered']}; "
            f"payload_headings_ignored={sum(quoted.values())}; "
            f"blocking={len(document['blocking_errors'])}; status={document['status']}"
        )
    print()
    print(f"Structural gold Articles:      {audit['structural_gold_articles']}")
    print(f"Structural gold Clauses:       {audit['structural_gold_clauses']}")
    print(f"Structural gold Point regions: {audit['structural_gold_point_regions']}")
    print(f"Structural gold regions:       {audit['structural_gold_regions']}")
    print(f"Structural gold passed:  {audit['structural_gold_passed']}")
    print(f"Structural gold failed:  {audit['structural_gold_failed']}")
    print(f"Unexpected gold Points: {audit['unexpected_gold_points']}")
    print(f"Missing gold Points:    {audit['missing_gold_points']}")
    print(f"Blocking errors: {len(audit['blocking_errors'])}")
    print(f"Structural audit: {audit['status']}")
    for error in audit["blocking_errors"]:
        print(f"[ERROR] {error}")
    return 0 if audit["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
