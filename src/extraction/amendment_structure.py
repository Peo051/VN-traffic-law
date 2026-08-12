#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structural audits for amendment-heavy legal documents."""

from collections import Counter, defaultdict
import re
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple


AMENDMENT_DOCUMENT_IDS: Tuple[str, ...] = (
    "LAW_112_2025",
    "LAW_118_2025",
    "ND_238_2026",
    "ND_241_2026",
)

VERIFIED_OUTER_CLAUSE_SEQUENCES: Mapping[Tuple[str, str], Sequence[int]] = {
    ("LAW_112_2025", "55"): tuple(range(1, 15)),
    ("LAW_118_2025", "8"): tuple(range(1, 11)),
}

QUOTED_HEADING_ISSUES = (
    "quoted_article_heading_ignored",
    "quoted_clause_heading_ignored",
    "quoted_point_heading_ignored",
)


def _article_sort_key(value: str) -> Tuple[int, str]:
    match = re.fullmatch(r"(\d+)([a-z]?)", value, re.IGNORECASE)
    if not match:
        return 10**9, value
    return int(match.group(1)), match.group(2).lower()


def _sequence_jumps(sequence: Sequence[int]) -> List[Tuple[int, int]]:
    if not sequence:
        return []
    jumps: List[Tuple[int, int]] = []
    if sequence[0] != 1:
        jumps.append((0, sequence[0]))
    jumps.extend(
        (left, right)
        for left, right in zip(sequence, sequence[1:])
        if right != left + 1
    )
    return jumps


def audit_amendment_document(
    document_id: str,
    records: Iterable[Mapping[str, Any]],
    review_items: Iterable[Mapping[str, Any]],
) -> Dict[str, Any]:
    rows = list(records)
    reviews = [item for item in review_items if item.get("document_id") == document_id]
    article_numbers = [
        str(row.get("hierarchy", {}).get("article"))
        for row in rows
        if row.get("provision_type") == "article"
    ]
    clauses: Dict[str, List[int]] = defaultdict(list)
    for row in rows:
        if row.get("provision_type") != "clause":
            continue
        hierarchy = row.get("hierarchy", {})
        article = str(hierarchy.get("article"))
        clause = hierarchy.get("clause")
        if isinstance(clause, int):
            clauses[article].append(clause)

    review_by_article: Counter = Counter()
    for item in reviews:
        decision = str(item.get("parser_decision", ""))
        match = re.search(r"_ART_([0-9]+[A-Z]?)", decision)
        if match:
            review_by_article[match.group(1).lower()] += 1

    articles: List[Dict[str, Any]] = []
    blocking_errors: List[str] = []
    for article in sorted(set(article_numbers), key=_article_sort_key):
        sequence = clauses.get(article, [])
        duplicates = sorted(
            value for value, count in Counter(sequence).items() if count > 1
        )
        jumps = _sequence_jumps(sequence)
        expected = VERIFIED_OUTER_CLAUSE_SEQUENCES.get((document_id, article))
        verified = expected is None or list(expected) == sequence
        if duplicates:
            blocking_errors.append(
                f"{document_id} Article {article} has duplicate outer clauses {duplicates}"
            )
        if not verified:
            blocking_errors.append(
                f"{document_id} Article {article} outer clauses are {sequence}, "
                f"expected {list(expected or [])}"
            )
        articles.append({
            "article": article,
            "outer_clauses": sequence,
            "jumps": jumps,
            "duplicates": duplicates,
            "review_items": review_by_article.get(article.lower(), 0),
            "verified_invariant": list(expected) if expected is not None else None,
            "status": "PASS" if not duplicates and verified else "FAIL",
        })

    issue_counts = Counter(str(item.get("issue_type")) for item in reviews)
    return {
        "document_id": document_id,
        "article_count": len(article_numbers),
        "articles": articles,
        "sequence_jump_count": sum(len(article["jumps"]) for article in articles),
        "duplicate_clause_count": sum(len(article["duplicates"]) for article in articles),
        "quoted_heading_counts": {
            issue_type: issue_counts.get(issue_type, 0)
            for issue_type in QUOTED_HEADING_ISSUES
        },
        "outer_clause_sequence_jump_reviews": issue_counts.get(
            "outer_clause_sequence_jump", 0
        ),
        "blocking_errors": blocking_errors,
        "status": "PASS" if not blocking_errors else "FAIL",
    }


def audit_amendment_corpus(
    per_document: Mapping[str, Iterable[Mapping[str, Any]]],
    review_items: Iterable[Mapping[str, Any]],
) -> Dict[str, Any]:
    review_rows = list(review_items)
    documents = {
        document_id: audit_amendment_document(
            document_id,
            per_document.get(document_id, []),
            review_rows,
        )
        for document_id in AMENDMENT_DOCUMENT_IDS
    }
    blocking_errors = [
        error
        for document in documents.values()
        for error in document["blocking_errors"]
    ]
    return {
        "documents": documents,
        "blocking_errors": blocking_errors,
        "status": "PASS" if not blocking_errors else "FAIL",
    }
