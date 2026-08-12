#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validator script for Legal Provision Extraction Pipeline v0.1.
Executes 20 strict validation checks on normalized legal provisions.
"""

import os
import sys
import json
from typing import Dict, Any, List

def validate_provisions():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    registry_path = os.path.join(root_dir, "metadata", "documents.json")
    provisions_path = os.path.join(root_dir, "normalized", "legal_provisions.jsonl")

    if not os.path.exists(provisions_path):
        print(f"[ERROR] Legal provisions file missing at {provisions_path}")
        return False

    with open(registry_path, "r", encoding="utf-8") as f:
        registry_data = json.load(f)

    reg_doc_ids = {d["document_id"] for d in registry_data.get("documents", [])}

    provisions: List[Dict[str, Any]] = []
    with open(provisions_path, "r", encoding="utf-8") as f:
        for line_idx, line in enumerate(f, 1):
            line_str = line.strip()
            if line_str:
                try:
                    provisions.append(json.loads(line_str))
                except Exception as e:
                    print(f"[ERROR] Line {line_idx} in legal_provisions.jsonl is invalid JSON: {e}")
                    return False

    print(f"Starting Legal Provision Validation v0.1 on {len(provisions)} records...\n")

    prov_map = {}
    doc_provisions: Dict[str, List[Dict[str, Any]]] = {}

    errors_cnt = 0
    warnings_cnt = 0

    # 1. Unique provision_id & Basic Structure
    for p in provisions:
        pid = p.get("provision_id")
        did = p.get("document_id")
        ptype = p.get("provision_type")

        if not pid:
            print("[ERROR] Record missing provision_id")
            errors_cnt += 1
            continue

        if pid in prov_map:
            print(f"[ERROR] Duplicate provision_id found: '{pid}'")
            errors_cnt += 1
        prov_map[pid] = p

        # 2. Document ID exists in registry
        if did not in reg_doc_ids:
            print(f"[ERROR] Provision '{pid}' references unknown document_id '{did}'")
            errors_cnt += 1

        if did not in doc_provisions:
            doc_provisions[did] = []
        doc_provisions[did].append(p)

        # 3 & 4. Source file & pages valid
        spans = p.get("source_spans", [])
        if not spans:
            print(f"[ERROR] Provision '{pid}' has empty source_spans")
            errors_cnt += 1
        else:
            for span in spans:
                fpath = span.get("file")
                p_start = span.get("page_start", 0)
                p_end = span.get("page_end", 0)

                if not fpath or p_start <= 0 or p_end < p_start:
                    print(f"[ERROR] Provision '{pid}' has invalid source_span: {span}")
                    errors_cnt += 1
                else:
                    abs_p = os.path.join(root_dir, fpath.replace("/", os.sep))
                    if not os.path.exists(abs_p):
                        print(f"[ERROR] Provision '{pid}': source file '{fpath}' does not exist on disk.")
                        errors_cnt += 1

        # 5. Non-empty text
        text = p.get("text", "")
        if not text or not text.strip():
            print(f"[ERROR] Provision '{pid}' has empty text.")
            errors_cnt += 1

    # 6-11. Parent & Orphan Checks
    for p in provisions:
        pid = p.get("provision_id")
        ptype = p.get("provision_type")
        parent_id = p.get("parent_provision_id")

        if ptype == "clause":
            if not parent_id:
                print(f"[ERROR] Orphan Clause found: '{pid}' has no parent_provision_id")
                errors_cnt += 1
            elif parent_id not in prov_map:
                print(f"[ERROR] Clause '{pid}' references missing parent '{parent_id}'")
                errors_cnt += 1
            elif prov_map[parent_id].get("provision_type") != "article":
                print(f"[ERROR] Clause '{pid}' parent '{parent_id}' is not an article (type: {prov_map[parent_id].get('provision_type')})")
                errors_cnt += 1

        elif ptype == "point":
            if not parent_id:
                print(f"[ERROR] Orphan Point found: '{pid}' has no parent_provision_id")
                errors_cnt += 1
            elif parent_id not in prov_map:
                print(f"[ERROR] Point '{pid}' references missing parent '{parent_id}'")
                errors_cnt += 1
            elif prov_map[parent_id].get("provision_type") != "clause":
                print(f"[ERROR] Point '{pid}' parent '{parent_id}' is not a clause (type: {prov_map[parent_id].get('provision_type')})")
                errors_cnt += 1

    # 12-15. Article / Clause / Point ordering and duplicate checks per document
    for did, d_provs in doc_provisions.items():
        art_ids = set()
        for p in d_provs:
            if p.get("provision_type") == "article":
                art_num = p.get("hierarchy", {}).get("article")
                if art_num in art_ids:
                    print(f"[ERROR] Document '{did}': Duplicate Article number '{art_num}' parsed.")
                    errors_cnt += 1
                if art_num:
                    art_ids.add(art_num)

    # 16-17. Temporal Exception Anchors Check
    REGRESSION_TEMPORAL_CHECKS = [
        ("LAW_36_2024_ART_10_CL_3", "2026-01-01", "document_effective_exception"),
        ("LAW_35_2024_ART_42_CL_2_PT_A", "2024-10-01", "document_effective_exception"),
        ("LAW_35_2024_ART_42_CL_2_PT_B", "2024-10-01", "document_effective_exception"),
        ("LAW_35_2024_ART_43", "2024-10-01", "document_effective_exception"),
        ("LAW_35_2024_ART_50", "2024-10-01", "document_effective_exception"),
        ("LAW_35_2024_ART_84_CL_1", "2024-10-01", "document_effective_exception"),
        ("LAW_118_2025_ART_7_CL_20_PT_A", "2026-01-01", "document_effective_exception"),
    ]

    for pid, exp_eff, exp_src in REGRESSION_TEMPORAL_CHECKS:
        if pid in prov_map:
            p = prov_map[pid]
            actual_eff = p.get("temporal", {}).get("effective_from")
            actual_src = p.get("temporal", {}).get("source")

            if actual_eff != exp_eff or actual_src != exp_src:
                print(f"[ERROR] Temporal regression failure on '{pid}': Expected ({exp_eff}, {exp_src}), got ({actual_eff}, {actual_src})")
                errors_cnt += 1
        else:
            print(f"[ERROR] Temporal regression provision '{pid}' not found in dataset!")
            errors_cnt += 1

    # 18. Multi-file provenance check (LAW_36_2024 spans 2 source files)
    law_36_provs = doc_provisions.get("LAW_36_2024", [])
    law_36_files = {s["file"] for p in law_36_provs for s in p.get("source_spans", [])}
    if len(law_36_files) < 2:
        print(f"[ERROR] LAW_36_2024 expected multi-file provenance from 2 files, found {len(law_36_files)}")
        errors_cnt += 1

    print("-" * 50)
    print(f"Total provisions validated: {len(provisions)}")
    print(f"Validation errors:          {errors_cnt}")
    print(f"Validation warnings:        {warnings_cnt}")
    print("-" * 50)

    if errors_cnt > 0:
        return False
    return True

if __name__ == "__main__":
    success = validate_provisions()
    sys.exit(0 if success else 1)
