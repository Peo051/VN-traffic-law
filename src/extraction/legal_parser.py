#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Legal Parser for Legal Provision Extraction Pipeline v0.1.
Parses Vietnamese laws, decrees, and circulars into canonical LegalProvision records.
Supports quote tracking to prevent embedded quoted text from creating duplicate clauses/points.
"""

from typing import List, Dict, Any, Optional, Tuple
from src.extraction.models import (
    PageData, LegalProvision, Hierarchy, SourceSpan, TemporalInfo, ParseMeta, ReviewItem
)
from src.extraction.structural_parser import StructuralParser

class LegalParser:
    def __init__(self, doc_metadata: Dict[str, Any]):
        self.doc_metadata = doc_metadata
        self.doc_id = doc_metadata["document_id"]
        self.doc_effective_from = doc_metadata.get("effective_from")
        self.doc_effective_to = doc_metadata.get("effective_to")
        self.effective_exceptions = doc_metadata.get("effective_exceptions", [])

    def parse_pages(self, pages: List[PageData]) -> Tuple[List[LegalProvision], List[ReviewItem]]:
        provisions: List[LegalProvision] = []
        review_items: List[ReviewItem] = []

        current_part: Optional[str] = None
        current_chapter: Optional[str] = None
        current_section: Optional[str] = None

        current_article: Optional[Dict[str, Any]] = None
        current_clause: Optional[Dict[str, Any]] = None
        current_point: Optional[Dict[str, Any]] = None

        in_quote = False

        def resolve_temporal(art_str: Optional[str], cl_num: Optional[int], pt_ltr: Optional[str]) -> TemporalInfo:
            if not art_str:
                return TemporalInfo(effective_from=self.doc_effective_from, effective_to=self.doc_effective_to, source="document_default")

            art_int = None
            try:
                clean_art = "".join(filter(str.isdigit, art_str))
                if clean_art:
                    art_int = int(clean_art)
            except ValueError:
                pass

            for exc in self.effective_exceptions:
                eff_from = exc.get("effective_from")
                eff_to = exc.get("effective_to")
                targets = exc.get("targets", [])

                for t in targets:
                    target_art = t.get("article")
                    if art_int is not None and target_art == art_int:
                        target_cl = t.get("clause")
                        target_pts = t.get("points")

                        if target_cl is None:
                            return TemporalInfo(effective_from=eff_from, effective_to=eff_to, source="document_effective_exception")
                        elif target_cl == cl_num:
                            if target_pts is None or len(target_pts) == 0 or pt_ltr is None:
                                return TemporalInfo(effective_from=eff_from, effective_to=eff_to, source="document_effective_exception")
                            elif pt_ltr and pt_ltr.lower() in [p.lower() for p in target_pts]:
                                return TemporalInfo(effective_from=eff_from, effective_to=eff_to, source="document_effective_exception")

            return TemporalInfo(effective_from=self.doc_effective_from, effective_to=self.doc_effective_to, source="document_default")

        def finalize_point():
            nonlocal current_point
            if current_point and current_clause:
                pt_letter = current_point["point_letter"]
                pt_id_suffix = StructuralParser.normalize_point_id(pt_letter)
                prov_id = f"{current_clause['provision_id']}_PT_{pt_id_suffix}"

                temp_info = resolve_temporal(
                    current_article["article_number"],
                    current_clause["clause_number"],
                    pt_letter
                )

                h = Hierarchy(
                    part=current_part,
                    chapter=current_chapter,
                    section=current_section,
                    article=current_article["article_number"],
                    clause=current_clause["clause_number"],
                    point=pt_letter
                )

                span = SourceSpan(
                    file=current_point["file"],
                    page_start=current_point["page_start"],
                    page_end=current_point["page_end"]
                )

                pt_text = "\n".join(current_point["lines"]).strip()

                provision = LegalProvision(
                    provision_id=prov_id,
                    document_id=self.doc_id,
                    provision_type="point",
                    parent_provision_id=current_clause["provision_id"],
                    hierarchy=h,
                    title=None,
                    text=pt_text,
                    text_scope="self",
                    source_spans=[span],
                    temporal=temp_info,
                    parse=ParseMeta(method="deterministic", confidence=1.0, needs_review=False)
                )
                provisions.append(provision)
                current_point = None

        def finalize_clause():
            nonlocal current_clause
            finalize_point()
            if current_clause and current_article:
                cl_num = current_clause["clause_number"]
                prov_id = current_clause["provision_id"]

                temp_info = resolve_temporal(
                    current_article["article_number"],
                    cl_num,
                    None
                )

                h = Hierarchy(
                    part=current_part,
                    chapter=current_chapter,
                    section=current_section,
                    article=current_article["article_number"],
                    clause=cl_num,
                    point=None
                )

                span = SourceSpan(
                    file=current_clause["file"],
                    page_start=current_clause["page_start"],
                    page_end=current_clause["page_end"]
                )

                cl_text = "\n".join(current_clause["lines"]).strip()

                provision = LegalProvision(
                    provision_id=prov_id,
                    document_id=self.doc_id,
                    provision_type="clause",
                    parent_provision_id=current_article["provision_id"],
                    hierarchy=h,
                    title=None,
                    text=cl_text,
                    text_scope="full",
                    source_spans=[span],
                    temporal=temp_info,
                    parse=ParseMeta(method="deterministic", confidence=1.0, needs_review=False)
                )
                provisions.append(provision)
                current_clause = None

        def finalize_article():
            nonlocal current_article
            finalize_clause()
            if current_article:
                art_num = current_article["article_number"]
                prov_id = current_article["provision_id"]

                temp_info = resolve_temporal(
                    art_num,
                    None,
                    None
                )

                h = Hierarchy(
                    part=current_part,
                    chapter=current_chapter,
                    section=current_section,
                    article=art_num,
                    clause=None,
                    point=None
                )

                span = SourceSpan(
                    file=current_article["file"],
                    page_start=current_article["page_start"],
                    page_end=current_article["page_end"]
                )

                art_text = "\n".join(current_article["lines"]).strip()

                provision = LegalProvision(
                    provision_id=prov_id,
                    document_id=self.doc_id,
                    provision_type="article",
                    parent_provision_id=None,
                    hierarchy=h,
                    title=current_article["title"],
                    text=art_text,
                    text_scope="full",
                    source_spans=[span],
                    temporal=temp_info,
                    parse=ParseMeta(method="deterministic", confidence=1.0, needs_review=False)
                )
                provisions.append(provision)
                current_article = None

        # Parse text line by line across all pages
        for pdata in pages:
            rel_file = pdata.source.file
            log_page = pdata.logical_page
            norm_text = pdata.normalized_text

            if not norm_text or not norm_text.strip():
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=rel_file,
                    page=log_page,
                    issue_type="empty_page",
                    severity="warning",
                    context=f"Page {log_page} extracted text is empty.",
                    parser_decision="skipped_empty_page",
                    reason="No readable text extracted for page."
                ))
                continue

            lines = norm_text.split("\n")
            for line in lines:
                line_s = line.strip()
                if not line_s:
                    continue

                open_q = line_s.count('“') + line_s.count('"')
                close_q = line_s.count('”') + line_s.count('"')

                # If inside a quote block, treat lines as continuation text until quote closes
                if in_quote:
                    if close_q > 0 and (close_q >= open_q):
                        in_quote = False
                    
                    if current_point is not None:
                        current_point["page_end"] = log_page
                        current_point["lines"].append(line_s)
                    if current_clause is not None:
                        current_clause["page_end"] = log_page
                        current_clause["lines"].append(line_s)
                    if current_article is not None:
                        current_article["page_end"] = log_page
                        current_article["lines"].append(line_s)
                    continue

                # 1. Match Part
                part_match = StructuralParser.match_part(line_s)
                if part_match:
                    current_part = part_match[0]
                    continue

                # 2. Match Chapter
                chap_match = StructuralParser.match_chapter(line_s)
                if chap_match:
                    current_chapter = chap_match[0]
                    continue

                # 3. Match Section
                sec_match = StructuralParser.match_section(line_s)
                if sec_match:
                    current_section = sec_match[0]
                    continue

                # 4. Match Article
                art_match = StructuralParser.match_article(line_s)
                if art_match:
                    finalize_article()
                    art_num, art_title = art_match
                    current_article = {
                        "article_number": art_num,
                        "title": art_title if art_title else None,
                        "provision_id": f"{self.doc_id}_ART_{art_num.upper()}",
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }
                    if open_q > close_q:
                        in_quote = True
                    continue

                # 5. Match Clause
                cl_match = StructuralParser.match_clause(line_s)
                if cl_match and current_article is not None:
                    cl_num, cl_text_rest = cl_match
                    finalize_clause()
                    current_clause = {
                        "clause_number": cl_num,
                        "provision_id": f"{current_article['provision_id']}_CL_{cl_num}",
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }
                    current_article["page_end"] = log_page
                    current_article["lines"].append(line_s)
                    if open_q > close_q:
                        in_quote = True
                    continue

                # 6. Match Point
                pt_match = StructuralParser.match_point(line_s)
                if pt_match and current_clause is not None:
                    pt_ltr, pt_text_rest = pt_match
                    finalize_point()
                    current_point = {
                        "point_letter": pt_ltr,
                        "file": rel_file,
                        "page_start": log_page,
                        "page_end": log_page,
                        "lines": [line_s]
                    }
                    current_clause["page_end"] = log_page
                    current_clause["lines"].append(line_s)
                    current_article["page_end"] = log_page
                    current_article["lines"].append(line_s)
                    if open_q > close_q:
                        in_quote = True
                    continue

                # Check if quote opens on non-heading continuation line
                if open_q > close_q:
                    in_quote = True

                # Continuation line
                if current_point is not None:
                    current_point["page_end"] = log_page
                    current_point["lines"].append(line_s)

                if current_clause is not None:
                    current_clause["page_end"] = log_page
                    current_clause["lines"].append(line_s)

                if current_article is not None:
                    current_article["page_end"] = log_page
                    current_article["lines"].append(line_s)

        # Finalize remaining open provisions at end of document
        finalize_article()

        # Deduplicate provisions by provision_id if any duplicate clause/point keys occurred
        dedup_provisions: List[LegalProvision] = []
        seen_ids = set()
        for prov in provisions:
            if prov.provision_id not in seen_ids:
                seen_ids.add(prov.provision_id)
                dedup_provisions.append(prov)
            else:
                review_items.append(ReviewItem(
                    document_id=self.doc_id,
                    source_file=prov.source_spans[0].file,
                    page=prov.source_spans[0].page_start,
                    issue_type="duplicate_provision_id",
                    severity="warning",
                    context=f"Duplicate provision_id {prov.provision_id} ignored.",
                    parser_decision="deduplicated",
                    reason="Retained first occurrence, dropped sub-duplicate."
                ))

        # Sanity check: verify article numbering continuity
        prev_art_num = None
        for prov in dedup_provisions:
            if prov.provision_type == "article":
                art_str = prov.hierarchy.article
                try:
                    clean_art = "".join(filter(str.isdigit, art_str))
                    if clean_art:
                        art_num = int(clean_art)
                        if prev_art_num is not None and (art_num <= prev_art_num or art_num > prev_art_num + 5):
                            review_items.append(ReviewItem(
                                document_id=self.doc_id,
                                source_file=prov.source_spans[0].file,
                                page=prov.source_spans[0].page_start,
                                issue_type="article_order_jump",
                                severity="warning",
                                context=f"Article {art_str} follows Article {prev_art_num}.",
                                parser_decision="flagged_for_review",
                                reason="Discontinuity or jump in article numbering sequence."
                            ))
                        prev_art_num = art_num
                except ValueError:
                    pass

        return dedup_provisions, review_items
