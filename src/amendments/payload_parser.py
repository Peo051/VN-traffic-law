#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exact-text payload parsing and fragment safety checks."""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Mapping, Optional

from .reference_parser import fold_vietnamese, parse_target_scopes


OPEN_QUOTES = "[\"“]"
CLOSE_QUOTES = "[\"”]"


def _quoted_pair(text: str, lead: str, middle: Optional[str] = None) -> Optional[tuple[str, Optional[str]]]:
    if middle:
        pattern = rf"{lead}\s*{OPEN_QUOTES}(.*?){CLOSE_QUOTES}\s*{middle}\s*{OPEN_QUOTES}(.*?){CLOSE_QUOTES}"
    else:
        pattern = rf"{lead}\s*{OPEN_QUOTES}(.*?){CLOSE_QUOTES}"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    return match.group(1), match.group(2) if middle else None


def _after_intro(text: str) -> Optional[str]:
    intro = re.search(r"như\s+sau\s*:", text, re.IGNORECASE)
    if not intro:
        return None
    payload = text[intro.end() :].strip()
    if payload.startswith(("\"", "“")):
        payload = payload[1:]
    payload = re.sub(r"[\"”]\s*[.;]?\s*$", "", payload).strip()
    return payload or None


def _quoted_body_after_heading(text: str) -> Optional[str]:
    match = re.search(r"\n\s*[\"“](.*)[\"”]", text, re.DOTALL)
    return match.group(1).strip() if match else None


def _target_text(payload: Optional[str], scope: Optional[Mapping[str, Any]]) -> Optional[str]:
    if not payload or not scope:
        return payload
    point = scope.get("point")
    clause = scope.get("clause")
    article = scope.get("article")
    patterns = []
    if point:
        patterns.append(rf"(?m)^\s*[\"“]?{re.escape(str(point))}\)\s+")
    if clause and not point:
        patterns.append(rf"(?m)^\s*[\"“]?{re.escape(str(clause))}[\.,]\s+")
    if article and not clause:
        patterns.append(rf"(?mi)^\s*[\"“]?Điều\s+{re.escape(str(article))}\b")
    for pattern in patterns:
        match = re.search(pattern, payload)
        if not match:
            continue
        next_marker = re.search(
            r"(?m)^\s*(?:[a-zđ]\)|\d+[a-z]?[\.,]|Điều\s+\d+[a-z]?)\s+",
            payload[match.end() :],
        )
        end = match.end() + next_marker.start() if next_marker else len(payload)
        return payload[match.start() : end].strip().rstrip(";”)\"")
    return payload


