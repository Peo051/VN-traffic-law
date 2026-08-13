#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Context-aware classification of Vietnamese amendment operations."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Optional

from .reference_parser import fold_vietnamese


OPERATIONS = {"modify", "replace", "add", "repeal", "rename", "renumber", "unresolved"}


@dataclass(frozen=True)
class OperationParse:
    operation: str
    confidence: float
    basis: str
    new_structure: bool = False


def _clean(text: str) -> str:
    folded = fold_vietnamese(text).lstrip(" “”\"'._-:;")
    folded = re.sub(r"^\s*(?:(?:\d+|dd|[a-z])[\.)]\s*)?", "", folded)
    return folded.lstrip(" “”\"'._-:;")


def parse_operation(text: str, *, parent_context: Optional[str] = None) -> OperationParse:
    """Classify an operation using its complete atomic source context."""
    folded = _clean(text)
    parent = _clean(parent_context or "")
    context = f"{folded} {parent}".strip()

    if re.match(r"(?:doi\s+ten|thay\s+ten)\b", folded):
        return OperationParse("rename", 1.0, "explicit_rename")
    if re.match(r"(?:danh\s+so\s+lai|sua\s+so\s+thu\s+tu|chuyen\s+thanh)\b", folded):
        return OperationParse("renumber", 1.0, "explicit_renumber")
    if re.match(r"bai\s+bo\b", folded):
        return OperationParse("repeal", 1.0, "explicit_structural_repeal")
    if re.match(r"bo\s+(?:cum\s+tu|tu|so)\b", folded):
        return OperationParse("modify", 1.0, "explicit_fragment_deletion")
    if re.match(r"thay\s+the\b", folded):
        return OperationParse("replace", 1.0, "explicit_replacement")

    supplement = re.match(r"b[eo]+\s+sung\b", folded)
    if supplement:
        remainder = folded[supplement.end() :].lstrip(" ,;:")
        structural = bool(re.match(r"(?:cac\s+)?(?:diem|khoan|dieu)\b", remainder))
        if structural:
            return OperationParse("add", 1.0, "explicit_structural_addition", True)
        return OperationParse("modify", 1.0, "explicit_fragment_addition")

    if re.match(r"sua\s+(?:doi|doi,\s*b[eo]+\s+sung|doi\s+b[eo]+\s+sung)\b", folded):
        return OperationParse("modify", 1.0, "explicit_modification")
    if any(token in context for token in ("sua doi", "bo sung", "thay the", "bai bo")):
        return OperationParse("unresolved", 0.5, "operation_only_in_parent_context")
    return OperationParse("unresolved", 0.0, "no_deterministic_operation_grammar")


def scope_is_explicit_addition(text: str, scope: Mapping[str, Optional[str]]) -> bool:
    """Detect the added member in a mixed modify-and-add operation."""
    folded = _clean(text)
    matches = list(re.finditer(r"b[eo]+\s+sung\s+(?:cac\s+)?(diem|khoan|dieu)\s+", folded))
    for match in matches:
        prefix = folded[max(0, match.start() - 12) : match.start()]
        if re.search(r"sua\s+doi,?\s*$", prefix):
            continue
        end_candidates = [
            position
            for position in (
                folded.find(" vao ", match.end()),
                folded.find(" tai ", match.end()),
                folded.find(" nhu sau", match.end()),
            )
            if position >= 0
        ]
        phrase = folded[match.end() : min(end_candidates) if end_candidates else len(folded)]
        explicitly_inserted = bool(
            re.search(r"(?:^|\s)va\s*$", prefix)
            or re.search(r"\bvao\s+(?:sau|truoc)\b", folded[match.end() :])
        )
        if not explicitly_inserted:
            continue
        kind = match.group(1)
        value = {
            "diem": scope.get("point"),
            "khoan": scope.get("clause"),
            "dieu": scope.get("article"),
        }.get(kind)
        if value is not None and re.search(rf"(?<![a-z0-9]){re.escape(str(value))}(?![a-z0-9])", phrase):
            return True
    return False


def operation_for_scope(
    parsed: OperationParse,
    text: str,
    scope: Mapping[str, Optional[str]],
) -> OperationParse:
    if parsed.operation == "modify" and scope_is_explicit_addition(text, scope):
        return OperationParse("add", 1.0, "mixed_operation_explicit_addition", True)
    return parsed
