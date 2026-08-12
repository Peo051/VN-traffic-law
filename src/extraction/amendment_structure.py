#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Source-backed QA audits for amendment-document outer structure."""

from collections import Counter, defaultdict
import json
import os
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


AMENDMENT_DOCUMENT_IDS: Tuple[str, ...] = (
    "LAW_112_2025",
    "LAW_118_2025",
    "ND_238_2026",
    "ND_241_2026",
)

QUOTED_HEADING_ISSUES = (
    "quoted_article_heading_ignored",
    "quoted_clause_heading_ignored",
    "quoted_point_heading_ignored",
)

PAYLOAD_POINT_ISSUE = "payload_point_heading_ignored"

RECOVERY_ISSUES = (
    "ocr_quote_boundary_recovered",
    "ocr_clause_heading_recovered",
    "ocr_outer_clause_number_recovered",
    "ocr_outer_point_letter_recovered",
    "payload_boundary_inferred",
    "payload_to_outer_transition_recovered",
)


def load_amendment_structure_gold(root_dir: str) -> Dict[str, Any]:
    """Load the signed-source QA oracle; extraction code must not call this."""
    path = os.path.join(root_dir, "metadata", "amendment_structure_gold.json")
    with open(path, "r", encoding="utf-8") as stream:
        gold = json.load(stream)
    if gold.get("runtime_generation_forbidden") is not True:
        raise ValueError("amendment structure gold must be marked QA-only")
    if not isinstance(gold.get("documents"), dict):
        raise ValueError("amendment structure gold is missing documents")
    return gold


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


def _gold_articles(
    gold: Mapping[str, Any], document_id: str
) -> Mapping[str, Mapping[str, Any]]:
    document = gold.get("documents", {}).get(document_id, {})
    articles = document.get("articles", {})
    return articles if isinstance(articles, dict) else {}


