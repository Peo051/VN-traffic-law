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

        if len(clean_native) >= 5:
            method = "native_text"
        else:
            layout_text = page.get_text("blocks")
            layout_str = "\n".join([b[4] for b in layout_text if len(b) >= 5 and b[4].strip()])
            if len(layout_str.strip()) >= 5:
                raw_text = layout_str
                method = "layout_text"
                confidence = 0.9
            elif OCR_AVAILABLE and doc_id == "LAW_118_2025":
                # OCR Fallback for scanned text PDF LAW_118_2025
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
            warnings=warnings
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

    def extract_document_pages(self, document_id: str, tasks: List[Dict[str, Any]], force: bool = False) -> List[PageData]:
        cache_file = os.path.join(self.pages_cache_dir, f"{document_id}.jsonl")
        
        if not force and os.path.exists(cache_file):
            cached_pages = []
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            d = json.loads(line)
                            src = PageSource(**d["source"])
                            ext = PageExtractionMeta(**d["extraction"])
                            pdata = PageData(
                                document_id=d["document_id"],
                                logical_page=d["logical_page"],
                                source=src,
                                extraction=ext,
                                raw_text=d["raw_text"],
                                normalized_text=d["normalized_text"]
                            )
                            cached_pages.append(pdata)
                if len(cached_pages) == len(tasks):
                    print(f"[{document_id}] Loaded {len(cached_pages)} pages from cache.", flush=True)
                    return cached_pages
            except Exception:
                pass

        print(f"[{document_id}] Extracting {len(tasks)} pages...", flush=True)
        extracted_pages = []
        with open(cache_file, "w", encoding="utf-8") as f:
            for idx, task in enumerate(tasks, 1):
                pdata = self.extract_page(task)
                extracted_pages.append(pdata)
                f.write(json.dumps(pdata.to_dict(), ensure_ascii=False) + "\n")

        return extracted_pages
