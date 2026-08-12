#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QCVN Parser for Legal Provision Extraction Pipeline v0.1.
Specialized parser for QCVN 41:2024/BGTVT technical provisions, road signs, pavement markings, and annexes.
"""

import re
from typing import List, Dict, Any, Tuple
from src.extraction.models import (
    PageData, LegalProvision, Hierarchy, SourceSpan, TemporalInfo, ParseMeta, ReviewItem
)
from src.extraction.structural_parser import StructuralParser

class QCVNParser:
    def __init__(self, doc_metadata: Dict[str, Any]):
        self.doc_metadata = doc_metadata
        self.doc_id = doc_metadata["document_id"]
        self.doc_effective_from = doc_metadata.get("effective_from", "2025-01-01")
        self.doc_effective_to = doc_metadata.get("effective_to")

    def parse_pages(self, pages: List[PageData]) -> Tuple[List[LegalProvision], List[ReviewItem]]:
        provisions: List[LegalProvision] = []
        review_items: List[ReviewItem] = []

        current_chapter: Optional[str] = None
        current_section: Optional[str] = None
        current_article: Optional[Dict[str, Any]] = None

        RE_QCVN_ARTICLE = re.compile(r"^(ĐIỀU|Điều)\s+(\d+)\s*[\.\:]?\s*(.*)$")
        RE_QCVN_APPENDIX = re.compile(r"^(PHỤ LỤC|Phụ lục)\s+([A-Z\d]+)\s*[\.\:]?\s*(.*)$")

        def finalize_article():
            nonlocal current_article
            if current_article:
                art_num = current_article["number"]
                node_type = current_article["node_type"]
                prov_id = f"{self.doc_id}_{node_type.upper()}_{art_num}"

                h = Hierarchy(
                    chapter=current_chapter,
                    section=current_section,
                    article=str(art_num)
                )

                span = SourceSpan(
                    file=current_article["file"],
                    page_start=current_article["page_start"],
                    page_end=current_article["page_end"]
                )

                text = "\n".join(current_article["lines"]).strip()

                temp_info = TemporalInfo(
                    effective_from=self.doc_effective_from,
                    effective_to=self.doc_effective_to,
                    source="document_default"
                )

                provision = LegalProvision(
                    provision_id=prov_id,
                    document_id=self.doc_id,
                    provision_type=node_type,
                    parent_provision_id=None,
                    hierarchy=h,
                    title=current_article["title"],
                    text=text,
                    text_scope="full",
                    source_spans=[span],
                    temporal=temp_info,
                    parse=ParseMeta(method="qcvn_deterministic", confidence=1.0, needs_review=False)
                )
                provisions.append(provision)
                current_article = None

        for pdata in pages:
            rel_file = pdata.source.file
            log_page = pdata.logical_page
            norm_text = pdata.normalized_text

            if not norm_text or not norm_text.strip():
                continue

            lines = norm_text.split("\n")
            for line in lines:
                line_s = line.strip()
                if not line_s:
                    continue

                chap_match = StructuralParser.match_chapter(line_s)
                if chap_match:
                    current_chapter = chap_match[0]
                    continue

                app_match = RE_QCVN_APPENDIX.match(line_s)
                if app_match:
                    finalize_article()
                    app_ltr, app_title = app_match.group(2), app_match.group(3)
                    current_article = {
                        "number": app_ltr.upper(),
                        "title": app_title if app_title else f"Phụ lục {app_ltr}",
                        "node_type": "appendix",
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }
                    continue

                art_match = RE_QCVN_ARTICLE.match(line_s)
                if art_match:
                    finalize_article()
                    art_num, art_title = art_match.group(2), art_match.group(3)
                    current_article = {
                        "number": art_num,
                        "title": art_title if art_title else f"Điều {art_num}",
                        "node_type": "article",
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }
                    continue

                if current_article is not None:
                    current_article["page_end"] = log_page
                    current_article["lines"].append(line_s)

        finalize_article()
        return provisions, review_items
