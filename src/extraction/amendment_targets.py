#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QA-only amendment target hierarchy and reference auditing.

This module never creates legal provisions or amendment events. It derives
target references from the canonical amendment-source hierarchy, classifies
whether each target should pre-exist, and checks the frozen Phase 2 corpus.
"""

import json
import os
import re
import unicodedata
from collections import Counter
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


AMENDMENT_TARGET_DOCUMENTS = {
    "ND_238_2026": {
        "target_document_id": "ND_168_2024",
        "operative_articles": range(1, 20),
    },
    "ND_241_2026": {
        "target_document_id": "ND_165_2024",
        "operative_articles": range(1, 26),
    },
}

# The canonical amendment text retains a small number of source-PDF OCR
# substitutions in target labels. These reviewed overrides affect only the QA
# inventory and are never consulted by runtime legal provision extraction.
SIGNED_REFERENCE_OVERRIDES = {
    "ND_238_2026_ART_9_CL_3": {
        "operation_family": "modify",
        "expected_preexisting": True,
        "scopes": [
            ("26", "13", "c"),
            ("26", "13", "d"),
        ],
        "verification": "signed_pdf_page_6",
    },
}


def load_target_structure_gold(root_dir: str) -> Dict[str, Any]:
    path = os.path.join(root_dir, "metadata", "amendment_target_structure_gold.json")
    with open(path, "r", encoding="utf-8") as stream:
        return json.load(stream)


def _point_suffix(point: str) -> str:
    return "DD" if point.lower() == "đ" else point.upper()


def canonical_target_id(
    document_id: str,
    article: str,
    clause: Optional[str] = None,
    point: Optional[str] = None,
) -> str:
    result = f"{document_id}_ART_{article.upper()}"
    if clause is not None:
        result += f"_CL_{clause.upper()}"
    if point is not None:
        result += f"_PT_{_point_suffix(point)}"
    return result


def audit_target_structure(
    documents: Mapping[str, Sequence[Mapping[str, Any]]],
    gold: Mapping[str, Any],
) -> Dict[str, Any]:
    """Compare signed-source target gold regions with canonical children."""
    rows: List[Dict[str, Any]] = []
    blocking_errors: List[str] = []

    for document_id, document_gold in gold.get("documents", {}).items():
        records = list(documents.get(document_id, []))
        for region_id, region in document_gold.get("verified_regions", {}).items():
            article = str(region["article"])
            clause = str(region["clause"])
            expected = list(region.get("expected_points", []))
            clause_id = canonical_target_id(document_id, article, clause)
            points = [
                record for record in records
                if record.get("provision_type") == "point"
                and record.get("parent_provision_id") == clause_id
            ]
            actual = [str(record.get("hierarchy", {}).get("point")) for record in points]
            counts = Counter(actual)
            duplicates = sorted(value for value, count in counts.items() if count > 1)
            missing = [value for value in expected if value not in counts]
            unexpected = [value for value in actual if value not in expected]
            point_map = {
                str(record.get("hierarchy", {}).get("point")): record for record in points
            }
            text_failures: List[str] = []
            for point, checks in region.get("text_checks", {}).items():
                record = point_map.get(point)
                if record is None:
                    continue
                text = str(record.get("text", ""))
                for fragment in checks.get("must_contain", []):
                    if fragment not in text:
                        text_failures.append(f"point {point} missing fragment {fragment!r}")
                for fragment in checks.get("must_not_contain", []):
                    if fragment in text:
                        text_failures.append(f"point {point} contains fragment {fragment!r}")

            actual_pages = sorted({
                span.get("page_start")
                for point in points
                for span in point.get("source_spans", [])
                if span.get("page_start") is not None
            })
            expected_pages = list(region.get("source_pages", []))
            page_mismatch = bool(expected_pages and actual_pages != expected_pages)
            passed = not (
                actual != expected
                or missing
                or unexpected
                or duplicates
                or text_failures
                or page_mismatch
            )
            row = {
                "document_id": document_id,
                "region_id": region_id,
                "article": article,
                "clause": clause,
                "expected": expected,
                "actual": actual,
                "missing": missing,
                "unexpected": unexpected,
                "duplicates": duplicates,
                "expected_source_pages": expected_pages,
                "actual_source_pages": actual_pages,
                "text_failures": text_failures,
                "status": "PASS" if passed else "ERROR",
            }
            rows.append(row)
            if not passed:
                blocking_errors.append(
                    f"{document_id} {region_id}: expected {expected}, actual {actual}, "
                    f"missing {missing}, unexpected {unexpected}, duplicates {duplicates}, "
                    f"text failures {text_failures}, pages {actual_pages}"
                )

    return {
        "regions": rows,
        "target_structural_gold_regions": len(rows),
        "target_structural_gold_passed": sum(row["status"] == "PASS" for row in rows),
        "target_structural_gold_failed": sum(row["status"] != "PASS" for row in rows),
        "blocking_errors": blocking_errors,
    }


def _source_article_number(record: Mapping[str, Any]) -> Optional[int]:
    value = str(record.get("hierarchy", {}).get("article", ""))
    return int(value) if value.isdigit() else None


def _operation_header(record: Mapping[str, Any]) -> str:
    if record.get("provision_type") == "article":
        return str(record.get("title", "")).strip()
    text = str(record.get("text", "")).strip()
    match = re.search(r"như\s+sau\s*:", text, re.IGNORECASE)
    return text[:match.end()].strip() if match else text


def _canonicalize_operation_text(text: str) -> str:
    # Preserve point đ before folding Vietnamese diacritics and resolve only
    # source-observed OCR substitutions in structural references.
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"(?i)(đi[ểeê]m\s+)đ\b", r"\1DDPOINT", text)
    text = re.sub(r"(?i)(đi[ểeê]m\s+)kI\b", r"\1k1", text)
    text = re.sub(r"(?i)(đi[ểeê]m\s+)[IÏ1]\b", r"\1l", text)
    text = re.sub(r"(?i)(đi[ểeê]m\s+)¡\b", r"\1i", text)
    text = re.sub(r"(?i)(kho[ảa]n\s+)[Il]\b", r"\g<1>1", text)
    folded = unicodedata.normalize("NFD", text.lower())
    folded = "".join(
        char for char in folded if unicodedata.category(char) != "Mn"
    ).replace("đ", "d")
    return folded.replace("ddpoint", "dd")


def _strip_quoted_fragments(text: str) -> str:
    return re.sub(r"[\"“”'].*?[\"“”']", " ", text, flags=re.DOTALL)


def _operation_family(header: str) -> Tuple[str, Any, bool]:
    folded = _canonicalize_operation_text(header).lstrip(" “”\"'._-:;")
    folded = re.sub(r"^\s*(?:(?:\d+|dd|[a-z])[\.)]\s*)?", "", folded)
    folded = folded.lstrip(" “”\"'._-:;")
    if folded.startswith("thay the"):
        return "replace", True, False
    supplement = re.match(r"b[eo]+\s+sung\b", folded)
    if supplement:
        after_operation = folded[supplement.end():].lstrip(" ,;:")
        new_structure = bool(re.match(
            r"(?:cac\s+)?(?:diem|khoan|dieu)\b", after_operation
        ))
        return ("add" if new_structure else "modify"), (not new_structure), new_structure
    if folded.startswith(("bai bo", "bo ")):
        return "repeal", True, False
    if folded.startswith("sua"):
        return "modify", True, False
    return "uncertain", "uncertain", False


def _article_context(article_record: Mapping[str, Any]) -> Optional[str]:
    title = str(article_record.get("title", ""))
    lines = str(article_record.get("text", "")).splitlines()
    context = " ".join([title, *lines[1:2]])
    folded = _canonicalize_operation_text(context)
    matches = re.findall(r"\bdieu\s+(\d+[a-z]?)\b", folded)
    return matches[-1] if matches else None


def _clause_context(record: Mapping[str, Any]) -> Optional[str]:
    folded = _canonicalize_operation_text(_operation_header(record))
    insertion = re.search(r"\bvao\s+(?:sau|truoc)\b", folded)
    primary = folded[:insertion.start()] if insertion else folded
    matches = re.findall(r"\bkhoan\s+(\d+[a-z]?)\b", primary)
    return matches[-1] if matches else None


def _scope_rows(
    text: str,
    *,
    article_context: Optional[str],
    clause_context: Optional[str],
) -> List[Tuple[str, Optional[str], Optional[str]]]:
    """Return (article, clause, point) leaf references from an operation."""
    article_matches = list(re.finditer(r"\bdieu\s+(\d+[a-z]?)\b", text))
    groups: List[Tuple[str, str]] = []
    if article_matches:
        start = 0
        for match in article_matches:
            groups.append((match.group(1), text[start:match.start()]))
            start = match.end()
    elif article_context:
        groups.append((article_context, text))
    else:
        return []

    results: List[Tuple[str, Optional[str], Optional[str]]] = []
    for article, group in groups:
        point_matches = list(re.finditer(r"\bdiem\s+([a-z]{1,2}\d?)\b", group))
        clause_matches = list(re.finditer(r"\bkhoan\s+(\d+[a-z]?)\b", group))
        consumed_clauses = set()
        for point_index, point_match in enumerate(point_matches):
            next_point_start = (
                point_matches[point_index + 1].start()
                if point_index + 1 < len(point_matches)
                else len(group)
            )
            following = [
                (index, clause_match)
                for index, clause_match in enumerate(clause_matches)
                if point_match.end() <= clause_match.start() < next_point_start
            ]
            if not following:
                following = [
                    (index, clause_match)
                    for index, clause_match in enumerate(clause_matches)
                    if clause_match.start() >= point_match.end()
                ]
            clause = following[0][1].group(1) if following else clause_context
            if clause is None:
                continue
            if following:
                consumed_clauses.add(following[0][0])
            raw_point = point_match.group(1)
            point = "đ" if raw_point == "dd" else raw_point
            results.append((article, clause, point))

        for index, clause_match in enumerate(clause_matches):
            if index not in consumed_clauses:
                results.append((article, clause_match.group(1), None))
        if not point_matches and not clause_matches:
            results.append((article, None, None))

    # Preserve signed-source order while removing exact duplicates.
    return list(dict.fromkeys(results))


def _target_scopes(
    header: str,
    *,
    article_context: Optional[str],
    clause_context: Optional[str],
    new_structure: bool,
) -> List[Tuple[str, Optional[str], Optional[str]]]:
    folded = _canonicalize_operation_text(header).lstrip(" “”\"'._-:;")
    folded = re.sub(r"^\s*(?:(?:\d+|dd|[a-z])[\.)]\s*)?", "", folded)
    folded = folded.lstrip(" “”\"'._-:;")
    without_quotes = _strip_quoted_fragments(folded)
    if new_structure:
        insertion = re.search(r"\bvao\s+(?:sau|truoc)\b", without_quotes)
        primary = without_quotes[:insertion.start()] if insertion else without_quotes
        explicit_articles = re.findall(r"\bdieu\s+(\d+[a-z]?)\b", without_quotes)
        explicit_clauses = re.findall(r"\bkhoan\s+(\d+[a-z]?)\b", without_quotes)
        inferred_article = explicit_articles[-1] if explicit_articles else article_context
        return _scope_rows(
            primary,
            article_context=inferred_article,
            clause_context=explicit_clauses[-1] if explicit_clauses else clause_context,
        )

    fragment = re.search(r"\btai\b", without_quotes)
    target_text = without_quotes[fragment.end():] if fragment else without_quotes
    return _scope_rows(
        target_text,
        article_context=article_context,
        clause_context=clause_context,
    )


def _leaf_operations(
    records: Sequence[Mapping[str, Any]],
    operative_articles: Iterable[int],
) -> List[Tuple[Mapping[str, Any], Mapping[str, Any], Optional[Mapping[str, Any]]]]:
    operative = set(operative_articles)
    articles = [
        record for record in records
        if record.get("provision_type") == "article"
        and _source_article_number(record) in operative
    ]
    children: Dict[str, List[Mapping[str, Any]]] = {}
    for record in records:
        parent_id = record.get("parent_provision_id")
        if parent_id:
            children.setdefault(str(parent_id), []).append(record)

    leaves = []
    for article in articles:
        clauses = [
            child for child in children.get(str(article.get("provision_id")), [])
            if child.get("provision_type") == "clause"
        ]
        if not clauses:
            leaves.append((article, article, None))
            continue
        for clause in clauses:
            points = [
                child for child in children.get(str(clause.get("provision_id")), [])
                if child.get("provision_type") == "point"
            ]
            if points:
                leaves.extend((article, point, clause) for point in points)
            else:
                leaves.append((article, clause, None))
    return leaves


def evaluate_target_reference(
    reference: Mapping[str, Any],
    canonical_ids: Iterable[str],
) -> Dict[str, Any]:
    """Evaluate one inventory row; kept independent for focused unit tests."""
    ids = canonical_ids if isinstance(canonical_ids, set) else set(canonical_ids)
    row = dict(reference)
    canonical_id = row.get("canonical_target_id")
    if row.get("target_surface") == "noncanonical":
        row["canonical_exists"] = None
        row["verification_status"] = "NONCANONICAL"
        return row
    exists = canonical_id in ids if canonical_id else False
    row["canonical_exists"] = exists
    expected = row.get("expected_preexisting")
    if expected is True:
        row["verification_status"] = "PASS" if exists else "ERROR"
    elif expected is False:
        row["verification_status"] = "ERROR" if exists else "PASS"
    else:
        row["verification_status"] = "REVIEW"
    return row


def build_target_reference_inventory(
    source_documents: Mapping[str, Sequence[Mapping[str, Any]]],
    target_documents: Mapping[str, Sequence[Mapping[str, Any]]],
) -> List[Dict[str, Any]]:
    references: List[Dict[str, Any]] = []
    for source_document_id, config in AMENDMENT_TARGET_DOCUMENTS.items():
        target_document_id = str(config["target_document_id"])
        target_ids = {
            str(record.get("provision_id"))
            for record in target_documents.get(target_document_id, [])
        }
        for article, source, parent_clause in _leaf_operations(
            source_documents.get(source_document_id, []),
            config["operative_articles"],
        ):
            header = _operation_header(source)
            family, expected, new_structure = _operation_family(header)
            page = None
            spans = source.get("source_spans", [])
            if spans:
                page = spans[0].get("page_start")

            folded = _canonicalize_operation_text(header)
            override = SIGNED_REFERENCE_OVERRIDES.get(str(source.get("provision_id")))
            if override:
                for target_article, target_clause, target_point in override["scopes"]:
                    canonical_id = canonical_target_id(
                        target_document_id,
                        target_article,
                        target_clause,
                        target_point,
                    )
                    reference = {
                        "source_document_id": source_document_id,
                        "source_provision_id": source.get("provision_id"),
                        "operation_family": override["operation_family"],
                        "target_document_id": target_document_id,
                        "target_surface": "canonical",
                        "target_scope": {
                            "article": target_article,
                            "clause": target_clause,
                            "point": target_point,
                        },
                        "expected_preexisting": override["expected_preexisting"],
                        "canonical_target_id": canonical_id,
                        "source_page": page,
                        "reference_verification": override["verification"],
                    }
                    references.append(evaluate_target_reference(reference, target_ids))
                continue

            if re.search(r"\b(?:phu luc|mau so)\b", folded):
                reference = {
                    "source_document_id": source_document_id,
                    "source_provision_id": source.get("provision_id"),
                    "operation_family": family,
                    "target_document_id": target_document_id,
                    "target_surface": "noncanonical",
                    "target_scope": {"description": header},
                    "expected_preexisting": "uncertain",
                    "canonical_target_id": None,
                    "source_page": page,
                }
                references.append(evaluate_target_reference(reference, target_ids))
                continue

            context_article = _article_context(article)
            context_clause = (
                _clause_context(parent_clause)
                if parent_clause
                else _clause_context(article)
            )
            scopes = _target_scopes(
                header,
                article_context=context_article,
                clause_context=context_clause,
                new_structure=new_structure,
            )
            if not scopes:
                reference = {
                    "source_document_id": source_document_id,
                    "source_provision_id": source.get("provision_id"),
                    "operation_family": "uncertain",
                    "target_document_id": target_document_id,
                    "target_surface": "canonical",
                    "target_scope": {},
                    "expected_preexisting": "uncertain",
                    "canonical_target_id": None,
                    "source_page": page,
                }
                references.append(evaluate_target_reference(reference, target_ids))
                continue

            for target_article, target_clause, target_point in scopes:
                canonical_id = canonical_target_id(
                    target_document_id,
                    target_article,
                    target_clause,
                    target_point,
                )
                reference = {
                    "source_document_id": source_document_id,
                    "source_provision_id": source.get("provision_id"),
                    "operation_family": family,
                    "target_document_id": target_document_id,
                    "target_surface": "canonical",
                    "target_scope": {
                        "article": target_article,
                        "clause": target_clause,
                        "point": target_point,
                    },
                    "expected_preexisting": expected,
                    "canonical_target_id": canonical_id,
                    "source_page": page,
                }
                references.append(evaluate_target_reference(reference, target_ids))
    return references


def summarize_target_references(references: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    canonical = [row for row in references if row.get("target_surface") == "canonical"]
    existing = [row for row in canonical if row.get("expected_preexisting") is True]
    new = [row for row in canonical if row.get("expected_preexisting") is False]
    uncertain = [row for row in canonical if row.get("expected_preexisting") == "uncertain"]
    noncanonical = [row for row in references if row.get("target_surface") == "noncanonical"]
    return {
        "total_references": len(references),
        "expected_existing": len(existing),
        "existing_found": sum(row.get("canonical_exists") is True for row in existing),
        "existing_missing": sum(row.get("canonical_exists") is False for row in existing),
        "expected_new": len(new),
        "new_correctly_absent": sum(row.get("canonical_exists") is False for row in new),
        "new_unexpectedly_existing": sum(row.get("canonical_exists") is True for row in new),
        "uncertain": len(uncertain),
        "noncanonical": len(noncanonical),
        "errors": sum(row.get("verification_status") == "ERROR" for row in references),
        "reviews": sum(row.get("verification_status") == "REVIEW" for row in references),
    }


def reference_document_summaries(
    references: Sequence[Mapping[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    result = {}
    for source_document_id in AMENDMENT_TARGET_DOCUMENTS:
        result[source_document_id] = summarize_target_references([
            row for row in references
            if row.get("source_document_id") == source_document_id
        ])
    return result
