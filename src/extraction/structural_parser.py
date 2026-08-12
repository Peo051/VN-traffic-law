#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Structural Parser regex utilities for Legal Provision Extraction Pipeline v0.1.
Regex patterns for detecting Vietnamese legal headings (Phần, Chương, Mục, Điều, Khoản, Điểm).
"""

import re
from typing import Optional, Tuple, List

# Heading patterns
RE_PART = re.compile(r"^(PHẦN|Phần)\s+([IVXLCDM\d]+|[A-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĐ]+(?:\s+[A-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĐ]+)*)[\.\:]?\s*(.*)$", re.IGNORECASE)
RE_CHAPTER = re.compile(r"^(CHƯƠNG|Chương)\s+([IVXLCDM\d]+)[\.\:]?\s*(.*)$", re.IGNORECASE)
RE_SECTION = re.compile(r"^(MỤC|Mục)\s+(\d+)[\.\:]?\s*(.*)$", re.IGNORECASE)

# Article heading pattern requiring period or colon after Article number to distinguish from body citations
RE_ARTICLE = re.compile(
    r"^(?:ĐIỀU|Điều|ĐIÊU|Điêu|ÐIỀU|Ðiều|DIỀU|Diều)\s+"
    r"(?P<number>\d+[a-z]?)(?:(?P<punct>[\.:])\s*|\s+)(?P<title>.*)$"
)
RE_ARTICLE_OCR_A4 = re.compile(
    r"^(?:ĐIỀU|Điều|ĐIÊU|Điêu|ÐIỀU|Ðiều|DIỀU|Diều)\s+"
    r"A(?P<tail>\d+)\s*[\.:]\s*(?P<title>.*)$"
)

RE_CLAUSE = re.compile(r"^(\d+)\.\s*(.*)$")
RE_POINT = re.compile(r"^([a-zđĐ])[\)\.]\s*(.*)$", re.IGNORECASE)

# Body citation filter
RE_BODY_CITATION = re.compile(r"^(của|tại|theo|về|được|nêu)\s+(Luật|Nghị định|Thông tư|Quy định|Khoản|Điều)\b", re.IGNORECASE)

class StructuralParser:
    @staticmethod
    def match_part(line: str) -> Optional[Tuple[str, str]]:
        m = RE_PART.match(line.strip())
        if m:
            return m.group(2).strip(), m.group(3).strip()
        return None

    @staticmethod
    def match_chapter(line: str) -> Optional[Tuple[str, str]]:
        m = RE_CHAPTER.match(line.strip())
        if m:
            return m.group(2).strip(), m.group(3).strip()
        return None

    @staticmethod
    def match_section(line: str) -> Optional[Tuple[str, str]]:
        m = RE_SECTION.match(line.strip())
        if m:
            return m.group(2).strip(), m.group(3).strip()
        return None

    @staticmethod
    def match_article(line: str) -> Optional[Tuple[str, str]]:
        line_s = line.strip().lstrip(",;:_-*# ")
        m = RE_ARTICLE.match(line_s)
        ocr_a4_match = RE_ARTICLE_OCR_A4.match(line_s)
        if not m and ocr_a4_match:
            return f"4{ocr_a4_match.group('tail')}", ocr_a4_match.group("title").strip()
        if m:
            art_num = m.group("number").strip()
            rest = m.group("title").strip()
            # Filter out body citations
            if rest and RE_BODY_CITATION.match(rest):
                return None
            if m.group("punct") is None and re.match(
                r"^(Luật|Nghị định|Thông tư|Quy chuẩn|khoản|điểm)\b",
                rest,
                re.IGNORECASE,
            ):
                return None
            if rest.endswith("của Luật này.") or rest.endswith("của Nghị định này."):
                return None
            return art_num, rest
        return None

    @staticmethod
    def match_clause(line: str) -> Optional[Tuple[int, str]]:
        m = RE_CLAUSE.match(line.strip())
        if m:
            try:
                cl_num = int(m.group(1))
                return cl_num, m.group(2).strip()
            except ValueError:
                return None
        return None

    @staticmethod
    def match_point(line: str) -> Optional[Tuple[str, str]]:
        m = RE_POINT.match(line.strip())
        if m:
            pt_ltr = m.group(1).lower()
            return pt_ltr, m.group(2).strip()
        return None

    @staticmethod
    def normalize_point_id(point_str: str) -> str:
        """
        Normalizes point letter for canonical ID generation.
        Specifically converts 'đ' -> 'DD' so that provision_id contains no non-ASCII characters.
        """
        pt = point_str.upper()
        if pt in ["Đ", "Đ"]:
            return "DD"
        return pt
