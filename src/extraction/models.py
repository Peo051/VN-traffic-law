#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data models for Legal Provision Extraction Pipeline v0.1.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any

@dataclass
class PageSource:
    file: str
    source_page: int
    sequence: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class PageExtractionMeta:
    method: str  # native_text, layout_text, ocr_fallback
    confidence: float = 1.0
    warnings: List[str] = field(default_factory=list)
    extractor_version: str = "0.1"
    normalizer_version: str = "0.1"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class PageData:
    document_id: str
    logical_page: int
    source: PageSource
    extraction: PageExtractionMeta
    raw_text: str
    normalized_text: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "logical_page": self.logical_page,
            "source": self.source.to_dict(),
            "extraction": self.extraction.to_dict(),
            "raw_text": self.raw_text,
            "normalized_text": self.normalized_text
        }

@dataclass
class SourceSpan:
    file: str
    page_start: int
    page_end: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class TemporalInfo:
    effective_from: Optional[str]
    effective_to: Optional[str]
    source: str  # document_default, document_effective_exception

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class ParseMeta:
    method: str = "deterministic"
    confidence: float = 1.0
    needs_review: bool = False
    contains_amendment_payload: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class Hierarchy:
    part: Optional[str] = None
    chapter: Optional[str] = None
    section: Optional[str] = None
    article: Optional[str] = None
    clause: Optional[int] = None
    point: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class LegalProvision:
    provision_id: str
    document_id: str
    provision_type: str  # part, chapter, section, article, clause, point, node, technical_section
    hierarchy: Hierarchy
    title: Optional[str]
    text: str
    text_scope: str  # full, self
    source_spans: List[SourceSpan]
    temporal: TemporalInfo
    parse: ParseMeta
    parent_provision_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provision_id": self.provision_id,
            "document_id": self.document_id,
            "provision_type": self.provision_type,
            "parent_provision_id": self.parent_provision_id,
            "hierarchy": self.hierarchy.to_dict(),
            "title": self.title,
            "text": self.text,
            "text_scope": self.text_scope,
            "source_spans": [s.to_dict() for s in self.source_spans],
            "temporal": self.temporal.to_dict(),
            "parse": self.parse.to_dict()
        }

@dataclass
class ReviewItem:
    document_id: str
    source_file: str
    page: int
    issue_type: str
    severity: str  # warning, error, info
    context: str
    parser_decision: str
    reason: str
    recovery: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        if self.recovery is None:
            result.pop("recovery")
        return result
