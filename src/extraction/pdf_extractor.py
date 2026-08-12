#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF Extractor module for Legal Provision Extraction Pipeline v0.1.
Prioritizes native text extraction, layout-aware extraction, and targeted OCR fallback for scanned documents.
"""

import os
import sys
import json
import fitz  # PyMuPDF
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any, Optional

from src.extraction.models import PageData, PageSource, PageExtractionMeta
from src.extraction.text_normalizer import TextNormalizer

try:
    import pytesseract
    from PIL import Image
    import io
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

class PDFExtractor:
    EXTRACTOR_VERSION = "0.2"
    OCR_DOCUMENTS = frozenset({
        "LAW_112_2025",
        "LAW_118_2025",
        "ND_165_2024",
        "ND_168_2024",
        "ND_238_2026",
        "ND_241_2026",
    })
    OCR_NATIVE_TEXT_THRESHOLD = 500

    def __init__(self, root_dir: str):
        self.root_dir = root_dir
        self.normalizer = TextNormalizer()
        self.pages_cache_dir = os.path.join(root_dir, "normalized", "pages")
        os.makedirs(self.pages_cache_dir, exist_ok=True)

    def extract_page(self, task: Dict[str, Any]) -> PageData:
        doc_id = task["document_id"]
        logical_page = task["logical_page"]
        rel_file = task["source_file"]
        abs_file = task["abs_file_path"]
        source_page = task["source_page"]
        seq = task["sequence"]

        doc_pdf = fitz.open(abs_file)
        page = doc_pdf[source_page - 1]

        warnings = []
        raw_text = page.get_text("text")

        clean_native = raw_text.strip()
        method = "native_text"
        confidence = 1.0

        should_prefer_ocr = (
            doc_id in self.OCR_DOCUMENTS
            and len(clean_native) < self.OCR_NATIVE_TEXT_THRESHOLD
        )

        if should_prefer_ocr and OCR_AVAILABLE:
            ocr_text = self._ocr_page(page)
            if ocr_text and len(ocr_text.strip()) > len(clean_native):
                raw_text = ocr_text
                method = "ocr_fallback"
                confidence = 0.8
                warnings.append("Scanned document page; used targeted OCR fallback.")
            elif len(clean_native) >= 5:
                method = "native_text"
                warnings.append("Targeted OCR did not improve the available native text.")
            else:
                raw_text = ""
                method = "layout_text"
                confidence = 0.5
                warnings.append("Page text empty and targeted OCR returned empty.")
        elif len(clean_native) >= 5:
            method = "native_text"
        else:
            layout_text = page.get_text("blocks")
            layout_str = "\n".join([b[4] for b in layout_text if len(b) >= 5 and b[4].strip()])
            if len(layout_str.strip()) >= 5:
                raw_text = layout_str
                method = "layout_text"
                confidence = 0.9
            elif OCR_AVAILABLE and doc_id in self.OCR_DOCUMENTS:
                # Targeted OCR fallback for the known scanned documents.
                ocr_text = self._ocr_page(page)
                if ocr_text and len(ocr_text.strip()) > 0:
                    raw_text = ocr_text
                    method = "ocr_fallback"
                    confidence = 0.8
                    warnings.append("Scanned document page; used OCR fallback.")
                else:
                    raw_text = ""
                    method = "layout_text"
                    confidence = 0.5
                    warnings.append("Page text empty and OCR returned empty.")
            else:
                raw_text = ""
                method = "layout_text"
                confidence = 0.5
                warnings.append("Page text empty or image diagram.")

        doc_pdf.close()

        # Generate normalized text
        normalized_text = self.normalizer.normalize(raw_text)

        source_obj = PageSource(
            file=rel_file,
            source_page=source_page,
            sequence=seq
        )
        meta_obj = PageExtractionMeta(
            method=method,
            confidence=confidence,
            warnings=warnings,
            extractor_version=self.EXTRACTOR_VERSION,
            normalizer_version=self.normalizer.VERSION,
        )

        return PageData(
            document_id=doc_id,
            logical_page=logical_page,
            source=source_obj,
            extraction=meta_obj,
            raw_text=raw_text,
            normalized_text=normalized_text
        )

    def _ocr_page(self, page: fitz.Page) -> str:
        try:
            pix = page.get_pixmap(dpi=150)
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            try:
                ocr_txt = pytesseract.image_to_string(img, lang="vie")
            except Exception:
                ocr_txt = pytesseract.image_to_string(img)
            return ocr_txt
        except Exception:
            return ""

    @staticmethod
    def _cache_matches_task(page: PageData, task: Dict[str, Any]) -> bool:
        return (
            page.document_id == task["document_id"]
            and page.logical_page == task["logical_page"]
            and page.source.file == task["source_file"]
            and page.source.source_page == task["source_page"]
            and page.source.sequence == task["sequence"]
        )

    def _cache_needs_extraction(self, page: PageData) -> bool:
        if page.extraction.extractor_version == self.EXTRACTOR_VERSION:
            return False
        if page.document_id not in self.OCR_DOCUMENTS:
            return False
        raw_text = page.raw_text.strip()
        if page.extraction.method == "layout_text" and not raw_text:
            return True
        return (
            page.extraction.method == "native_text"
            and len(raw_text) < self.OCR_NATIVE_TEXT_THRESHOLD
        )

    def _load_cached_pages(self, cache_file: str) -> Dict[int, PageData]:
        cached_pages: Dict[int, PageData] = {}
        if not os.path.exists(cache_file):
            return cached_pages
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    page = PageData(
                        document_id=data["document_id"],
                        logical_page=data["logical_page"],
                        source=PageSource(**data["source"]),
                        extraction=PageExtractionMeta(**data["extraction"]),
                        raw_text=data["raw_text"],
                        normalized_text=data["normalized_text"],
                    )
                    cached_pages[page.logical_page] = page
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            return {}
        return cached_pages

    def extract_document_pages(self, document_id: str, tasks: List[Dict[str, Any]], force: bool = False) -> List[PageData]:
        cache_file = os.path.join(self.pages_cache_dir, f"{document_id}.jsonl")
        cached_pages = {} if force else self._load_cached_pages(cache_file)
        pages: List[PageData] = []
        tasks_to_extract: List[Dict[str, Any]] = []
        for task in tasks:
            cached = cached_pages.get(task["logical_page"])
            if (
                cached is None
                or not self._cache_matches_task(cached, task)
                or self._cache_needs_extraction(cached)
            ):
                tasks_to_extract.append(task)

        extracted_pages: Dict[int, PageData] = {}
        if tasks_to_extract:
            worker_count = min(4, len(tasks_to_extract), os.cpu_count() or 1)
            print(
                f"[{document_id}] Extracting {len(tasks_to_extract)} pages with {worker_count} workers...",
                flush=True,
            )
            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                for page in executor.map(self.extract_page, tasks_to_extract):
                    extracted_pages[page.logical_page] = page

        for task in tasks:
            cached = extracted_pages.get(task["logical_page"])
            if cached is None:
                cached = cached_pages[task["logical_page"]]
                # Normalization is cheap and versioned separately from OCR/PDF
                # extraction, so parser changes cannot reuse stale normalized text.
                cached.normalized_text = self.normalizer.normalize(cached.raw_text)
                cached.extraction.extractor_version = self.EXTRACTOR_VERSION
                cached.extraction.normalizer_version = self.normalizer.VERSION
            pages.append(cached)

        with open(cache_file, "w", encoding="utf-8") as f:
            for page in pages:
                f.write(json.dumps(page.to_dict(), ensure_ascii=False) + "\n")

        extracted_count = len(tasks_to_extract)
        if extracted_count:
            print(
                f"[{document_id}] Re-extracted {extracted_count} of {len(tasks)} pages; reused {len(tasks) - extracted_count}.",
                flush=True,
            )
        else:
            print(f"[{document_id}] Loaded {len(pages)} pages from validated cache.", flush=True)
        return pages
