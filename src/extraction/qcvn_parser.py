#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic parser for QCVN technical Articles and appendices."""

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


RE_QCVN_APPENDIX = re.compile(
    r"^(?:PHỤ LỤC|Phụ lục)\s+([A-ZĐ\d]+)\s*[\.:]?\s*(.*)$",
    re.IGNORECASE,
)


class QCVNParser:
    VERSION = "0.2"

    def __init__(self, doc_metadata: Dict[str, Any]):
        self.doc_metadata = doc_metadata
        self.doc_id = doc_metadata["document_id"]
        self.doc_effective_from = doc_metadata.get("effective_from", "2025-01-01")
        self.doc_effective_to = doc_metadata.get("effective_to")

    def parse_pages(self, pages: List[PageData]) -> Tuple[List[LegalProvision], List[ReviewItem]]:
        records: List[Tuple[PageData, str]] = []
        for page in pages:
            for raw_line in page.normalized_text.split("\n"):
                line = raw_line.strip()
                if line:
                    records.append((page, line))

        article_lines: Set[int] = set()
        expected_article = 1
        last_article_index = -1
        for index, (page, line) in enumerate(records):
            match = StructuralParser.match_article(line)
            if not match:
                continue
            article_number = match[0]
            if article_number.isdigit() and int(article_number) == expected_article:
                article_lines.add(index)
                last_article_index = index
                expected_article += 1

        appendix_lines: Set[int] = set()
        seen_appendices: Set[str] = set()
        for index, (page, line) in enumerate(records):
            if index <= last_article_index:
                continue
            match = RE_QCVN_APPENDIX.match(line)
            if not match:
                continue
            appendix_number = match.group(1).upper()
            if appendix_number not in seen_appendices:
                seen_appendices.add(appendix_number)
                appendix_lines.add(index)

        provisions: List[LegalProvision] = []
        current_node: Optional[Dict[str, Any]] = None
        current_chapter: Optional[str] = None
        current_section: Optional[str] = None

        def extend_source(node: Dict[str, Any], page: PageData) -> None:
            spans = node["source_spans"]
            if spans and spans[-1]["file"] == page.source.file:
                spans[-1]["page_end"] = page.logical_page
            else:
                spans.append({
                    "file": page.source.file,
                    "page_start": page.logical_page,
                    "page_end": page.logical_page,
                })

        def finalize_node() -> None:
            nonlocal current_node
            if current_node is None:
                return
            node_type = current_node["node_type"]
            number = current_node["number"]
            provisions.append(LegalProvision(
                provision_id=f"{self.doc_id}_{node_type.upper()}_{number}",
                document_id=self.doc_id,
                provision_type=node_type,
                parent_provision_id=None,
                hierarchy=Hierarchy(
                    chapter=current_node["chapter"],
                    section=current_node["section"],
                    article=str(number),
                ),
                title=current_node["title"],
                text="\n".join(current_node["lines"]).strip(),
                text_scope="full",
                source_spans=[SourceSpan(**span) for span in current_node["source_spans"]],
                temporal=TemporalInfo(
                    effective_from=self.doc_effective_from,
                    effective_to=self.doc_effective_to,
                    source="document_default",
                ),
                parse=ParseMeta(method="qcvn_deterministic", confidence=1.0, needs_review=False),
            ))
            current_node = None

        for index, (page, line) in enumerate(records):
            if index in article_lines:
                finalize_node()
                article_number, title = StructuralParser.match_article(line)  # type: ignore[misc]
                current_node = {
                    "node_type": "article",
                    "number": article_number,
                    "title": title or f"Điều {article_number}",
                    "chapter": current_chapter,
                    "section": current_section,
                    "lines": [line],
                    "source_spans": [],
                }
                extend_source(current_node, page)
                continue

            if index in appendix_lines:
                finalize_node()
                match = RE_QCVN_APPENDIX.match(line)
                assert match is not None
                appendix_number = match.group(1).upper()
                title = match.group(2).strip() or f"Phụ lục {appendix_number}"
                current_node = {
                    "node_type": "appendix",
                    "number": appendix_number,
                    "title": title,
                    "chapter": None,
                    "section": None,
                    "lines": [line],
                    "source_spans": [],
                }
                extend_source(current_node, page)
                continue

            chapter_match = StructuralParser.match_chapter(line)
            if chapter_match and current_node is None:
                current_chapter = chapter_match[0]
                continue
            section_match = StructuralParser.match_section(line)
            if section_match and current_node is None:
                current_section = section_match[0]
                continue

            if current_node is not None:
                current_node["lines"].append(line)
                extend_source(current_node, page)

        finalize_node()
        return provisions, []