def parse_payload(
    source_text: str,
    operation: str,
    *,
    scope: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """Return an exact-text payload; source text is never paraphrased."""
    parse_text = source_text.replace("Ï", '"')
    replacement = _quoted_pair(
        parse_text,
        r"Thay\s+th[ếểe]\s+(?:(?:cụm\s+từ|từ)\s*)?",
        r"bằng\s+(?:(?:cụm\s+từ|từ)\s*)?",
    )
    if replacement is None:
        indirect = re.search(
            rf"Thay\s+th[ếểe]\s+(?:các\s+)?(?:cụm\s+từ|từ)\s*{OPEN_QUOTES}"
            rf"(.*?){CLOSE_QUOTES}.*?\bb.ng\s+(?:cụm\s+từ|từ)\s*{OPEN_QUOTES}"
            rf"(.*?){CLOSE_QUOTES}",
            parse_text,
            re.IGNORECASE | re.DOTALL,
        )
        if indirect:
            replacement = (indirect.group(1), indirect.group(2))
    if replacement:
        return {
            "kind": "fragment_replace",
            "old_text": replacement[0],
            "new_text": replacement[1],
            "occurrence_policy": "all_in_explicit_target_scope",
            "source_text": source_text,
        }

    addition = re.search(
        rf"B[^\s,.;:]{{1,2}}\s+sung\s+(?:cụm\s+từ|từ)\s*{OPEN_QUOTES}(.*?){CLOSE_QUOTES}\s+"
        rf"(vào\s+(?:sau|trước))\s+(?:cụm\s+từ|từ)\s*{OPEN_QUOTES}(.*?){CLOSE_QUOTES}",
        parse_text,
        re.IGNORECASE | re.DOTALL,
    )
    if addition:
        return {
            "kind": "fragment_add",
            "text": addition.group(1),
            "position": "after" if "sau" in addition.group(2).lower() else "before",
            "anchor_text": addition.group(3),
            "occurrence_policy": "all_in_explicit_target_scope",
            "source_text": source_text,
        }

    deletion_candidates = []
    folded_start = re.sub(
        r"^\s*(?:(?:\d+|dd|[a-z])[\.)]\s*)?", "", fold_vietnamese(parse_text)
    ).lstrip(" “”\"'._-:;")
    if folded_start.startswith("bo "):
        for match in re.finditer(
            rf"(?:Bỏ\s+)?(?:cụm\s+từ|từ|số)\s*{OPEN_QUOTES}(.*?)[\"”`]\s+tại\s+"
            rf"(.*?)(?=,\s*(?:cụm\s+từ|từ|số)\s*{OPEN_QUOTES}|$)",
            parse_text,
            re.IGNORECASE | re.DOTALL,
        ):
            candidate_scopes = parse_target_scopes(f"tại {match.group(2)}")
            deletion_candidates.append((match.group(1), candidate_scopes))
    deletion = None
    for old_text, candidate_scopes in deletion_candidates:
        if scope and any(
            candidate.get("article") == str(scope.get("article"))
            and candidate.get("clause") == (
                str(scope.get("clause")) if scope.get("clause") is not None else None
            )
            and candidate.get("point") == scope.get("point")
            for candidate in candidate_scopes
        ):
            deletion = (old_text, None)
            break
    if deletion is None and len(deletion_candidates) == 1:
        deletion = (deletion_candidates[0][0], None)
    if deletion is None:
        deletion = _quoted_pair(parse_text, r"Bỏ\s+(?:(?:cụm\s+từ|từ|số)\s*)?")
    if deletion:
        return {
            "kind": "fragment_delete",
            "old_text": deletion[0],
            "occurrence_policy": "all_in_explicit_target_scope",
            "source_text": source_text,
        }

    full_text = _after_intro(source_text) or _quoted_body_after_heading(source_text)
    if full_text is not None:
        return {
            "kind": "new_text" if operation == "add" else "full_text",
            "text": _target_text(full_text, scope),
            "source_text": source_text,
        }
    if operation == "repeal":
        return {"kind": "repeal", "source_text": source_text}
    if operation in {"rename", "renumber"}:
        return {"kind": operation, "source_text": source_text}
    return {"kind": "reference_only", "source_text": source_text}


def _normalized_with_spans(text: str) -> tuple[str, list[tuple[int, int]]]:
    characters: list[str] = []
    spans: list[tuple[int, int]] = []
    pending_separator: Optional[tuple[int, int]] = None
    for index, original in enumerate(text):
        if original in {"Ì", "Ï", "¡", "§", "©", "€", "ø"}:
            continue
        base = "d" if original.lower() == "đ" else original
        folded = "".join(
            char
            for char in unicodedata.normalize("NFD", base.lower())
            if unicodedata.category(char) != "Mn"
        )
        alphanumeric = "".join(char for char in folded if char.isalnum())
        if alphanumeric:
            if pending_separator and characters and characters[-1] != " ":
                characters.append(" ")
                spans.append(pending_separator)
            pending_separator = None
            for char in alphanumeric:
                characters.append(char)
                spans.append((index, index + 1))
        elif characters:
            pending_separator = (
                pending_separator[0] if pending_separator else index,
                index + 1,
            )
    return "".join(characters).strip(), spans[: len("".join(characters).strip())]


def _fragment_spans(needle: str, target_text: str) -> list[tuple[int, int]]:
    normalized_needle, _ = _normalized_with_spans(needle)
    normalized_target, spans = _normalized_with_spans(target_text)
    if not normalized_needle:
        return []
    matches = list(re.finditer(re.escape(normalized_needle), normalized_target))
    results = []
    for match in matches:
        start_span = spans[match.start()]
        end_span = spans[match.end() - 1]
        results.append((start_span[0], end_span[1]))
    return results


def fragment_match_count(payload: Mapping[str, Any], target_text: str) -> Optional[int]:
    kind = payload.get("kind")
    needle = payload.get("anchor_text") if kind == "fragment_add" else payload.get("old_text")
    if kind not in {"fragment_add", "fragment_replace", "fragment_delete"} or not needle:
        return None
    return len(_fragment_spans(str(needle), target_text))


def apply_fragment(payload: Mapping[str, Any], target_text: str) -> str:
    count = fragment_match_count(payload, target_text)
    multiple_allowed = payload.get("occurrence_policy") == "all_in_explicit_target_scope"
    if count == 0 or (count != 1 and not multiple_allowed):
        raise ValueError(f"fragment requires a deterministic match, found {count}")
    kind = str(payload["kind"])
    needle = str(payload.get("anchor_text") if kind == "fragment_add" else payload.get("old_text"))
    spans = _fragment_spans(needle, target_text)

    def replacement(original: str) -> str:
        if kind == "fragment_replace":
            return str(payload.get("new_text") or "")
        if kind == "fragment_delete":
            return ""
        if payload.get("position") == "before":
            return f"{payload.get('text', '')}{original}"
        return f"{original}{payload.get('text', '')}"

    selected = spans if multiple_allowed else spans[:1]
    result = target_text
    for start, end in reversed(selected):
        result = result[:start] + replacement(result[start:end]) + result[end:]
    return result
