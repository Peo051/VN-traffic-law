#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic parser for Vietnamese legal article hierarchies."""

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from src.extraction.models import (
    Hierarchy,
    LegalProvision,
    PageData,
    ParseMeta,
    ReviewItem,
    SourceSpan,
    TemporalInfo,
)
from src.extraction.structural_parser import StructuralParser


class LegalParser:
    """Parse canonical outer Articles, Clauses, and Points.

    Amendment payloads remain verbatim inside their outer provision text, but
    quoted replacement headings are not promoted into the amendment document's
    canonical hierarchy.
    """

    VERSION = "0.9"
    QUOTE_AWARE_DOCUMENTS = frozenset({
        "LAW_112_2025",
        "LAW_118_2025",
        "ND_238_2026",
        "ND_241_2026",
    })
    NESTED_POINT_AWARE_DOCUMENTS = frozenset({
        "LAW_118_2025",
        "ND_238_2026",
        "ND_241_2026",
    })
    OCR_POINT_AWARE_DOCUMENTS = NESTED_POINT_AWARE_DOCUMENTS | frozenset({
        "ND_165_2024",
        "ND_168_2024",
    })
    BASE_OCR_POINT_AWARE_DOCUMENTS = frozenset({
        "ND_165_2024",
        "ND_168_2024",
    })

    def __init__(self, doc_metadata: Dict[str, Any]):
        self.doc_metadata = doc_metadata
        self.doc_id = doc_metadata["document_id"]
        self.doc_effective_from = doc_metadata.get("effective_from")
        self.doc_effective_to = doc_metadata.get("effective_to")
        self.effective_exceptions = doc_metadata.get("effective_exceptions", [])

    @staticmethod
    def _article_number_parts(article_number: str) -> Tuple[int, str]:
        match = re.fullmatch(r"(\d+)([a-z]?)", article_number, re.IGNORECASE)
        if not match:
            return -1, ""
        return int(match.group(1)), match.group(2).lower()

    @staticmethod
    def _quote_state(line: str, in_quote: bool) -> Tuple[bool, bool]:
        stripped = line.lstrip()
        if in_quote:
            closes_typographic = "”" in line
            # A stray ASCII quote at the beginning of an OCR continuation is
            # not a reliable closing boundary. Canonical source closers occur
            # at the end of the quoted payload, optionally before punctuation.
            closes_ascii = bool(re.search(r'"\s*[\.;,:\)\]]*\s*$', stripped))
            return True, not (closes_typographic or closes_ascii)

        starts_typographic = stripped.startswith("“")
        starts_ascii = stripped.startswith('"')
        if not starts_typographic and not starts_ascii:
            return False, False

        if starts_typographic:
            return True, "”" not in stripped[1:]
        return True, stripped[1:].count('"') == 0

    def _flatten_lines(self, pages: List[PageData]) -> List[Dict[str, Any]]:
        records: List[Dict[str, Any]] = []
        in_quote = False
        quote_aware = self.doc_id in self.QUOTE_AWARE_DOCUMENTS
        for page in pages:
            page_lines = page.normalized_text.split("\n")
            first_content_index = next(
                (index for index, value in enumerate(page_lines) if value.strip()),
                None,
            )
            for line_index, raw_line in enumerate(page_lines):
                line = raw_line.strip()
                if not line:
                    continue
                if (
                    self.doc_id in self.BASE_OCR_POINT_AWARE_DOCUMENTS
                    and line_index == first_content_index
                    and line in {
                        str(page.logical_page),
                        str(page.source.source_page),
                    }
                ):
                    continue
                if quote_aware:
                    quoted, in_quote = self._quote_state(line, in_quote)
                else:
                    quoted, in_quote = False, False
                records.append({
                    "page": page,
                    "line": line,
                    "quoted": quoted,
                    "starts_quote": line.lstrip().startswith(('"', "“", "”")),
                })
        return records

    def _select_canonical_articles(
        self,
        records: List[Dict[str, Any]],
        review_items: List[ReviewItem],
    ) -> Set[int]:
        candidates: List[Tuple[int, str, str]] = []
        for index, record in enumerate(records):
            if record["starts_quote"]:
                continue
            match = StructuralParser.match_article(record["line"])
            if match:
                candidates.append((index, match[0], match[1]))

        accepted: Set[int] = set()
        last_number = 0
        last_suffix = ""
        started = False
        has_article_one = any(
            self._article_number_parts(article_number) == (1, "")
            for _record_index, article_number, _title in candidates
        )

        for candidate_index, (record_index, article_number, _title) in enumerate(candidates):
            number, suffix = self._article_number_parts(article_number)
            accept = False
            gap = False

            if not started:
                accept = (number == 1 and not suffix) or not has_article_one
            elif suffix:
                accept = number == last_number and suffix > last_suffix
            elif number == last_number + 1:
                accept = True
            elif number > last_number + 1:
                next_number = None
                if candidate_index + 1 < len(candidates):
                    next_number, _ = self._article_number_parts(candidates[candidate_index + 1][1])
                # Recover from a single OCR-missed heading only when the next
                # candidate confirms a continuing outer sequence.
                if number - last_number <= 2 and next_number == number + 1:
                    accept = True
                    gap = True

            if accept:
                accepted.add(record_index)
                started = True
                last_number = number
                last_suffix = suffix
                if gap:
                    page = records[record_index]["page"]
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="article_sequence_gap",
                        severity="warning",
                        context=f"Accepted Article {article_number} after an OCR-visible numbering gap.",
                        parser_decision="accepted_with_sequence_gap",
                        reason="The following heading confirmed the canonical outer sequence.",
                    ))
                continue

            page = records[record_index]["page"]
            review_items.append(ReviewItem(
                document_id=self.doc_id,
                source_file=page.source.file,
                page=page.logical_page,
                issue_type="noncanonical_article_heading",
                severity="info",
                context=records[record_index]["line"],
                parser_decision="preserved_as_parent_text",
                reason="Heading is quoted, duplicated, out of sequence, or a body citation.",
            ))

        return accepted

    def _apply_canonical_quote_resets(
        self,
        records: List[Dict[str, Any]],
        canonical_article_lines: Set[int],
    ) -> None:
        if self.doc_id not in self.QUOTE_AWARE_DOCUMENTS:
            return
        in_quote = False
        for index, record in enumerate(records):
            if index in canonical_article_lines:
                record["quoted"] = False
                in_quote = False
                continue
            record["quoted"], in_quote = self._quote_state(record["line"], in_quote)

    @staticmethod
    def _has_unmatched_closing_quote(line: str) -> bool:
        if line.count("”") > line.count("“"):
            return True
        return line.count('"') % 2 == 1 and line.rstrip(" .;,:").endswith('"')

    def _missing_open_quote_end(
        self,
        records: List[Dict[str, Any]],
        start_index: int,
        canonical_article_lines: Set[int],
    ) -> Optional[int]:
        """Find a deterministic OCR-dropped opening quote boundary.

        The candidate must close before another outer amendment-operation
        heading or canonical Article. This keeps sequence gaps available for
        review instead of treating every numeric jump as quoted payload.
        """
        for index in range(start_index, min(len(records), start_index + 100)):
            if index != start_index and index in canonical_article_lines:
                return None
            line = records[index]["line"]
            if index != start_index:
                clause = StructuralParser.match_clause(line)
                if clause and StructuralParser.looks_like_amendment_heading(clause[1]):
                    return None
            if self._has_unmatched_closing_quote(line):
                return index
        return None

    def _resolve_temporal(
        self,
        article_number: Optional[str],
        clause_number: Optional[int],
        point_letter: Optional[str],
    ) -> TemporalInfo:
        default = TemporalInfo(
            effective_from=self.doc_effective_from,
            effective_to=self.doc_effective_to,
            source="document_default",
        )
        if not article_number:
            return default

        article_int, _ = self._article_number_parts(article_number)
        for exception in self.effective_exceptions:
            for target in exception.get("targets", []):
                if target.get("article") != article_int:
                    continue
                target_clause = target.get("clause")
                target_points = [str(value).lower() for value in target.get("points", [])]
                if target_clause is not None and target_clause != clause_number:
                    continue
                if target_points and point_letter is not None and point_letter.lower() not in target_points:
                    continue
                if target_points and point_letter is None and clause_number is not None:
                    # The clause inherits the exception because it contains
                    # point-level targets, matching the v0.1 temporal semantics.
                    pass
                return TemporalInfo(
                    effective_from=exception.get("effective_from"),
                    effective_to=exception.get("effective_to"),
                    source="document_effective_exception",
                )
        return default

    @staticmethod
    def _extend_source(container: Dict[str, Any], page: PageData) -> None:
        spans = container["source_spans"]
        if spans and spans[-1]["file"] == page.source.file:
            spans[-1]["page_end"] = page.logical_page
        else:
            spans.append({
                "file": page.source.file,
                "page_start": page.logical_page,
                "page_end": page.logical_page,
            })

    @staticmethod
    def _source_spans(container: Dict[str, Any]) -> List[SourceSpan]:
        return [SourceSpan(**span) for span in container["source_spans"]]

    def parse_pages(self, pages: List[PageData]) -> Tuple[List[LegalProvision], List[ReviewItem]]:
        provisions: List[LegalProvision] = []
        review_items: List[ReviewItem] = []

        for page in pages:
            if not page.normalized_text.strip():
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=page.source.file,
                    page=page.logical_page,
                    issue_type="empty_page",
                    severity="warning",
                    context=f"Page {page.logical_page} extracted text is empty.",
                    parser_decision="skipped_empty_page",
                    reason="No readable text was extracted from the source page.",
                ))

        records = self._flatten_lines(pages)
        canonical_article_lines = self._select_canonical_articles(records, review_items)
        self._apply_canonical_quote_resets(records, canonical_article_lines)

        current_part: Optional[str] = None
        current_chapter: Optional[str] = None
        current_section: Optional[str] = None
        current_article: Optional[Dict[str, Any]] = None
        current_clause: Optional[Dict[str, Any]] = None
        current_point: Optional[Dict[str, Any]] = None
        seen_clause_numbers: Set[int] = set()
        seen_point_ids: Set[str] = set()
        last_point_letter: Optional[str] = None
        last_clause_number = 0
        recovered_quote_end: Optional[int] = None
        payload_mode: Optional[str] = None
        document_body_ended = False

        def parse_meta(container: Dict[str, Any]) -> ParseMeta:
            return ParseMeta(
                method="deterministic",
                confidence=1.0,
                needs_review=False,
                contains_amendment_payload=container.get("contains_amendment_payload", False),
            )

        def append_to(container: Optional[Dict[str, Any]], line: str, page: PageData, quoted: bool) -> None:
            if container is None:
                return
            container["lines"].append(line)
            self._extend_source(container, page)
            if quoted:
                container["contains_amendment_payload"] = True

        def record_quoted_heading(
            line: str,
            page: PageData,
            *,
            known_type: Optional[str] = None,
        ) -> None:
            issue_type = None
            if known_type == "clause" or StructuralParser.match_quoted_clause(line):
                issue_type = "quoted_clause_heading_ignored"
            elif StructuralParser.match_quoted_article(line):
                issue_type = "quoted_article_heading_ignored"
            elif StructuralParser.match_quoted_point(line):
                issue_type = "quoted_point_heading_ignored"
            if issue_type is None:
                return
            parent_id = None
            if current_point is not None and current_clause is not None:
                parent_id = (
                    f"{current_clause['provision_id']}_PT_"
                    f"{StructuralParser.normalize_point_id(current_point['point_letter'])}"
                )
            elif current_clause is not None:
                parent_id = current_clause["provision_id"]
            elif current_article is not None:
                parent_id = current_article["provision_id"]
            review_items.append(ReviewItem(
                document_id=self.doc_id,
                source_file=page.source.file,
                page=page.logical_page,
                issue_type=issue_type,
                severity="info",
                context=line,
                parser_decision=f"preserved_in_{parent_id or 'parent_text'}",
                reason=(
                    "The structural-looking line is inside deterministic quoted "
                    "amendment payload and is not part of the outer hierarchy."
                ),
            ))

        def record_payload_point_heading(
            line: str,
            page: PageData,
            *,
            reason: str,
        ) -> None:
            point = StructuralParser.match_quoted_point(line)
            if point is None or current_clause is None:
                return
            normalized_heading = f"{point[0]}) {point[1]}".rstrip()
            review_items.append(ReviewItem(
                document_id=self.doc_id,
                source_file=page.source.file,
                page=page.logical_page,
                issue_type="payload_point_heading_ignored",
                severity="info",
                context=line,
                parser_decision=f"preserved_in_{current_clause['provision_id']}",
                reason=(
                    "The outer Clause announces a replacement/addition payload, "
                    "while this Point is target text rather than an outer Point."
                ),
                recovery={
                    "event": "payload_point_heading_ignored",
                    "document_id": self.doc_id,
                    "article": (
                        current_article["article_number"]
                        if current_article else None
                    ),
                    "outer_clause": current_clause["clause_number"],
                    "raw_heading": line,
                    "normalized_heading": normalized_heading,
                    "source_page": page.logical_page,
                    "reason": reason,
                    "confidence": 1.0,
                },
            ))

        def finalize_point() -> None:
            nonlocal current_point
            if current_point is None or current_clause is None or current_article is None:
                current_point = None
                return
            point_letter = current_point["point_letter"]
            point_id = f"{current_clause['provision_id']}_PT_{StructuralParser.normalize_point_id(point_letter)}"
            provisions.append(LegalProvision(
                provision_id=point_id,
                document_id=self.doc_id,
                provision_type="point",
                parent_provision_id=current_clause["provision_id"],
                hierarchy=Hierarchy(
                    part=current_part,
                    chapter=current_chapter,
                    section=current_section,
                    article=current_article["article_number"],
                    clause=current_clause["clause_number"],
                    point=point_letter,
                ),
                title=None,
                text="\n".join(current_point["lines"]).strip(),
                text_scope="self",
                source_spans=self._source_spans(current_point),
                temporal=self._resolve_temporal(
                    current_article["article_number"],
                    current_clause["clause_number"],
                    point_letter,
                ),
                parse=parse_meta(current_point),
            ))
            current_point = None

        def finalize_clause() -> None:
            nonlocal current_clause
            finalize_point()
            if current_clause is None or current_article is None:
                current_clause = None
                return
            provisions.append(LegalProvision(
                provision_id=current_clause["provision_id"],
                document_id=self.doc_id,
                provision_type="clause",
                parent_provision_id=current_article["provision_id"],
                hierarchy=Hierarchy(
                    part=current_part,
                    chapter=current_chapter,
                    section=current_section,
                    article=current_article["article_number"],
                    clause=current_clause["clause_number"],
                    point=None,
                ),
                title=None,
                text="\n".join(current_clause["lines"]).strip(),
                text_scope="full",
                source_spans=self._source_spans(current_clause),
                temporal=self._resolve_temporal(
                    current_article["article_number"],
                    current_clause["clause_number"],
                    None,
                ),
                parse=parse_meta(current_clause),
            ))
            current_clause = None

        def finalize_article() -> None:
            nonlocal current_article
            finalize_clause()
            if current_article is None:
                return
            provisions.append(LegalProvision(
                provision_id=current_article["provision_id"],
                document_id=self.doc_id,
                provision_type="article",
                parent_provision_id=None,
                hierarchy=Hierarchy(
                    part=current_part,
                    chapter=current_chapter,
                    section=current_section,
                    article=current_article["article_number"],
                    clause=None,
                    point=None,
                ),
                title=current_article["title"],
                text="\n".join(current_article["lines"]).strip(),
                text_scope="full",
                source_spans=self._source_spans(current_article),
                temporal=self._resolve_temporal(current_article["article_number"], None, None),
                parse=parse_meta(current_article),
            ))
            current_article = None

        for record_index, record in enumerate(records):
            page: PageData = record["page"]
            line = record["line"]
            quoted = record["quoted"]

            if document_body_ended:
                continue
            if (
                self.doc_id in self.QUOTE_AWARE_DOCUMENTS
                and (
                    StructuralParser.looks_like_signature_footer(line)
                    or (
                        self.doc_id in self.NESTED_POINT_AWARE_DOCUMENTS
                        and StructuralParser.looks_like_enactment_footer(line)
                    )
                )
            ):
                finalize_article()
                document_body_ended = True
                continue

            if record_index in canonical_article_lines:
                finalize_article()
                article_number, title = StructuralParser.match_article(line)  # type: ignore[misc]
                current_article = {
                    "article_number": article_number,
                    "title": title or None,
                    "provision_id": f"{self.doc_id}_ART_{article_number.upper()}",
                    "lines": [line],
                    "source_spans": [],
                    "contains_amendment_payload": False,
                }
                self._extend_source(current_article, page)
                seen_clause_numbers = set()
                seen_point_ids = set()
                last_point_letter = None
                last_clause_number = 0
                recovered_quote_end = None
                payload_mode = None
                continue

            embedded_article = StructuralParser.match_quoted_article(line)
            if (
                current_article is not None
                and current_clause is None
                and embedded_article is not None
                and StructuralParser.looks_like_full_article_operation(
                    current_article.get("title") or ""
                )
            ):
                payload_mode = "article"
                record_quoted_heading(line, page)
                append_to(current_article, line, page, True)
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=page.source.file,
                    page=page.logical_page,
                    issue_type="payload_boundary_inferred",
                    severity="info",
                    context=line,
                    parser_decision=f"entered_article_payload_{current_article['provision_id']}",
                    reason=(
                        "A whole-Article amendment operation is followed by an "
                        "embedded target Article heading; its nested hierarchy is payload."
                    ),
                    recovery={
                        "event": "payload_boundary_inferred",
                        "raw_heading": line,
                        "canonical_heading": None,
                        "reason": "whole_article_restatement_context",
                        "confidence": 1.0,
                        "source_page": page.logical_page,
                    },
                ))
                continue

            if payload_mode == "article":
                record_quoted_heading(line, page)
                append_to(current_article, line, page, True)
                continue

            if recovered_quote_end is not None:
                record_quoted_heading(line, page)
                append_to(current_point, line, page, True)
                append_to(current_clause, line, page, True)
                append_to(current_article, line, page, True)
                if record_index >= recovered_quote_end:
                    recovered_quote_end = None
                continue

            if quoted:
                reset_clause = StructuralParser.match_clause(line)
                if reset_clause is None and current_article is not None:
                    reset_clause = StructuralParser.match_ocr_clause(
                        line,
                        expected_number=last_clause_number + 1,
                    )
                reset_point = StructuralParser.match_point(line)
                resumes_outer_point = bool(
                    current_clause is not None
                    and reset_point is not None
                    and self.doc_id in self.NESTED_POINT_AWARE_DOCUMENTS
                    and StructuralParser.looks_like_amendment_heading(reset_point[1])
                )
                if not resumes_outer_point and not (
                    reset_clause
                    and reset_clause[0] == last_clause_number + 1
                    and StructuralParser.looks_like_amendment_heading(reset_clause[1])
                ):
                    record_quoted_heading(line, page)
                    append_to(current_point, line, page, True)
                    append_to(current_clause, line, page, True)
                    append_to(current_article, line, page, True)
                    continue
                quoted = False
                record["quoted"] = False
                resumed_outer = (
                    f"point_{reset_point[0]}"
                    if resumes_outer_point and reset_point is not None
                    else f"clause_{reset_clause[0]}"
                )
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=page.source.file,
                    page=page.logical_page,
                    issue_type="ocr_quote_boundary_recovered",
                    severity="info",
                    context=line,
                    parser_decision=f"resumed_outer_{resumed_outer}",
                    reason=(
                        "The next expected outer amendment operation closes a stale "
                        "OCR quote state whose source closing mark was omitted."
                    ),
                ))
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=page.source.file,
                    page=page.logical_page,
                    issue_type="payload_to_outer_transition_recovered",
                    severity="info",
                    context=line,
                    parser_decision=f"resumed_outer_{resumed_outer}",
                    reason=(
                        "Expected numbering and amendment-operation wording identify "
                        "a genuine outer clause after payload."
                    ),
                    recovery={
                        "event": "payload_to_outer_transition_recovered",
                        "raw_heading": line,
                        "canonical_heading": line,
                        "reason": "expected_number_and_operation_semantics",
                        "confidence": 1.0,
                        "source_page": page.logical_page,
                    },
                ))

            if payload_mode == "clause":
                payload_clause = StructuralParser.match_clause(line)
                if payload_clause is None and current_article is not None:
                    payload_clause = StructuralParser.match_ocr_clause(
                        line,
                        expected_number=last_clause_number + 1,
                    )
                if not (
                    payload_clause
                    and payload_clause[0] == last_clause_number + 1
                    and StructuralParser.looks_like_amendment_heading(payload_clause[1])
                ):
                    if (
                        self.doc_id in self.NESTED_POINT_AWARE_DOCUMENTS
                        and StructuralParser.match_quoted_point(line)
                    ):
                        record_payload_point_heading(
                            line,
                            page,
                            reason="inferred_clause_payload_state",
                        )
                    else:
                        record_quoted_heading(line, page)
                    append_to(current_point, line, page, True)
                    append_to(current_clause, line, page, True)
                    append_to(current_article, line, page, True)
                    continue
                payload_mode = None
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=page.source.file,
                    page=page.logical_page,
                    issue_type="payload_to_outer_transition_recovered",
                    severity="info",
                    context=line,
                    parser_decision=f"resumed_outer_clause_{payload_clause[0]}",
                    reason=(
                        "Expected numbering and amendment-operation wording close "
                        "the inferred unquoted payload state."
                    ),
                    recovery={
                        "event": "payload_to_outer_transition_recovered",
                        "raw_heading": line,
                        "canonical_heading": line,
                        "reason": "expected_number_and_operation_semantics",
                        "confidence": 1.0,
                        "source_page": page.logical_page,
                    },
                ))

            part_match = StructuralParser.match_part(line)
            if part_match:
                current_part = part_match[0]
                continue
            chapter_match = StructuralParser.match_chapter(line)
            if chapter_match:
                current_chapter = chapter_match[0]
                continue
            section_match = StructuralParser.match_section(line)
            if section_match:
                current_section = section_match[0]
                continue

            clause_match = StructuralParser.match_clause(line)
            recovered_ocr_clause = False
            if clause_match is None and current_article is not None:
                clause_match = StructuralParser.match_ocr_clause(
                    line,
                    expected_number=last_clause_number + 1,
                    allow_substantive=(
                        self.doc_id in self.BASE_OCR_POINT_AWARE_DOCUMENTS
                    ),
                )
                recovered_ocr_clause = clause_match is not None
            if clause_match and current_article is not None:
                clause_number = clause_match[0]
                current_heading = current_clause["lines"][0] if current_clause else ""
                current_intro = StructuralParser.match_clause(current_heading)
                introduces_payload = bool(
                    current_intro
                    and StructuralParser.looks_like_payload_introducer(current_intro[1])
                )
                if (
                    self.doc_id in self.QUOTE_AWARE_DOCUMENTS
                    and introduces_payload
                    and not StructuralParser.looks_like_amendment_heading(clause_match[1])
                ):
                    quote_end = self._missing_open_quote_end(
                        records,
                        record_index,
                        canonical_article_lines,
                    )
                    if quote_end is not None:
                        record_quoted_heading(line, page, known_type="clause")
                        append_to(current_point, line, page, True)
                        append_to(current_clause, line, page, True)
                        append_to(current_article, line, page, True)
                        if quote_end > record_index:
                            recovered_quote_end = quote_end
                        continue
                    payload_mode = "clause"
                    record_quoted_heading(line, page, known_type="clause")
                    append_to(current_point, line, page, True)
                    append_to(current_clause, line, page, True)
                    append_to(current_article, line, page, True)
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="payload_boundary_inferred",
                        severity="info",
                        context=line,
                        parser_decision=f"preserved_in_{current_clause['provision_id']}",
                        reason=(
                            "A replacement payload was announced, while this numbered "
                            "substantive heading is not the next outer amendment operation."
                        ),
                        recovery={
                            "event": "payload_boundary_inferred",
                            "raw_heading": line,
                            "canonical_heading": None,
                            "reason": "payload_introducer_and_nonoperation_heading",
                            "confidence": 1.0,
                            "source_page": page.logical_page,
                        },
                    ))
                    continue

                recovered_outer_number = False
                if (
                    self.doc_id in self.QUOTE_AWARE_DOCUMENTS
                    and current_clause is not None
                    and clause_number == 1
                    and last_clause_number >= 2
                    and StructuralParser.looks_like_amendment_heading(clause_match[1])
                    and not introduces_payload
                ):
                    expected_number = last_clause_number + 1
                    raw_heading = line
                    clause_match = (expected_number, clause_match[1])
                    clause_number = expected_number
                    recovered_outer_number = True
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="ocr_outer_clause_number_recovered",
                        severity="info",
                        context=raw_heading,
                        parser_decision=f"normalized_to_outer_clause_{expected_number}",
                        reason=(
                            "A repeated OCR 1 follows a continuous outer sequence, begins "
                            "an amendment operation, and no replacement payload is pending."
                        ),
                        recovery={
                            "event": "ocr_outer_clause_number_recovered",
                            "raw_heading": raw_heading,
                            "canonical_heading": f"{expected_number}. {clause_match[1]}",
                            "reason": "sequence_operation_and_nonpayload_context",
                            "confidence": 1.0,
                            "source_page": page.logical_page,
                        },
                    ))
                if clause_number not in seen_clause_numbers and clause_number > last_clause_number:
                    canonical_line = line
                    if recovered_ocr_clause or recovered_outer_number:
                        canonical_line = f"{clause_number}. {clause_match[1]}".rstrip()
                    if recovered_ocr_clause:
                        review_items.append(ReviewItem(
                            document_id=self.doc_id,
                            source_file=page.source.file,
                            page=page.logical_page,
                            issue_type="ocr_clause_heading_recovered",
                            severity="info",
                            context=line,
                            parser_decision=f"normalized_to_clause_{clause_number}",
                            reason=(
                                "The OCR glyph maps to the next expected outer clause "
                                "number and is supported by the signed source layout."
                            ),
                        ))
                    if clause_number > last_clause_number + 1:
                        review_items.append(ReviewItem(
                            document_id=self.doc_id,
                            source_file=page.source.file,
                            page=page.logical_page,
                            issue_type="outer_clause_sequence_jump",
                            severity="info",
                            context=line,
                            parser_decision="accepted_with_sequence_jump",
                            reason=(
                                f"Outer clause sequence advanced from {last_clause_number} "
                                f"to {clause_number}; signed-source review is required."
                            ),
                        ))
                    finalize_clause()
                    current_clause = {
                        "clause_number": clause_number,
                        "provision_id": f"{current_article['provision_id']}_CL_{clause_number}",
                        "lines": [canonical_line],
                        "source_spans": [],
                        "contains_amendment_payload": False,
                    }
                    self._extend_source(current_clause, page)
                    append_to(current_article, canonical_line, page, False)
                    seen_clause_numbers.add(clause_number)
                    seen_point_ids = set()
                    last_point_letter = None
                    last_clause_number = clause_number
                    continue

            point_match = StructuralParser.match_point(line)
            recovered_ocr_point = False
            expected_point = StructuralParser.next_point(last_point_letter)
            if (
                point_match is None
                and current_clause is not None
                and self.doc_id in self.OCR_POINT_AWARE_DOCUMENTS
            ):
                point_match = StructuralParser.match_ocr_point(line, expected_point)
                if point_match is not None:
                    recovered_ocr_point = True
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="ocr_outer_point_letter_recovered",
                        severity="info",
                        context=line,
                        parser_decision=f"normalized_to_outer_point_{point_match[0]}",
                        reason=(
                            "The OCR glyph maps to the next expected outer Point and "
                            "the surrounding source hierarchy supports a point heading."
                        ),
                        recovery={
                            "event": "ocr_outer_point_letter_recovered",
                            "document_id": self.doc_id,
                            "article": (
                                current_article["article_number"]
                                if current_article else None
                            ),
                            "outer_clause": current_clause["clause_number"],
                            "raw_heading": line,
                            "normalized_heading": f"{point_match[0]}) {point_match[1]}",
                            "source_page": page.logical_page,
                            "reason": "next_outer_point_sequence_and_source_glyph",
                            "confidence": 1.0,
                        },
                    ))
            if point_match and current_clause is not None:
                point_letter, point_body = point_match
                current_heading = current_clause["lines"][0]
                current_intro = StructuralParser.match_clause(current_heading)
                introduces_payload = bool(
                    current_intro
                    and StructuralParser.looks_like_payload_introducer(current_intro[1])
                )
                is_amendment_operation = StructuralParser.looks_like_amendment_heading(
                    point_body
                )

                point_suffix = StructuralParser.normalize_point_id(point_letter)
                expected_suffix = (
                    StructuralParser.normalize_point_id(expected_point)
                    if expected_point is not None else None
                )
                if (
                    self.doc_id in self.BASE_OCR_POINT_AWARE_DOCUMENTS
                    and expected_point is not None
                    and point_letter.lower() != expected_point
                    and point_suffix in seen_point_ids
                    and expected_suffix not in seen_point_ids
                ):
                    raw_heading = line
                    point_letter = expected_point
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="ocr_outer_point_letter_recovered",
                        severity="info",
                        context=raw_heading,
                        parser_decision=f"normalized_to_outer_point_{point_letter}",
                        reason=(
                            "A repeated OCR point glyph was normalized to the next "
                            "unused Vietnamese sequence slot."
                        ),
                    ))

                if (
                    self.doc_id in self.OCR_POINT_AWARE_DOCUMENTS
                    and last_point_letter is not None
                    and expected_point is not None
                    and (
                        (point_letter.lower() == "đ" and expected_point == "d")
                        or (point_letter.lower() == "d" and expected_point == "đ")
                    )
                ):
                    raw_heading = line
                    point_letter = expected_point
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="ocr_outer_point_letter_recovered",
                        severity="info",
                        context=raw_heading,
                        parser_decision=f"normalized_to_outer_point_{point_letter}",
                        reason=(
                            "The OCR glyph does not distinguish consecutive d and đ "
                            "labels; the next Vietnamese point sequence slot resolves it."
                        ),
                        recovery={
                            "event": "ocr_outer_point_letter_recovered",
                            "document_id": self.doc_id,
                            "article": (
                                current_article["article_number"]
                                if current_article else None
                            ),
                            "outer_clause": current_clause["clause_number"],
                            "raw_heading": raw_heading,
                            "normalized_heading": f"{point_letter}) {point_body}",
                            "source_page": page.logical_page,
                            "reason": "next_vietnamese_point_sequence_and_d_dd_ocr",
                            "confidence": 1.0,
                        },
                    ))

                if (
                    self.doc_id in self.OCR_POINT_AWARE_DOCUMENTS
                    and last_point_letter is not None
                    and expected_point is not None
                    and point_letter.lower() != expected_point
                    and StructuralParser.point_follows(point_letter, expected_point)
                    and (not introduces_payload or is_amendment_operation)
                ):
                    raw_heading = line
                    point_letter = expected_point
                    review_items.append(ReviewItem(
                        document_id=self.doc_id,
                        source_file=page.source.file,
                        page=page.logical_page,
                        issue_type="ocr_outer_point_letter_recovered",
                        severity="info",
                        context=raw_heading,
                        parser_decision=f"normalized_to_outer_point_{point_letter}",
                        reason=(
                            "A later OCR point letter was normalized to the next expected "
                            "outer Point using sequence and hierarchy context."
                        ),
                        recovery={
                            "event": "ocr_outer_point_letter_recovered",
                            "document_id": self.doc_id,
                            "article": (
                                current_article["article_number"]
                                if current_article else None
                            ),
                            "outer_clause": current_clause["clause_number"],
                            "raw_heading": raw_heading,
                            "normalized_heading": f"{point_letter}) {point_body}",
                            "source_page": page.logical_page,
                            "reason": "next_outer_point_sequence_and_hierarchy_context",
                            "confidence": 1.0,
                        },
                    ))

                if (
                    self.doc_id in self.NESTED_POINT_AWARE_DOCUMENTS
                    and introduces_payload
                    and not is_amendment_operation
                ):
                    record_payload_point_heading(
                        line,
                        page,
                        reason="payload_introducer_and_nonoperation_point_heading",
                    )
                    append_to(current_point, line, page, True)
                    append_to(current_clause, line, page, True)
                    append_to(current_article, line, page, True)
                    continue

                point_suffix = StructuralParser.normalize_point_id(point_letter)
                if point_suffix not in seen_point_ids:
                    finalize_point()
                    canonical_line = line
                    if recovered_ocr_point or point_letter != point_match[0]:
                        canonical_line = f"{point_letter}) {point_body}".rstrip()
                    current_point = {
                        "point_letter": point_letter,
                        "lines": [canonical_line],
                        "source_spans": [],
                        "contains_amendment_payload": False,
                    }
                    self._extend_source(current_point, page)
                    append_to(current_clause, canonical_line, page, False)
                    append_to(current_article, canonical_line, page, False)
                    seen_point_ids.add(point_suffix)
                    last_point_letter = point_letter.lower()
                    continue

            append_to(current_point, line, page, False)
            append_to(current_clause, line, page, False)
            append_to(current_article, line, page, False)

        finalize_article()

        seen_ids: Set[str] = set()
        for provision in provisions:
            if provision.provision_id in seen_ids:
                span = provision.source_spans[0]
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=span.file,
                    page=span.page_start,
                    issue_type="duplicate_provision_id",
                    severity="error",
                    context=f"Duplicate provision_id {provision.provision_id} was emitted.",
                    parser_decision="retained_for_validation_failure",
                    reason="Canonical IDs must be unique; the parser must be corrected.",
                ))
            seen_ids.add(provision.provision_id)

        return provisions, review_items
