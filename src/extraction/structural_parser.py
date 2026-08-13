#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Structural Parser regex utilities for Legal Provision Extraction Pipeline v0.1.
Regex patterns for detecting Vietnamese legal headings (Phần, Chương, Mục, Điều, Khoản, Điểm).
"""

import re
import unicodedata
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

RE_CLAUSE = re.compile(r"^(\d+)\.(?!\d)\s*(.*)$")
RE_CLAUSE_OCR_GLYPH = re.compile(r"^(?P<glyph>§)\.\s*(?P<body>.*)$")
RE_CLAUSE_OCR_PREFIX = re.compile(
    r"^[„\.,;:_*#]+\s*(?P<number>\d+)\.\s*(?P<body>.*)$"
)
RE_CLAUSE_OCR_COMMA = re.compile(r"^(?P<number>\d+),\s*(?P<body>.*)$")
RE_POINT = re.compile(
    r"^[„\.,;:_*#\-—_]*\s*([a-zđĐ])[\)\.]\s*(.*)$",
    re.IGNORECASE,
)
RE_POINT_OCR_GLYPH = re.compile(
    r"^[„\.,;:_*#\-—_]*\s*(?P<glyph>[©ø4ï¡IÏDJ198Ð€`])"
    r"(?:\)|(?=\s+(?:Buộc|Thực hiện|Điểm|Khoản|Điều|Các\b)))\s*(?P<body>.*)$",
)
RE_POINT_OCR_TOKEN = re.compile(
    r"^[„\.,;:_*#\-—_]*\s*(?P<glyph>đd|bà|độ)\)\.?\s*(?P<body>.*)$",
    re.IGNORECASE,
)
RE_CLAUSE_OCR_TOKEN = re.compile(
    r"^(?P<glyph>VÃ)\s+(?P<body>.*)$",
)
RE_CLAUSE_OCR_COLON = re.compile(
    r"^(?P<glyph>5):\s*(?P<body>.*)$",
)

OCR_CLAUSE_NUMBER_GLYPHS = {
    "§": 8,
    "VÃ": 2,
    "5:": 3,
}

OCR_POINT_GLYPHS = {
    "©": "c",
    "4": ("a", "d"),
    "ø": "g",
    "ï": "i",
    "¡": "i",
    "I": ("i", "l"),
    "Ï": "l",
    "D": "l",
    "J": "l",
    "1": ("i", "l"),
    "8": "a",
    "9": "o",
    "Ð": ("l", "t"),
    "€": "c",
    "`": "d",
    "đd": ("d", "đ"),
    "bà": "d",
    "độ": "đ",
}

POINT_SEQUENCE = (
    "a", "b", "c", "d", "đ", "e", "g", "h", "i", "k", "l", "m",
    "n", "o", "p", "q", "r", "s", "t", "u", "v", "x", "y",
)

# Body citation filter
RE_BODY_CITATION = re.compile(r"^(của|tại|theo|về|được|nêu)\s+(Luật|Nghị định|Thông tư|Quy định|Khoản|Điều)\b", re.IGNORECASE)

class StructuralParser:
    @staticmethod
    def _ascii_fold(value: str) -> str:
        folded = unicodedata.normalize("NFD", value.lower())
        return "".join(char for char in folded if unicodedata.category(char) != "Mn").replace(
            "đ", "d"
        )

    @staticmethod
    def looks_like_amendment_heading(text: str) -> bool:
        """Return whether text begins with a canonical amendment operation.

        OCR introduces many accent substitutions in scanned amendment laws, so
        the comparison intentionally folds Vietnamese diacritics. This helper
        classifies structure only; it does not infer amendment semantics.
        """
        stripped = unicodedata.normalize("NFC", text.lower()).lstrip(
            ".,;:_-*# '“”\""
        )
        if stripped.startswith("bỏ "):
            return True
        folded = StructuralParser._ascii_fold(stripped)
        if re.match(r"^b[eo]+\s+sung\b", folded):
            return True
        return folded.startswith((
            "sua ",
            "bai bo ",
            "thay ",
            "doi ten ",
            "danh so ",
        ))

    @staticmethod
    def looks_like_payload_introducer(text: str) -> bool:
        folded = StructuralParser._ascii_fold(text)
        return (
            StructuralParser.looks_like_amendment_heading(text)
            and "nhu sau" in folded
        )

    @staticmethod
    def looks_like_full_article_operation(text: str) -> bool:
        """Return whether an operation restates one complete target Article."""
        folded = StructuralParser._ascii_fold(text)
        if not StructuralParser.looks_like_amendment_heading(text):
            return False
        if any(token in folded for token in ("khoan", "diem", "ten cua", "mot so dieu")):
            return False
        return bool(re.search(r"\bdieu\s+\d+[a-z]?\b", folded))

    @staticmethod
    def looks_like_signature_footer(text: str) -> bool:
        """Detect the promulgation footer that terminates operative legal text."""
        return StructuralParser._ascii_fold(text).strip().startswith("noi nhan")

    @staticmethod
    def looks_like_enactment_footer(text: str) -> bool:
        """Detect a signed-law enactment attestation after the final provision."""
        return StructuralParser._ascii_fold(text).strip().startswith(
            "luat nay duoc quoc hoi"
        )

    @staticmethod
    def strip_opening_quote(line: str) -> str:
        return line.strip().lstrip('"“').lstrip()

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
    def match_ocr_clause(
        line: str,
        expected_number: int,
        *,
        allow_substantive: bool = False,
    ) -> Optional[Tuple[int, str]]:
        """Recover a clause heading only when its OCR glyph fits the sequence.

        The section sign is a recurring visual OCR substitution for the digit
        eight in scanned legal documents. Requiring the recovered number to be
        exactly the next expected outer clause prevents a real section symbol
        in body text from being promoted into the canonical hierarchy.
        """
        match = RE_CLAUSE_OCR_GLYPH.match(line.strip())
        if match:
            recovered_number = OCR_CLAUSE_NUMBER_GLYPHS.get(match.group("glyph"))
            if recovered_number == expected_number:
                return recovered_number, match.group("body").strip()

        token = RE_CLAUSE_OCR_TOKEN.match(line.strip())
        if token:
            recovered_number = OCR_CLAUSE_NUMBER_GLYPHS.get(token.group("glyph"))
            if recovered_number == expected_number:
                return recovered_number, token.group("body").strip()

        colon = RE_CLAUSE_OCR_COLON.match(line.strip())
        if colon:
            recovered_number = OCR_CLAUSE_NUMBER_GLYPHS.get(
                f"{colon.group('glyph')}:"
            )
            if recovered_number == expected_number:
                return recovered_number, colon.group("body").strip()

        prefixed = RE_CLAUSE_OCR_PREFIX.match(line.strip())
        comma = RE_CLAUSE_OCR_COMMA.match(line.strip())
        candidate = prefixed or comma
        if not candidate:
            return None
        recovered_number = int(candidate.group("number"))
        body = candidate.group("body").strip()
        if (
            recovered_number == expected_number
            and (
                StructuralParser.looks_like_amendment_heading(body)
                or allow_substantive
            )
        ):
            return recovered_number, body
        return None

    @staticmethod
    def match_quoted_article(line: str) -> Optional[Tuple[str, str]]:
        stripped = StructuralParser.strip_opening_quote(line)
        stripped = stripped.lstrip("'`.,;:_-*# ")
        return StructuralParser.match_article(stripped)

    @staticmethod
    def match_quoted_clause(line: str) -> Optional[Tuple[int, str]]:
        return StructuralParser.match_clause(StructuralParser.strip_opening_quote(line))

    @staticmethod
    def match_quoted_point(line: str) -> Optional[Tuple[str, str]]:
        return StructuralParser.match_point(StructuralParser.strip_opening_quote(line))

    @staticmethod
    def match_point(line: str) -> Optional[Tuple[str, str]]:
        m = RE_POINT.match(line.strip())
        if m:
            pt_ltr = m.group(1).lower()
            if pt_ltr not in POINT_SEQUENCE:
                return None
            return pt_ltr, m.group(2).strip()
        return None

    @staticmethod
    def match_ocr_point(
        line: str,
        expected_point: Optional[str],
    ) -> Optional[Tuple[str, str]]:
        """Recover a point label only when its glyph matches the next sequence slot."""
        if expected_point is None:
            return None
        match = RE_POINT_OCR_TOKEN.match(line.strip())
        if not match:
            match = RE_POINT_OCR_GLYPH.match(line.strip())
        if not match:
            return None
        candidates = OCR_POINT_GLYPHS.get(match.group("glyph"))
        if isinstance(candidates, str):
            candidates = (candidates,)
        if not candidates or expected_point not in candidates:
            return None
        return expected_point, match.group("body").strip()

    @staticmethod
    def next_point(point: Optional[str]) -> Optional[str]:
        if point is None:
            return POINT_SEQUENCE[0]
        normalized = point.lower()
        try:
            index = POINT_SEQUENCE.index(normalized)
        except ValueError:
            return None
        if index + 1 >= len(POINT_SEQUENCE):
            return None
        return POINT_SEQUENCE[index + 1]

    @staticmethod
    def point_follows(candidate: str, expected: Optional[str]) -> bool:
        """Return whether candidate occurs later than the expected sequence slot."""
        if expected is None:
            return False
        try:
            return POINT_SEQUENCE.index(candidate.lower()) > POINT_SEQUENCE.index(expected)
        except ValueError:
            return False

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
