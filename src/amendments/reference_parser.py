#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vietnamese legal-reference parsing used by the amendment mapper.

The functions in this module operate on canonical source provisions.  They do
not read the Phase 2 target-reference QA inventory; that inventory remains an
independent validation oracle.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, Mapping, Optional, Sequence


POINT_SUFFIXES = {"đ": "DD"}
NONCANONICAL_PATTERN = re.compile(
    r"\b(?:phụ\s+lục|mẫu\s+số|biểu\s+mẫu|bảng|danh\s+mục)\b", re.IGNORECASE
)

# The signed page has labels c and d.  The canonical source text contains an
# OCR substitution in the operation header; the payload itself begins with
# the correct c)/d) labels.  This correction is source-specific and carries an
# explicit evidence label into generated events.
SIGNED_REFERENCE_CORRECTIONS: dict[str, dict[str, Any]] = {
    "ND_238_2026_ART_9_CL_3": {
        "scopes": [
            {"article": "26", "clause": "13", "point": "c"},
            {"article": "26", "clause": "13", "point": "d"},
        ],
        "basis": "signed_pdf_page_6",
    }
}


def fold_vietnamese(text: str) -> str:
    """Fold Vietnamese text while retaining the legal point đ as ``dd``."""
    normalized = unicodedata.normalize("NFC", text)
    normalized = re.sub(r"(?i)(đi[ểeê]m\s+)đ\b", r"\1DDPOINT", normalized)
    # Source-observed OCR substitutions in structural references.
    normalized = re.sub(r"(?i)(đi[ểeê]m\s+)kI\b", r"\1k1", normalized)
    normalized = re.sub(r"(?i)(đi[ểeê]m\s+)[IÏ1]\b", r"\1l", normalized)
    normalized = re.sub(r"(?i)(đi[ểeê]m\s+)¡\b", r"\1i", normalized)
    normalized = re.sub(r"(?i)(kho[ảa]n\s+)[Il]\b", r"\g<1>1", normalized)
    folded = unicodedata.normalize("NFD", normalized.lower())
    folded = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    return folded.replace("đ", "d").replace("ddpoint", "dd")


def point_suffix(point: str) -> str:
    return POINT_SUFFIXES.get(point.lower(), point.upper())


def canonical_provision_id(
    document_id: str,
    article: str,
    clause: Optional[str] = None,
    point: Optional[str] = None,
) -> str:
    result = f"{document_id}_ART_{str(article).upper()}"
    if clause is not None:
        result += f"_CL_{str(clause).upper()}"
    if point is not None:
        result += f"_PT_{point_suffix(str(point))}"
    return result


def operation_header(record: Mapping[str, Any]) -> str:
    if record.get("provision_type") == "article":
        return str(record.get("title") or "").strip()
    text = str(record.get("text") or "").strip()
    match = re.search(r"như\s+sau\s*:", text, re.IGNORECASE)
    return text[: match.end()].strip() if match else text


def strip_quoted_text(text: str) -> str:
    # OCR frequently substitutes a backtick for a closing quotation mark.
    # Normalize that glyph before removing payload quotations so later target
    # references are not swallowed together with the quoted text.
    normalized = text.replace("`", '"')
    return re.sub(r"[\"“”'].*?[\"“”']", " ", normalized, flags=re.DOTALL)


def article_context(record: Optional[Mapping[str, Any]]) -> Optional[str]:
    if not record:
        return None
    if record.get("provision_type") == "article":
        lines = str(record.get("text") or "").splitlines()
        context = " ".join([str(record.get("title") or ""), *lines[:2]])
    else:
        context = operation_header(record)
    folded = fold_vietnamese(context)
    matches = re.findall(r"\bdieu\s+(\d+[a-z]?)\b", folded)
    return matches[-1] if matches else None


def clause_context(record: Optional[Mapping[str, Any]]) -> Optional[str]:
    if not record:
        return None
    folded = fold_vietnamese(operation_header(record))
    insertion = re.search(r"\bvao\s+(?:sau|truoc)\b", folded)
    primary = folded[: insertion.start()] if insertion else folded
    matches = re.findall(r"\bkhoan\s+(\d+[a-z]?)\b", primary)
    return matches[-1] if matches else None


