#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Orchestration for reproducible legal provision extraction."""

import json
import os
from typing import Any, Dict, List

from src.extraction.appendix_parser import AppendixParser
from src.extraction.legal_parser import LegalParser
from src.extraction.models import LegalProvision, ReviewItem
from src.extraction.pdf_extractor import PDFExtractor
from src.extraction.qcvn_parser import QCVNParser
from src.extraction.reconciliation import (
    LEGAL_PROVISION_TYPES,
    generate_extraction_metadata,
    read_json,
    read_jsonl,
)
from src.extraction.source_resolver import SourceResolver


class ExtractionPipeline:
    VERSION = "0.1.1"

    def __init__(self, root_dir: str):
        self.root_dir = root_dir
        self.resolver = SourceResolver(root_dir)
        self.extractor = PDFExtractor(root_dir)
        self.normalized_dir = os.path.join(root_dir, "normalized")
        self.documents_dir = os.path.join(self.normalized_dir, "documents")
        self.appendices_dir = os.path.join(self.normalized_dir, "appendices")
        self.qcvn_dir = os.path.join(self.normalized_dir, "qcvn")
        self.metadata_dir = os.path.join(root_dir, "metadata")

        os.makedirs(self.documents_dir, exist_ok=True)
        os.makedirs(self.appendices_dir, exist_ok=True)
        os.makedirs(self.qcvn_dir, exist_ok=True)

    def run_all(self, force: bool = False) -> Dict[str, Any]:
        return self.run_documents(self.resolver.get_all_document_ids(), force=force)

    @staticmethod
    def _write_jsonl(path: str, records: List[Dict[str, Any]]) -> None:
        with open(path, "w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    @staticmethod
    def _page_review_items(document_id: str, pages: List[Any]) -> List[ReviewItem]:
        items: List[ReviewItem] = []
        for page in pages:
            if page.extraction.method == "ocr_fallback":
                items.append(ReviewItem(
                    document_id=document_id,
                    source_file=page.source.file,
                    page=page.logical_page,
                    issue_type="ocr_fallback",
                    severity="info",
                    context=f"Page {page.logical_page} was read with targeted OCR.",
                    parser_decision="preserved_ocr_text_with_provenance",
                    reason="The PDF page did not contain a sufficient native text layer.",
                ))
        return items

    def _rebuild_master(self) -> None:
        document_ids = self.resolver.get_all_document_ids()
        document_order = {document_id: index for index, document_id in enumerate(document_ids)}
        records: List[Dict[str, Any]] = []
        for document_id in document_ids:
            path = os.path.join(self.documents_dir, f"{document_id}.jsonl")
            for record in read_jsonl(path):
                if record.get("provision_type") in LEGAL_PROVISION_TYPES:
                    records.append(record)

        def sort_key(record: Dict[str, Any]):
            spans = record.get("source_spans", [])
            page = spans[0].get("page_start", 0) if spans else 0
            type_order = {"article": 0, "clause": 1, "point": 2}
            return (
                document_order.get(record.get("document_id"), 999),
                page,
                record.get("hierarchy", {}).get("article") or "",
                type_order.get(record.get("provision_type"), 9),
                record.get("provision_id", ""),
            )

        records.sort(key=sort_key)
        self._write_jsonl(
            os.path.join(self.normalized_dir, "legal_provisions.jsonl"), records
        )

    def run_documents(self, doc_ids: List[str], force: bool = False) -> Dict[str, Any]:
        registry_ids = self.resolver.get_all_document_ids()
        unknown = sorted(set(doc_ids) - set(registry_ids))
        if unknown:
            raise KeyError(f"Unknown document IDs: {', '.join(unknown)}")

        review_path = os.path.join(self.metadata_dir, "provision_review_required.json")
        existing_reviews = read_json(review_path, [])
        all_review_items: List[Dict[str, Any]] = [
            item for item in existing_reviews if item.get("document_id") not in set(doc_ids)
        ]

        for document_id in doc_ids:
            metadata = self.resolver.get_document(document_id)
            tasks = self.resolver.resolve_pages(document_id)
            pages = self.extractor.extract_document_pages(document_id, tasks, force=force)
            document_provisions: List[LegalProvision] = []
            document_reviews: List[ReviewItem] = self._page_review_items(document_id, pages)

            if document_id == "QCVN_41_2024_BGTVT":
                qcvn_nodes, parser_reviews = QCVNParser(metadata).parse_pages(pages)
                document_reviews.extend(parser_reviews)
                self._write_jsonl(
                    os.path.join(self.qcvn_dir, "QCVN_41_2024_BGTVT.jsonl"),
                    [node.to_dict() for node in qcvn_nodes],
                )
            elif document_id == "ND_165_2024":
                main_pages = [page for page in pages if page.source.sequence == 1]
                appendix_pages = [page for page in pages if page.source.sequence == 2]
                document_provisions, parser_reviews = LegalParser(metadata).parse_pages(main_pages)
                document_reviews.extend(parser_reviews)
                appendix_records, appendix_reviews = AppendixParser(metadata).parse_pages(appendix_pages)
                document_reviews.extend(appendix_reviews)
                self._write_jsonl(
                    os.path.join(self.appendices_dir, "ND_165_2024.jsonl"),
                    appendix_records,
                )
            else:
                document_provisions, parser_reviews = LegalParser(metadata).parse_pages(pages)
                document_reviews.extend(parser_reviews)

            self._write_jsonl(
                os.path.join(self.documents_dir, f"{document_id}.jsonl"),
                [provision.to_dict() for provision in document_provisions],
            )
            all_review_items.extend(item.to_dict() for item in document_reviews)

        all_review_items.sort(
            key=lambda item: (
                registry_ids.index(item.get("document_id"))
                if item.get("document_id") in registry_ids else 999,
                item.get("page", 0),
                item.get("severity", ""),
                item.get("issue_type", ""),
            )
        )
        with open(review_path, "w", encoding="utf-8") as stream:
            json.dump(all_review_items, stream, ensure_ascii=False, indent=2)
            stream.write("\n")

        self._rebuild_master()
        return generate_extraction_metadata(
            self.root_dir,
            pipeline_version=self.VERSION,
            parser_versions={
                "legal_parser": LegalParser.VERSION,
                "qcvn_parser": QCVNParser.VERSION,
                "pdf_extractor": PDFExtractor.EXTRACTOR_VERSION,
                "text_normalizer": self.extractor.normalizer.VERSION,
            },
        )
