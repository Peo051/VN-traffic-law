#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI script to run Legal Provision Extraction Pipeline v0.1.
Usage:
  python scripts/extract_provisions.py --all
  python scripts/extract_provisions.py --document LAW_36_2024
"""

import os
import sys
import argparse
import json

# Unbuffer stdout for background task logging
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from src.extraction.pipeline import ExtractionPipeline

def main():
    parser = argparse.ArgumentParser(description="Legal Provision Extraction Pipeline v0.1")
    parser.add_argument("--all", action="store_true", help="Extract all 11 documents in registry.")
    parser.add_argument("--document", type=str, help="Extract single document by ID.")
    parser.add_argument("--force", action="store_true", help="Force re-extraction of pages, ignoring cache.")
    parser.add_argument("--output-dir", type=str, help="Optional output directory.")

    args = parser.parse_args()

    if not args.all and not args.document:
        print("Please specify --all or --document <DOC_ID>.")
        sys.exit(1)

    pipeline = ExtractionPipeline(root_dir)

    if args.document:
        doc_ids = [args.document]
    else:
        doc_ids = pipeline.resolver.get_all_document_ids()

    print(f"Starting Legal Provision Extraction Pipeline v{pipeline.VERSION} for {len(doc_ids)} documents...\n", flush=True)
    report = pipeline.run_documents(doc_ids, force=args.force)

    totals = report.get("dataset_totals", {})
    print("-" * 50, flush=True)
    print("EXTRACTION COMPLETE", flush=True)
    print(f"Documents processed: {totals.get('documents_processed', 0)}", flush=True)
    print(f"Physical files:      {totals.get('physical_files', 0)}", flush=True)
    print(f"Total pages:         {totals.get('pages', 0)}", flush=True)
    print(f"Native pages:        {totals.get('pages_native_text', 0)}", flush=True)
    print(f"OCR pages:           {totals.get('pages_ocr', 0)}", flush=True)
    print(f"Legal provisions:    {totals.get('legal_provision_records', 0)}", flush=True)
    print(f"Articles parsed:     {totals.get('articles', 0)}", flush=True)
    print(f"Clauses parsed:      {totals.get('clauses', 0)}", flush=True)
    print(f"Points parsed:       {totals.get('points', 0)}", flush=True)
    print(f"QCVN nodes:          {totals.get('qcvn_nodes', 0)}", flush=True)
    print(f"Appendix nodes:      {totals.get('appendix_nodes', 0)}", flush=True)
    print(f"Review items:        {totals.get('review_items_total', 0)}", flush=True)
    print("-" * 50, flush=True)

if __name__ == "__main__":
    main()