def _scope_rows(
    text: str,
    *,
    article_hint: Optional[str],
    clause_hint: Optional[str],
) -> list[dict[str, Optional[str]]]:
    article_matches = list(re.finditer(r"\bdieu\s+(\d+[a-z]?)\b", text))
    groups: list[tuple[str, str]] = []
    if article_matches:
        start = 0
        for match in article_matches:
            groups.append((match.group(1), text[start : match.start()]))
            start = match.end()
    elif article_hint:
        groups.append((article_hint, text))
    else:
        return []

    results: list[dict[str, Optional[str]]] = []
    for article, group in groups:
        points = list(re.finditer(r"\bdiem\s+([a-z]{1,2}\d?)\b", group))
        clauses = list(re.finditer(r"\bkhoan\s+(\d+[a-z]?)\b", group))
        consumed_clauses: set[int] = set()
        for point_index, point_match in enumerate(points):
            next_point = points[point_index + 1].start() if point_index + 1 < len(points) else len(group)
            following = [
                (index, match)
                for index, match in enumerate(clauses)
                if point_match.end() <= match.start() < next_point
            ]
            if not following:
                following = [
                    (index, match)
                    for index, match in enumerate(clauses)
                    if match.start() >= point_match.end()
                ]
            clause = following[0][1].group(1) if following else clause_hint
            if clause is None:
                continue
            if following:
                consumed_clauses.add(following[0][0])
            raw_point = point_match.group(1)
            results.append({
                "article": article,
                "clause": clause,
                "point": "đ" if raw_point == "dd" else raw_point,
            })

        for index, clause_match in enumerate(clauses):
            if index not in consumed_clauses:
                results.append({
                    "article": article,
                    "clause": clause_match.group(1),
                    "point": None,
                })
        if not points and not clauses:
            results.append({"article": article, "clause": None, "point": None})

    unique: list[dict[str, Optional[str]]] = []
    seen: set[tuple[Optional[str], Optional[str], Optional[str]]] = set()
    for scope in results:
        key = (scope["article"], scope["clause"], scope["point"])
        if key not in seen:
            unique.append(scope)
            seen.add(key)
    return unique


def parse_target_scopes(
    header: str,
    *,
    article_hint: Optional[str] = None,
    clause_hint: Optional[str] = None,
    new_structure: bool = False,
) -> list[dict[str, Optional[str]]]:
    """Parse canonical Article/Clause/Point leaf scopes in source order."""
    folded = fold_vietnamese(header).lstrip(" “”\"'._-:;")
    folded = re.sub(r"^\s*(?:(?:\d+|dd|[a-z])[\.)]\s*)?", "", folded)
    folded = folded.lstrip(" “”\"'._-:;")
    without_quotes = strip_quoted_text(folded)
    if new_structure:
        insertion = re.search(r"\bvao\s+(?:sau|truoc)\b", without_quotes)
        primary = without_quotes[: insertion.start()] if insertion else without_quotes
        explicit_articles = re.findall(r"\bdieu\s+(\d+[a-z]?)\b", without_quotes)
        explicit_clauses = re.findall(r"\bkhoan\s+(\d+[a-z]?)\b", without_quotes)
        inferred_article = explicit_articles[-1] if explicit_articles else article_hint
        return _scope_rows(
            primary,
            article_hint=inferred_article,
            clause_hint=explicit_clauses[-1] if explicit_clauses else clause_hint,
        )

    fragment = re.search(r"\btai\b", without_quotes)
    target_text = without_quotes[fragment.end() :] if fragment else without_quotes
    return _scope_rows(
        target_text,
        article_hint=article_hint,
        clause_hint=clause_hint,
    )


def is_noncanonical_reference(text: str) -> bool:
    return bool(NONCANONICAL_PATTERN.search(text))


def source_leaf_operations(
    records: Sequence[Mapping[str, Any]],
    operative_articles: Iterable[int],
) -> list[tuple[Mapping[str, Any], Mapping[str, Any], Optional[Mapping[str, Any]]]]:
    operative = set(operative_articles)
    articles = [
        record
        for record in records
        if record.get("provision_type") == "article"
        and str(record.get("hierarchy", {}).get("article", "")).isdigit()
        and int(str(record["hierarchy"]["article"])) in operative
    ]
    children: dict[str, list[Mapping[str, Any]]] = {}
    for record in records:
        parent_id = record.get("parent_provision_id")
        if parent_id:
            children.setdefault(str(parent_id), []).append(record)

    leaves = []
    for article in articles:
        clauses = [
            child
            for child in children.get(str(article.get("provision_id")), [])
            if child.get("provision_type") == "clause"
        ]
        if not clauses:
            leaves.append((article, article, None))
            continue
        for clause in clauses:
            points = [
                child
                for child in children.get(str(clause.get("provision_id")), [])
                if child.get("provision_type") == "point"
            ]
            if points:
                leaves.extend((article, point, clause) for point in points)
            else:
                leaves.append((article, clause, None))
    return leaves


def split_lettered_suboperations(text: str) -> list[str]:
    """Split source-backed lettered amendment operations, excluding payload lists."""
    intro = re.search(r"như\s+sau\s*:", text, re.IGNORECASE)
    body = text[intro.end() :] if intro else text
    matches = list(re.finditer(r"(?m)^\s*([a-zđ])\)\s+(?=(?:Sửa|Bổ|Bỗ|Bồ|Thay|Bãi|Bỏ|Đổi|Sắp))", body))
    if not matches:
        return []
    parts = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        parts.append(body[match.start() : end].strip())
    return parts
