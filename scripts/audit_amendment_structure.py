#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit outer structure in amendment-heavy corpus documents."""

import os
import sys


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.extraction.amendment_structure import (  # noqa: E402
    AMENDMENT_DOCUMENT_IDS,
    audit_amendment_corpus,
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
    audit = audit_amendment_corpus(per_document, reviews)

    print("Amendment Document Structural Audit")
    print("=" * 38)
    law118 = audit["documents"]["LAW_118_2025"]
    print("LAW_118_2025")
    for article in law118["articles"]:
        sequence = ",".join(str(value) for value in article["outer_clauses"]) or "-"
        jumps = ",".join(f"{left}->{right}" for left, right in article["jumps"]) or "-"
        duplicates = ",".join(str(value) for value in article["duplicates"]) or "-"
        print(
            f"Article {article['article']}: clauses={sequence}; jumps={jumps}; "
            f"duplicates={duplicates}; review={article['review_items']}; "
            f"status={article['status']}"
        )

    print()
    for document_id in AMENDMENT_DOCUMENT_IDS:
        document = audit["documents"][document_id]
        quoted = document["quoted_heading_counts"]
        print(
            f"{document_id}: articles={document['article_count']}; "
            f"sequence_jumps={document['sequence_jump_count']}; "
            f"duplicates={document['duplicate_clause_count']}; "
            f"quoted_article={quoted['quoted_article_heading_ignored']}; "
            f"quoted_clause={quoted['quoted_clause_heading_ignored']}; "
            f"quoted_point={quoted['quoted_point_heading_ignored']}; "
            f"status={document['status']}"
        )
    print()
    print(f"Blocking errors: {len(audit['blocking_errors'])}")
    print(f"Structural audit: {audit['status']}")
    for error in audit["blocking_errors"]:
        print(f"[ERROR] {error}")
    return 0 if audit["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