def audit_amendment_document(
    document_id: str,
    records: Iterable[Mapping[str, Any]],
    review_items: Iterable[Mapping[str, Any]],
    gold: Mapping[str, Any],
) -> Dict[str, Any]:
    rows = list(records)
    reviews = [item for item in review_items if item.get("document_id") == document_id]
    article_numbers = [
        str(row.get("hierarchy", {}).get("article"))
        for row in rows
        if row.get("provision_type") == "article"
    ]
    article_pages: Dict[str, List[int]] = {}
    for row in rows:
        if row.get("provision_type") != "article":
            continue
        article = str(row.get("hierarchy", {}).get("article"))
        spans = row.get("source_spans", [])
        starts = [span.get("page_start") for span in spans if isinstance(span.get("page_start"), int)]
        ends = [span.get("page_end") for span in spans if isinstance(span.get("page_end"), int)]
        if starts and ends:
            article_pages[article] = [min(starts), max(ends)]
    clauses: Dict[str, List[int]] = defaultdict(list)
    points: Dict[Tuple[str, int], List[str]] = defaultdict(list)
    for row in rows:
        hierarchy = row.get("hierarchy", {})
        article = str(hierarchy.get("article"))
        clause = hierarchy.get("clause")
        if row.get("provision_type") == "clause" and isinstance(clause, int):
            clauses[article].append(clause)
        elif row.get("provision_type") == "point" and isinstance(clause, int):
            point = hierarchy.get("point")
            if isinstance(point, str):
                points[(article, clause)].append(point)

    review_by_article: Counter = Counter()
    for item in reviews:
        decision = str(item.get("parser_decision", ""))
        match = re.search(r"_ART_([0-9]+[A-Z]?)", decision)
        if match:
            review_by_article[match.group(1).lower()] += 1

    gold_articles = _gold_articles(gold, document_id)
    gold_document = gold.get("documents", {}).get(document_id, {})
    all_outer_clauses_have_point_gold = (
        gold_document.get("point_coverage") == "all_outer_clauses"
    )
    all_articles = set(article_numbers) | set(gold_articles)
    articles: List[Dict[str, Any]] = []
    blocking_errors: List[str] = []
    for article in sorted(all_articles, key=_article_sort_key):
        sequence = clauses.get(article, [])
        duplicates = sorted(
            value for value, count in Counter(sequence).items() if count > 1
        )
        jumps = _sequence_jumps(sequence)
        gold_region = gold_articles.get(article)
        expected: Optional[List[int]] = None
        missing: List[int] = []
        unexpected: List[int] = []
        gold_status: Optional[str] = None
        expected_points: Dict[str, List[str]] = {}
        actual_points: Dict[str, List[str]] = {}
        point_mismatches: Dict[str, Dict[str, List[str]]] = {}
        point_regions: List[Dict[str, Any]] = []
        expected_source_pages: Optional[List[int]] = None
        actual_source_pages: Optional[List[int]] = article_pages.get(article)
        source_page_mismatch = False
        if gold_region is not None:
            expected = list(gold_region.get("outer_clauses", []))
            missing = [value for value in expected if value not in sequence]
            unexpected = [value for value in sequence if value not in expected]
            if all_outer_clauses_have_point_gold:
                expected_points = {str(clause): [] for clause in expected}
            expected_points.update({
                str(clause): list(values)
                for clause, values in gold_region.get("outer_points", {}).items()
            })
            expected_points.update({
                str(clause): list(region.get("outer_points", []))
                for clause, region in gold_region.get("clauses", {}).items()
            })
            actual_points = {
                clause: points.get((article, int(clause)), [])
                for clause in expected_points
            }
            point_mismatches = {
                clause: {
                    "expected": expected_points[clause],
                    "actual": actual_points[clause],
                }
                for clause in expected_points
                if actual_points[clause] != expected_points[clause]
            }
            point_regions = [
                {
                    "article": article,
                    "clause": clause,
                    "expected": expected_points[clause],
                    "actual": actual_points[clause],
                    "missing": [
                        value for value in expected_points[clause]
                        if value not in actual_points[clause]
                    ],
                    "unexpected": [
                        value for value in actual_points[clause]
                        if value not in expected_points[clause]
                    ],
                    "status": (
                        "PASS"
                        if actual_points[clause] == expected_points[clause]
                        else "FAIL"
                    ),
                }
                for clause in expected_points
            ]
            expected_source_pages = list(gold_region.get("source_pages", []))
            source_page_mismatch = actual_source_pages != expected_source_pages
            gold_status = (
                "PASS"
                if (
                    sequence == expected
                    and not duplicates
                    and not source_page_mismatch
                )
                else "FAIL"
            )
            if gold_status == "FAIL":
                blocking_errors.append(
                    f"{document_id} Article {article} gold mismatch: "
                    f"expected {expected}, actual {sequence}, missing {missing}, "
                    f"unexpected {unexpected}, duplicates {duplicates}, "
                    f"source_pages "
                    f"expected {expected_source_pages}, actual {actual_source_pages}"
                )
            for point_region in point_regions:
                if point_region["status"] == "FAIL":
                    blocking_errors.append(
                        f"{document_id} Article {article} Clause "
                        f"{point_region['clause']} structural gold point mismatch: "
                        f"expected {point_region['expected']}, "
                        f"actual {point_region['actual']}, "
                        f"missing {point_region['missing']}, "
                        f"unexpected {point_region['unexpected']}"
                    )
        elif duplicates:
            blocking_errors.append(
                f"{document_id} Article {article} has duplicate outer clauses {duplicates}"
            )

        status = gold_status or ("FAIL" if duplicates else "PASS")
        articles.append({
            "article": article,
            "outer_clauses": sequence,
            "jumps": jumps,
            "duplicates": duplicates,
            "review_items": review_by_article.get(article.lower(), 0),
            "expected_outer_clauses": expected,
            "missing": missing,
            "unexpected": unexpected,
            "expected_outer_points": expected_points,
            "actual_outer_points": actual_points,
            "point_mismatches": point_mismatches,
            "point_regions": point_regions,
            "expected_source_pages": expected_source_pages,
            "actual_source_pages": actual_source_pages,
            "source_page_mismatch": source_page_mismatch,
            "verification": gold_region.get("verification") if gold_region else None,
            "gold_status": gold_status,
            "status": status,
        })

    issue_counts = Counter(str(item.get("issue_type")) for item in reviews)
    gold_rows = [article for article in articles if article["gold_status"] is not None]
    return {
        "document_id": document_id,
        "article_count": len(article_numbers),
        "articles": articles,
        "gold_article_count": len(gold_rows),
        "gold_passed": sum(article["gold_status"] == "PASS" for article in gold_rows),
        "gold_failed": sum(article["gold_status"] == "FAIL" for article in gold_rows),
        "missing_outer_clause_count": sum(len(article["missing"]) for article in gold_rows),
        "unexpected_outer_clause_count": sum(
            len(article["unexpected"]) for article in gold_rows
        ),
        "point_mismatch_count": sum(
            len(article["point_mismatches"]) for article in gold_rows
        ),
        "point_region_count": sum(
            len(article["point_regions"]) for article in gold_rows
        ),
        "point_regions_passed": sum(
            point["status"] == "PASS"
            for article in gold_rows
            for point in article["point_regions"]
        ),
        "point_regions_failed": sum(
            point["status"] == "FAIL"
            for article in gold_rows
            for point in article["point_regions"]
        ),
        "missing_gold_point_count": sum(
            len(point["missing"])
            for article in gold_rows
            for point in article["point_regions"]
        ),
        "unexpected_gold_point_count": sum(
            len(point["unexpected"])
            for article in gold_rows
            for point in article["point_regions"]
        ),
        "source_page_mismatch_count": sum(
            article["source_page_mismatch"] for article in gold_rows
        ),
        "sequence_jump_count": sum(len(article["jumps"]) for article in articles),
        "duplicate_clause_count": sum(len(article["duplicates"]) for article in articles),
        "quoted_heading_counts": {
            issue_type: issue_counts.get(issue_type, 0)
            for issue_type in QUOTED_HEADING_ISSUES
        },
        "payload_point_heading_ignored": issue_counts.get(PAYLOAD_POINT_ISSUE, 0),
        "recovery_counts": {
            issue_type: issue_counts.get(issue_type, 0)
            for issue_type in RECOVERY_ISSUES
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
    gold: Mapping[str, Any],
) -> Dict[str, Any]:
    review_rows = list(review_items)
    documents = {
        document_id: audit_amendment_document(
            document_id,
            per_document.get(document_id, []),
            review_rows,
            gold,
        )
        for document_id in AMENDMENT_DOCUMENT_IDS
    }
    blocking_errors = [
        error
        for document in documents.values()
        for error in document["blocking_errors"]
    ]
    article_matrix = [
        {
            "document": document_id,
            "article": article["article"],
            "expected_outer_clauses": article["expected_outer_clauses"],
            "actual_outer_clauses": article["outer_clauses"],
            "missing": article["missing"],
            "unexpected": article["unexpected"],
            "duplicates": article["duplicates"],
            "point_mismatches": article["point_mismatches"],
            "source_page_mismatch": article["source_page_mismatch"],
            "status": article["gold_status"],
        }
        for document_id, document in documents.items()
        for article in document["articles"]
        if article["gold_status"] is not None
    ]
    point_matrix = [
        {
            "document": document_id,
            "article": article["article"],
            "clause": point["clause"],
            "expected": point["expected"],
            "actual": point["actual"],
            "missing": point["missing"],
            "unexpected": point["unexpected"],
            "status": point["status"],
        }
        for document_id, document in documents.items()
        for article in document["articles"]
        if article["gold_status"] is not None
        for point in article["point_regions"]
    ]
    article_passed = sum(row["status"] == "PASS" for row in article_matrix)
    point_passed = sum(row["status"] == "PASS" for row in point_matrix)
    article_failed = sum(row["status"] == "FAIL" for row in article_matrix)
    point_failed = sum(row["status"] == "FAIL" for row in point_matrix)
    return {
        "documents": documents,
        "structural_gold_articles": len(article_matrix),
        "structural_gold_clauses": sum(
            len(row["expected_outer_clauses"]) for row in article_matrix
        ),
        "structural_gold_point_regions": len(point_matrix),
        "structural_gold_regions": len(article_matrix) + len(point_matrix),
        "structural_gold_articles_passed": article_passed,
        "structural_gold_articles_failed": article_failed,
        "structural_gold_points_passed": point_passed,
        "structural_gold_points_failed": point_failed,
        "structural_gold_passed": article_passed + point_passed,
        "structural_gold_failed": article_failed + point_failed,
        "unexpected_gold_points": sum(
            len(row["unexpected"]) for row in point_matrix
        ),
        "missing_gold_points": sum(len(row["missing"]) for row in point_matrix),
        "matrix": article_matrix,
        "point_matrix": point_matrix,
        "blocking_errors": blocking_errors,
        "status": "PASS" if not blocking_errors else "FAIL",
    }
