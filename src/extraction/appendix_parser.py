#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Appendix Parser for Legal Provision Extraction Pipeline v0.1.
Specialized parser for document appendices (e.g. ND_165_2024 Appendix I).
"""

import re
from typing import List, Dict, Any, Tuple
from src.extraction.models import (
    PageData, LegalProvision, Hierarchy, SourceSpan, TemporalInfo, ParseMeta, ReviewItem
)

class AppendixParser:
    def __init__(self, doc_metadata: Dict[str, Any]):
        self.doc_metadata = doc_metadata
        self.doc_id = doc_metadata["document_id"]
        self.doc_effective_from = doc_metadata.get("effective_from", "2025-01-01")

    def parse_pages(self, pages: List[PageData]) -> Tuple[List[Dict[str, Any]], List[ReviewItem]]:
        appendix_records: List[Dict[str, Any]] = []
        review_items: List[ReviewItem] = []

        RE_APP_HEADER = re.compile(r"^(PHỤ LỤC|Phụ lục)\s+([IVXLCDM\d]+|[A-Z])", re.IGNORECASE)

        current_app: Optional[Dict[str, Any]] = None

        def finalize_app():
            nonlocal current_app
            if current_app:
                app_num = current_app["number"]
                app_id = f"{self.doc_id}_APP_{app_num}"

                record = {
                    "appendix_id": app_id,
                    "document_id": self.doc_id,
                    "source_file": current_app["file"],
                    "page_start": current_app["page_start"],
                    "page_end": current_app["page_end"],
                    "heading": current_app["heading"],
                    "text": "\n".join(current_app["lines"]).strip(),
                    "table": None
                }
                appendix_records.append(record)
                current_app = None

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

                m = RE_APP_HEADER.match(line_s)
                if m:
                    finalize_app()
                    app_num = m.group(2)
                    current_app = {
                        "number": app_num,
                        "heading": line_s,
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }
                    continue

                if current_app is not None:
                    current_app["page_end"] = log_page
                    current_app["lines"].append(line_s)
                else:
                    # Generic appendix start if no explicit PHỤ LỤC header found on page 1
                    current_app = {
                        "number": "I",
                        "heading": line_s,
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }

        finalize_app()
        return appendix_records, review_items
