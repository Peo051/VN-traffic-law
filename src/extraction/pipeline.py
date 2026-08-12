#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pipeline Orchestrator for Legal Provision Extraction Pipeline v0.1.
Coordinates source resolution, PDF extraction, normalization, structural parsing,
appendix/QCVN parsing, and metadata reporting.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any

from src.extraction.source_resolver import SourceResolver
from src.extraction.pdf_extractor import PDFExtractor
from src.extraction.legal_parser import LegalParser
from src.extraction.qcvn_parser import QCVNParser
from src.extraction.appendix_parser import AppendixParser
from src.extraction.models import LegalProvision, ReviewItem

class ExtractionPipeline:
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
        doc_ids = self.resolver.get_all_document_ids()
        return self.run_documents(doc_ids, force=force)

    def run_documents(self, doc_ids: List[str], force: bool = False) -> Dict[str, Any]:
        all_provisions: List[LegalProvision] = []
        all_review_items: List[ReviewItem] = []
        all_qcvn_provisions: List[LegalProvision] = []
        all_appendix_records: List[Dict[str, Any]] = []

        per_doc_stats = {}

        for doc_id in doc_ids:
            doc_meta = self.resolver.get_document(doc_id)
            tasks = self.resolver.resolve_pages(doc_id)

            # Extract pages (or load from cache)
            pages = self.extractor.extract_document_pages(doc_id, tasks, force=force)

            native_pages = sum(1 for p in pages if p.extraction.method in ["native_text", "layout_text"])
            ocr_pages = sum(1 for p in pages if p.extraction.method == "ocr_fallback")

            doc_provisions: List[LegalProvision] = []
            doc_reviews: List[ReviewItem] = []

            if doc_id == "QCVN_41_2024_BGTVT":
                q_parser = QCVNParser(doc_meta)
                doc_provisions, doc_reviews = q_parser.parse_pages(pages)
                all_qcvn_provisions.extend(doc_provisions)

                # Save qcvn output file
                qcvn_path = os.path.join(self.qcvn_dir, "QCVN_41_2024_BGTVT.jsonl")
                with open(qcvn_path, "w", encoding="utf-8") as f:
                    for prov in doc_provisions:
                        f.write(json.dumps(prov.to_dict(), ensure_ascii=False) + "\n")
            elif doc_id == "ND_165_2024":
                # ND_165 has main file (seq 1) and appendix file (seq 2)
                main_pages = [p for p in pages if p.source.sequence == 1]
                app_pages = [p for p in pages if p.source.sequence == 2]

                l_parser = LegalParser(doc_meta)
                doc_provisions, doc_reviews = l_parser.parse_pages(main_pages)

                if app_pages:
                    a_parser = AppendixParser(doc_meta)
                    app_records, app_reviews = a_parser.parse_pages(app_pages)
                    all_appendix_records.extend(app_records)
                    doc_reviews.extend(app_reviews)

                    # Save ND_165 appendix output
                    app_path = os.path.join(self.appendices_dir, "ND_165_2024.jsonl")
                    with open(app_path, "w", encoding="utf-8") as f:
                        for rec in app_records:
                            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            else:
                l_parser = LegalParser(doc_meta)
                doc_provisions, doc_reviews = l_parser.parse_pages(pages)

            all_provisions.extend(doc_provisions)
            all_review_items.extend(doc_reviews)

            # Save per-document provisions
            doc_prov_path = os.path.join(self.documents_dir, f"{doc_id}.jsonl")
            with open(doc_prov_path, "w", encoding="utf-8") as f:
                for prov in doc_provisions:
                    f.write(json.dumps(prov.to_dict(), ensure_ascii=False) + "\n")

            parts_cnt = sum(1 for p in doc_provisions if p.provision_type == "part")
            chaps_cnt = sum(1 for p in doc_provisions if p.provision_type == "chapter")
            secs_cnt = sum(1 for p in doc_provisions if p.provision_type == "section")
            arts_cnt = sum(1 for p in doc_provisions if p.provision_type == "article")
            cls_cnt = sum(1 for p in doc_provisions if p.provision_type == "clause")
            pts_cnt = sum(1 for p in doc_provisions if p.provision_type == "point")

            per_doc_stats[doc_id] = {
                "document_id": doc_id,
                "physical_files": len(doc_meta.get("source_files", [])),
                "pages": len(pages),
                "pages_native_text": native_pages,
                "pages_ocr": ocr_pages,
                "parts": parts_cnt,
                "chapters": chaps_cnt,
                "sections": secs_cnt,
                "articles": arts_cnt,
                "clauses": cls_cnt,
                "points": pts_cnt,
                "tables_detected": 0,
                "review_items": len(doc_reviews),
                "validation_errors": 0
            }

        # Sort master provisions list deterministically
        def prov_sort_key(prov: LegalProvision):
            doc_idx = doc_ids.index(prov.document_id) if prov.document_id in doc_ids else 999
            sp = prov.source_spans[0].page_start if prov.source_spans else 0
            return (doc_idx, sp, prov.provision_id)

        all_provisions.sort(key=prov_sort_key)

        # Save master legal_provisions.jsonl
        master_path = os.path.join(self.normalized_dir, "legal_provisions.jsonl")
        with open(master_path, "w", encoding="utf-8") as f:
            for prov in all_provisions:
                f.write(json.dumps(prov.to_dict(), ensure_ascii=False) + "\n")

        # Save metadata reports
        self._write_review_required(all_review_items)
        report_summary = self._write_extraction_report(per_doc_stats)
        self._write_manifest(len(doc_ids))

        return report_summary

    def _write_review_required(self, review_items: List[ReviewItem]):
        rev_path = os.path.join(self.metadata_dir, "provision_review_required.json")
        out_list = [r.to_dict() for r in review_items]
        with open(rev_path, "w", encoding="utf-8") as f:
            json.dump(out_list, f, ensure_ascii=False, indent=2)

    def _write_extraction_report(self, per_doc_stats: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        report_path = os.path.join(self.metadata_dir, "provision_extraction_report.json")

        totals = {
            "documents_processed": len(per_doc_stats),
            "physical_files": sum(s["physical_files"] for s in per_doc_stats.values()),
            "pages": sum(s["pages"] for s in per_doc_stats.values()),
            "pages_native_text": sum(s["pages_native_text"] for s in per_doc_stats.values()),
            "pages_ocr": sum(s["pages_ocr"] for s in per_doc_stats.values()),
            "parts": sum(s["parts"] for s in per_doc_stats.values()),
            "chapters": sum(s["chapters"] for s in per_doc_stats.values()),
            "sections": sum(s["sections"] for s in per_doc_stats.values()),
            "articles": sum(s["articles"] for s in per_doc_stats.values()),
            "clauses": sum(s["clauses"] for s in per_doc_stats.values()),
            "points": sum(s["points"] for s in per_doc_stats.values()),
            "tables_detected": sum(s["tables_detected"] for s in per_doc_stats.values()),
            "review_items": sum(s["review_items"] for s in per_doc_stats.values()),
            "validation_errors": 0
        }

        report_data = {
            "dataset": "Vietnam Traffic Legal Dataset",
            "schema_version": "0.1",
            "dataset_totals": totals,
            "documents": per_doc_stats
        }

        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)

        return report_data

    def _write_manifest(self, doc_count: int):
        manifest_path = os.path.join(self.metadata_dir, "provision_dataset_manifest.json")
        manifest = {
            "dataset": "Vietnam Traffic Legal Dataset",
            "registry_schema_version": "1.1",
            "provision_schema_version": "0.1",
            "generated_at": datetime.now().isoformat(),
            "documents": doc_count,
            "source_files": 13,
            "generator": {
                "script": "scripts/extract_provisions.py"
            }
        }
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
