#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sanction Parser for fine ranges and license point deductions.
Phase 6: Temporal Violation Rule Knowledge Base v0.1.
"""

import re
from typing import Dict, Any, Optional, Tuple, List
from src.rules.models import FineInfo, LicensePointsInfo


class SanctionParser:
    """
    Extracts fine ranges and license point deductions deterministically
    from official legal provisions.
    """

    RE_WARNING = re.compile(r"phạt\s+cảnh\s+cáo", re.IGNORECASE)
    RE_FINE_RANGE = re.compile(
        r"[Pp]hạt\s+tiền\s+từ\s+([\d\.\,]+)(?:\s+đồng)?\s+đến\s+([\d\.\,]+)\s+đồng",
        re.DOTALL
    )
    RE_POINTS = re.compile(
        r"trừ\s+điểm(?:\s+giấy\s+phép\s+lái\s+xe)?\s+(\d+)\s+điểm",
        re.IGNORECASE | re.DOTALL
    )

    @classmethod
    def parse_fine_from_text(cls, text: str) -> FineInfo:
        if not text:
            return FineInfo(applicable=False, currency=None, min=None, max=None)

        # Warning penalty
        if cls.RE_WARNING.search(text):
            return FineInfo(
                applicable=True,
                currency=None,
                min=None,
                max=None,
                warning_penalty=True
            )

        # Monetary fine range
        m = cls.RE_FINE_RANGE.search(text)
        if m:
            try:
                min_str = m.group(1).replace(".", "").replace(",", "").strip()
                max_str = m.group(2).replace(".", "").replace(",", "").strip()
                return FineInfo(
                    applicable=True,
                    currency="VND",
                    min=int(min_str),
                    max=int(max_str),
                    warning_penalty=False
                )
            except Exception:
                pass

        return FineInfo(applicable=False, currency=None, min=None, max=None)

    @classmethod
    def parse_points_from_text(cls, text: str) -> Optional[int]:
        if not text:
            return None
        m = cls.RE_POINTS.search(text)
        if m:
            try:
                return int(m.group(1))
            except Exception:
                return None
        return None
