#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Source File Resolver for Legal Provision Extraction Pipeline v0.1.
Resolves logical documents to ordered physical PDF source files from metadata/documents.json.
"""

import os
import json
import fitz  # PyMuPDF
from typing import List, Dict, Any, Tuple

class SourceResolver:
    def __init__(self, root_dir: str):
        self.root_dir = root_dir
        self.registry_path = os.path.join(root_dir, "metadata", "documents.json")
        self.doc_map: Dict[str, Dict[str, Any]] = {}
        self.load_registry()

    def load_registry(self):
        if not os.path.exists(self.registry_path):
            raise FileNotFoundError(f"Registry not found at {self.registry_path}")
        with open(self.registry_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for doc in data.get("documents", []):
            doc_id = doc.get("document_id")
            if doc_id:
                self.doc_map[doc_id] = doc

    def get_document(self, document_id: str) -> Dict[str, Any]:
        if document_id not in self.doc_map:
            raise KeyError(f"Document ID '{document_id}' not found in registry.")
        return self.doc_map[document_id]

    def get_all_document_ids(self) -> List[str]:
        return list(self.doc_map.keys())

    def get_source_files(self, document_id: str) -> List[Dict[str, Any]]:
        doc = self.get_document(document_id)
        source_files = doc.get("source_files", [])
        # Ensure ordered by sequence
        return sorted(source_files, key=lambda sf: sf.get("sequence", 1))

    def resolve_pages(self, document_id: str) -> List[Dict[str, Any]]:
        """
        Resolves all pages across physical source files into an ordered list of page tasks.
        Each entry contains:
        - document_id
        - logical_page (1-based global sequence for document)
        - source_file (relative path to file)
        - abs_file_path (absolute path to file)
        - source_page (1-based page index inside physical file)
        - sequence (physical file sequence index)
        """
        source_files = self.get_source_files(document_id)
        pages_tasks = []
        logical_page_counter = 1

        for sf in source_files:
            rel_path = sf.get("path")
            seq = sf.get("sequence", 1)
            abs_path = os.path.join(self.root_dir, rel_path.replace("/", os.sep))

            if not os.path.exists(abs_path):
                raise FileNotFoundError(f"Source file for {document_id} missing on disk: {abs_path}")

            doc_pdf = fitz.open(abs_path)
            num_pages = len(doc_pdf)
            doc_pdf.close()

            for sp in range(1, num_pages + 1):
                pages_tasks.append({
                    "document_id": document_id,
                    "logical_page": logical_page_counter,
                    "source_file": rel_path,
                    "abs_file_path": abs_path,
                    "source_page": sp,
                    "sequence": seq
                })
                logical_page_counter += 1

        return pages_tasks
