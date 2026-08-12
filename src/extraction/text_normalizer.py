#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Text Normalizer for Legal Provision Extraction Pipeline v0.1.
Performs deterministic text normalization, Unicode NFC enforcement, header/footer removal,
and artifact sanitation without rewriting legal terms or modifying raw text.
"""

import re
import unicodedata
from typing import List, Dict, Any

class TextNormalizer:
    VERSION = "0.2"

    def __init__(self):
        # QCVN & PDF extraction artifact replacements
        self.artifact_replacements = [
            (r"\uFFFE", ""),
            (r"Đi\s+ều\b", "Điều"),
            (r"Quychuẩn\b", "Quy chuẩn"),
            (r"báohiệu\b", "báo hiệu"),
            (r"bảođảm\b", "bảo đảm"),
            (r"giao thôngđường\b", "giao thông đường"),
        ]

    def normalize(self, text: str) -> str:
        if not text:
            return ""

        # 1. Unicode NFC normalization
        text = unicodedata.normalize("NFC", text)

        # 2. Normalize line endings (CRLF / CR -> LF)
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # 3. PDF text layers frequently use C0 control characters as visual
        # word separators. Preserve line breaks but normalize the other
        # controls to spaces so legal headings remain machine-readable.
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)

        # 4. Clean line by line
        lines = text.split("\n")
        cleaned_lines = []

        for line in lines:
            # Strip trailing whitespace
            l_strip = line.strip()

            # Collapse internal multiple spaces (preserving single space)
            l_clean = re.sub(r"[ \t]+", " ", l_strip)

            # Apply deterministic artifact sanitation
            for pattern, repl in self.artifact_replacements:
                l_clean = re.sub(pattern, repl, l_clean, flags=re.IGNORECASE)

            cleaned_lines.append(l_clean)

        # Rejoin lines
        result = "\n".join(cleaned_lines)

        # Merge excessive empty newlines (more than 2 consecutive newlines -> 2 newlines)
        result = re.sub(r"\n{3,}", "\n\n", result)

        return result.strip()

    def strip_headers_footers(self, page_texts: List[str]) -> List[str]:
        """
        Detects repeating headers/footers across a list of page texts and removes them.
        Line must repeat in >= 40% of pages to be classified as header/footer.
        """
        if not page_texts or len(page_texts) < 3:
            return page_texts

        line_counts: Dict[str, int] = {}
        total_pages = len(page_texts)

        for text in page_texts:
            seen_in_page = set()
            for line in text.split("\n"):
                line_s = line.strip()
                # Consider candidate headers/footers (Công báo, Số..., Page numbers)
                if line_s and (
                    re.match(r"^CÔNG BÁO/Số\s+\d+", line_s, re.IGNORECASE) or
                    re.match(r"^Ngày\s+\d{2}/\d{2}/\d{4}", line_s, re.IGNORECASE) or
                    re.match(r"^\d+$", line_s)
                ):
                    if line_s not in seen_in_page:
                        line_counts[line_s] = line_counts.get(line_s, 0) + 1
                        seen_in_page.add(line_s)

        # Repeating threshold: >= 3 pages or 30% of pages
        repeating_lines = {l for l, count in line_counts.items() if count >= 3 or (count / total_pages) >= 0.3}

        cleaned_pages = []
        for text in page_texts:
            lines = text.split("\n")
            filtered_lines = [l for l in lines if l.strip() not in repeating_lines]
            cleaned_pages.append("\n".join(filtered_lines))

        return cleaned_pages
